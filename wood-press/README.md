# Two-Board Press v3: Vertical Parallel Press with Toggle Handle

A tortilla press that uses **only two pieces of wood**: the base and the upper platen (the pressing plate).
The platen slides **straight down, staying parallel**, on two Ø12 steel guide rods. A U-shaped handle drives a pull-down **toggle** linkage.
Parametric CadQuery model: change `P` in `press.py` and rebuild. The previous hinged-lid design is in [`v2/`](v2/).

![preview](out/press_preview.png)

## How it works
- **Guiding:** the platen hangs between two carriages. Each carriage holds 2× LM12UU linear bearings on a 12 mm rod, spaced 60 mm apart so the plate can't tilt front-to-back.
- **Drive:** on each side a crank (part of the handle arm) pivots on a low bracket bolted to the base. A link in **tension** connects the crank to the carriage. Pulling the handle down lines the crank and link up into a toggle.
- **Load path:** platen → links → cranks → brackets → tee-nuts. The **rods carry no press load** and only guide the platen.
- **Stops:**
  - The handle locks shut about 3° past the toggle point. The platen sits 0.04 mm above 2 mm and stays there hands-free.
  - When open, the handle rests back on the same stop with the platen lifted **92 mm**.
- **Load centring:** two symmetric links pull the platen on its centreline. The plate never tilts, so the tortilla thickness is set by the linkage and is the same every time.

## v2 → v3

| | v2 (hinged lid, side lever) | **v3 (vertical toggle)** |
|---|---|---|
| Platen motion | rotates; slightly wedge-shaped at any thickness except the design 2 mm | **stays parallel** |
| Where the load lands | front-left corner | **centred, both sides** |
| Hand force for 1 kN at 5.9 mm | ~73 N | **74 N** |
| …at 3.7 mm | ~76 N | **48 N** |
| …at 2.4 mm | ~79 N | **24 N** |
| Final thickness | wherever you stop | **set by the linkage, locks over-centre** |
| Operator | push down on the right | **two-hand grip bar across the front** |
| Size (L × W × H) | 280 × 300 × ~100 mm | 350 × 360 × 270 mm |
| Printed plastic (solid volume) | ~268 cm³ | ~650 cm³ (grips are a third of it; print them at 15% infill) |

### Force at each stage
The force needed to squash dough climbs steeply as it gets thinner. The toggle matches that: leverage is low while the plate travels fast through thick dough and very high at the end.

| Handle angle | Dough thickness | MA | Hand force for 1 kN |
|---|---|---|---|
| 60° | 18.7 mm | 6.0 | 168 N |
| 45° | 11.0 mm | 8.5 | 118 N |
| 30° | 5.9 mm | 13.5 | 74 N |
| 20° | 3.7 mm | 20.8 | 48 N |
| 10° | 2.4 mm | 42 | 24 N |
| 5° | 2.1 mm | 85 | 12 N |

These assume the hand pushes perpendicular to the lever.

**Design load:** 2 kN on the platen (1 kN per link). At that load:
- Links: ~15 MPa
- Handle arms: ~14 MPa at 150 N on the grip
- Pivot bolts: ~120 MPa (grade 12.9 is rated far higher)

Above 2 kN it's out of spec. Dough flows and limits the force, but don't press hard lumps.

## Printed parts (2 of each, mirrored for the left side; PETG, PA-CF for arms and links if it will see heavy use)
| Part | Print orientation |
|---|---|
| `carriage` | standing, flange down |
| `link` | flat |
| `arm` | flat (layers run along the lever) |
| `bracket` | standing on its −X end |
| `rod_collar` | flange down |
| `grip` | standing |

## Hardware
- 2× Ø12 × 270 mm linear shaft, **M6 tapped bottom end** + 2× M6 × 30 bolt + Ø25 fender washer (from under the base)
- 4× LM12UU linear bearings (press-fit / epoxied into the carriages)
- 2× M8 shoulder bolt, Ø10 × 12 shoulder (crank pivots) + 2× M8 nut
- 4× M8 × 20 countersunk bolt + 4× M8 nut (link pins, flush both sides)
- 1× Ø12 × 336 mm steel rod (grip bar) + 2× Ø12 shaft collars
- 4× M6 tee-nut + M6 × 25 bolt (brackets into the base)
- 12× #8 × 5/8" pan-head wood screws (carriages to platen, collars to base)

## Wood
- Base: 350 × 360 × 19 mm. It extends under the grip so the press can't tip forward.
- Platen: 200 × 200 × 19 mm.
- Hardwood.
- Drill using `out/base_drill.dxf` and `out/plate_drill.dxf` (1:1, origin at the platen centre).

## Adjusting thickness
The final gap comes from the link length (110 mm between pin centres). Reprint the link with a different `l`, or shim the carriage flanges.
To make it adjustable, replace the links with M8 rod-ends on a threaded rod (the standard way to make a link adjustable).

```bash
pip install cadquery matplotlib
python press.py    # exports + interference sweep (-2.5° to 140°) + force table
python render.py   # preview
```
