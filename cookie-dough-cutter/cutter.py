"""Parametric slice-and-bake dough cutter: slotted cradle + wire harp.

Run:  python3 cutter.py            -> cradle.stl, harp.stl (10 mm slices)
      python3 cutter.py --slice 8  -> same parts for 8 mm slices
All dimensions in millimetres. X = along the log, Y = across, Z = up.
"""
import argparse
import numpy as np
import trimesh
from manifold3d import Manifold

ap = argparse.ArgumentParser()
ap.add_argument("--slice", type=float, default=10.0, help="slice thickness")
ap.add_argument("--log", type=float, nargs=3, default=[44, 40, 200],
                metavar=("W", "H", "L"), help="dough log width height length")
a = ap.parse_args()

LOG_W, LOG_H, LOG_L = a.log
P = a.slice                 # slice pitch
CLR = 1.0                   # dough clearance per side
WALL = 5.0                  # cradle wall
FLOOR = 8.0                 # cradle floor
GROOVE = 3.0                # wire groove depth in floor
SLOT = 2.0                  # slot / groove width
STOP = 5.0                  # end-stop wall
FIT = 0.5                   # harp-to-cradle sliding clearance per side
PLATE = 6.0                 # harp side plate
BRACE = 6.0                 # harp top brace thickness
HOLE_D = 1.2                # wire hole
WIRE_Z = FLOOR - GROOVE + 1.5   # wire height when harp is fully down

IN_W = LOG_W + 2 * CLR
IN_L = LOG_L + 2 * CLR
CW = IN_W + 2 * WALL                    # cradle outer width
CL = STOP + IN_L                        # cradle length (one end open)
CH = FLOOR + LOG_H                      # cradle height
cuts = [STOP + P * i for i in range(1, int(LOG_L // P) + 1) if STOP + P * i < STOP + LOG_L - 0.5]

HW_IN = CW + 2 * FIT                    # harp inner width
HW = HW_IN + 2 * PLATE                  # harp outer width
HL_IN = CL + 2 * FIT
HL = HL_IN + 2 * PLATE                  # harp outer length
HH = CH + 2 + BRACE                     # harp height: braces clear the log


def box(x, y, z, sx, sy, sz):
    return Manifold.cube([sx, sy, sz]).translate([x, y, z])


def cyl_y(x, z, d, y0, length, seg=24):
    """Cylinder along Y."""
    return (Manifold.cylinder(length, d / 2, d / 2, seg)
            .rotate([-90, 0, 0]).translate([x, y0, z]))


def cradle():
    m = box(0, 0, 0, CL, CW, CH)
    m -= box(STOP, WALL, FLOOR, IN_L + 1, IN_W, CH)          # dough channel, open end
    for x in cuts:
        m -= box(x - SLOT / 2, -1, FLOOR - GROOVE, SLOT, CW + 2, CH)   # wall slots + floor groove
    # finger notch on the open end so slices tip out easily
    m -= box(CL - 12, WALL + IN_W / 2 - 12, FLOOR - 1, 13, 24, 2)
    return m


def harp():
    x0 = -FIT - PLATE                       # harp placed in cradle coordinates
    y0 = -FIT - PLATE
    m = box(x0, y0, 0, HL, HW, HH)
    m -= box(-FIT, -FIT, -1, HL_IN, HW_IN, HH + 2)          # hollow ring
    for xb in (CL * 0.33, CL * 0.67):                       # two push braces on top
        m += box(xb - 5, -FIT - 0.1, HH - BRACE, 10, HW_IN + 0.2, BRACE)
    for x in cuts:                                          # one wire hole per cut, both plates
        m -= cyl_y(x, WIRE_Z, HOLE_D, y0 - 1, HW + 2)
    # lacing recess on both outer faces
    m -= box(x0 - 1, y0 - 1, WIRE_Z - 1, HL + 2, 1.8, 2)
    m -= box(x0 - 1, y0 + HW - 0.8, WIRE_Z - 1, HL + 2, 1.8, 2)
    # tie-off pegs (one each end of each plate)
    for x in (cuts[0] - 6, cuts[-1] + 6):
        m += cyl_y(x, WIRE_Z + 10, 5, y0 - 6, 6.2)
        m += cyl_y(x, WIRE_Z + 10, 5, y0 + HW - 0.2, 6.2)
    return m.translate([-x0, -y0, 0])


def save(m, name):
    mesh = m.to_mesh()
    t = trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))
    t.export(name)
    ext = t.bounds[1] - t.bounds[0]
    print(f"{name}: {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm, "
          f"{t.volume / 1000:.1f} cm3, watertight={t.is_watertight}")


if __name__ == "__main__":
    tag = "" if P == 10 else f"_{P:g}mm"
    save(cradle(), f"cradle{tag}.stl")
    save(harp(), f"harp{tag}.stl")
    print(f"slice {P:g} mm -> {len(cuts)} wires, {len(cuts) + 1} slices; cuts at x = {cuts[0]:g}..{cuts[-1]:g}")
    print(f"cradle {CL:g} x {CW:g} x {CH:g}; harp {HL:g} x {HW:g} x {HH:g}; wire z={WIRE_Z:g}")
