# Alien Drone — parametric CAD body

Curvy, organic quad frame built in **CadQuery** (Python on the OpenCascade B-rep kernel — the same kernel family as FreeCAD).
Everything is driven by the `P` dict at the top of `alien_drone.py`.

![preview](out/alien_drone_preview.png)

## Design
- **Fuselage** — smooth B-spline loft of superellipse sections: teardrop planform, dorsal ridge, upswept stinger tail.
- **Arms** — S-curved, tapering elliptical limbs lofted along 3D splines (arch up, drop into the pods).
- **Motor pods** — teardrop hubs with a hanging claw spike, aerofoil duct rings (5.1" / 130 mm props), 3 curved stator vanes.
- **Functional** — 2 mm-wall hollow electronics bay, bottom hatch (80 × 34 mm), dorsal gill vents, 16×16 M3 motor pattern + shaft clearance, 30 mm camera "eye" dome (separate part).

Envelope: ~304 × 332 × 56 mm, ~245 mm motor diagonal.

## Files (`out/`)
| File | Use |
|---|---|
| `alien_drone_frame.step` | Editable solid — import into Fusion 360 / SolidWorks / Onshape / FreeCAD |
| `alien_drone_assembly.step` | Frame + eye dome with colours |
| `alien_drone_frame.stl`, `alien_drone_eye_dome.stl` | 3D printing |

## Rebuild
```bash
pip install cadquery trimesh matplotlib
python alien_drone.py   # STEP + STL
python render.py        # preview PNG
```
