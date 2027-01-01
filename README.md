# go-hub-go

<img src="docs/logo.svg" alt="Logo: a lily with a USB symbol in its middle petal" width="120">

A flat USB 2.0 hub for the Lenovo Legion Go. It connects to the bottom USB-C port of the tablet.

![Front of the hub with two USB-A ports, one USB-C port, the buttons and the Bluetooth module](docs/hub-front.webp)

## What the hub does

- It gives 1 USB-C port and 2 USB-A ports, all at USB 2.0 speed (480 Mbps).
- It has 3 buttons. The computer sees them as a USB keyboard.
- It has holes for 2 more buttons, for example buttons in the case.
- It can be the Bluetooth receiver for a ZMK keyboard, for example Loquat.
- It gives 5 V to charge the Loquat keyboard. The 5 V is on only when the keyboard is connected.

The hub has no charging input. Charge the Legion Go through its top USB-C port.

## Design

The KiCad project is in `pcb/`. The schematic is one A3 sheet.

| Block | Part | Notes |
|---|---|---|
| Hub chip | WCH CH334R (QSOP-16) | 4 ports. It has the lowest idle current of the hub chips that we compared: about 21 mA with only the key module attached. |
| Plug to the Legion Go | Vertical USB-C plug 918-118A2021Y40006 (LCSC C399938), 16 pins | 8.65 mm high. Two legs of the shell go into slots in the board. A 5.1 kΩ resistor on CC tells the Legion Go to turn on 5 V. |
| 3.3 V supply | ME6211C33M5G | Feeds the nRF52840 module. Its idle current is about 50 µA. The hub chip makes its own 3.3 V. |
| Keys and Bluetooth | Ebyte E73-2G4M08S1C (nRF52840) | On hub port 4. Firmware: ZMK. |
| USB-A ports | Connfly DS1095-WNR0, through-hole | 14 mm deep and about 7 mm high. It is the tallest part. |
| Port power | SY6280AAC, one for each port | Current limit of 1 A for USB-C and 0.68 A for each USB-A port. The four limits, with the charge output, add up to 2.9 A. The plug is rated for 3 A. |
| Port protection | USBLC6-2SC6, one for each port | Protects the data lines from static discharge. Each one has a 100 nF capacitor at pin 5. |
| Keyboard charge output | SY6280AAC, AO3401A (Q1), and three holes at 2.54 mm (J5) | Current limit of 0.5 A. Hole 1 is 5 V, hole 2 is GND, hole 3 is the detect contact. |

The keyboard has a 5.1 kΩ resistor between its detect contact and GND. When you connect the keyboard, this resistor pulls the detect contact low. Then Q1 turns on U14, and U14 gives 5 V to the keyboard. Without the keyboard, R15 and R16 keep Q1 and U14 off. On Loquat, all three contacts are on J18, in the same order as on J5.

Each key connects one module pin to GND:

| Key | Part | Module pin | Module pad |
|---|---|---|---|
| KEY1 | SW1 | P0.06 | 14 |
| KEY2 | SW2 | P0.08 | 16 |
| KEY3 | SW3 | P0.04 | 18 |
| KEY4 | J7, hole 1 | P0.12 | 20 |
| KEY5 | J7, hole 2 | P0.07 | 22 |

J7 also has GND on hole 3 and 5 V on hole 4. The 5 V comes directly from the plug, without a power switch.

These pads are on the left end of the module, near the keys. Each one has a via next to it, below the module, that connects it to a track on the back layer. The order of the pads lets the tracks run without crossings. Pads 11 and 13 stay free, because they are the pins for a 32 kHz crystal.

## Build the schematic

`pcb/scripts/build_schematic.py` writes `go-hub-go.kicad_sch` and `go-hub-go.kicad_sym`. The tables in that script are the netlist.

1. Close the schematic editor of KiCad.
2. Change the tables in the script.
3. Run `/usr/bin/python3 pcb/scripts/build_schematic.py` from the root of the repository.
4. Run `kicad-cli sch erc pcb/go-hub-go.kicad_sch` and make sure that it reports 0 violations.

Do not run the script after you change the schematic by hand in KiCad. The script replaces the file, and you lose those changes.

## Board layout

![Legion Go model and overlay of the board on the bottom scan](docs/Legion-Go.webp)

The [Legion Go model](mechanical/Legion-Go.step) shows the tablet without controllers. See the [dimensions and model limits](mechanical/README.md) before you design a case.

Use `pcb/go-hub-go.kicad_pcb` for the routed board. Do not regenerate it with `pcb/scripts/build_pcb.py`. That script describes an older layout and erases the tracks and the back silkscreen.

The `User.Drawings` layer shows the bottom profile with the kickstand out of the way. The center of the tablet port lines up with J1 at (68.5, 85.8) mm in KiCad.

- The board lies flat below the tablet. The plug is on the side toward the tablet (back copper layer). All other parts are on the other side.
- KiCad shows the board from below. The USB ports are on the top edge of the screen, and they open toward the screen side of the tablet.
- The board is 174.5 mm long and 15.2 mm deep. J1 is 12.5 mm from the left board edge and 4.6 mm from the screen-side board edge.
- The kickstand cutout is 76.7 mm to the right of J1, centered on the tablet. It is 1.4 mm deep, with a 26.6 mm flat and a 3.5 mm slope run at each end.
- The front board edge sits about 1.2 mm behind the glass. The USB ports extend 1.2 mm past the board, approximately flush with the glass.
- The gap between the tablet and the board is about 2.0 mm. The plug is 8.65 mm high, and about 6.65 mm of it goes into the tablet. The top of the case goes into the gap, so the tablet rests on the case. Make the top of the case 1.7 mm thick or less. A thicker top stops the plug before it is fully in.
- The legs of the USB-A parts stick out about 2.1 mm on the tablet side. Cut them short after you solder them, and leave room for them in the case.
- The antenna of the module is at the end of the board. A rule area keeps copper away from it.
- The 4 holes of 2.2 mm are for M2 screws.

![Tablet side of the hub with the upright USB-C plug and white lily pattern](docs/hub-back.webp)

### Layers and track sizes

The board has 4 layers. The sizes are for the JLCPCB stackup JLC04161H-7628, 1.6 mm thick.

| Layer | Use |
|---|---|
| F.Cu | Parts, USB pairs, short tracks |
| In1.Cu | GND plane |
| In2.Cu | +5V plane |
| B.Cu | Plug, key tracks, other tracks |

KiCad uses these sizes when you route a net:

| Net class | Nets | Track | Via (diameter / hole) |
|---|---|---|---|
| USB | All `D+` and `D-` pairs | 0.26 mm, gap 0.2 mm | 0.6 / 0.3 mm |
| Power | `+5V`, `VBUS1` to `VBUS3`, `VCHG` | 0.8 mm | 0.8 / 0.4 mm |
| Supply | `GND`, `+3V3`, `HUB_3V3` | 0.5 mm | 0.6 / 0.3 mm |
| Default | Keys, reset, SWD, CC, ISET, crystal | 0.2 mm | 0.6 / 0.3 mm |

- The USB size gives about 90 Ω. This value comes from our own calculation. Compare it with the JLCPCB impedance calculator before the order.
- Route the USB pairs on F.Cu where possible, because the GND plane is directly below it. The pair to the module (`P4`) is less critical, because it runs at 12 Mbps only.
- Use a thinner track (0.2 mm or more) for the last part of a power track if the pad is small.
- One 0.4 mm via carries about 1 A. Use 4 or more vias between the plug and the +5V plane.
- After you route the board, fill the free area on F.Cu and B.Cu with GND.

### Small parts for each chip

Put each part close to the pin in the table. The other end of each capacitor goes to GND.

| Chip | Part | Value | Chip pin | Net | Purpose |
|---|---|---|---|---|---|
| U1 hub | C4 | 1 µF | 12 | `+5V` | Input capacitor |
| U1 hub | C5 | 100 nF | 13 | `HUB_3V3` | Closest to the pin |
| U1 hub | C6 | 10 µF | 13 | `HUB_3V3` | After C5 |
| U1 hub | Y1 | 12 MHz | 15, 16 | `XO`, `XI` | Crystal, short tracks |
| U2 3.3 V supply | C2 | 10 µF | 1, 3 | `+5V` | Input capacitor |
| U2 3.3 V supply | C3 | 22 µF | 5 | `+3V3` | Output capacitor |
| U3 module | C31 | 100 nF | 19 | `+3V3` | Closest to the pad |
| U3 module | C30 | 4.7 µF | 19, 23 | `+3V3` | After C31 |
| U3 module | C32 | 4.7 µF | 27 | `+5V` | USB supply of the module |
| U11 switch, USB-C | C11 | 1 µF | 5 | `+5V` | Input capacitor |
| U11 switch, USB-C | R11 | 6.8 kΩ | 3 | `ISET1` | Current limit, to GND |
| U11 switch, USB-C | C21 | 22 µF | 1 | `VBUS1` | Output capacitor |
| U12 switch, USB-A 1 | C12 | 1 µF | 5 | `+5V` | Input capacitor |
| U12 switch, USB-A 1 | R12 | 10 kΩ | 3 | `ISET2` | Current limit, to GND |
| U12 switch, USB-A 1 | C22 | 22 µF | 1 | `VBUS2` | Output capacitor |
| U13 switch, USB-A 2 | C13 | 1 µF | 5 | `+5V` | Input capacitor |
| U13 switch, USB-A 2 | R13 | 10 kΩ | 3 | `ISET3` | Current limit, to GND |
| U13 switch, USB-A 2 | C23 | 22 µF | 1 | `VBUS3` | Output capacitor |
| U14 switch, charge | C14 | 1 µF | 5 | `+5V` | Input capacitor |
| U14 switch, charge | R14 | 13 kΩ | 3 | `ISET4` | Current limit, to GND |
| U14 switch, charge | C24 | 22 µF | 1 | `VCHG` | Output capacitor |
| U14 switch, charge | R16 | 100 kΩ | 4 | `CHG_EN` | Keeps U14 off, to GND |
| Q1 charge detect | R15 | 100 kΩ | 1 | `CHG_DET` | Keeps Q1 off, to `+5V` |
| U21 protection, USB-C | C41 | 100 nF | 5 | `VBUS1` | Absorbs static discharge |
| U22 protection, USB-A 1 | C42 | 100 nF | 5 | `VBUS2` | Absorbs static discharge |
| U23 protection, USB-A 2 | C43 | 100 nF | 5 | `VBUS3` | Absorbs static discharge |

These parts belong to a connector:

| Connector | Part | Value | Net | Purpose |
|---|---|---|---|---|
| J1 plug | C1 | 22 µF | `+5V` | Input capacitor of the board |
| J1 plug | R1 | 5.1 kΩ | `UP_CC` | Asks the Legion Go for 5 V, to GND |
| J2 USB-C | R21 | 56 kΩ | `C1_CC1` | Marks the port as a host, to `VBUS1` |
| J2 USB-C | R22 | 56 kΩ | `C1_CC2` | Marks the port as a host, to `VBUS1` |

After you change the board in KiCad, run `kicad-cli pcb drc --refill-zones --schematic-parity pcb/go-hub-go.kicad_pcb`.

## Assembly

JLCPCB can solder most parts on the front side. Solder these parts by hand, in this order:

1. U3, the nRF52840 module, with C30, C31 and C32. JLCPCB does not have the module in stock. The three capacitors are so close to U3 that a stencil for U3 cannot lie flat when they are on the board.
2. J1, the USB-C plug. It is the only part on the back side. Solder it before the USB-A ports, because their legs stick out on the back.
3. J3 and J4, the USB-A ports (LCSC C19944603).

The inner pads of U3 carry key signals. They are below the module, so you cannot reach them with a soldering iron. Use solder paste and hot air. The antenna must point to the end of the board.

The small parts have these JLCPCB part numbers:

| Value | Size | Parts | JLCPCB part |
|---|---|---|---|
| 22 µF | 0805 | C1, C3, C21 to C24 | C45783 |
| 10 µF | 0805 | C2, C6 | C15850 |
| 4.7 µF | 0603 | C30, C32 | C19666 |
| 1 µF | 0603 | C4, C11 to C14 | C15849 |
| 100 nF | 0603 | C5, C31, C41 to C43 | C14663 |
| 5.1 kΩ | 0603 | R1 | C23186 |
| 6.8 kΩ | 0603 | R11 | C23212 |
| 10 kΩ | 0603 | R12, R13 | C25804 |
| 13 kΩ | 0603 | R14 | C22797 |
| 56 kΩ | 0603 | R21, R22 | C23206 |
| 100 kΩ | 0603 | R15, R16 | C25803 |

Before you order, look at the placement preview of JLCPCB. Make sure that the chips, the USB-C port and the buttons have the correct rotation.

## Open points

- The hub is about 12.5 mm thick below the tablet, because the USB-A part is about 7 mm high. A sunk USB-A part can make the hub thinner, but it needs a new footprint.
- The keys point away from the tablet, toward the table. The case needs printed caps of about 6 mm to reach them.
- The capacitors on the 5 V input add up to about 42 µF. The USB standard allows 10 µF when a device is plugged in. Smaller values for C1, C2, and C32 bring the total closer to that limit. If the Legion Go turns off the port when you connect the hub, remove C1 first.
- A new E73 module comes without firmware. Flash a bootloader one time through the SWD pads (J6). If you use a module from an old board, erase the full chip first.
- Linux does not suspend USB keyboards by default. Without a udev rule for autosuspend, the hub draws about 31 mA all the time. With it, the hub draws about 1 mA when idle.
