"""
Clamshell press — 100 % printed hardware.

Two planks of wood + printed parts only (no screws, bolts, rods or inserts).

Design rules
  * Every printed part clamps the SIDE EDGES of a plank. Both pressing faces stay
    untouched and nothing goes through the wood.
  * One fastener for every plastic-to-wood joint: an octagonal printed dowel,
    press-fit into a Ø10 hole and loaded in SHEAR, so it can't pull out.
  * Hinge pins are printed, held by a tapered printed key.
  * Every part is a flat slab with 45° chamfers. That is the style, and it is also
    what makes everything print with no supports.
  * All holes sit 20 mm and 70 mm from a plank end, so one drill jig with an
    end-fence drills all 12 holes with no measuring.

Units: mm.  +X toward the user (handle end), +Y right, +Z up.  Base top = Z0.
Run:  python press.py   -> STEP / STL in ./out + checks
"""
from math import radians, cos, sin, tan, sqrt, atan2, degrees
from pathlib import Path
import cadquery as cq

# ------------------------------------------------------------------ parameters
T = 19.0                                   # plank thickness (both planks)
BASE = dict(x0=-150.0, x1=205.0, w=240.0)  # base extends under the grip
LID = dict(L=220.0, w=220.0)
GAP = 2.0                                  # final thickness (planks parallel)
HX = -125.0                                # hinge pin X
SLAB = 10.0                                # standard part thickness
DOWEL = dict(af=9.6, head_af=13.0, head=2.5, length=25.0)   # octagonal press-fit dowel
HOLE_FROM_END = (20.0, 70.0)               # dowel holes from each plank end
PIN_D = 12.0

LX0, LX1 = -LID["L"] / 2, LID["L"] / 2
LY = LID["w"] / 2                          # lid side face (110)
BY = BASE["w"] / 2                         # base side face (120)
LZ0, LZ1 = GAP, GAP + T                    # lid bottom / top (2 / 21)
HZ = LZ1                                   # pin level with lid top -> parallel at GAP
LZM, BZM = (LZ0 + LZ1) / 2, -T / 2         # dowel heights (plank mid-thickness)

# Y planes (+Y side; -Y mirrored)
Y_INNER_EAR = (BY - 20.0, BY - 10.5)       # 100 .. 109.5
Y_LEAF = (LY, LY + 9.5)                    # 110 .. 119.5  (on the lid side face)
Y_OUTER = (BY, BY + SLAB)                  # 120 .. 130    (on the base side face)
Y_HANDLE = (LY, LY + SLAB)                 # 110 .. 120

# handle grip (D-profile: flat face toward the user, round back)
G_FRONT, G_BACK_C, G_ZC, G_R = 178.0, 162.0, 60.0, 16.0


# ------------------------------------------------------------------ helpers
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def xz_poly(pts, y0, y1):
    return cq.Workplane("XZ").polyline(pts).close().extrude(y1 - y0).translate((0, y1, 0))


def oct_pts(cx, cz, af):
    """Octagon with flats on the axes (prints flat / bridges cleanly)."""
    rc = af / 2 / cos(radians(22.5))
    return [(cx + rc * cos(radians(22.5 + 45 * i)), cz + rc * sin(radians(22.5 + 45 * i))) for i in range(8)]


def oct_y(cx, cz, af, y0, y1):
    return xz_poly(oct_pts(cx, cz, af), y0, y1)


def cyl_y(cx, cz, r, y0, y1):
    return cq.Workplane().add(cq.Solid.makeCylinder(r, y1 - y0, cq.Vector(cx, y0, cz), cq.Vector(0, 1, 0)))


def teardrop_y(cx, cz, r, y0, y1, tip=+1):
    """Round hole with a 45° tip toward +X (print 'up' for parts printed rear-face-down)."""
    pts = [(cx + tip * r * sqrt(2), cz), (cx + tip * r * cos(radians(45)), cz + r * sin(radians(45))),
           (cx, cz), (cx + tip * r * cos(radians(45)), cz - r * sin(radians(45)))]
    return cyl_y(cx, cz, r, y0, y1).union(xz_poly(pts, y0, y1))


def dowel_seat(cx, cz, y_face_out, y_face_in):
    """Octagonal slip hole through a slab + flush counterbore for the dowel head on the outer face."""
    s = oct_y(cx, cz, DOWEL["af"] + 0.3, min(y_face_out, y_face_in) - 1, max(y_face_out, y_face_in) + 1)
    d = 1 if y_face_out > y_face_in else -1
    y_cb = y_face_out - d * DOWEL["head"]
    return s.union(oct_y(cx, cz, DOWEL["head_af"] + 0.4, min(y_cb, y_face_out + d), max(y_cb, y_face_out + d)))


DOWEL_SITES = []      # (name_prefix, x, z, y_outer_face, direction into wood (-1 = toward -Y))


# ------------------------------------------------------------------ wood
def base_board():
    return box(BASE["x0"], BASE["x1"], -BY, BY, -T, 0).edges("|Z or >Z").fillet(3)


def lid_board():
    return box(LX0, LX1, -LY, LY, LZ0, LZ1).edges("|Z or >Z").fillet(3)


# ------------------------------------------------------------------ handle (ONE piece)
def handle():
    """Two side cheeks + full-width D-grip. Prints grip-face-down, no supports."""
    x0 = LX1 - 85.0                                        # cheek rear end (25)
    cheek = [(x0 + 3, LZ0), (LX1, LZ0),                    # along the lid side
             (LX1 + (G_ZC - G_R - LZ0), G_ZC - G_R),       # 45° up to the grip
             (G_FRONT - 3, G_ZC - G_R), (G_FRONT, G_ZC - G_R + 3),
             (G_FRONT, G_ZC + G_R - 3), (G_FRONT - 3, G_ZC + G_R),
             (G_BACK_C - 12, G_ZC + G_R), (x0 + 6, LZ1 + 10), (x0, LZ1 + 4), (x0, LZ0 + 3)]
    part = xz_poly(cheek, *Y_HANDLE).union(xz_poly(cheek, -Y_HANDLE[1], -Y_HANDLE[0]))
    # full-width grip bar, D-profile: chamfered flat face toward the user, round back
    d = [(G_BACK_C, G_ZC - G_R), (G_FRONT - 3, G_ZC - G_R), (G_FRONT, G_ZC - G_R + 3),
         (G_FRONT, G_ZC + G_R - 3), (G_FRONT - 3, G_ZC + G_R), (G_BACK_C, G_ZC + G_R)]
    grip = (cq.Workplane("XZ").polyline(d).threePointArc((G_BACK_C - G_R, G_ZC), d[0]).close()
            .extrude(2 * Y_HANDLE[1]).translate((0, Y_HANDLE[1], 0)))
    part = part.union(grip)
    for x in (LX1 - HOLE_FROM_END[0], LX1 - HOLE_FROM_END[1]):
        for s in (1, -1):
            part = part.cut(dowel_seat(x, LZM, s * Y_HANDLE[1], s * Y_HANDLE[0]) if s > 0 else
                            dowel_seat(x, LZM, -Y_HANDLE[1], -Y_HANDLE[0]))
            DOWEL_SITES.append(("lid", x, LZM, s * Y_HANDLE[1], -s))
    return part


# ------------------------------------------------------------------ hinge
def hinge_leaf():
    """Lid half (+Y side): slab on the lid side face + knuckle. Prints flat."""
    y0, y1 = Y_LEAF
    pts = [(LX0 + 3 + 0, LZ0), (-25.0, LZ0), (-22.0, LZ0 + 3), (-22.0, LZ1 - 3), (-25.0, LZ1),
           (-100.0, LZ1), (HX, HZ + 11), (HX - 11, HZ), (HX, HZ - 11), (LX0, LZ0 + 3)]
    part = xz_poly(pts, y0, y1).union(cyl_y(HX, HZ, 11, y0, y1))
    part = part.cut(cyl_y(HX, HZ, PIN_D / 2 + 0.3, y0 - 1, y1 + 1))
    for x in (LX0 + HOLE_FROM_END[0], LX0 + HOLE_FROM_END[1]):
        part = part.cut(dowel_seat(x, LZM, y1, y0))
    return part


EAR = [(BASE["x0"], 0), (-113.0, 0), (-113.0, 25), (-121.0, 33), (-129.0, 33), (-129.0, 41), (BASE["x0"], 41)]


def hinge_base():
    """Base half (+Y side): outer slab on the base side face + two ears + foot + stop bar.
    Prints standing on its rear face (−X), no supports."""
    outer = xz_poly(EAR, *Y_OUTER).union(
        xz_poly([(BASE["x0"], -T), (-65.0, -T), (-62.0, -T + 3), (-62.0, 0), (BASE["x0"], 0)], *Y_OUTER))
    inner = xz_poly(EAR, *Y_INNER_EAR)
    foot = box(BASE["x0"], -113.0, Y_INNER_EAR[0], Y_OUTER[1], 0, 5)
    # stop pads: the lid's top face lands on the inner-ear pad (the outer one is
    # stiffening); the leaf swings through the notch between them
    stop = (box(BASE["x0"], -129.0, Y_INNER_EAR[0], Y_INNER_EAR[1], 35, 41)
            .union(box(BASE["x0"], -129.0, *Y_OUTER, 35, 41)))
    web = box(BASE["x0"], BASE["x0"] + 5, Y_INNER_EAR[0], Y_OUTER[1], 0, 41)   # rear web ties the ears
    part = outer.union(inner).union(foot).union(stop).union(web)
    part = part.cut(teardrop_y(HX, HZ, PIN_D / 2 + 0.3, Y_INNER_EAR[0] - 1, Y_OUTER[1] + 1))
    for x in (BASE["x0"] + HOLE_FROM_END[0], BASE["x0"] + HOLE_FROM_END[1]):
        part = part.cut(dowel_seat(x, BZM, Y_OUTER[1], Y_OUTER[0]))
    return part


def hinge_pin():
    """Ø12 pin, octagonal head outside, key slot inside. Prints lying on its flat."""
    y_tail, y_head = Y_INNER_EAR[0] - 6, Y_OUTER[1]
    pin = cyl_y(HX, HZ, PIN_D / 2, y_tail, y_head).union(oct_y(HX, HZ, 18, y_head, y_head + 3))
    pin = pin.cut(box(HX - 3.2, HX + 3.2, Y_INNER_EAR[0] - 3.6, Y_INNER_EAR[0] + 0.4, HZ - 7, HZ + 7))  # key slot
    pin = pin.cut(box(HX - PIN_D / 2 - 1, HX - PIN_D / 2 + 0.7, y_tail - 1, y_head + 4, HZ - 10, HZ + 10))  # print flat
    return pin


def pin_key():
    """Tapered key: tap it down through the pin slot to lock the pin."""
    y1 = Y_INNER_EAR[0]
    pts = [(HZ - 12, y1 - 3.0), (HZ + 12, y1 - 3.4), (HZ + 12, y1), (HZ - 12, y1)]
    k = (cq.Workplane("YZ").polyline([(y, z) for z, y in pts]).close().extrude(6.0)
         .translate((HX - 3.0, 0, 0)))
    return k


def dowel():
    """Octagonal press-fit dowel (corners 10.4 bite into a Ø10 hole). Prints lying on a flat."""
    L, h = DOWEL["length"], DOWEL["head"]
    return oct_y(0, 0, DOWEL["af"], -L + h, 0).union(oct_y(0, 0, DOWEL["head_af"], 0, h)).translate((0, -h, 0))


def place_dowel(x, z, y_face, inward):
    """Dowel with its head flush in the counterbore of a slab whose outer face is at y_face."""
    d = dowel().val()
    if inward > 0:                                   # pointing toward +Y: flip
        d = d.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 180)
    return d.translate(cq.Vector(x, y_face, z))


def drill_jig():
    """End-fence drill guide: rests on the plank top, fence on the plank end,
    guides at 20 and 70 mm from the end at mid-thickness. Prints outer face down."""
    side = box(0, 85, 0, 15, -T - 8, 5)
    top = box(0, 85, -20, 0, 0, 5)
    fence = box(-5, 0, -20, 15, -T - 8, 5)
    j = side.union(top).union(fence)
    for x in HOLE_FROM_END:
        j = j.cut(cyl_y(x, -T / 2, 5.1, -1, 16))
    return j


# ------------------------------------------------------------------ assembly
WOOD1, WOOD2 = (0.80, 0.62, 0.42), (0.86, 0.69, 0.48)
INK, STONE, ACCENT = (0.13, 0.14, 0.16), (0.78, 0.78, 0.76), (0.88, 0.40, 0.18)


def build():
    DOWEL_SITES.clear()
    parts = {"base_board": (base_board(), WOOD1), "lid_board": (lid_board(), WOOD2),
             "handle": (handle(), INK)}
    leaf, base, pin, key = hinge_leaf(), hinge_base(), hinge_pin(), pin_key()
    for side, f in (("R", lambda w: w), ("L", lambda w: w.mirror("XZ"))):
        parts[f"hinge_leaf_{side}"] = (f(leaf), STONE)
        parts[f"hinge_base_{side}"] = (f(base), STONE)
        parts[f"hinge_pin_{side}"] = (f(pin), ACCENT)
        parts[f"pin_key_{side}"] = (f(key), ACCENT)
    sites = [(x, LZM, Y_LEAF[1], -1, "lid") for x in (LX0 + 20, LX0 + 70)]
    sites += [(x, BZM, Y_OUTER[1], -1, "base") for x in (BASE["x0"] + 20, BASE["x0"] + 70)]
    sites += [(x, LZM, Y_HANDLE[1], -1, "lid") for x in (LX1 - 20, LX1 - 70)]
    i = 0
    for (x, z, yf, inward, grp) in sites:
        for s in (1, -1):
            d = place_dowel(x, z, yf, -1)
            if s < 0:
                d = d.mirror("XZ")
            parts[f"dowel_{grp}_{i}"] = (cq.Workplane().add(d), ACCENT)
            i += 1
    return parts


def lid_group(n):
    return n in ("lid_board", "handle") or n.startswith(("hinge_leaf", "dowel_lid"))


def pose(parts, open_deg=0.0):
    out = {}
    for n, (wp, c) in parts.items():
        s = wp.val()
        if lid_group(n) and open_deg:
            s = s.rotate(cq.Vector(HX, 0, HZ), cq.Vector(HX, 1, HZ), -open_deg)
        out[n] = (s, c)
    return out


def ignored(a, b):
    pair = {a, b}
    if any(n.startswith("dowel") for n in pair):            # press-fit by design
        return True
    if any(n.startswith("hinge_pin") for n in pair) and any(n.startswith(("hinge_base", "hinge_leaf", "pin_key")) for n in pair):
        return True
    return False


def clashes(parts, a):
    shp = pose(parts, a)
    n = list(shp)
    bad = []
    for i in range(len(n)):
        for j in range(i + 1, len(n)):
            if ignored(n[i], n[j]):
                continue
            v = shp[n[i]][0].intersect(shp[n[j]][0]).Volume()
            if v > 1.0:
                bad.append(f"{n[i]}/{n[j]}={v:.0f}")
    return bad


PRINT_LIST = [("handle", 1), ("hinge_leaf", 2), ("hinge_base", 2), ("hinge_pin", 2), ("pin_key", 2),
              ("dowel", 12), ("drill_jig", 1)]

if __name__ == "__main__":
    out = Path(__file__).parent / "out"
    (out / "parts").mkdir(parents=True, exist_ok=True)
    for f in (out / "parts").glob("*"):
        f.unlink()
    for f in out.glob("*.dxf"):
        f.unlink()
    parts = build()

    print("closed:", clashes(parts, 0) or "no interference")
    sweep = [a for a in range(10, 100, 10) if clashes(parts, a)]
    print("opening 10-90 deg:", sweep or "clear")
    stop = next(a for a in range(90, 130) if clashes(parts, a))
    print(f"lid rests on the stop at ~{stop} deg")

    singles = {"handle": parts["handle"][0], "hinge_leaf": parts["hinge_leaf_R"][0],
               "hinge_base": parts["hinge_base_R"][0], "hinge_pin": parts["hinge_pin_R"][0],
               "pin_key": parts["pin_key_R"][0], "dowel": dowel(), "drill_jig": drill_jig()}
    vol = 0.0
    for name, q in PRINT_LIST:
        wp = singles[name]
        v = wp.val().Volume() / 1000
        vol += v * q
        cq.exporters.export(wp, str(out / "parts" / f"{name}.step"))
        cq.exporters.export(wp, str(out / "parts" / f"{name}.stl"), tolerance=0.05, angularTolerance=0.2)
        bb = wp.val().BoundingBox()
        print(f"  {name:11s} x{q:<2d} valid={wp.val().isValid()}  {v:6.1f} cm3  "
              f"{bb.xlen:.0f}x{bb.ylen:.0f}x{bb.zlen:.0f} mm")
    print(f"  printed total {vol:.0f} cm3 solid")

    asm = cq.Assembly(name="clamshell_all_printed")
    for n, (wp, c) in parts.items():
        asm.add(wp, name=n, color=cq.Color(*c))
    asm.export(str(out / "press_assembly.step"))

    hand_x = (G_FRONT + G_BACK_C - G_R) / 2
    ma = (hand_x - HX) / (0 - HX)
    print(f"MA {ma:.2f}: 300 N on the grip -> {300 * ma:.0f} N on the dough; "
          f"grip span {2 * Y_HANDLE[0]:.0f} mm; finger clearance {G_ZC - G_R:.0f} mm; "
          f"grip {BASE['x1'] - G_FRONT:.0f} mm inside the base edge")
