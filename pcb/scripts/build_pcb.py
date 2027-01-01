#!/usr/bin/python3
"""Write go-hub-go.kicad_pcb: board outline, all parts in place and the two
inner planes, no tracks. It also writes the net classes to go-hub-go.kicad_pro.

The nets come from the schematic. Run it from the root of the repository:

    /usr/bin/python3 pcb/scripts/build_pcb.py

The script replaces the board file and the net classes. Do not run it after you route the
board in KiCad, or you lose the tracks.

Positions are in the original board datum, in mm. The scan-based frame is
offset to align its bottom USB-C with J1. This is a historical placement
script, not the current routed board.
KiCad shows the board from below, the side away from the tablet. So the
ports are on the top edge of the screen and the plug is on the back side.
"""

import json
import os
import subprocess
import sys
import tempfile

import pcbnew
from pcbnew import FromMM, VECTOR2I

from sexpr import find, first, parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../mechanical"))
import section_go

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.dirname(HERE)
PROJECT = "go-hub-go"
STOCK = "/usr/share/kicad/footprints"

# Where tablet coordinate 0, 0 is on the KiCad page.
OX, OY = 40.0, 80.0

# ---------------------------------------------------------------- tablet

# Keep J1 in the existing board coordinates. Register the scan to its centre,
# not the edge of the old pencil trace.
PORT = (28.5, 5.8)


def tablet_frame(board):
    def point(x, y):
        return pt(x + PORT[0] - section_go.USB[0], y + PORT[1] - section_go.USB[1])

    for edge in section_go.bottom() + section_go.port():
        shape = pcbnew.PCB_SHAPE(board)
        if len(edge) == 3:
            shape.SetShape(pcbnew.SHAPE_T_ARC)
            shape.SetArcGeometry(*(point(*p) for p in edge))
        else:
            shape.SetShape(pcbnew.SHAPE_T_SEGMENT)
            shape.SetStart(point(*edge[0]))
            shape.SetEnd(point(*edge[1]))
        shape.SetLayer(pcbnew.Dwgs_User)
        shape.SetWidth(FromMM(0.15))
        board.Add(shape)


# ----------------------------------------------------------------- board

WALL = 1.5  # room for the case wall between the board and the tablet outline
FRONT = 1.2  # board edge on the screen side. The USB ports stick out to y = 0.
BACK = 16.4  # retain routed edge; the scan frame, not the board, follows the tablet
BACK_NOTCH = 15.0  # keep 0.6 mm from the two GND vias
NOTCH_CENTER = PORT[0] - section_go.USB[0] + section_go.CENTER
NOTCH_HALF = 13.3  # 5 mm beyond each end of the tablet flat
SLOPE = 3.5  # 1.4 mm rise, approximately parallel to the tablet slopes
BACK_END = 14.7 - WALL
LEFT, RIGHT = 2.0, 190.5

OUTLINE = [
    (LEFT, FRONT), (RIGHT, FRONT), (RIGHT, BACK),
    (NOTCH_CENTER + NOTCH_HALF + SLOPE, BACK), (NOTCH_CENTER + NOTCH_HALF, BACK_NOTCH),
    (NOTCH_CENTER - NOTCH_HALF, BACK_NOTCH), (NOTCH_CENTER - NOTCH_HALF - SLOPE, BACK),
    (16, BACK), (12.8, BACK_END), (LEFT, BACK_END),
]

# Centers of the downstream ports and of the keys along x (green marks on the sketch).
X_USB_C, X_USB_A1, X_USB_A2 = 41.0, 61.5, 85.0
X_KEYS = (118.0, 140.0, 162.0)
Y_KEYS = 8.8
X_MODULE = 172.0  # left end of the nRF52840 module. Its antenna is at the right end of the board.

# reference: (x, y, rotation, side)
PLACE = {
    # Plug to the tablet: the only part on the tablet side.
    "J1": (PORT[0], PORT[1], 90, "B"),
    # Keyboard charge output, left end.
    "J5": (10.0, 4.0, 90, "F"),
    "U14": (11.5, 9.9, 0, "F"),
    "C14": (6.0, 11.6, 0, "F"),
    "R14": (15.6, 8.0, 90, "F"),
    "C24": (16.0, 11.6, 0, "F"),
    # Upstream: CC resistor and bulk capacitor.
    "R1": (18.5, 3.0, 0, "F"),
    "C1": (17.5, 5.4, 0, "F"),
    # Hub chip. Pins 9 to 16 (upstream, power, crystal) point to the plug,
    # pins 1 to 8 (downstream ports) point to the ports.
    "U1": (30.5, 10.8, 180, "F"),
    "Y1": (21.3, 14.2, 0, "F"),
    "C4": (25.0, 7.9, 0, "F"),
    "C5": (25.0, 10.9, 0, "F"),
    "C6": (25.3, 14.9, 0, "F"),
    # USB-C port.
    "J2": (X_USB_C, 3.65, 180, "F"),
    "U11": (29.0, 5.3, 0, "F"),
    "C11": (27.0, 2.6, 0, "F"),
    "R11": (30.0, 2.6, 0, "F"),
    "C21": (33.2, 2.6, 0, "F"),
    "U21": (41.0, 11.0, 0, "F"),
    "R21": (49.5, 2.8, 0, "F"),
    "R22": (49.5, 4.6, 0, "F"),
    # First USB-A port. The footprint origin is pin 1.
    "J3": (X_USB_A1 + 3.5, 12.99, 180, "F"),
    "U22": (49.5, 14.0, 0, "F"),
    "U12": (73.25, 3.6, 90, "F"),
    "C12": (72.2, 7.6, 90, "F"),
    "R12": (74.3, 7.6, 90, "F"),
    "C22": (73.25, 10.4, 0, "F"),
    # Second USB-A port.
    "J4": (X_USB_A2 + 3.5, 12.99, 180, "F"),
    "U23": (73.25, 14.0, 0, "F"),
    "U13": (97.5, 4.2, 0, "F"),
    "C13": (96.0, 7.6, 0, "F"),
    "R13": (99.4, 7.6, 0, "F"),
    "C23": (97.5, 9.8, 0, "F"),
    # 3.3 V supply.
    "U2": (105.5, 4.2, 0, "F"),
    "C2": (104.0, 7.8, 0, "F"),
    "C3": (108.0, 7.8, 0, "F"),
    # Keys, holes for 2 more keys, reset, programming holes.
    "SW1": (X_KEYS[0], Y_KEYS, 0, "F"),
    "SW2": (X_KEYS[1], Y_KEYS, 0, "F"),
    "SW3": (X_KEYS[2], Y_KEYS, 0, "F"),
    "J7": (124.0, 3.6, 90, "F"),
    "SW4": (151.0, 4.3, 0, "F"),
    "J6": (147.2, 14.2, 90, "F"),
    # nRF52840 module and its capacitors.
    # The footprint origin is the center of the pads, 7 mm from the left end of the module.
    "U3": (X_MODULE + 7, Y_KEYS, 90, "F"),
    "C30": (168.0, 9.6, 90, "F"),
    "C31": (170.0, 9.6, 90, "F"),
    "C32": (168.3, 13.6, 0, "F"),
}

# M2 screw holes to hold the board in the case.
HOLES = [(5.5, 7.2), (108.0, 11.8), (129.0, 12.6), (168.8, 4.0)]
FP_HOLE = "MountingHole:MountingHole_2.2mm_M2"

# No copper under the antenna of the module (the last 3.7 mm of its 18.1 mm).
ANTENNA = (X_MODULE + 14.5, FRONT, RIGHT, BACK)

# ---------------------------------------------------------------- copper

# JLCPCB stackup JLC04161H-7628: (type, material, thickness in mm, dielectric constant).
STACKUP = [
    ("F.Cu", "copper", 0.035, None),
    ("dielectric 1", "prepreg", 0.2104, 4.4),
    ("In1.Cu", "copper", 0.0152, None),
    ("dielectric 2", "core", 1.065, 4.6),
    ("In2.Cu", "copper", 0.0152, None),
    ("dielectric 3", "prepreg", 0.2104, 4.4),
    ("B.Cu", "copper", 0.035, None),
]
# Planes on the inner layers: (layer, net).
PLANES = [(pcbnew.In1_Cu, "GND"), (pcbnew.In2_Cu, "+5V")]

# Net classes: name, track width, via diameter, via drill, net name patterns.
# USB: 0.26 mm tracks with a gap of 0.2 mm are about 90 ohm above the plane on the next layer.
# Power: 0.8 mm carries about 2 A on an outer layer. One 0.4 mm via carries about 1 A.
USB_GAP = 0.2
NET_CLASSES = [
    ("Default", 0.2, 0.6, 0.3, []),
    ("USB", 0.26, 0.6, 0.3, ["/*_D+", "/*_D-"]),
    ("Power", 0.8, 0.8, 0.4, ["+5V", "/VBUS*", "/VCHG"]),
    ("Supply", 0.5, 0.6, 0.3, ["GND", "+3V3", "/HUB_3V3"]),
]


def pt(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))


def netlist():
    """Components and nets of the schematic, from kicad-cli."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "netlist.net")
        subprocess.run(
            ["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", path,
             os.path.join(PCB, PROJECT + ".kicad_sch")],
            check=True, stdout=subprocess.DEVNULL,
        )
        with open(path) as f:
            root = parse(f.read())
    parts = {}
    for comp in find(first(root, "components"), "comp"):
        ref = str(first(comp, "ref")[1])
        props = {str(first(p, "name")[1]): p for p in find(comp, "property")}
        parts[ref] = {
            "value": str(first(comp, "value")[1]),
            "footprint": str(first(comp, "footprint")[1]),
            "uuid": str(first(comp, "tstamps")[1]),
            "dnp": "dnp" in props,
            "fields": {str(first(f, "name")[1]): str(f[2]) for f in find(first(comp, "fields"), "field")
                       if len(f) > 2},
            "pads": {},
        }
    for net in find(first(root, "nets"), "net"):
        name = str(first(net, "name")[1])
        for node in find(net, "node"):
            parts[str(first(node, "ref")[1])]["pads"][str(first(node, "pin")[1])] = name
    return parts


def load(footprint):
    lib, name = footprint.split(":")
    folder = os.path.join(PCB if lib == PROJECT else STOCK, lib + ".pretty")
    fp = pcbnew.FootprintLoad(folder, name)
    assert fp, footprint
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def put(board, fp, x, y, rotation, side):
    board.Add(fp)
    fp.SetPosition(pt(x, y))
    if side == "B":
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    fp.SetOrientationDegrees(rotation)


def polygon(board, points, layer, width):
    for a, b in zip(points, points[1:] + points[:1]):
        line = pcbnew.PCB_SHAPE(board)
        line.SetShape(pcbnew.SHAPE_T_SEGMENT)
        line.SetStart(pt(*a))
        line.SetEnd(pt(*b))
        line.SetLayer(layer)
        line.SetWidth(FromMM(width))
        board.Add(line)


def text(board, body, x, y, layer=pcbnew.Dwgs_User, size=1.0):
    item = pcbnew.PCB_TEXT(board)
    item.SetText(body)
    item.SetPosition(pt(x, y))
    item.SetLayer(layer)
    item.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
    item.SetTextThickness(FromMM(size * 0.15))
    item.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    board.Add(item)


def plane(board, layer, net):
    """A filled zone over the full board. The edge clearance and the antenna area cut it."""
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNet(net)
    zone.SetZoneName(net.GetNetname())
    zone.SetLocalClearance(FromMM(0.2))
    zone.SetMinThickness(FromMM(0.2))
    chain = zone.Outline()
    chain.NewOutline()
    for x, y in OUTLINE:
        chain.Append(pt(x, y))
    board.Add(zone)


def write_stackup(path):
    """Put the stackup into the board file, because pcbnew has no Python call for it."""
    rows = []
    for name, kind, thickness, er in STACKUP:
        extra = ' (material "FR4") (epsilon_r %s) (loss_tangent 0.02)' % er if er else ""
        rows.append('(layer "%s" (type "%s") (thickness %s)%s)' % (name, kind, thickness, extra))
    with open(path) as f:
        body = f.read()
    assert body.count("\t(setup\n") == 1 and "(stackup" not in body
    body = body.replace("\t(setup\n", "\t(setup\n\t\t(stackup\n\t\t\t%s\n\t\t)\n" % "\n\t\t\t".join(rows))
    with open(path, "w") as f:
        f.write(body)


def write_net_classes(path):
    """Put the net classes, and the same sizes for the KiCad menus, into the project file."""
    with open(path) as f:
        project = json.load(f)
    settings = project["net_settings"]
    base = next(c for c in settings["classes"] if c["name"] == "Default")
    classes, patterns = [], []
    for i, (name, width, via, drill, nets) in enumerate(NET_CLASSES):
        classes.append(dict(
            base, name=name, priority=base["priority"] if name == "Default" else i - 1,
            track_width=width, via_diameter=via, via_drill=drill,
            diff_pair_width=NET_CLASSES[1][1], diff_pair_gap=USB_GAP, diff_pair_via_gap=USB_GAP,
        ))
        patterns += [{"netclass": name, "pattern": net} for net in nets]
    settings["classes"], settings["netclass_patterns"] = classes, patterns
    design = project["board"]["design_settings"]
    # The first entry of each list is zero: it means "use the net class".
    design["track_widths"] = [0.0] + sorted({c[1] for c in NET_CLASSES})
    design["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}] + [
        {"diameter": d, "drill": h} for d, h in sorted({(c[2], c[3]) for c in NET_CLASSES})]
    with open(path, "w") as f:
        json.dump(project, f, indent=2)
        f.write("\n")


def build():
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    settings = board.GetDesignSettings()
    settings.SetAuxOrigin(pt(0, 0))
    settings.SetGridOrigin(pt(0, 0))

    parts = netlist()
    assert set(parts) == set(PLACE), set(parts) ^ set(PLACE)
    nets = {}
    for ref, part in sorted(parts.items()):
        fp = load(part["footprint"])
        fp.SetReference(ref)
        fp.SetValue(part["value"])
        fp.SetPath(pcbnew.KIID_PATH("/" + part["uuid"]))
        fp.SetDNP(part["dnp"])
        for name, value in part["fields"].items():
            if name != "Footprint":
                fp.SetField(name, value)
                fp.GetField(name).SetVisible(False)
        for pad in fp.Pads():
            name = part["pads"].get(pad.GetNumber())
            if not name:
                continue
            if name not in nets:
                nets[name] = pcbnew.NETINFO_ITEM(board, name)
                board.Add(nets[name])
            pad.SetNet(nets[name])
        put(board, fp, *PLACE[ref])

    for i, (x, y) in enumerate(HOLES, 1):
        fp = load(FP_HOLE)
        fp.SetReference("H%d" % i)
        fp.SetBoardOnly(True)
        fp.SetExcludedFromBOM(True)
        fp.SetExcludedFromPosFiles(True)
        put(board, fp, x, y, 0, "F")

    polygon(board, OUTLINE, pcbnew.Edge_Cuts, 0.1)

    # The tablet, as a drawing only.
    tablet_frame(board)
    text(board, "Bottom face of the Legion Go, seen from below. Screen side at the top.", 0, -6)
    text(board, "Kickstand side", 96, 22)
    text(board, "USB-C port of the tablet", 12, -3.5)

    zone = pcbnew.ZONE(board)
    zone.SetIsRuleArea(True)
    zone.SetZoneName("antenna")
    zone.SetLayerSet(pcbnew.LSET.AllCuMask())
    zone.SetDoNotAllowZoneFills(True)
    zone.SetDoNotAllowTracks(True)
    zone.SetDoNotAllowVias(True)
    zone.SetDoNotAllowPads(False)
    zone.SetDoNotAllowFootprints(False)
    x1, y1, x2, y2 = ANTENNA
    chain = zone.Outline()
    chain.NewOutline()
    for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        chain.Append(pt(x, y))
    board.Add(zone)

    for layer, name in PLANES:
        plane(board, layer, nets[name])
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    path = os.path.join(PCB, PROJECT + ".kicad_pcb")
    pcbnew.SaveBoard(path, board, True)  # True: do not touch the project file
    write_stackup(path)
    write_net_classes(os.path.join(PCB, PROJECT + ".kicad_pro"))


if __name__ == "__main__":
    build()
