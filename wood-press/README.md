# Two-Board Press: Hinge System + Lever Handle

A tortilla-style press that uses **only two pieces of wood**: the base and the lid. The hinge, handle and pad are 3D-printed or machined parts, and the rest is hardware-store fasteners.
Parametric CadQuery model: change `P` in `press.py` and rebuild.

![preview](out/press_preview.png)

## How it works
- **Rear hinge (×2):** fixed-pin, two-plate hinge. The base bracket's upright ear and the lid bracket's knuckle sit side by side on an **M6 pin**. The pin sits level with the lid's top face, so the lid closes parallel to the base at the set gap (2 mm). The lid opens 120° or more with no clash (sweep-checked).
- **Handle:** a **class-2 lever**. It pivots on a front clevis bracket and presses with a rounded cam onto a crowned wear pad on the lid. It then continues rearward into a raised grip. When not in use it flips forward and rests on the table.
- **Force:** lever 3.9 : 1 × lid 1.5 : 1 ≈ **5.9 : 1**. Pushing **200 N** on the grip puts about **1.2 kN** on the dough.
- **Load path into the wood:** the front pivot pulls up on the base with about 0.6 kN, so it uses **through-bolts**, not screws (the standard approach for pull-out loads in wood). The rear hinges carry about 0.35 kN uplift, which #8 screws in hardwood handle easily.

## Parts
| Part | Qty | Material (recommended) |
|---|---|---|
| `hinge_base` | 2 (1 mirrored) | PETG / PA-CF, or 6061 aluminium |
| `hinge_lid` | 2 (1 mirrored) | PETG / PA-CF, or 6061 aluminium |
| `front_bracket` | 1 | PA-CF or 6061 aluminium |
| `pressure_pad` | 1 | PETG, or UHMW / acetal (lower friction) |
| `lever` | 1 | PA-CF at 100% infill, printed on its side, or 6061 aluminium |
| Base board 280 × 220 × 19 mm | 1 | Hardwood (maple, beech, oak) |
| Lid board 200 × 200 × 19 mm | 1 | Hardwood |

The lever's peak bending stress is about 21 MPa at 200 N. That gives a safety factor of about 2 in printed PETG. Use PA-CF or aluminium if it will see heavy use.

### Hardware
- 2× M6 × 35 bolt + nylock + 4 washers (hinge pins)
- 1× M8 × 45 bolt or shoulder bolt + nylock + 2 washers (lever pivot)
- 2× flanged bushing 8 ID × 10 OD (bronze or igus), pressed into the lever
- 2× M6 × 40 bolt + washers + nylock (front bracket through the base)
- 16× #8 × 5/8" (4 × 16 mm) countersunk wood screws, plus 2× 4 × 30 mm into the base's front edge
- 4× rubber feet, ≥ 6 mm tall (to clear the nuts under the base)

## Build
1. Cut and round over the two boards. Drill them using `out/base_board_drill.dxf` and `out/lid_board_drill.dxf` (1:1, origin at the board centre).
2. Bolt the front bracket on with M6 through-bolts and add the 2 edge screws.
3. Screw the base hinge brackets to the base and the lid brackets plus pad to the lid.
4. Set the lid on a 2 mm spacer and fit the M6 hinge pins.
5. Press the bushings into the lever and fit it with the M8 pin. Add rubber feet.

## Files
- `out/press_assembly.step`: full colour assembly (Fusion / SolidWorks / Onshape / FreeCAD)
- `out/parts/*.step|.stl`: each non-wood part
- `out/*_drill.dxf`: drilling templates for the two boards

```bash
pip install cadquery matplotlib
python press.py    # exports + interference check + mechanical advantage
python render.py   # preview
```
