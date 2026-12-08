"""
Two-board press v2 — print-friendly hinge + side-lever ("paper-cutter") handle.

Only TWO pieces of wood (base + lid). Everything else prints with NO supports,
plus off-the-shelf hardware (608 bearing, bolts, tee-nuts).

Units: mm.  Axes: +X toward the user (front), +Y user's right, +Z up.  Base top = Z0.
Run:   python press.py   -> STEP / STL / DXF in ./out + force table
"""
from math import sin, cos, radians, degrees, atan2, hypot
from pathlib import Path
import cadquery as cq

# ------------------------------------------------------------------ parameters
P = dict(
    base=(280, 300, 19),     # X x Y x T (3/4" hardwood)
    lid=(200, 200, 19),
    gap=2.0,                 # final tortilla thickness
    hinge_x=-112.0, hinge_y=70.0,
    pivot=(-115.0, 62.0),    # lever pivot (Y, Z), axis along X
    lever_x=92.0,            # lever mid-plane X (over the lid's front edge)
    lever_t=18.0, lever_h=26.0,
    roller_y=-75.0,          # 608 bearing on the lid, 40 mm from the pivot
    roller_r=11.0,
    tang_deg=12.0,           # grip rises 12 deg for knuckle clearance + neutral wrist
)
LID_TOP = P["gap"] + P["lid"][2]          # 21
HX, HZ = P["hinge_x"], LID_TOP            # rear hinge axis (Y)
PY, PZ = P["pivot"]
LX = P["lever_x"]
RZ = PZ - P["lever_h"] / 2 - P["roller_r"]   # roller centre Z when pressed (38)
T = radians(P["tang_deg"])
TANG0 = (95.0, PZ)                        # tang start (Y, Z)
holes = {"base": [], "lid": []}


# ------------------------------------------------------------------ helpers
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def xz(build, y0, y1):            # profile in (X, Z), extruded over Y
    return build(cq.Workplane("XZ")).extrude(y1 - y0).translate((0, y1, 0))


def yz(build, x0, x1):            # profile in (Y, Z), extruded over X
    return build(cq.Workplane("YZ")).extrude(x1 - x0).translate((x0, 0, 0))


def cyl(p, d, r, h):
    return cq.Workplane().add(cq.Solid.makeCylinder(r, h, cq.Vector(*p), cq.Vector(*d)))


def vhole(x, y, z0, z1, dia, board=None, pilot=None, note=""):
    if board:
        holes[board].append((x, y, pilot or dia, note))
    return cyl((x, y, z0), (0, 0, 1), dia / 2, z1 - z0)


# ------------------------------------------------------------------ wood
def base_board():
    L, W, T_ = P["base"]
    return box(-L / 2, L / 2, -W / 2, W / 2, -T_, 0).edges("|Z or >Z").fillet(3)


def lid_board():
    L, W, T_ = P["lid"]
    return box(-L / 2, L / 2, -W / 2, W / 2, P["gap"], LID_TOP).edges("|Z or >Z").fillet(3)


# ------------------------------------------------------------------ rear hinge (prints on its side)
def hinge_base(y0):
    """L-profile: plate on base + ear for the M6 pin. Extruded 20 mm in Y."""
    prof = lambda w: (w.moveTo(-139, 0).lineTo(-103, 0).lineTo(-103, HZ)
                      .threePointArc((HX, HZ + 9), (HX - 9, HZ)).lineTo(HX - 9, 6)
                      .lineTo(-139, 6).close())
    part = xz(prof, y0 + 10.5, y0 + 30.5).edges("|Y").fillet(1)
    part = part.cut(cyl((HX, y0, HZ), (0, 1, 0), 3.2, 40))
    for y in (y0 + 15.5, y0 + 25.5):
        part = part.cut(vhole(-131, y, -1, 7, 4.5, "base", 3.0, "pilot 3 mm, #8 pan-head"))
    return part


def hinge_lid(y0):
    """Plate on lid + knuckle on the pin. Extruded 20 mm in Y."""
    prof = lambda w: (w.moveTo(-56, HZ).lineTo(-56, HZ + 6).lineTo(HX, HZ + 6)
                      .threePointArc((HX - 9, HZ), (HX, HZ - 9)).lineTo(-100, HZ - 9)
                      .lineTo(-100, HZ).close())
    part = xz(prof, y0 - 10, y0 + 10).edges("|Y").fillet(1)
    part = part.cut(cyl((HX, y0 - 11, HZ), (0, 1, 0), 3.2, 22))
    for x in (-90, -66):
        part = part.cut(vhole(x, y0, HZ - 1, HZ + 7, 4.5, "lid", 3.0, "pilot 3 mm, #8 pan-head"))
    return part


# ------------------------------------------------------------------ lever side
def clevis():
    """Foot + two cheeks; prints upright (foot on bed), pin hole bridges."""
    gi = P["lever_t"] / 2 + 0.5
    foot = box(LX - 30, LX + 30, -132, -101, 0, 6)
    cheek = lambda w: (w.moveTo(-129, 0).lineTo(-101, 0).lineTo(-101, PZ)
                       .threePointArc((PY, PZ + 14), (-129, PZ)).close())
    part = foot.union(yz(cheek, LX + gi, LX + gi + 7)).union(yz(cheek, LX - gi - 7, LX - gi))
    part = part.cut(cyl((LX - 30, PY, PZ), (1, 0, 0), 4.2, 60))
    for x in (LX - 24, LX + 24):
        part = part.cut(vhole(x, -116, -1, 7, 6.5, "base", 8.0, "8 mm for M6 tee-nut (from below)"))
    return part


def roller_bracket():
    """Base plate + two cheeks carrying the 608 bearing axle; prints upright."""
    plate = box(LX - 12, LX + 8, P["roller_y"] - 22, P["roller_y"] + 22, LID_TOP, LID_TOP + 5)
    cheek = lambda w: (w.moveTo(P["roller_y"] - 8, LID_TOP).lineTo(P["roller_y"] + 8, LID_TOP)
                       .lineTo(P["roller_y"] + 8, RZ).threePointArc((P["roller_y"], RZ + 8),
                                                                    (P["roller_y"] - 8, RZ)).close())
    part = plate.union(yz(cheek, LX - 8, LX - 4)).union(yz(cheek, LX + 4, LX + 8))
    part = part.cut(cyl((LX - 9, P["roller_y"], RZ), (1, 0, 0), 4.2, 18))
    for y in (P["roller_y"] - 16, P["roller_y"] + 16):
        part = part.cut(vhole(LX - 2, y, LID_TOP - 1, LID_TOP + 6, 4.5, "lid", 3.0, "pilot 3 mm, #8 pan-head"))
    return part


def bearing():
    r = cq.Workplane("YZ").circle(P["roller_r"]).circle(4).extrude(7).translate((LX - 3.5, P["roller_y"], RZ))
    return r


def tang_pt(s, off=0.0):
    """Point along the rising grip tang at distance s, offset perpendicular."""
    return (TANG0[0] + s * cos(T) - off * sin(T), TANG0[1] + s * sin(T) + off * cos(T))


def lever():
    """Flat 2.5D profile (prints on its side): pivot boss, straight bar, rising tang."""
    h = P["lever_h"] / 2
    x0, x1 = LX - P["lever_t"] / 2, LX + P["lever_t"] / 2
    bar = yz(lambda w: w.center((PY + 100) / 2, PZ).rect(100 - PY, 2 * h), x0, x1)
    boss = yz(lambda w: w.center(PY, PZ).circle(14), x0, x1)
    c = tang_pt(47.5)                                                   # tang s = -20 .. 115
    tang = yz(lambda w: w.center(*c).transformed(rotate=(0, 0, P["tang_deg"])).rect(135, 18), x0, x1)
    part = bar.edges("|X").fillet(4).union(boss).union(tang.edges("|X").fillet(3))
    # lightening slots on the neutral axis (-6 % stiffness, -38 % bar mass)
    for (a, b) in [(-58, -14), (12, 80)]:   # solid where the bearing rolls (-115..-60)
        part = part.cut(yz(lambda w: w.center((a + b) / 2, PZ).slot2D(b - a, 10), x0 - 1, x1 + 1))
    part = part.cut(cyl((x0 - 1, PY, PZ), (1, 0, 0), 5.0, 20))           # 8x10 flanged bushing
    gy, gz = tang_pt(108)
    part = part.cut(cyl((x0 - 1, gy, gz), (1, 0, 0), 2.2, 20))           # M4 grip retainer
    return part


def grip():
    """Barrel grip sleeve, 34 mm max dia x 115 mm, closed end; prints vertical, cap down."""
    prof = [(16.5, 0), (17.5, 30), (17.5, 75), (16.0, 106), (19.5, 112), (19.5, 115)]
    wp = (cq.Workplane("XZ").moveTo(0, 0).lineTo(*prof[0]).spline(prof[1:5], includeCurrent=True)
          .lineTo(*prof[5]).lineTo(0, 115).close().revolve(360, (0, 0, 0), (0, 1, 0)))
    wp = wp.cut(box(-9.3, 9.3, -9.3, 9.3, -1, 112))                     # square bore for tang
    wp = wp.cut(cyl((-25, 0, 98), (1, 0, 0), 2.2, 50))                  # M4 cross hole
    # place along the tang: local +Z -> tang direction, starting 10 mm up the tang
    sy, sz = tang_pt(10)
    return wp.rotate((0, 0, 0), (1, 0, 0), -(90 - P["tang_deg"])).translate((LX, sy, sz))


# ------------------------------------------------------------------ assembly
STEEL, PLA, DARK = (0.62, 0.64, 0.68), (0.30, 0.33, 0.38), (0.12, 0.13, 0.15)


def build():
    y0 = P["hinge_y"]
    return {
        "base_board": (base_board(), (0.80, 0.62, 0.42)),
        "lid_board": (lid_board(), (0.86, 0.69, 0.48)),
        "hinge_base_L": (hinge_base(y0), PLA),
        "hinge_base_R": (hinge_base(y0).mirror("XZ"), PLA),
        "hinge_lid_L": (hinge_lid(y0), PLA),
        "hinge_lid_R": (hinge_lid(y0).mirror("XZ"), PLA),
        "clevis": (clevis(), PLA),
        "roller_bracket": (roller_bracket(), PLA),
        "bearing_608": (bearing(), STEEL),
        "lever": (lever(), DARK),
        "grip": (grip(), (0.85, 0.35, 0.15)),
    }


LID_MOVING = {"lid_board", "hinge_lid_L", "hinge_lid_R", "roller_bracket", "bearing_608"}
LEVER_MOVING = {"lever", "grip"}


def pose(parts, lid_deg=0.0, lever_deg=0.0):
    out = {}
    for n, (wp, c) in parts.items():
        s = wp.val()
        if n in LID_MOVING and lid_deg:
            s = s.rotate(cq.Vector(HX, 0, HZ), cq.Vector(HX, 1, HZ), -lid_deg)
        if n in LEVER_MOVING and lever_deg:
            s = s.rotate(cq.Vector(0, PY, PZ), cq.Vector(1, PY, PZ), lever_deg)
        out[n] = (s, c)
    return out


def clashes(parts, **kw):
    shp = pose(parts, **kw)
    n = list(shp)
    bad = []
    for i in range(len(n)):
        for j in range(i + 1, len(n)):
            v = shp[n[i]][0].intersect(shp[n[j]][0]).Volume()
            if v > 1.0:
                bad.append(f"{n[i]}/{n[j]}={v:.0f}")
    return bad


# ------------------------------------------------------------------ force analysis
def force_table():
    """Virtual work: MA = hand travel / dough travel, hand pushing perpendicular to the lever."""
    a = P["roller_y"] - PY                       # 40
    hr = P["lever_h"] / 2 + P["roller_r"]
    gy, gz = tang_pt(67.5)
    L = hypot(gy - PY, gz - PZ)                  # pivot -> grip centre
    d = LX - HX                                  # hinge -> roller (X)
    c = 0 - HX                                   # hinge -> dough centre
    rows = []
    for deg in (40, 30, 20, 10, 5, 0):
        th = radians(deg)
        rise = (a * sin(th) - hr) / cos(th) + hr          # roller rise vs pressed
        thick = P["gap"] + rise * c / d
        dz = (a - hr * sin(th)) / cos(th) ** 2            # roller dz / dθ
        ma = L / dz * d / c
        rows.append((deg, thick, ma, 1000 / ma))
    return L, rows


DOC_PARTS = ["hinge_base_L", "hinge_lid_L", "clevis", "roller_bracket", "lever", "grip"]

if __name__ == "__main__":
    out = Path(__file__).parent / "out"
    (out / "parts").mkdir(parents=True, exist_ok=True)
    for f in (out / "parts").glob("*"):
        f.unlink()
    parts = build()

    print("pressed:", clashes(parts) or "no interference")
    print("lever sweep (lid closed):",
          [a for a in range(0, 191, 15) if clashes(parts, lever_deg=a)] or "clear 0-190 deg")
    print("lid sweep (lever parked on table, 186):",
          [a for a in range(0, 121, 15) if clashes(parts, lid_deg=a, lever_deg=186)] or "clear 0-120 deg")

    asm = cq.Assembly(name="two_board_press_v2")
    printed = 0.0
    for n, (wp, c) in parts.items():
        asm.add(wp, name=n, color=cq.Color(*c))
        if n in DOC_PARTS:
            v = wp.val().Volume() / 1000 * (2 if "hinge" in n else 1)
            printed += v
            name = n.replace("_L", "")
            cq.exporters.export(wp, str(out / "parts" / f"{name}.step"))
            cq.exporters.export(wp, str(out / "parts" / f"{name}.stl"), tolerance=0.05, angularTolerance=0.2)
            print(f"  {name:15s} valid={wp.val().isValid()}  {v:5.1f} cm3")
    print(f"  printed total {printed:.0f} cm3 (~{printed * 1.27:.0f} g PETG solid)")
    asm.export(str(out / "press_assembly.step"))

    for b, size in (("base", P["base"][:2]), ("lid", P["lid"][:2])):
        wp = cq.Workplane("XY").rect(*size)
        for (x, y, dia, _) in dict.fromkeys(holes[b]):
            wp = wp.moveTo(x, y).circle(dia / 2)
        cq.exporters.export(wp, str(out / f"{b}_board_drill.dxf"))

    L, rows = force_table()
    print(f"grip arm L = {L:.0f} mm")
    print(" lever deg | dough mm | total MA | hand N for 1 kN")
    for deg, t, ma, f in rows:
        print(f"   {deg:5.0f}   |  {t:5.1f}   |  {ma:5.1f}   |   {f:5.0f}")
