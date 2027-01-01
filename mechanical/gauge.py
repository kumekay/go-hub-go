"""Build the v4 fit prints with the proposed symmetric kickstand cutout.

Run from the repository root with: uv run mechanical/gauge.py OUTPUT_DIRECTORY
"""
# /// script
# requires-python = ">=3.10"
# dependencies = ["manifold3d>=3", "numpy", "scipy", "shapely>=2.1", "trimesh>=4"]
# ///

import argparse
import math
import sys
from io import BytesIO
from pathlib import Path

import manifold3d as m
import numpy as np
import section_go as g
import shapely as s
import trimesh
from shapely import affinity

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pcb/scripts"))
from sexpr import find, first, parse


def xy(item, key):
    return tuple(map(float, first(item, key)[1:3]))


def board(verify_board=False):
    pcb = parse((ROOT / "pcb/go-hub-go.kicad_pcb").read_text())
    parts = {first(fp, "property")[2]: fp for fp in find(pcb, "footprint")}
    jx, jy = xy(parts["J1"], "at")
    ox, oy = jx - g.USB[0], jy - g.USB[1]

    def local(item, key):
        x, y = xy(item, key)
        return round(x - ox, 5), round(y - oy, 5)

    # Keep the board envelope and J1 datum. The proposed cut is independent of KiCad.
    edges, drawing = [], []
    for item in find(pcb, "gr_line") + find(pcb, "gr_arc"):
        layer = first(item, "layer")[1]
        keys = ("start", "mid", "end") if item[0] == "gr_arc" else ("start", "end")
        points = [local(item, key) for key in keys]
        if layer == "Edge.Cuts":
            assert len(points) == 2
            edges.append(s.LineString(points))
        elif layer == "Dwgs.User":
            drawing.append(s.LineString(points))
    (routed,) = s.get_parts(s.polygonize(edges))
    assert routed.is_valid and abs(routed.length - sum(e.length for e in edges)) < 0.001
    assert np.allclose(routed.bounds, (15.8, 1.2, 190.3, 16.4))
    left, front, right, back = routed.bounds
    a, b, c, d = g.symmetric(16.8, 13.3)
    flat = back - 1.4
    outline = s.Polygon(
        [
            (left, front),
            (right, front),
            (right, back),
            (d, back),
            (c, flat),
            (b, flat),
            (a, back),
            (left, back),
        ]
    )
    if verify_board:
        assert outline.symmetric_difference(routed).area < 0.001, "Edge.Cuts differs from v4"
        for segment in g.bottom() + g.port():
            expected = s.LineString(segment)
            assert any(expected.hausdorff_distance(line) < 0.001 for line in drawing), segment

    # Show mounting holes and header drills on the raised board, not the tablet.
    for ref in ("H1", "H2", "H3", "H4", "J5", "J6", "J7"):
        fp = parts[ref]
        x, y = local(fp, "at")
        angle = float((first(fp, "at")[3:] or [0])[0])
        for pad in find(fp, "pad"):
            p = affinity.rotate(s.Point(xy(pad, "at")), -angle, origin=(0, 0))
            hole = affinity.translate(p, x, y).buffer(
                float(first(pad, "drill")[1]) / 2, quad_segs=20
            )
            assert outline.contains(hole)
            outline -= hole
    return outline


def profile(segments):
    """Tessellate the circular arcs, preserving the through point on semicircles."""
    points = []
    for segment in segments:
        points.append(segment[0])
        if len(segment) == 2:
            continue
        a, b, c = np.array(segment)
        center = np.linalg.solve(2 * np.array([b - a, c - a]), [b @ b - a @ a, c @ c - a @ a])
        start, mid, end = [math.atan2(*(v - center)[::-1]) for v in (a, b, c)]
        sweep = (end - start) % math.tau
        if (mid - start) % math.tau > sweep:
            sweep -= math.tau
        for t in np.linspace(start, start + sweep, 65)[1:-1]:
            points.append(
                center + np.linalg.norm(a - center) * np.array([math.cos(t), math.sin(t)])
            )
    return s.Polygon(points)


def layer(poly, height, z=0):
    assert poly.is_valid and poly.geom_type == "Polygon"
    poly = s.orient_polygons(poly)
    rings = [np.asarray(r.coords)[:-1] for r in (poly.exterior, *poly.interiors)]
    return m.CrossSection(rings).extrude(height).translate((0, 0, z))


def save(path, solid, base, height):
    # Top view of the print: USB-C at left, glass toward the top, flat face down.
    x, _, _, y = base.bounds
    solid = solid.translate((-x, -y, 0)).mirror((0, 1, 0))
    mesh = solid.to_mesh()
    data = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts).export(file_type="stl")

    check = trimesh.load_mesh(BytesIO(data), file_type="stl")
    assert check.is_volume and check.body_count == 1 and check.area_faces.min() > 0
    assert np.allclose(check.bounds[:, 2], [0, height])
    # No cap or bridge across the sight window at any height.
    projected = check.triangles[:, :, :2] * [1, -1] + [x, y]
    window = profile(g.port()).buffer(-0.002)
    assert not s.intersects(s.polygons(projected), window).any()
    floor = projected[(check.triangles[:, :, 2] == 0).all(axis=1)]
    actual = s.coverage_union_all(s.polygons(floor))
    assert actual.is_valid and actual.boundary.hausdorff_distance(base.boundary) < 0.002
    assert len(actual.interiors) == len(base.interiors)
    path.write_bytes(data)
    print(path, check.extents.round(3), "mm, one closed solid")


def build(out, verify_board=False):
    tablet, window, pcb = profile(g.bottom()), profile(g.port()), board(verify_board)
    assert tablet.contains(pcb) and pcb.contains(window)
    assert np.allclose(window.bounds, [23.55, 4.05, 33.05, 7.55])
    assert math.isclose(tablet.boundary.distance(pcb), 1.2, abs_tol=0.001)
    assert tablet.symmetric_difference(affinity.scale(tablet, xfact=-1)).area < 0.001
    pcb -= window
    tablet -= window
    gauge = layer(tablet, 1.2) + layer(pcb, 0.4, 1.2)
    for sign in (-1, 1):
        for tip in [[(0, 2.1), (-0.68, 3.35), (0.68, 3.35)], [(5, 0), (6.2, 0.68), (6.2, -0.68)]]:
            mark = s.Polygon(np.array(tip) * sign + g.USB)
            assert pcb.contains(mark)
            gauge += layer(mark, 0.4, 1.6)
    out.mkdir(parents=True, exist_ok=True)
    save(out / "Legion-Go-USB-C-alignment-gauge-v4.stl", gauge, tablet, 2)
    save(out / "go-hub-go-PCB-J1-window-v4.stl", layer(pcb, 1.6), pcb, 1.6)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "--verify-board", action="store_true", help="Require the v4 KiCad outline and drawing"
    )
    args = parser.parse_args()
    build(args.out, args.verify_board)
