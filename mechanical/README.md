# Legion Go tablet

The [SolidCraft file](Legion-Go.sc) and [STEP model](Legion-Go.step) show the outside shape of the tablet without controllers. Hide `Kickstand` to see the finger recess. The model shows the stand closed. It does not simulate the hinge.

![Tablet, top edge and bottom scan with the hub outline](../docs/Legion-Go.webp)

## Dimensions

The original six views are 300 dpi. Three more scans of the bottom edge at 600 dpi (23.62 pixels per mm) supplied the v4 dimensions. These are estimates, not factory tolerances. Curved edges and parts away from the scanner glass have less distinct outlines.

Face the display. Start at the lower left of the tablet on the glass plane. X increases to the right, Y toward the back and Z toward the top. All dimensions are in mm. The housing measures 210 × 129.5 × 19.7 in width, height and maximum depth. The rail ends are 14.5 deep.

| Feature | X center | Y center | Size at surface |
| --- | ---: | ---: | --- |
| Bottom USB-C | 28.3 | 5.8 | 9.5 × 3.5 |
| Volume down / up | 17.6 / 30.5 | 5.4 | Ø6.8 |
| Top USB-C | 46.2 | 5.3 | 9.6 × 3.6 |
| microSD | 70.0 | 6.4 | 12.4 × 2.1 |
| Four exhaust openings | 131.3 / 154.6 | 7.6 / 14.95 | 21.8 × 5 each |
| Audio jack | 179.4 | 5.6 | Ø4.1 |
| Power | 194.0 | 6.3 | Ø9, flush |

Each controller rail has a 74.8 × 8 recess centered at Z = 64.7, Y = 7. The five contact centers run from Z = 69 to 82.6 at 3.4 pitch. The back has 27 staggered columns of intake slots. Keep both the rear intake and the top exhaust clear.

The scans show feature positions, not internal depths. The port cavities, vent depths, screw seats, rail interiors and button travel are not mating specifications. The model uses a solid housing with shallow cuts. Do not use it to predict mass, connector insertion depth or latch fit.

## Hub fit

![Go-Hub-Go mounted on the bottom edge of the Legion Go](../docs/hub-mounted.webp)

The renders and prints show the proposed v4 board cutout. They are not fabrication files. The connector bodies and hinge parts in the renders are illustrative.

[Port detail](../docs/hub-ports.webp) · [Rear view](../docs/hub-rear.webp) · [Open kickstand](../docs/hub-kickstand.webp)

The v4 window is 1.5 mm farther right and 0.5 mm farther from the glass than the v3 window. The board stays fixed at J1. To convert model X and Y to KiCad page coordinates, add (40.2, 80.0). J1 is at (68.5, 85.8).

![The three bottom scans with the tablet in cyan and the proposed board edge in yellow](../docs/Legion-Go-fit.webp)

Each view uses the glass edge for rotation and the socket for position. The two diagonal views show both slopes most clearly. They put the recess center about 76.5 to 76.7 mm to the right of the socket. The model uses 76.7 mm. The shoulders, stand opening and recess mirror about X = 105. The stand opening runs from X = 22 to 188.

| Feature | Outer limits, X | Flat limits, X | Depth from glass at flat, Y |
| --- | --- | --- | --- |
| Finger recess | 93.3 to 116.7 | 96.7 to 113.3 | 16.5 |
| Board cutout | 88.2 to 121.8 | 91.7 to 118.3 | 15.0 |

With the stand open, calipers give about 17.85 mm at the ledge and 16.5 mm at the recess. This leaves 1.45 mm at the ledge and 1.5 mm at the flat for the case and fit tolerance. The proposed cutout moved 1 mm left from v3. Its slopes follow the recess. The two nearest ground vias have 0.6 mm of copper clearance to the proposed edge.

![The hub cutout below the open kickstand](../docs/hub-kickstand.webp)

## Fit prints

The printed v4 gauge fits the tablet, and the kickstand opens freely with the hub in place. Print at 100% in mm, flat side down. Use a 0.2 mm layer height for the raised marks.

1. Measure the [v4 gauge](print/Legion-Go-USB-C-alignment-gauge-v4.stl) after it cools. Its full width is 210 mm.
2. Open the stand. Hold the flat face against the bottom of the tablet with the raised board facing you.
3. Center the four pointers on the socket. Compare both shoulders and both recess slopes without forcing the gauge against either rail.
4. Use the [board-only print](print/go-hub-go-PCB-J1-window-v4.stl) to test the stand travel. Keep the window centered as you open the stand.

The window represents the socket opening, not a mating plug. Neither print tests plug insertion or case thickness.

## Rebuild

With Python 3.10 or later and `solidcraft-cli` 0.72.1 on `PATH`, run this command from the repository root:

```sh
python3 mechanical/legion_go.py /tmp/legion-go
```

The script writes `Legion-Go.sc` and `Legion-Go.step`. It tests the outside dimensions, closed bodies, sketch constraints and interference. It also tests points inside the openings and in the material between them. The `ButtonRise` parameter sets the estimated projection of the two volume buttons. The power button stays flush with the top face.

`section_go.py` defines the shoulder arcs, bottom recess and port. Changes to that file do not automatically update the routed board.

To rebuild the prints with `uv`, run:

```sh
uv run mechanical/gauge.py mechanical/print
```

The script reads J1, the board dimensions and the hole positions from KiCad. It substitutes the proposed v4 cutout and tests both STL files for a closed mesh and an open window.

After you update the KiCad board, add `--verify-board` to compare `Edge.Cuts` and `Dwgs.User` with the v4 geometry.
