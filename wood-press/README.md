# Two-Board Press v2: Print-Friendly Hinge + Side-Lever Handle

A tortilla-style press that uses **only two pieces of wood** (base + lid). Every other part prints **without supports**, plus standard hardware.
Parametric CadQuery model: change `P` in `press.py` and rebuild.

![preview](out/press_preview.png)

## v1 → v2

| Goal | v1 | v2 | How |
|---|---|---|---|
| Hand force for 1 kN on the dough | 170 N | **72–81 N** (2.2× less) | Bearing contact moved from 96 mm to 40 mm from the pivot. Lid lever 1.8:1 × handle 6.9:1 ≈ **12.6–14.0:1** |
| Losses at the contact | sliding plastic (μ ≈ 0.3) | **rolling 608 bearing** (μ ≈ 0.002) | Rolling contact instead of a sliding pad |
| Force curve | flat 5.9:1 | stays above 12:1 across the whole working range | Starts at 16 mm of dough (12:1), peaks at 14:1 around 9 mm |
| Operator position | reach across, 180° swing | **stand in front, push down on the right**, ~30° stroke | Paper-cutter layout. The lid opens away from you |
| Grip | lofted, needs supports | **34 mm barrel grip, rising 12°** | 30–40 mm grip diameter, 115 mm long; the rise gives knuckle clearance and keeps the wrist straight |
| Printing | 3 parts need supports | **0 supports** | Every part is a flat profile. Pivot holes are printed vertically so they come out round |
| Plastic | ~350 cm³ | **~268 cm³** | Lightening slots run along the lever's centre, outside the bearing's rolling zone |
| Wood fixing | through-bolts + nuts under the base | **M6 tee-nuts**, flush underneath | The standard fitting for wood |

All of this is checked in `press.py`:
- No parts overlap when pressed.
- The lever sweeps 0–190° clear.
- The lid opens 0–120° clear with the handle parked on the table.
- Lever bending stress is 11.5 MPa at 100 N on the grip, about 3× below PETG's strength.

### Force at each stage (hand force pushing perpendicular to the lever)
| Lever angle | Dough thickness | Total MA | Hand force for 1 kN |
|---|---|---|---|
| 40° | 16.4 mm | 12.0 | 83 N |
| 30° | 12.6 mm | 13.5 | 74 N |
| 20° | 9.1 mm | 14.0 | 72 N |
| 10° | 5.7 mm | 13.6 | 73 N |
| 0° | 2.0 mm | 12.6 | 79 N |

## Printed parts (PETG; PA-CF for the lever if it will see heavy use)
| Part | Qty | Print orientation |
|---|---|---|
| `hinge_base` | 2 (flip one) | on its side |
| `hinge_lid` | 2 (flip one) | on its side |
| `clevis` | 1 | foot down (pin hole bridges) |
| `roller_bracket` | 1 | plate down |
| `lever` | 1 | on its side (layers run along the bending load) |
| `grip` | 1 | standing, end cap down |

## Hardware
- 1× 608 bearing + M8 × 30 bolt + nylock (roller)
- 1× M8 × 45 bolt + nylock + 2 washers, 2× flanged bushing 8 × 10 mm (lever pivot)
- 2× M6 × 35 bolt + nylock + washers (hinge pins)
- 2× M6 tee-nut + M6 × 25 bolt (clevis into the base)
- 10× #8 × 5/8" pan-head wood screws, 1× M4 × 40 bolt + nut (grip retainer)

## Wood
Base 280 × 300 × 19 mm, lid 200 × 200 × 19 mm, hardwood. Drill using `out/*_drill.dxf` (1:1, origin at the board centre).
The lever sits on the left so a right-handed user pushes with the right hand. For a left-handed user, mirror the clevis, roller and drill pattern (`Y → −Y`).

```bash
pip install cadquery matplotlib
python press.py    # exports + interference sweeps + force table
python render.py   # preview
```
