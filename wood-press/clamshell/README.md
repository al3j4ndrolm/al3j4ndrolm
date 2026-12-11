# Clamshell press: 100 % printed hardware

Two planks of wood plus printed parts only. No screws, bolts, rods or inserts.

![preview](out/press_preview.png)

## Design rules
- **Nothing goes through the wood and both pressing faces stay clean.** Every printed part clamps the plank's *side edges*.
- **One fastener everywhere:** an octagonal printed dowel, press-fit into a Ø10 hole. The press force loads it in **shear**, so it cannot pull out.
- **Printed hinge:** a Ø12 pin in double shear (outer slab / leaf / inner ear), locked by a tapered key.
- **Style is function:** flat 10 mm slabs and 45° chamfers. That modern, minimal look is also why every part prints **without supports**.

## Print list (PETG or PLA+, 4 walls, 40 % gyroid)
| Part | Qty | Orientation | Note |
|---|---|---|---|
| `handle` (one piece) | 1 | grip face down | 153 × 240 mm footprint → needs a ≥ 250 mm bed (fits diagonally on 235) |
| `hinge_leaf` | 2 | flat | mirror the second one in the slicer |
| `hinge_base` | 2 | standing on the rear face | teardrop pin hole, mirror the second one |
| `hinge_pin` | 2 | on its flat | |
| `pin_key` | 2 | flat | |
| `dowel` | 12 | on a flat | 100 % infill |
| `drill_jig` | 1 | outer face down | |

## Wood
- Base: 355 × 240 × 19 mm. Lid: 220 × 220 × 19 mm.
- **Holes:** Ø10, 16 deep, centred in the edge thickness, **20 mm and 70 mm from the plank end**. Use the jig: fence on the end, flange on the top face, drill through the guides.
  - Lid: both side edges at both ends (8 holes).
  - Base: both side edges at the hinge end (4 holes).

## Assembly
1. Drill the 12 holes with the jig.
2. Fit the handle over the lid's front end and the leaves on the rear end. Tap the dowels in through the slabs; the heads sit flush. A drop of wood glue makes it permanent.
3. Fit the hinge bases on the base's rear end and dowel them the same way.
4. Line up the knuckles, slide in each pin from outside, then tap the key down through the slot.

## Numbers (checked in `press.py`)
- No interference closed or anywhere from 0° to 100°. The lid rests on the printed stop at **~102°** and stays open by itself.
- Pin is level with the lid's top face, so the planks are **parallel at 2 mm** when closed.
- **Mechanical advantage 2.3:** 300 N on the grip puts ~690 N on the dough.
- Grip: 220 mm wide D-profile (Ø32 round back, flat face for the palm), 44 mm finger clearance, sitting 27 mm inside the base edge so it won't tip.

## Files
- `press.py`: parametric model plus checks. Running it writes `out/press_assembly.step` and `out/parts/*.step|stl`.
- `render.py`: writes `out/press_preview.png`.
- `press_hardware.py`: previous version with metal hardware (M8 pins, M10 rod, M6 inserts), kept for reference. Running it overwrites `out/`.
