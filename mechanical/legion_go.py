"""Build and check the scan reference with SolidCraft CLI 0.72.1 or later.
Run: python3 mechanical/legion_go.py OUTPUT_DIRECTORY
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import section_go as g

W, H = g.WIDTH, g.HEIGHT
CASE = "Housing"
steps = []


def cmd(command, **params):
    steps.append({"command": command, "params": params})


def sketch(name, plane, offset):
    cmd("sketch.create", plane=plane, offset=offset, name=name + " section")


def extrude(name, depth, op="cut", body=CASE):
    cmd("sketch.finish")
    how = {"body_name": body} if op == "new" else {"targets": [body]}
    cmd(
        "solid.extrude",
        name=name,
        distance=abs(depth),
        operation=op,
        direction="negative" if depth < 0 else "positive",
        **how,
    )


def fix(lines=0, arcs=0):
    cmd(
        "sketch.constraint.fix",
        fixed=True,
        entities=[
            f"{prefix}{i + 1}" for prefix, n in [("l", lines), ("a", arcs)] for i in range(n)
        ],
    )


def polygon(points):
    cmd("sketch.line", points=points, closed=True, infer=False)
    fix(len(points))


def slot(name, plane, offset, x, y, w, h, depth, op="cut", body=CASE):
    sketch(name, plane, offset)
    cmd("sketch.slot.overall", p0=[x - w / 2, y], p1=[x + w / 2, y], width=h)
    fix(2, 2)
    extrude(name, depth, op, body)


def rounded(name, plane, offset, x, y, w, h, r, depth, op="cut", body=CASE):
    sketch(name, plane, offset)
    cmd("sketch.rectangle.rounded", p0=[x - w / 2, y - h / 2], p1=[x + w / 2, y + h / 2], radius=r)
    fix(4, 4)
    extrude(name, depth, op, body)


def box(name, corner, size, op="cut", body=CASE):
    how = {"body_name": body} if op == "new" else {"targets": [body]}
    cmd(
        "solid.box",
        name=name,
        corner=corner,
        length=size[0],
        width=size[1],
        height=size[2],
        operation=op,
        **how,
    )


def pin(name, base, diameter, height, axis="Z", op="cut", body=CASE):
    how = {"body_name": body} if op == "new" else {"targets": [body]}
    cmd(
        "solid.cylinder",
        name=name,
        base=base,
        diameter=diameter,
        height=height,
        axis=axis,
        operation=op,
        **how,
    )


def paint(color, *bodies):
    cmd("appearance.assign", color=color, bodies=bodies)


def pattern(feature, name, n, dx, rows=1, dz=0):
    second = {"count2": rows, "spacing2": dz, "dir2": [0, 0, 1]} if rows > 1 else {}
    cmd(
        "solid.pattern.rectangular",
        name=name,
        features=[feature],
        count1=n,
        spacing1=dx,
        dir1=[1, 0, 0],
        **second,
    )


def housing():
    sketch("Shell", "XY", 0)
    for seg in g.shell(1.15):
        if len(seg) == 2:
            cmd("sketch.line", points=seg, infer=False)
        else:
            cmd("sketch.arc.three_point", start=seg[0], through=seg[1], end=seg[2])
    fix(6, 4)
    extrude("Shell", H, "new")
    cmd(
        "solid.fillet",
        body=CASE,
        name="Rail corners",
        radius=1,
        edges=[[x, 7, z] for x in (0, W) for z in (0, H)],
    )
    l, r = g.STAND
    box("Kickstand rebate", [l, g.LEDGE, -1], [r - l, 4, 71.5])
    a, b, c, d = g.RECESS
    sketch("Finger relief", "XY", -1)
    polygon([(a, g.LEDGE), (b, g.LIP), (c, g.LIP), (d, g.LEDGE), (d, 21), (a, 21)])
    extrude("Finger relief", 4.5)
    # Fixed display envelope and separate closed leaf. XZ sketch y = -Z.
    rounded("Cover glass", "XZ", 0.08, W / 2, -H / 2, 209.6, 129.1, 2.4, 1.07, "new", "Bezel")
    box("Active display", [9.4, 0, 5], [191.2, 0.08, 119.5], "new", "Display")
    rounded(
        "Stand",
        "XZ",
        g.LEDGE,
        W / 2,
        -35.6,
        r - l - 0.4,
        69.4,
        0.7,
        g.BACK - g.LEDGE,
        "new",
        "Kickstand",
    )
    paint("#33373e", CASE)
    paint("#12141a", "Bezel")
    paint("#1b2b3c", "Display")
    paint("#484e56", "Kickstand")


def ports():
    slot("Bottom USB-C", "XY", -1, *g.USB, *g.USB_SIZE, 8)
    slot("Top USB-C", "XY", H + 1, 46.2, 5.3, 9.6, 3.6, -8)
    rounded("microSD", "XY", H + 1, 70, 6.4, 12.4, 2.1, 0.65, -7)
    pin("Headphones", [179.4, 5.6, H - 10], 4.1, 11)
    for name, x, y, d in [
        ("Volume down", 17.6, 5.4, 6.8),
        ("Volume up", 30.5, 5.4, 6.8),
    ]:
        pin(name + " seat", [x, y, H - 0.6], d + 0.35, 1)
        pin(name + " cap", [x, y, H - 0.6], d, "ButtonRise + 0.6", "Z", "new", name)
    for name, x in [("Volume down", 17.6), ("Volume up", 30.5)]:
        box(name + " bar", [x - 1.6, 5.1, "129.3 + ButtonRise"], [3.2, 0.6, 0.5], "cut", name)
    box("Plus", [30.2, 3.8, "129.3 + ButtonRise"], [0.6, 3.2, 0.5], "cut", "Volume up")
    # Both the ring and the centre are flush. Only the volume keys project.
    pin("Power seat", [194, 6.3, H - 0.6], 9.35, 1)
    pin("Power cap", [194, 6.3, H - 0.6], 9, 0.6, "Z", "new", "Power")
    pin("Power bezel", [194, 6.3, H - 0.3], 7.5, 0.6, "Z", "cut", "Power")
    pin("Power centre", [194, 6.3, H - 0.3], 7.5, 0.3, "Z", "new", "Power disc")
    paint("#555e68", "Volume down", "Volume up", "Power disc")
    paint("#a0bdcc", "Power")


def rails():
    contacts = []
    for side, x, sign in [("Left", 0, 1), ("Right", W, -1)]:
        rounded(side + " rail", "YZ", x - sign, 7, 64.7, 8, 74.8, 1.5, sign * 2.9)
        for z in [14.1, 115.4]:
            rounded(f"{side} magnet pad {z}", "YZ", x - sign, 7.3, z, 8.3, 25.1, 0.8, sign * 1.2)
        for z in [32, 59.5, 95.6]:
            pin(side + " rail screw " + str(z), [x - sign, 7, z], 3.7, 3.8, [sign, 0, 0])
        for i in range(5):
            name = side + " contact " + str(i + 1)
            pin(
                name + " disc",
                [x + sign * 1.9, 7, 69 + i * 3.4],
                2.95,
                0.35,
                [-sign, 0, 0],
                "new",
                name,
            )
            contacts.append(name)
        for z in [5.8, 65, 123]:
            pin(side + " cover screw " + str(z), [x + sign * 5.6, 13, z], 3.6, 2, "Y")
    paint("#edb958", *contacts)


def speakers():
    for side, x in [("Left", 17.2), ("Right", 174.2)]:
        for i, (y, n) in enumerate([(12.3, 3), (13.4, 4), (14.5, 3)]):
            name = side + " speaker " + str(i + 1)
            slot(name, "XY", H + 1, x + (3.2 if n == 3 else 0), y, 2.7, 0.95, -3)
            pattern(name, name + " slots", n, 6.4)


def cooling():
    # Four hexagonal exhaust mouths, each with sixteen narrow dividers.
    for i, x in enumerate((131.3, 154.6)):
        for j, y in enumerate((7.6, 14.95)):
            name = f"Exhaust {i * 2 + j + 1}"
            sketch(name, "XY", H + 1)
            polygon(
                [
                    (x + dx, y + dy)
                    for dx, dy in [
                        (-10.9, 0),
                        (-9.45, -2.5),
                        (9.45, -2.5),
                        (10.9, 0),
                        (9.45, 2.5),
                        (-9.45, 2.5),
                    ]
                ]
            )
            extrude(name, -4.5)
            box(name + " fin", [x - 8.37, y - 2.65, H - 3.6], [0.24, 5.3, 3.35], "join")
            pattern(name + " fin", name + " fins", 16, 1.1)

    # Alternating columns of 14 and 15 horizontal slots.
    for i, (x, z, n, rows) in enumerate([(35.6, 84.35, 14, 14), (41.36, 83.30, 13, 15)]):
        name = "Rear intake " + str(i + 1)
        slot(name, "XZ", 21, x, -z, 4.7, 1.1, -3.3)
        pattern(name, name + " slots", n, 11.52, rows, 2.1)


# Test points are in housing coordinates, independent of the sketch construction.
# Positive = air, negative = material. Check rims as well as hole centres.
def probes():
    air = [
        (28.3, 5.8, 3),
        (23.7, 5.8, 2),
        (32.9, 5.8, 2),
        (28.3, 7.4, 2),
        (46.2, 5.3, 126),
        (70, 6.4, 126),
        (179.4, 5.6, 126),
        (105, 17, 1),
        (96.9, 16.65, 1),
        (113.1, 16.65, 1),
    ]
    solid = [
        (23.4, 5.8, 2),
        (33.2, 5.8, 2),
        (28.3, 7.7, 2),
        (28.3, 3.9, 2),
        (92, 17, 1),
        (117, 17, 1),
        (105, 16.3, 1),
        (105, 17, 5),
    ]
    # Both shoulders, stand steps and the midpoints of the finger slopes.
    for sign in (-1, 1):
        for dx, y in [(101, 14.5), (90.75, 17.51), (84, 19.7), (82, 17.85), (10, 17.175)]:
            x = 105 + sign * dx
            solid.append((x, y - 0.15, 1))
            air.append((x, y + 0.15, 1))
    for x in [80, 129]:
        solid.append((x, 17.77, 1))
        air.append((x, 17.93, 1))
    for x in [17.2, 174.2]:
        air.extend(
            (x + 3.2 * i, 13.4 + dy, 129)
            for i in range(7)
            for dy in ([-1.1, 1.1] if i % 2 else [0])
        )
    for x in [0.9, 209.1]:
        air.extend((x, 7, z) for z in (28, 65, 101))
        solid.extend((x, 7, z) for z in (26, 103))
    for x in (131.3, 154.6):
        for y in (7.6, 14.95):
            air.extend((x + i * 1.1, y, 128) for i in range(-8, 9))
            solid.extend((x + (i + 0.5) * 1.1, y, 128) for i in range(-8, 8))
    for col in range(27):
        for row in range(14 + col % 2):
            x = 35.6 + 5.76 * col
            z = 84.35 + 2.1 * row - 1.05 * (col % 2)
            air.append((x, 19, z))
            solid.append((x, 19, z + 1))
    return air, solid


def check(report, air, solid):
    doc, measures, fit, *distances = report
    for feature in doc["timeline"]:
        assert not (feature["error"] or feature["warning"]), feature
    for sketch_data in doc["sketches"]:
        assert sketch_data["wires_ok"] and sketch_data["dof"] == 0, sketch_data
    assert not any(
        fit[k] for k in ("count", "unchecked", "budget_exceeded", "truncated", "pairs_not_checked")
    ), fit
    bodies = measures["bodies"]
    assert len(bodies) == 18 and all(b["closed"] for b in bodies)
    bounds = {b["name"]: b["bbox"] for b in bodies}
    for name in ("Power", "Power disc"):
        assert abs(bounds[name]["max"][2] - 129.5) < 0.001
    assert abs(bounds["Kickstand"]["min"][0] - 22.2) < 0.001
    assert abs(bounds["Kickstand"]["max"][0] - 187.8) < 0.001
    assert abs(bounds["Kickstand"]["min"][1] - 17.85) < 0.001
    assert abs(bounds["Kickstand"]["max"][1] - 19.7) < 0.001
    for bound, expected, fn in [("min", (0, 0, 0), min), ("max", (210, 19.7, 130.3), max)]:
        for i, value in enumerate(expected):
            actual = fn(b["bbox"][bound][i] for b in bodies)
            assert abs(actual - value) < 0.01, (bound, i, actual)
    results = [r for group in distances for r in group["results"]]
    assert len(results) == len(air) + len(solid)
    for i, (point, r) in enumerate(zip(air + solid, results)):
        assert r["distance_mm"] * (1 if i < len(air) else -1) > 0.05, (point, r)
    print(f"{len(bodies)} closed solids, no interference; {len(results)} section probes passed.")


def build(out):
    steps.clear()
    cmd(
        "parameters.add",
        name="ButtonRise",
        expression="0.8 mm",
        favorite=True,
        comment="Estimated projection of the volume buttons, 0.5 to 1.2 mm",
    )
    housing()
    ports()
    rails()
    speakers()
    cooling()
    air, solid = probes()
    checks = len(steps)
    cmd("document.inspect", measure=False)
    cmd("inspect.measure")
    cmd("inspect.interference")
    for pts in (air, solid):
        for i in range(0, len(pts), 256):
            cmd("inspect.distance_to_body", body=CASE, points=pts[i : i + 256])
    out.mkdir(exist_ok=True, parents=True)
    # Do not replace a previous export until the geometry passes.
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        base = Path(tmp) / "Legion-Go"
        files = [base.with_suffix(ext) for ext in (".sc", ".step")]
        run = subprocess.run(
            [
                "solidcraft-cli",
                "run",
                "-",
                "--results",
                "--param-check",
                "strict",
                "--save",
                str(files[0]),
                "--out",
                str(files[1]),
            ],
            check=False,
            input=json.dumps({"commands": steps}),
            text=True,
            stdout=subprocess.PIPE,
        )
        if run.returncode:
            raise RuntimeError(run.stdout[-500:])
        check(json.loads(run.stdout)[checks:], air, solid)
        for file in files:
            file.replace(out / file.name)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
