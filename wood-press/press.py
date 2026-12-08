"""
Two-board press v3 — vertical parallel press with a pull-down toggle (juicer-style).

Only TWO pieces of wood (base + upper platen). The platen slides straight down
on two Ø12 steel guide rods (LM12UU linear bearings). A U-handle drives a crank
on each side; links in TENSION pull the platen down. Near the bottom the crank
and link line up (toggle), so leverage climbs steeply exactly where the dough
resists most. The rods only guide — all press load goes through short brackets
bolted to the base with tee-nuts.

Units: mm.  +X toward the user, +Y user's right, +Z up.  Base top = Z0.
Run:  python press.py   -> STEP / STL / DXF in ./out + checks + force table
"""
from math import sin, cos, asin, radians, degrees, sqrt, hypot
from pathlib import Path
import cadquery as cq

# ------------------------------------------------------------------ parameters
P = dict(
    base_x=(-135.0, 215.0), base_y=180.0, base_t=19.0,   # base extends under the grip
    plate=(200.0, 200.0, 19.0), gap=2.0,                 # final tortilla thickness
    rod_y=116.0, rod_d=12.0, rod_top=251.0,              # 12 x 270 mm shafts
    r=55.0, l=110.0,                                     # crank radius, link length
    A_z=72.0,                                            # crank pivot height
    L=205.0, rise=15.0,                                  # handle length, grip rise (deg)
)
r, l, AZ, L = P["r"], P["l"], P["A_z"], P["L"]
YR = P["rod_y"]
PT = P["gap"] + P["plate"][2]                    # platen top when closed (21)
CZ = AZ + l - r                                  # link top pin, closed (127)
# Y planes (+Y side; -Y is mirrored)
Y_LINK = (134.5, 142.5)
Y_ARM = (143.0, 153.0)
Y_CHEEK = (153.5, 165.5)
holes = {"base": [], "plate": []}


# ------------------------------------------------------------------ helpers
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def xz(build, y0, y1):            # profile in (X, Z) extruded over Y
    return build(cq.Workplane("XZ")).extrude(y1 - y0).translate((0, y1, 0))


def yz(build, x0, x1):            # profile in (Y, Z) extruded over X
    return build(cq.Workplane("YZ")).extrude(x1 - x0).translate((x0, 0, 0))


def cyl(p, d, rad, h):
    return cq.Workplane().add(cq.Solid.makeCylinder(rad, h, cq.Vector(*p), cq.Vector(*d)))


def ycyl(x, z, rad, y0, y1):
    return cyl((x, y0, z), (0, 1, 0), rad, y1 - y0)


def zcyl(x, y, rad, z0, z1):
    return cyl((x, y, z0), (0, 0, 1), rad, z1 - z0)


def nut_pocket_y(x, z, y0, y1):    # M8 hex pocket (13 AF) as a Y-extruded hexagon
    return xz(lambda w: w.center(x, z).polygon(6, 15.0), y0, y1)


def csk_y(x, z, y_face, inward):   # M8 flat-head countersink from a face along Y
    d = 1 if inward else -1
    return cq.Workplane().add(cq.Solid.makeCone(8.2, 4.2, 4.6, cq.Vector(x, y_face - d * 0.01 * 0, z),
                                                cq.Vector(0, d, 0)))


def s_of(th):
    """Distance pivot A -> link pin C for crank angle th (rad), 0 = toggle (closed)."""
    return -r * cos(th) + sqrt(l * l - (r * sin(th)) ** 2)


def lift_of(th):
    return s_of(th) - (l - r)


def ds_of(th):
    return r * sin(th) * (1 - r * cos(th) / sqrt(l * l - (r * sin(th)) ** 2))


def sector(a0, a1, r0, r1, cx, cz, n=12):
    """2D annular-sector polygon (degrees) in a local (x, z) frame."""
    pts = [(cx + r1 * cos(radians(a0 + (a1 - a0) * i / n)), cz + r1 * sin(radians(a0 + (a1 - a0) * i / n)))
           for i in range(n + 1)]
    pts += [(cx + r0 * cos(radians(a1 - (a1 - a0) * i / n)), cz + r0 * sin(radians(a1 - (a1 - a0) * i / n)))
            for i in range(n + 1)]
    return pts


# ------------------------------------------------------------------ wood
def base_board():
    (x0, x1), w, t = P["base_x"], P["base_y"], P["base_t"]
    b = box(x0, x1, -w, w, -t, 0).edges("|Z or >Z").fillet(3)
    for sy in (1, -1):
        b = b.cut(zcyl(0, sy * YR, 6.0, -t - 1, 1))                  # rod socket
        b = b.cut(zcyl(0, sy * YR, 12.5, -t - 1, -t + 5))           # washer counterbore below
        holes["base"].append((0, sy * YR, 12.0, "Ø12 rod hole + Ø25x5 counterbore underneath"))
        for x in (-30, 30):
            holes["base"].append((x, sy * 170, 8.0, "Ø8 for M6 tee-nut (from below)"))
        for x, y in ((-11, 105), (11, 105), (-11, 127), (11, 127)):
            holes["base"].append((x, sy * y, 3.0, "pilot 3 mm, rod collar screw"))
    return b


def platen():
    w, d, t = P["plate"]
    return box(-w / 2, w / 2, -d / 2, d / 2, P["gap"], PT).edges("|Z or >Z").fillet(3)


# ------------------------------------------------------------------ printed parts (+Y side)
def carriage():
    """Bearing tube (2x LM12UU) + flange screwed to the platen + ear for the link pin.
    Prints standing, flange down."""
    tube = zcyl(0, YR, 15.5, 22, 137)
    flange = box(-25, 25, 78, 112, PT, PT + 6).edges("|Z").fillet(4)
    ear = box(-11, 11, 118, 134, PT, 137).edges("|Z").fillet(2)          # full-height rib: no overhang
    part = tube.union(flange).union(ear)
    part = part.cut(zcyl(0, YR, 10.6, 21, 116))                     # LM12UU x2 (press fit)
    part = part.cut(zcyl(0, YR, 6.5, 115, 140))                     # rod clearance
    part = part.cut(ycyl(0, CZ, 4.2, 123, 135))                     # link pin
    part = part.cut(nut_pocket_y(0, CZ, 124.5, 131).union(box(0, 12, 124.5, 131, CZ - 6.6, CZ + 6.6)))
    for x in (-16, 16):
        part = part.cut(zcyl(x, 88, 2.25, PT - 1, PT + 7))
        holes["plate"].append((x, 88, 3.0, "pilot 3 mm, #8 pan-head"))
        holes["plate"].append((x, -88, 3.0, "pilot 3 mm, #8 pan-head"))
    return part


def link():
    """Tension link, C (top) to B (bottom), flat profile; flush countersunk pins."""
    y0, y1 = Y_LINK
    zb = CZ - l
    part = xz(lambda w: w.center(0, (CZ + zb) / 2).rect(16, l), y0, y1)
    part = part.union(ycyl(0, CZ, 10, y0, y1)).union(ycyl(0, zb, 10, y0, y1))
    for z in (CZ, zb):
        part = part.cut(ycyl(0, z, 4.2, y0 - 1, y1 + 1))
    part = part.cut(cq.Workplane().add(cq.Solid.makeCone(8.2, 4.2, 4.0, cq.Vector(0, y1, CZ), cq.Vector(0, -1, 0))))
    part = part.cut(cq.Workplane().add(cq.Solid.makeCone(8.2, 4.2, 4.0, cq.Vector(0, y0, zb), cq.Vector(0, 1, 0))))
    return part


def arm():
    """Bell-crank handle arm: pivot hub, crank lobe to B, stop tooth, rising lever to the grip bar."""
    y0, y1 = Y_ARM
    a = radians(P["rise"])
    gx, gz = L * cos(a), AZ + L * sin(a)
    hub = ycyl(0, AZ, 15, y0, y1)
    lobe = xz(lambda w: w.center(0, AZ - r / 2).rect(22, r), y0, y1).union(ycyl(0, AZ - r, 11, y0, y1))
    beam = xz(lambda w: w.center(gx / 2, (AZ + gz) / 2).transformed(rotate=(0, 0, P["rise"])).rect(L, 26),
              y0, y1).union(ycyl(gx, gz, 14, y0, y1))
    tooth = xz(lambda w: w.polyline(sector(203, 221, 10, 34, 0, AZ)).close(), y0, y1)
    part = hub.union(lobe).union(beam).union(tooth)
    part = part.cut(ycyl(0, AZ, 4.2, y0 - 1, y1 + 1))                       # M8 thread of shoulder bolt
    part = part.cut(nut_pocket_y(0, AZ, y0 - 1, y0 + 6.5))                   # nut flush on inner face
    part = part.cut(ycyl(0, AZ - r, 4.2, y0 - 1, y1 + 1))                   # B pin
    part = part.cut(nut_pocket_y(0, AZ - r, y1 - 6.5, y1 + 1))              # nut flush on outer face
    part = part.cut(ycyl(gx, gz, 6.1, y0 - 1, y1 + 1))                      # Ø12 grip bar
    # lightening window in the lever (2.5D, prints fine)
    part = part.cut(xz(lambda w: w.center(gx * 0.55, AZ + gz * 0 + (gz - AZ) * 0.55)
                       .transformed(rotate=(0, 0, P["rise"])).slot2D(90, 10), y0 - 1, y1 + 1))
    return part


def bracket():
    """Pivot cheek + foot (2x M6 tee-nuts) + stop nub. Prints standing on its -X end."""
    y0, y1 = Y_CHEEK
    tower = box(-40, 16, y0, y1, 0, AZ + 16).edges("|Y and >Z").fillet(8)  # carries the stop nub
    foot = box(-40, 40, y0, 178, 0, 8).edges("|Z").fillet(5)
    nub = xz(lambda w: w.polyline(sector(186, 200, 25, 36, 0, AZ)).close(), Y_ARM[0] + 1, y0 + 4)
    part = tower.union(foot).union(nub)
    part = part.cut(ycyl(0, AZ, 5.1, y0 - 1, y1 + 1))                        # Ø10 shoulder
    for x in (-30, 30):
        part = part.cut(zcyl(x, 170, 3.25, -1, 9))
    return part


def rod_collar():
    """Squareness collar for the guide rod (rod is bolted from under the base)."""
    c = zcyl(0, YR, 9.5, 0, 20).union(box(-16, 16, YR - 15, YR + 15, 0, 5).edges("|Z").fillet(5))
    c = c.cut(zcyl(0, YR, 6.1, -1, 21))
    for x, y in ((-11, 105), (11, 105), (-11, 127), (11, 127)):
        c = c.cut(zcyl(x, y, 2.25, -1, 6))
    return c


def grip_sleeve(y0, y1):
    """Free-spinning barrel grip on the Ø12 bar; prints standing."""
    n = y1 - y0
    prof = [(16.0, 0), (17.5, n * 0.25), (17.5, n * 0.75), (16.0, n)]
    wp = (cq.Workplane("XZ").moveTo(6.3, 0).lineTo(*prof[0]).spline(prof[1:], includeCurrent=True)
          .lineTo(6.3, n).close().revolve(360, (0, 0, 0), (0, 1, 0)))
    a = radians(P["rise"])
    return (wp.rotate((0, 0, 0), (1, 0, 0), -90)
            .translate((L * cos(a), y0, AZ + L * sin(a))))


# ------------------------------------------------------------------ hardware (visual)
def rod():
    return zcyl(0, YR, 6, -P["base_t"], P["rod_top"])


def bearings():
    b = cq.Workplane()
    for z0 in (24, 85):
        b = b.union(zcyl(0, YR, 10.5, z0, z0 + 30).cut(zcyl(0, YR, 6, z0 - 1, z0 + 31)))
    return b


def grip_bar():
    a = radians(P["rise"])
    gx, gz = L * cos(a), AZ + L * sin(a)
    bar = ycyl(gx, gz, 6, -168, 168)
    for s in (1, -1):
        y = Y_ARM[1] if s > 0 else -Y_ARM[1] - 10
        bar = bar.union(ycyl(gx, gz, 11, y, y + 10))                         # shaft collars
    return bar


# ------------------------------------------------------------------ assembly
WOOD1, WOOD2 = (0.80, 0.62, 0.42), (0.86, 0.69, 0.48)
PLA, DARK, STEEL, ORANGE = (0.30, 0.33, 0.38), (0.12, 0.13, 0.15), (0.70, 0.72, 0.76), (0.85, 0.35, 0.15)


def build():
    parts = {"base_board": (base_board(), WOOD1), "platen": (platen(), WOOD2)}
    for side, m in (("R", False), ("L", True)):
        f = (lambda w: w.mirror("XZ")) if m else (lambda w: w)
        parts[f"rod_{side}"] = (f(rod()), STEEL)
        parts[f"rod_collar_{side}"] = (f(rod_collar()), PLA)
        parts[f"carriage_{side}"] = (f(carriage()), PLA)
        parts[f"bearings_{side}"] = (f(bearings()), STEEL)
        parts[f"link_{side}"] = (f(link()), DARK)
        parts[f"arm_{side}"] = (f(arm()), DARK)
        parts[f"bracket_{side}"] = (f(bracket()), PLA)
    parts["grip_bar"] = (grip_bar(), STEEL)
    parts["grip_R"] = (grip_sleeve(5, 135), ORANGE)
    parts["grip_L"] = (grip_sleeve(-135, -5), ORANGE)
    # de-duplicate drill lists
    for b in holes:
        holes[b] = list(dict.fromkeys(holes[b]))
    return parts


PLATEN_GRP = ("platen", "carriage_", "bearings_")
ARM_GRP = ("arm_", "grip")


def pose(parts, th_deg=0.0):
    """Mechanism pose for handle angle th (0 = closed/toggle, + = handle raised)."""
    th = radians(th_deg)
    lift = lift_of(th)
    psi = asin(r * sin(th) / l)
    out = {}
    for n, (wp, c) in parts.items():
        s = wp.val()
        if n.startswith(PLATEN_GRP):
            s = s.translate(cq.Vector(0, 0, lift))
        elif n.startswith(ARM_GRP):
            s = s.rotate(cq.Vector(0, 0, AZ), cq.Vector(0, 1, AZ), -th_deg)
        elif n.startswith("link_"):
            s = s.translate(cq.Vector(0, 0, lift)).rotate(
                cq.Vector(0, 0, CZ + lift), cq.Vector(0, 1, CZ + lift), -degrees(psi))
        out[n] = (s, c)
    return out


IGNORE = {("bearings_R", "carriage_R"), ("bearings_L", "carriage_L")}   # press-fit by design


def clashes(parts, th):
    shp = pose(parts, th)
    n = list(shp)
    bad = []
    for i in range(len(n)):
        for j in range(i + 1, len(n)):
            if (n[i], n[j]) in IGNORE or (n[j], n[i]) in IGNORE:
                continue
            a, b = shp[n[i]][0], shp[n[j]][0]
            if not a.BoundingBox().enlarge(0.1).intersect(b.BoundingBox()) if False else True:
                pass
            v = a.intersect(b).Volume()
            if v > 1.0:
                bad.append(f"{n[i]}/{n[j]}={v:.0f}")
    return bad


def force_table():
    rows = []
    for deg in (60, 45, 30, 20, 10, 5, 2):
        th = radians(deg)
        ma = L / ds_of(th)
        rows.append((deg, P["gap"] + lift_of(th), ma, 1000 / ma))
    return rows


PRINTED = ["carriage_R", "link_R", "arm_R", "bracket_R", "rod_collar_R", "grip_R"]

if __name__ == "__main__":
    out = Path(__file__).parent / "out"
    (out / "parts").mkdir(parents=True, exist_ok=True)
    parts = build()

    sweep = [-2.5, 0, 5, 10, 20, 30, 45, 60, 75, 90, 105, 120, 130, 140]  # stops engage at -3 and 141
    bad = {a: clashes(parts, a) for a in sweep}
    print("interference:", {a: b for a, b in bad.items() if b} or f"none at {sweep}")
    print(f"open rest 141 deg: platen lifts {lift_of(radians(141)):.0f} mm")

    asm = cq.Assembly(name="two_board_press_v3")
    vol = 0.0
    for n, (wp, c) in parts.items():
        asm.add(wp, name=n, color=cq.Color(*c))
        if n in PRINTED:
            qty = 2
            v = wp.val().Volume() / 1000 * qty
            vol += v
            name = n[:-2]
            cq.exporters.export(wp, str(out / "parts" / f"{name}.step"))
            cq.exporters.export(wp, str(out / "parts" / f"{name}.stl"), tolerance=0.05, angularTolerance=0.2)
            print(f"  {name:11s} x2 valid={wp.val().isValid()}  {v:5.1f} cm3")
    print(f"  printed total {vol:.0f} cm3")
    asm.export(str(out / "press_assembly.step"))

    for b, (x0, x1, y0, y1) in (("base", (*P["base_x"], -P["base_y"], P["base_y"])),
                                ("plate", (-100, 100, -100, 100))):
        wp = cq.Workplane("XY").center((x0 + x1) / 2, 0).rect(x1 - x0, y1 - y0).center(-(x0 + x1) / 2, 0)
        for (x, y, d, _) in holes[b]:
            wp = wp.moveTo(x, y).circle(d / 2)
        cq.exporters.export(wp, str(out / f"{b}_drill.dxf"))

    print(" handle deg | dough mm | MA    | hand N for 1 kN")
    for deg, t, ma, f in force_table():
        print(f"    {deg:5.0f}   |  {t:5.1f}   | {ma:5.1f} |  {f:5.0f}")
