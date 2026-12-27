#!/usr/bin/python3
"""Write go-hub-go.kicad_sch and go-hub-go.kicad_sym from the tables below.

Every pin gets a short wire with a net label or a power symbol, so the
tables in this file are the netlist. Run it again after each change:

    /usr/bin/python3 pcb/scripts/build_schematic.py

The script replaces the schematic. Do not run it after you edit the
schematic by hand in KiCad, or you lose those edits.
"""

import copy
import os
import uuid

from sexpr import Q, dump, find, first, parse

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.dirname(HERE)
PROJECT = "go-hub-go"
STOCK = "/usr/share/kicad/symbols"
ROOT_UUID = "6f1d3c1e-0b7a-5c4e-9a55-90b3c1e0a001"
POWER = ("GND", "+5V", "+3V3")
GRID = 2.54


def uid(key):
    return Q(str(uuid.uuid5(uuid.UUID(ROOT_UUID), key)))


# ---------------------------------------------------------------- symbols


def font(hide=False, justify=None):
    out = ["effects", ["font", ["size", 1.27, 1.27]]]
    if justify:
        out.append(["justify"] + justify)
    if hide:
        out.append(["hide", "yes"])
    return out


def box_symbol(name, ref, left, right, width, footprint, description):
    """A plain box symbol. left and right are lists of
    (number, name, type) from top to bottom. None leaves a gap."""
    rows = max(len(left), len(right))
    top = (rows - 1) * GRID / 2
    half = width / 2
    pins = []
    for side, items in ((-1, left), (1, right)):
        for i, item in enumerate(items):
            if item is None:
                continue
            number, pin_name, kind = item
            pins.append(
                [
                    "pin",
                    kind,
                    "line",
                    ["at", side * (half + GRID), top - i * GRID, 0 if side < 0 else 180],
                    ["length", GRID],
                    ["name", Q(pin_name), font()],
                    ["number", Q(number), font()],
                ]
            )

    def prop(key, value, y, hide):
        return ["property", Q(key), Q(value), ["at", 0, y, 0], font(hide)]

    return [
        "symbol",
        Q(name),
        ["pin_names", ["offset", 1.016]],
        ["exclude_from_sim", "no"],
        ["in_bom", "yes"],
        ["on_board", "yes"],
        prop("Reference", ref, top + 2 * GRID, False),
        prop("Value", name, -top - 2 * GRID, False),
        prop("Footprint", footprint, 0, True),
        prop("Datasheet", "", 0, True),
        prop("Description", description, 0, True),
        [
            "symbol",
            Q(name + "_0_1"),
            [
                "rectangle",
                ["start", -half, top + GRID],
                ["end", half, -top - GRID],
                ["stroke", ["width", 0.254], ["type", "default"]],
                ["fill", ["type", "background"]],
            ],
        ],
        ["symbol", Q(name + "_1_1")] + pins,
    ]


def io(number, name):
    return (number, name, "bidirectional")


def pwr(number, name):
    return (number, name, "power_in")


E73_LEFT = [
    "P1.11", "P1.10", "P0.03/AIN1", "P0.28/AIN4", "GND", "P1.13",
    "P0.02/AIN0", "P0.29/AIN5", "P0.31/AIN7", "P0.30/AIN6", "P0.00/XL1",
    "P0.26", "P0.01/XL2", "P0.06", "P0.05/AIN3", "P0.08", "P1.09",
    "P0.04/AIN2", "VDD", "P0.12", "GND", "P0.07",
]  # pads 1 to 22
E73_RIGHT = [
    "P0.10/NFC2", "P1.06", "P0.09/NFC1", "P1.04", "SWDCLK", "P1.02",
    "SWDIO", "P1.00", "P0.24", "P0.22", "P0.13", "P0.20", "USB_D+",
    "P0.17", "USB_D-", "P0.15", "VBUS", "P0.18/RESET", "DCCH", "GND",
    "VDDH",
]  # pads 43 down to 23
E73_POWER = ("GND", "VDD", "VDDH", "VBUS")


def e73_pin(number, name):
    if name in E73_POWER:
        return pwr(str(number), name)
    if name == "DCCH":
        return (str(number), name, "passive")
    return io(str(number), name)


E73 = box_symbol(
    "E73-2G4M08S1C",
    "U",
    left=[e73_pin(i + 1, n) for i, n in enumerate(E73_LEFT)],
    right=[e73_pin(43 - i, n) for i, n in enumerate(E73_RIGHT)],
    width=33.02,
    footprint="go-hub-go:E73-2G4M08S1C-52840",
    description="Ebyte nRF52840 Bluetooth module with PCB antenna, 18 x 13 mm",
)

SY6280 = box_symbol(
    "SY6280AAC",
    "U",
    left=[pwr("5", "IN"), ("4", "EN", "input"), pwr("2", "GND")],
    right=[("1", "OUT", "power_out"), ("3", "ISET", "passive")],
    width=15.24,
    footprint="Package_TO_SOT_SMD:SOT-23-5",
    description="Power switch with a current limit set by a resistor, SOT-23-5",
)

CUSTOM = {"E73-2G4M08S1C": E73, "SY6280AAC": SY6280}

_libs = {}


def lib_symbol(lib_id):
    """The symbol as it must appear in lib_symbols of the schematic."""
    lib, name = lib_id.split(":")
    if lib == PROJECT:
        sym = copy.deepcopy(CUSTOM[name])
    else:
        if lib not in _libs:
            with open(os.path.join(STOCK, lib + ".kicad_sym")) as f:
                _libs[lib] = {s[1]: s for s in find(parse(f.read()), "symbol")}
        sym = copy.deepcopy(_libs[lib][name])
        parent = first(sym, "extends")
        if parent:
            base = copy.deepcopy(_libs[lib][parent[1]])
            body = [x for x in base[2:] if not (isinstance(x, list) and x[0] == "property")]
            for unit in body:
                if isinstance(unit, list) and unit[0] == "symbol":
                    unit[1] = Q(unit[1].replace(parent[1], name, 1))
            props = find(sym, "property")
            sym = ["symbol", Q(name)] + props + body
    sym[1] = Q(lib_id)
    return sym


def pins_of(sym):
    out = []
    for unit in find(sym, "symbol"):
        for pin in find(unit, "pin"):
            at = first(pin, "at")
            out.append(
                {
                    "number": str(first(pin, "number")[1]),
                    "name": str(first(pin, "name")[1]),
                    "x": float(at[1]),
                    "y": float(at[2]),
                    "angle": int(float(at[3])),
                }
            )
    return out


# -------------------------------------------------------------- schematic


class Schematic:
    def __init__(self):
        self.libs = {}
        self.items = []
        self.power_count = 0
        self.refs = set()
        self.power_ends = {}

    def wire(self, x1, y1, x2, y2):
        self.items.append(
            [
                "wire",
                ["pts", ["xy", x1, y1], ["xy", x2, y2]],
                ["stroke", ["width", 0], ["type", "default"]],
                ["uuid", uid("wire %s %s %s %s" % (x1, y1, x2, y2))],
            ]
        )

    def label(self, net, x, y, dx, dy):
        angle, justify = {
            (-1, 0): (180, ["right", "bottom"]),
            (1, 0): (0, ["left", "bottom"]),
            (0, -1): (90, ["left", "bottom"]),
            (0, 1): (270, ["right", "bottom"]),
        }[(dx, dy)]
        self.items.append(
            [
                "label",
                Q(net),
                ["at", x, y, angle],
                font(justify=justify),
                ["uuid", uid("label %s %s %s" % (net, x, y))],
            ]
        )

    def text(self, body, x, y, size=1.27):
        self.items.append(
            [
                "text",
                Q(body.replace("\n", "\\n")),
                ["exclude_from_sim", "no"],
                ["at", x, y, 0],
                ["effects", ["font", ["size", size, size]], ["justify", "left", "top"]],
                ["uuid", uid("text %s %s" % (x, y))],
            ]
        )

    def no_connect(self, x, y):
        self.items.append(["no_connect", ["at", x, y], ["uuid", uid("nc %s %s" % (x, y))]])

    def place(self, lib_id, ref, value, x, y, fields=None, rotation=0, dnp=False, field_at=None):
        """Put a symbol on the sheet. Returns its pins with sheet positions."""
        assert ref not in self.refs, ref
        self.refs.add(ref)
        if lib_id not in self.libs:
            self.libs[lib_id] = lib_symbol(lib_id)
        sym = self.libs[lib_id]
        lib_props = {str(p[1]): p for p in find(sym, "property")}
        values = {
            "Reference": ref,
            "Value": value,
            "Footprint": str(lib_props["Footprint"][2]),
            "Datasheet": str(lib_props["Datasheet"][2]),
            "Description": str(lib_props["Description"][2]),
        }
        values.update(fields or {})
        power = ref.startswith("#")
        node = [
            "symbol",
            ["lib_id", Q(lib_id)],
            ["at", x, y, rotation],
            ["unit", 1],
            ["body_style", 1],
            ["exclude_from_sim", "no"],
            ["in_bom", "no" if power else "yes"],
            ["on_board", "yes"],
            ["in_pos_files", "yes"],
            ["dnp", "yes" if dnp else "no"],
            ["uuid", uid("symbol " + ref)],
        ]
        for key, value_ in values.items():
            at = first(lib_props[key], "at") if key in lib_props else ["at", 0, 0, 0]
            px, py, angle = float(at[1]), float(at[2]), int(float(at[3]))
            justify = None
            if key in lib_props:
                lib_justify = first(first(lib_props[key], "effects"), "justify")
                justify = lib_justify[1:] if lib_justify else None
            if field_at and key in field_at:
                px, py = field_at[key]
                angle, justify = 0, ["left"]
            if rotation == 180:
                px, py = -px, -py
            hide = key not in ("Reference", "Value") or (power and key == "Reference")
            node.append(
                [
                    "property",
                    Q(key),
                    Q(value_),
                    ["at", round(x + px, 4), round(y - py, 4), angle],
                    ["show_name", "no"],
                    ["do_not_autoplace", "no"],
                    font(hide, justify),
                ]
            )
        pins = pins_of(sym)
        for pin in pins:
            node.append(["pin", Q(pin["number"]), ["uuid", uid("pin %s %s" % (ref, pin["number"]))]])
            sign = -1 if rotation == 180 else 1
            pin["sx"] = round(x + sign * pin["x"], 4)
            pin["sy"] = round(y - sign * pin["y"], 4)
            # Direction from the pin end away from the symbol body.
            angle = (pin["angle"] + rotation) % 360
            pin["out"] = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[angle]
        node.append(
            [
                "instances",
                [
                    "project",
                    Q(PROJECT),
                    ["path", Q("/" + ROOT_UUID), ["reference", Q(ref)], ["unit", 1]],
                ],
            ]
        )
        self.items.append(node)
        return pins

    def power(self, net, x, y, rotation=0):
        self.power_count += 1
        self.place("power:" + net, "#PWR%03d" % self.power_count, net, x, y, rotation=rotation)

    def attach(self, x, y, out, net, stub=GRID):
        """Connect the pin end at x, y to a net."""
        dx, dy = out
        if net == "NC":
            self.no_connect(x, y)
            return
        if net in POWER:
            natural = (0, 1) if net == "GND" else (0, -1)
            if out == natural:
                self.power(net, x, y)
            elif dy == 0:
                ex = round(x + dx * GRID, 4)
                near = [(ex, round(y + d, 4)) for d in (-GRID, GRID)]
                same = [p for p in near if self.power_ends.get(p) == net]
                if same:
                    # The pin next to this one has the same net: use its symbol.
                    self.wire(x, y, ex, y)
                    self.wire(ex, y, *same[0])
                    self.power_ends[(ex, y)] = net
                    return
                while any(p in self.power_ends for p in near):
                    ex = round(ex + dx * 2 * GRID, 4)
                    near = [(ex, round(y + d, 4)) for d in (-GRID, GRID)]
                self.wire(x, y, ex, y)
                self.power(net, ex, y)
                self.power_ends[(ex, y)] = net
            else:
                ey = round(y + dy * GRID, 4)
                self.wire(x, y, x, ey)
                self.power(net, x, ey, rotation=180)
            return
        ex, ey = round(x + dx * stub, 4), round(y + dy * stub, 4)
        self.wire(x, y, ex, ey)
        self.label(net, ex, ey, dx, dy)

    def part(self, lib_id, ref, value, x, y, nets, fields=None, dnp=False, stub=GRID, field_at=None):
        """Place a symbol and connect all its pins.
        nets maps a pin number or a pin name to a net name, or to "NC"."""
        pins = self.place(lib_id, ref, value, x, y, fields, dnp=dnp, field_at=field_at)
        done = {}
        used = set()
        for pin in pins:
            key = pin["number"] if pin["number"] in nets else pin["name"]
            assert key in nets, "%s pin %s (%s) has no net" % (ref, pin["number"], pin["name"])
            used.add(key)
            net = nets[key]
            spot = (pin["sx"], pin["sy"])
            if spot in done:
                assert done[spot] == net, "%s: stacked pins on different nets" % ref
                continue
            done[spot] = net
            self.attach(pin["sx"], pin["sy"], pin["out"], net, stub)
        assert used == set(nets), "%s: unknown pins %s" % (ref, set(nets) - used)

    def two_pin(self, lib_id, ref, value, x, y, top, bottom, footprint, fields=None, dnp=False):
        """A vertical resistor or capacitor. Pin 1 is at the top."""
        all_fields = {"Footprint": footprint}
        all_fields.update(fields or {})
        side = {"Reference": (1.905, 1.27), "Value": (1.905, -1.27)}
        self.part(lib_id, ref, value, x, y, {"1": top, "2": bottom}, all_fields, dnp=dnp, field_at=side)

    def r(self, ref, value, x, y, top, bottom, **kw):
        self.two_pin("Device:R", ref, value, x, y, top, bottom, "Resistor_SMD:R_0603_1608Metric", **kw)

    def c(self, ref, value, x, y, top, bottom="GND", size="0603_1608", **kw):
        self.two_pin("Device:C", ref, value, x, y, top, bottom, "Capacitor_SMD:C_%sMetric" % size, **kw)

    def flag(self, net, x, y):
        """A PWR_FLAG next to a power symbol, for the electrical rules check."""
        self.power_count += 1
        self.place("power:PWR_FLAG", "#FLG%03d" % self.power_count, "PWR_FLAG", x, y)
        self.wire(x, y, x + GRID, y)
        if net == "GND":
            self.power(net, x + GRID, y)
        else:
            self.wire(x + GRID, y, x + GRID, y - GRID)
            self.power(net, x + GRID, y - GRID)

    def write(self, path, title, comment):
        root = [
            "kicad_sch",
            ["version", 20260306],
            ["generator", Q("eeschema")],
            ["generator_version", Q("10.0")],
            ["uuid", Q(ROOT_UUID)],
            ["paper", Q("A3")],
            ["title_block", ["title", Q(title)], ["comment", 1, Q(comment)]],
            ["lib_symbols"] + [self.libs[k] for k in sorted(self.libs)],
        ]
        root += self.items
        root.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
        root.append(["embedded_fonts", "no"])
        with open(path, "w") as f:
            f.write(dump(root) + "\n")


# ------------------------------------------------------------- the design

# Downstream ports of the hub chip. KiCad sees two nets as a differential pair
# when their names end in + and -.
PORT_C, PORT_A1, PORT_A2, PORT_MCU = 1, 2, 3, 4

# Buttons on the nRF52840 module: (reference, net, module pad).
# The pads are on the left end of the module, in the order that lets the tracks run without crossings.
# Pads 11 and 13 stay free: they are the pins for a 32 kHz crystal.
BUTTONS = [("SW1", "KEY1", "14"), ("SW2", "KEY2", "16"), ("SW3", "KEY3", "18")]
# Holes for 2 more keys: (net, module pad). Wire each key between its hole and GND.
EXTRA_KEYS = [("KEY4", "20"), ("KEY5", "22")]

LIMIT_C = "6.8k"  # 6800 / 6800 ohm = 1 A for the USB-C port
LIMIT_A = "10k"  # 6800 / 10000 ohm = 0.68 A for each USB-A port
LIMIT_CHARGE = "13k"  # 6800 / 13000 ohm = 0.52 A for the keyboard charge pads

FP_C0805 = "0805_2012"
FP_TACT = "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A"
FP_USB_C = "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12"
FP_USB_A = "Connector_USB:USB_A_Connfly_DS1095"  # Through-hole, 14 mm deep, about 7 mm high.
FP_PLUG = "go-hub-go:USB_C_Plug_918-118A2021Y40006_Vertical"  # 8.65 mm high


def lcsc(code):
    return {"LCSC": code}


def power_switch(s, n, x, y, out_net, limit, enable="+5V"):
    """SY6280 switch from +5V to out_net with its three small parts.
    It is on when the net enable is high."""
    s.part(
        "go-hub-go:SY6280AAC", "U%d" % (10 + n), "SY6280AAC", x, y,
        {"IN": "+5V", "EN": enable, "GND": "GND", "OUT": out_net, "ISET": "ISET%d" % n},
        lcsc("C55136"),
    )
    s.c("C%d" % (10 + n), "1u", x - 27.94, y + 20.32, "+5V")
    s.r("R%d" % (10 + n), limit, x + 2.54, y + 20.32, "ISET%d" % n, "GND")
    s.c("C%d" % (20 + n), "22u", x + 17.78, y + 20.32, out_net, size=FP_C0805)


def esd(s, n, x, y, vbus, dp, dm):
    s.part(
        "Power_Protection:USBLC6-2SC6", "U%d" % (20 + n), "USBLC6-2SC6", x, y,
        {"1": dp, "6": dp, "3": dm, "4": dm, "5": vbus, "2": "GND"},
        lcsc("C558442"),
    )
    # Put it close to pin 5. It absorbs part of a static discharge.
    s.c("C%d" % (40 + n), "100n", x, y + 27.94, vbus)


def build():
    s = Schematic()

    # --- Upstream plug and 3.3 V supply
    s.text("UPSTREAM PLUG AND 3.3 V SUPPLY\nThe plug goes into the bottom USB-C port of the Legion Go.\n"
           "R1 on CC tells the Legion Go to turn on 5 V.", 20.32, 17.78)
    s.part(
        "Connector:USB_C_Plug_USB2.0", "J1", "USB-C plug", 43.18, 60.96,
        {"VBUS": "+5V", "GND": "GND", "SHIELD": "GND", "CC": "UP_CC", "VCONN": "NC",
         "D+": "UP_D+", "D-": "UP_D-"},
        dict(lcsc("C399938"), Footprint=FP_PLUG),
    )
    s.r("R1", "5.1k", 83.82, 60.96, "UP_CC", "GND")
    s.c("C1", "22u", 96.52, 60.96, "+5V", size=FP_C0805)
    s.flag("+5V", 81.28, 38.1)
    s.flag("GND", 96.52, 88.9)
    s.part(
        # Low idle current (about 50 uA), because the hub stays on a battery device.
        "Regulator_Linear:ME6211C33M5", "U2", "ME6211C33M5G", 63.5, 114.3,
        {"1": "+5V", "3": "+5V", "2": "GND", "4": "NC", "5": "+3V3"}, lcsc("C82942"),
        field_at={"Reference": (-7.62, 8.89), "Value": (-7.62, 6.35)},
    )
    s.c("C2", "10u", 40.64, 124.46, "+5V", size=FP_C0805)
    s.c("C3", "22u", 86.36, 124.46, "+3V3", size=FP_C0805)

    # --- Hub chip
    s.text("USB 2.0 HUB, 4 PORTS\nPort 1: USB-C. Ports 2 and 3: USB-A. Port 4: nRF52840 module.\n"
           "The chip makes its own 3.3 V (VDD33) from 5 V.\n"
           "Y1 needs no capacitors: the chip has them inside. Pin 9 stays open for low sleep current.",
           127, 17.78)
    hub = {"10": "UP_D-", "11": "UP_D+", "9": "NC", "12": "+5V", "13": "HUB_3V3", "14": "GND",
           "15": "XO", "16": "XI"}
    for port in range(1, 5):
        hub[str(9 - 2 * port)] = "P%d_D-" % port
        hub[str(10 - 2 * port)] = "P%d_D+" % port
    s.part("Interface_USB:CH334R", "U1", "CH334R", 190.5, 73.66, hub, lcsc("C4154405"))
    s.part(
        "Device:Crystal_GND24", "Y1", "12MHz 10pF", 147.32, 121.92,
        {"1": "XI", "3": "XO", "G": "GND"},
        dict(lcsc("C2842186"), Footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm"),
    )
    s.c("C4", "1u", 180.34, 134.62, "+5V")
    s.c("C5", "100n", 190.5, 134.62, "HUB_3V3")
    s.c("C6", "10u", 200.66, 134.62, "HUB_3V3", size=FP_C0805)

    # --- nRF52840 module, buttons, programming pads
    s.text("KEYS AND BLUETOOTH\nnRF52840 module on hub port 4. It is a USB keyboard with 3 keys (ZMK),\n"
           "and it can be the Bluetooth receiver for another ZMK keyboard.\n"
           "SW4 is reset. J6 is for the first bootloader flash (SWD).\n"
           "J7 has holes for 2 more keys, GND and 5 V. Wire each key between its hole and GND.", 264.16, 15.24)
    mcu = {name: "NC" for name in E73_LEFT + E73_RIGHT}
    mcu.update({
        "GND": "GND", "VDD": "+3V3", "VDDH": "+3V3", "VBUS": "+5V",
        "USB_D+": "P%d_D+" % PORT_MCU, "USB_D-": "P%d_D-" % PORT_MCU,
        "P0.18/RESET": "NRST", "SWDIO": "SWDIO", "SWDCLK": "SWCLK",
    })
    for net, pad in [(net, pad) for _, net, pad in BUTTONS] + EXTRA_KEYS:
        n = int(pad)
        mcu.pop(E73_LEFT[n - 1] if n <= 22 else E73_RIGHT[43 - n])
        mcu[pad] = net
    s.part("go-hub-go:E73-2G4M08S1C", "U3", "E73-2G4M08S1C", 320.04, 76.2, mcu, lcsc("C356849"), stub=4 * GRID)
    tact = dict(lcsc("C318884"), Footprint=FP_TACT)
    for i, (ref, net, _) in enumerate(BUTTONS + [("SW4", "NRST", None)]):
        s.part("Switch:SW_Push", ref, "RESET" if ref == "SW4" else net, 381, 45.72 + i * 15.24,
               {"1": net, "2": "GND"}, tact)
    s.part(
        "Connector_Generic:Conn_01x04", "J6", "SWD", 381, 114.3,
        {"1": "+3V3", "2": "SWDIO", "3": "SWCLK", "4": "GND"},
        {"Footprint": "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical"}, dnp=True,
    )
    keys = {str(i): net for i, (net, _) in enumerate(EXTRA_KEYS, 1)}
    keys.update({"3": "GND", "4": "+5V"})  # GND is between the keys and 5 V.
    s.part(
        "Connector_Generic:Conn_01x04", "J7", "KEYS", 406.4, 114.3, keys,
        {"Footprint": "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical"}, dnp=True,
    )
    s.c("C30", "4.7u", 373.38, 134.62, "+3V3")
    s.c("C31", "100n", 381, 134.62, "+3V3")
    s.c("C32", "4.7u", 391.16, 134.62, "+5V")

    # --- Downstream ports
    s.text("DOWNSTREAM PORTS\nEach port has its own power switch and its own ESD protection.\n"
           "Current limit: 1 A for USB-C, 0.68 A for each USB-A port.\n"
           "R21 and R22 (56k to VBUS) mark the USB-C port as a host with standard USB power.",
           20.32, 144.78)
    top = 165.1
    for n, (kind, port) in enumerate([("C", PORT_C), ("A", PORT_A1), ("A", PORT_A2)], 1):
        x = 20.32 + (n - 1) * 81.28
        vbus, dp, dm = "VBUS%d" % n, "P%d_D+" % port, "P%d_D-" % port
        power_switch(s, n, x + 38.1, top, vbus, LIMIT_C if kind == "C" else LIMIT_A)
        esd(s, n, x + 12.7, top + 55.88, vbus, dp, dm)
        if kind == "A":
            s.part(
                "Connector:USB_A", "J%d" % (n + 1), "USB-A", x + 45.72, top + 55.88,
                {"VBUS": vbus, "D+": dp, "D-": dm, "GND": "GND", "Shield": "GND"},
                dict(lcsc("C19944603"), Footprint=FP_USB_A),
            )
        else:
            cc1, cc2 = "C%d_CC1" % n, "C%d_CC2" % n
            s.part(
                "Connector:USB_C_Receptacle_USB2.0_16P", "J%d" % (n + 1), "USB-C", x + 43.18, top + 68.58,
                {"VBUS": vbus, "GND": "GND", "SHIELD": "GND", "CC1": cc1, "CC2": cc2,
                 "D+": dp, "D-": dm, "SBU1": "NC", "SBU2": "NC"},
                dict(lcsc("C165948"), Footprint=FP_USB_C),
            )
            s.r("R%d1" % (n + 1), "56k", x + 66.04, top + 86.36, vbus, cc1)
            s.r("R%d2" % (n + 1), "56k", x + 73.66, top + 86.36, vbus, cc2)

    # --- 5 V charge output for the Loquat keyboard
    x = 20.32 + 3 * 81.28
    s.text("5 V FOR THE KEYBOARD\nLimit: 0.5 A. The 5 V is on only when a keyboard is connected:\n"
           "5.1k from CHG_DET to GND in the keyboard turns on Q1, and Q1 turns on U14.", x, 144.78)
    power_switch(s, 4, x + 38.1, top, "VCHG", LIMIT_CHARGE, enable="CHG_EN")
    s.part(
        "Connector_Generic:Conn_01x03", "J5", "5V CHG", x + 15.24, top + 58.42,
        {"1": "VCHG", "2": "GND", "3": "CHG_DET"},
        {"Footprint": "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical"}, dnp=True, stub=3 * GRID,
    )
    s.r("R15", "100k", x + 35.56, top + 58.42, "+5V", "CHG_DET")
    s.part(
        "Transistor_FET:AO3401A", "Q1", "AO3401A", x + 58.42, top + 58.42,
        {"G": "CHG_DET", "S": "+5V", "D": "CHG_EN"}, lcsc("C15127"),
    )
    s.r("R16", "100k", x + 76.2, top + 58.42, "CHG_EN", "GND")

    s.write(
        os.path.join(PCB, PROJECT + ".kicad_sch"),
        "go-hub-go: USB hub for the Legion Go",
        "USB 2.0 hub with 3 keys and a Bluetooth receiver",
    )
    lib = ["kicad_symbol_lib", ["version", 20241209], ["generator", Q("go-hub-go")],
           ["generator_version", Q("10.0")]] + [CUSTOM[k] for k in sorted(CUSTOM)]
    with open(os.path.join(PCB, PROJECT + ".kicad_sym"), "w") as f:
        f.write(dump(lib) + "\n")


if __name__ == "__main__":
    build()
