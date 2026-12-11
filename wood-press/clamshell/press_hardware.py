"""
Clamshell press — the simplest two-plank press: hinge at one end, handle at the other.

Only TWO pieces of wood. Printed parts are flat 2.5D profiles or round sleeves:
no supports. Pins and grip core are steel.

Units: mm.  +X toward the user (handle end), +Y right, +Z up.  Base top = Z0.
Run:  python press.py   -> STEP / STL / DXF in ./out + checks
"""
from math import radians, cos, sin
from pathlib import Path
import cadquery as cq

# ------------------------------------------------------------------ parameters
P = dict(
    base=(-150.0, 185.0, 120.0, 19.0),   # x0, x1, half-width, thickness (extends under the grip)
    lid=(220.0, 220.0, 19.0),            # top plank L x W x T
    gap=2.0,                             # plank-to-plank gap when parallel (final thickness)
    hinge_x=-125.0, hinge_y=70.0,        # pin axis X, hinge pair at +/-Y
    pin_d=8.4,                           # M8 pin
    grip_reach=45.0,                     # grip axis beyond the top plank's end
    grip_height=48.0,                    # grip axis above the top plank's top face
    grip_len=120.0,                      # between the legs (95th-pct hand + margin)
    grip_d=(35.0, 32.0),                 # barrel: middle, ends
)
BX0, BX1, BW, BT = P["base"]
LL, LW, LT = P["lid"]
LZ0 = P["gap"]
LZ1 = LZ0 + LT                     # lid top (21)
HX, HZ = P["hinge_x"], LZ1         # pin level with the lid top -> parallel at the set gap
GX = LL / 2 + P["grip_reach"]      # grip axis X (155)
GZ = LZ1 + P["grip_height"]        # grip axis Z (69)
LEG_Y = P["grip_len"] / 2 + 0.5    # inner face of each leg
holes = {"base": [], "lid": []}


# ------------------------------------------------------------------ helpers
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def xz(build, y0, y1):
    return build(cq.Workplane("XZ")).extrude(y1 - y0).translate((0, y1, 0))


def yz(build, x0, x1):
    return build(cq.Workplane("YZ")).extrude(x1 - x0).translate((x0, 0, 0))


def cyl(p, d, r, h):
    return cq.Workplane().add(cq.Solid.makeCylinder(r, h, cq.Vector(*p), cq.Vector(*d)))


def ycyl(x, z, r, y0, y1):
    return cyl((x, y0, z), (0, 1, 0), r, y1 - y0)


def zcyl(x, y, r, z0, z1):
    return cyl((x, y, z0), (0, 0, 1), r, z1 - z0)


def hexpocket(x, y, z0, z1, af=10.0):          # M6 nut, open on one face
    return cq.Workplane().polygon(6, af / cos(radians(30))).extrude(z1 - z0).translate((x, y, z0))


# ------------------------------------------------------------------ wood
def base_board():
    b = box(BX0, BX1, -BW, BW, -BT, 0).edges("|Z or >Z").fillet(3)
    for sy in (1, -1):
        for x, dy in ((-143.5, -13.5), (-143.5, 13.5)):
            y = sy * P["hinge_y"] + dy
            b = b.cut(zcyl(x, y, 3.25, -BT - 1, 1)).cut(zcyl(x, y, 6.5, -BT - 1, -BT + 6.5))
            holes["base"].append((x, y, 6.5, "M6 bolt up from below, Ø13x6 counterbore underneath"))
    return b


def lid_board():
    return box(-LL / 2, LL / 2, -LW / 2, LW / 2, LZ0, LZ1).edges("|Z or >Z").fillet(3)


# ------------------------------------------------------------------ hinge
def hinge_clevis(y0):
    """Base half: two ears (double shear) + foot + open-stop bar.
    YZ profile extruded along X; prints standing on its rear (-X) face."""
    x0, x1 = HX - 24, HX + 13                    # rear face .. front face (lid starts at -110)
    ear_h = HZ + 13
    prof = lambda w: (w.moveTo(y0 - 19.5, 0).lineTo(y0 + 19.5, 0).lineTo(y0 + 19.5, ear_h)
                      .lineTo(y0 + 7.5, ear_h).lineTo(y0 + 7.5, 6).lineTo(y0 - 7.5, 6)
                      .lineTo(y0 - 7.5, ear_h).lineTo(y0 - 19.5, ear_h).close())
    part = yz(prof, x0, x1)
    part = part.edges("|Y and >Z").fillet(9)
    # open-stop bar across the ears, behind and above the pin (lid rests on it at ~105 deg)
    part = part.union(box(x0, HX - 12, y0 - 19.5, y0 + 19.5, HZ + 4, ear_h))
    part = part.cut(ycyl(HX, HZ, P["pin_d"] / 2, y0 - 21, y0 + 21))
    for dy in (-13.5, 13.5):                                         # M6 nuts, bolts come up from below
        part = part.cut(zcyl(-143.5, y0 + dy, 3.25, -1, ear_h + 1))
        part = part.cut(hexpocket(-143.5, y0 + dy, ear_h - 6, ear_h + 1))
    return part


def hinge_tongue(y0):
    """Lid half: plate on the lid top + tongue + knuckle. XZ profile, prints flat."""
    z0, z1 = LZ1, LZ1 + 6
    prof = lambda w: (w.moveTo(-58, z0).lineTo(-58, z1).lineTo(HX, z1)
                      .threePointArc((HX - 11, HZ), (HX, HZ - 11)).lineTo(-112, HZ - 11)
                      .lineTo(-112, z0).close())
    part = xz(prof, y0 - 7, y0 + 7).edges("|Y").fillet(1)
    part = part.cut(ycyl(HX, HZ, P["pin_d"] / 2, y0 - 8, y0 + 8))
    for x in (-98, -70):
        part = part.cut(zcyl(x, y0, 3.25, z0 - 1, z1 + 1))
        holes["lid"].append((x, y0, 8.0, "M6 threaded insert for wood, 13 mm deep (do NOT drill through)"))
    return part


# ------------------------------------------------------------------ handle
def handle_leg(y_in, y_out):
    """Curved leg: foot on the lid top, sweeping up and forward to the grip boss.
    XZ profile, prints flat (layers follow the bending load; grip hole prints round)."""
    fx0, fx1 = 52.0, LL / 2 - 2               # foot on the lid
    prof = lambda w: (w.moveTo(fx0, LZ1).lineTo(fx1 + 2, LZ1)
                      .spline([(GX - 18, GZ - 22), (GX + 6, GZ - 14)], includeCurrent=True)
                      .threePointArc((GX + 14, GZ + 2), (GX + 2, GZ + 14))
                      .spline([(GX - 30, GZ + 8), (fx0 + 28, LZ1 + 14)], includeCurrent=True)
                      .lineTo(fx0, LZ1 + 8).close())
    part = xz(prof, y_in, y_out).edges("|Y").fillet(2)
    part = part.cut(ycyl(GX, GZ, 5.3, y_in - 1, y_out + 1))                    # M10 rod
    for x in (fx0 + 10, fx1 - 10):
        part = part.cut(zcyl(x, (y_in + y_out) / 2, 3.25, LZ1 - 1, LZ1 + 40))
        part = part.cut(zcyl(x, (y_in + y_out) / 2, 5.6, LZ1 + 8, LZ1 + 40))   # counterbore for head
        holes["lid"].append((x, (y_in + y_out) / 2, 8.0, "M6 threaded insert for wood, 13 mm deep"))
    return part


def grip_sleeve():
    """Free-spinning barrel grip, Ø35 middle / Ø32 ends. Prints standing."""
    n = P["grip_len"] - 1.0
    dm, de = P["grip_d"]
    prof = [(de / 2, 0), (dm / 2, n * 0.3), (dm / 2, n * 0.7), (de / 2, n)]
    wp = (cq.Workplane("XZ").moveTo(5.4, 0).lineTo(*prof[0]).spline(prof[1:], includeCurrent=True)
          .lineTo(5.4, n).close().revolve(360, (0, 0, 0), (0, 1, 0)))
    return wp.rotate((0, 0, 0), (1, 0, 0), -90).translate((GX, -n / 2, GZ))


def grip_rod():
    """M10 threaded rod + dome nuts (visual)."""
    y = LEG_Y + 14 + 3
    rod = ycyl(GX, GZ, 5, -y, y)
    for s in (1, -1):
        rod = rod.union(cq.Workplane().add(cq.Solid.makeSphere(9, cq.Vector(GX, s * y, GZ))))
    return rod


def pins():
    p = cq.Workplane()
    for s in (1, -1):
        y0 = s * P["hinge_y"]
        p = p.union(ycyl(HX, HZ, 4, y0 - 24, y0 + 24))
    return p


# ------------------------------------------------------------------ assembly
WOOD1, WOOD2, PLA, DARK, STEEL, GRIP = ((0.80, 0.62, 0.42), (0.86, 0.69, 0.48), (0.30, 0.33, 0.38),
                                        (0.14, 0.15, 0.17), (0.70, 0.72, 0.76), (0.85, 0.35, 0.15))


def build():
    y0 = P["hinge_y"]
    parts = {
        "base_board": (base_board(), WOOD1),
        "lid_board": (lid_board(), WOOD2),
        "hinge_clevis_R": (hinge_clevis(y0), PLA),
        "hinge_clevis_L": (hinge_clevis(y0).mirror("XZ"), PLA),
        "hinge_tongue_R": (hinge_tongue(y0), PLA),
        "hinge_tongue_L": (hinge_tongue(y0).mirror("XZ"), PLA),
        "handle_leg_R": (handle_leg(LEG_Y, LEG_Y + 14), DARK),
        "handle_leg_L": (handle_leg(LEG_Y, LEG_Y + 14).mirror("XZ"), DARK),
        "grip_sleeve": (grip_sleeve(), GRIP),
        "grip_rod": (grip_rod(), STEEL),
        "hinge_pins": (pins(), STEEL),
    }
    for b in holes:
        h = list(dict.fromkeys(holes[b]))
        holes[b] = h + [(x, -y, d, n) for (x, y, d, n) in h if y > 0 and b == "lid" and (x, -y, d, n) not in h]
    return parts


MOVING = ("lid_board", "hinge_tongue", "handle_leg", "grip_")


def pose(parts, open_deg=0.0):
    out = {}
    for n, (wp, c) in parts.items():
        s = wp.val()
        if n.startswith(MOVING) and open_deg:
            s = s.rotate(cq.Vector(HX, 0, HZ), cq.Vector(HX, 1, HZ), -open_deg)
        out[n] = (s, c)
    return out


IGNORE = {frozenset(("hinge_pins", n)) for n in
          ("hinge_clevis_R", "hinge_clevis_L", "hinge_tongue_R", "hinge_tongue_L")}
IGNORE |= {frozenset(("grip_rod", n)) for n in ("handle_leg_R", "handle_leg_L", "grip_sleeve")}


def clashes(parts, a):
    shp = pose(parts, a)
    n = list(shp)
    bad = []
    for i in range(len(n)):
        for j in range(i + 1, len(n)):
            if frozenset((n[i], n[j])) in IGNORE:
                continue
            v = shp[n[i]][0].intersect(shp[n[j]][0]).Volume()
            if v > 1.0:
                bad.append(f"{n[i]}/{n[j]}={v:.0f}")
    return bad


PRINTED = ["hinge_clevis_R", "hinge_tongue_R", "handle_leg_R", "grip_sleeve"]

if __name__ == "__main__":
    out = Path(__file__).parent / "out"
    (out / "parts").mkdir(parents=True, exist_ok=True)
    parts = build()

    free = [a for a in range(0, 101, 10) if clashes(parts, a)]
    print("interference 0-100 deg:", free or "none")
    stop = next(a for a in range(95, 140) if clashes(parts, a))
    print(f"lid rests on the stop bar at ~{stop} deg open")

    asm = cq.Assembly(name="clamshell_press")
    vol = 0
    for n, (wp, c) in parts.items():
        asm.add(wp, name=n, color=cq.Color(*c))
        if n in PRINTED:
            q = 1 if n == "grip_sleeve" else 2
            v = wp.val().Volume() / 1000 * q
            vol += v
            name = n.replace("_R", "")
            cq.exporters.export(wp, str(out / "parts" / f"{name}.step"))
            cq.exporters.export(wp, str(out / "parts" / f"{name}.stl"), tolerance=0.05, angularTolerance=0.2)
            print(f"  {name:13s} x{q} valid={wp.val().isValid()}  {v:5.1f} cm3")
    print(f"  printed total {vol:.0f} cm3")
    asm.export(str(out / "press_assembly.step"))

    for b, (x0, x1, w) in (("base", (BX0, BX1, 2 * BW)), ("lid", (-LL / 2, LL / 2, LW))):
        wp = cq.Workplane("XY").center((x0 + x1) / 2, 0).rect(x1 - x0, w).center(-(x0 + x1) / 2, 0)
        for (x, y, d, _) in holes[b]:
            wp = wp.moveTo(x, y).circle(d / 2)
        cq.exporters.export(wp, str(out / f"{b}_drill.dxf"))

    ma = (GX - HX) / (0 - HX)
    print(f"grip {GX - HX:.0f} mm from hinge, dough centre {-HX:.0f} mm -> MA {ma:.2f}"
          f"  (300 N push -> {300 * ma:.0f} N on dough, hinge pull {300 * (ma - 1):.0f} N)")
    print(f"finger clearance under grip (closed): {GZ - P['grip_d'][0] / 2:.0f} mm; "
          f"grip inside base footprint by {BX1 - GX:.0f} mm")
