# Clamshell Press: Hinge + Ergonomic Handle

The simplest two-plank press: **a hinge at one end, a handle at the other.**
Only two pieces of wood. All printed parts are flat profiles or round sleeves, so none needs supports. The pins and grip core are steel.
Parametric CadQuery model: change `P` in `press.py` and rebuild.

![preview](out/press_preview.png)

## Handle (top plank, front end)
| Feature | Value | Why |
|---|---|---|
| Grip | **Ø35 mm barrel, tapering to Ø32 at the ends** | Power-grip range is 30–40 mm |
| Grip length | **120 mm** between legs | Fits a 95th-percentile hand width (~97 mm) with margin |
| Spinning sleeve on an M10 steel rod | sleeve turns freely | No skin twist. The steel core takes the bending, not the plastic |
| Reach | grip axis **45 mm beyond the plank end**, **48 mm above it** | Push down with a straight wrist. The bar sits past the plank, so fingers wrap all the way round |
| Finger clearance under the grip | **52 mm** | Above the ~45 mm guideline |
| Grip inside the base footprint | **30 mm** | The press can't tip forward when you lean on it |
| Legs | curved, 14 mm thick, printed flat | Layers follow the bending load; the rod hole prints round |
| Fixing | 2× **M6 threaded inserts** per leg, 13 mm deep | The standard wood fixing. Nothing pokes through the pressing face |

## Hinge (other end)
| Feature | Value | Why |
|---|---|---|
| Type | **double-shear clevis**: two ears on the base, one tongue on the top plank | Pin supported on both sides, so it is stronger and has less play than a single-shear hinge |
| Pin | M8 bolt + nylock, ×2 hinges at ±70 mm | |
| Pin height | level with the top plank's upper face | The planks meet **parallel** at the set 2 mm gap |
| Open stop | built-in bar on the clevis | The lid **stays open by itself at ~112°**, so you have both hands free to load dough |
| Base fixing | 2× M6 bolts **up from underneath** into nut pockets | Bolt heads sit in the base's underside, not the food face, and the joint takes the uplift |
| Lid fixing | 2× M6 threaded inserts | Not drilled through |

## Forces
- The grip is 280 mm from the hinge pin and the dough centre is 125 mm from it, giving **leverage of 2.24:1**.
- Pushing with 300 N (≈ 30 kg, leaning on it) puts about **670 N on the dough**. The hinge pins then carry about 370 N, split across two double-shear M8 pins, which is easy.
- Grip rod: about 160 MPa at 300 N. Use **8.8 or A2-70 stainless** threaded rod (rated 450–640 MPa), not 4.8.
- For more force, increase `grip_reach`. Each extra 50 mm adds about +0.4 to the leverage, and the base gets longer to match.

## Parts
| Printed (PETG) | Qty | Print orientation |
|---|---|---|
| `hinge_clevis` | 2 | standing on its rear face |
| `hinge_tongue` | 2 | flat |
| `handle_leg` | 2 | flat |
| `grip_sleeve` | 1 | standing |

**Hardware**
- Grip: 1× M10 × 165 threaded rod (8.8 or A2-70) + 2× M10 dome nuts + 2× washers
- Hinges: 2× M8 × 50 bolt + nylock + 4× washers
- Fixings: 8× M6 threaded inserts for wood + 8× M6 × 16 bolts; 4× M6 × 30 bolts + 4× nuts (hinges up through the base)

**Wood**
- Base: 335 × 240 × 19 mm. It extends under the grip.
- Top plank: 220 × 220 × 19 mm.
- Hardwood.
- Drilling templates: `out/base_drill.dxf` and `out/lid_drill.dxf`.

```bash
pip install cadquery matplotlib
python press.py    # exports + interference sweep + stop angle + force/ergonomic numbers
python render.py   # preview
```
