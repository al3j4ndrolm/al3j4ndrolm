"""
Two-board press (tortilla-press style) — hinge system + lever handle.

Only TWO pieces of wood: base board + lid board. Everything else is
3D-printed (PETG / PA-CF) or machined aluminium, plus off-the-shelf hardware.

Units: mm.  Axes: +X front (handle side), +Y left, +Z up.  Base top = Z0.
Run:   python press.py   -> STEP / STL / DXF in ./out
"""
from pathlib import Path
import cadquery as cq

# ------------------------------------------------------------------ parameters
P = dict(
    base=(280, 220, 19),     # L x W x T  (3/4" hardwood)
    lid=(200, 200, 19),
    gap=2.0,                 # press gap at the hinge line (final tortilla thickness)
    hinge_x=-112.0,          # rear hinge pin X
    hinge_y=70.0,            # hinge pair at +/- Y
    pivot=(156.0, 49.0),     # lever pivot (X, Z)
    pad_x=60.0,              # contact point of lever cam on lid pad
    lever_w=20.0,
    screw=(4.5, 9.0),        # #8 / 4 mm wood screw: clearance, csk head dia
    m6=6.5, m8=8.4, bushing_od=10.0,
)
LID_TOP = P["gap"] + P["lid"][2]          # 21
HX, HZ = P["hinge_x"], LID_TOP            # hinge pin axis
PX, PZ = P["pivot"]
CAM_Z = LID_TOP + 12                      # pad crown / cam contact height (33)

holes = {"base": [], "lid": []}           # (x, y, dia, note) for drill templates


# ------------------------------------------------------------------ helpers
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def xz(build, y0, y1):
    """Extrude an XZ-plane profile (local x=X, local y=Z) to span Y in [y0, y1]."""
    return build(cq.Workplane("XZ")).extrude(y1 - y0).translate((0, y1, 0))


def ycyl(x, z, r, y0, y1):
    return cq.Workplane().add(cq.Solid.makeCylinder(r, y1 - y0, cq.Vector(x, y0, z), cq.Vector(0, 1, 0)))


def csk(x, y, z, board, depth=25):
    """Countersunk wood-screw hole going -Z from surface z; records pilot hole."""
    c, h = P["screw"]
    s = cq.Solid.makeCylinder(c / 2, depth + 1, cq.Vector(x, y, z + 1), cq.Vector(0, 0, -1))
    s = s.fuse(cq.Solid.makeCone(h / 2, c / 2, (h - c) / 2, cq.Vector(x, y, z), cq.Vector(0, 0, -1)))
    s = s.fuse(cq.Solid.makeCylinder(h / 2, 5, cq.Vector(x, y, z)))
    holes[board].append((x, y, 3.0, "pilot 3 mm for #8 screw"))
    return cq.Workplane().add(s)


def zhole(x, y, z0, z1, d):
    return cq.Workplane().add(cq.Solid.makeCylinder(d / 2, z1 - z0, cq.Vector(x, y, z0)))


# ------------------------------------------------------------------ wood
def base_board():
    L, W, T = P["base"]
    return box(-L / 2, L / 2, -W / 2, W / 2, -T, 0).edges("|Z or >Z").fillet(3)


def lid_board():
    L, W, T = P["lid"]
    return box(-L / 2, L / 2, -W / 2, W / 2, P["gap"], LID_TOP).edges("|Z or >Z").fillet(3)


# ------------------------------------------------------------------ hinge (rear)
def hinge_base_bracket(y0):
    """Plate screwed to base top, with an upright ear carrying the M6 hinge pin."""
    t = 5
    plate = box(-139, -104, y0 - 21, y0 + 14.5, 0, t).edges("|Z").fillet(4)
    ear = xz(lambda w: (w.moveTo(HX - 9, 0).lineTo(HX + 9, 0).lineTo(HX + 9, HZ)
                        .threePointArc((HX, HZ + 9), (HX - 9, HZ)).close()), y0 + 8.5, y0 + 14.5)
    part = plate.union(ear).cut(ycyl(HX, HZ, P["m6"] / 2, y0, y0 + 20))
    for (x, y) in [(-132, y0 - 15), (-112, y0 - 15), (-132, y0 + 4)]:
        part = part.cut(csk(x, y, t, "base"))
    return part


def hinge_lid_bracket(y0):
    """Plate screwed to lid top, tongue + knuckle on the M6 pin (beside the ear)."""
    z0, z1 = LID_TOP, LID_TOP + 5
    plate = box(-98, -55, y0 - 12, y0 + 8, z0, z1).edges("|Z").fillet(4)
    tongue = box(HX, -97, y0 - 8, y0 + 8, z0, z1)
    knuckle = ycyl(HX, HZ, 9, y0 - 8, y0 + 8)
    part = plate.union(tongue).union(knuckle).cut(ycyl(HX, HZ, P["m6"] / 2, y0 - 9, y0 + 9))
    for (x, y) in [(-88, y0 - 6), (-64, y0 - 6), (-76, y0 + 3)]:
        part = part.cut(csk(x, y, z1, "lid"))
    return part


def mirror_y(wp):
    return wp.mirror("XZ")


# ------------------------------------------------------------------ handle (front)
def front_bracket():
    """Clevis: top plate (2x M6 through-bolts) + front flange + two pivot ears."""
    L = P["base"][0] / 2                      # 140
    plate = box(104, L, -30, 30, 0, 6)
    flange = box(L, L + 6, -30, 30, -P["base"][2], 6)
    gi = P["lever_w"] / 2 + 0.5               # inner ear face
    ear_prof = lambda w: (w.moveTo(106, 0).lineTo(L, 0).lineTo(L, -P["base"][2]).lineTo(PX + 10, -P["base"][2])
                          .lineTo(PX + 14, PZ).threePointArc((PX, PZ + 14), (PX - 14, PZ))
                          .lineTo(106, 6).close())
    ears = xz(ear_prof, gi, gi + 7).union(xz(ear_prof, -gi - 7, -gi))
    part = plate.union(flange).union(ears).edges("|Z").fillet(1.5)
    part = part.cut(ycyl(PX, PZ, P["m8"] / 2, -40, 40))
    for y in (-24, 24):
        part = part.cut(zhole(124, y, -1, 7, P["m6"]))
        holes["base"].append((124, y, P["m6"], "M6 through-bolt"))
        # wood screw into the front edge of the base
        s = cq.Solid.makeCylinder(2.25, 32, cq.Vector(L + 7, y, -9), cq.Vector(-1, 0, 0))
        s = s.fuse(cq.Solid.makeCone(4.5, 2.25, 2.25, cq.Vector(L + 6, y, -9), cq.Vector(-1, 0, 0)))
        part = part.cut(cq.Workplane().add(s))
    return part


def pressure_pad():
    """Crowned wear pad screwed to the lid; the lever cam rolls on its crown."""
    x0, x1 = P["pad_x"] - 20, P["pad_x"] + 20
    blk = box(x0, x1, -22, 22, LID_TOP, CAM_Z)
    crown = ycyl(P["pad_x"], CAM_Z - 30, 30, -23, 23)
    pad = blk.intersect(crown).edges("|X").fillet(2)
    for x in (x0 + 6, x1 - 6):
        for y in (-15, 15):
            pad = pad.cut(zhole(x, y, LID_TOP - 1, CAM_Z + 1, P["screw"][0]))
            pad = pad.cut(zhole(x, y, LID_TOP + 4, CAM_Z + 1, 9.5))     # counterbore
            holes["lid"].append((x, y, 3.0, "pilot 3 mm for #8 screw"))
    return pad


def lever():
    """Class-2 lever: pivot at front, cam at pad, grip rising at the rear."""
    w = P["lever_w"] / 2
    bar = box(-105, PX, -w, w, CAM_Z + 2, CAM_Z + 30).edges("|X").fillet(5)
    boss = ycyl(PX, PZ, 16, -w, w)
    cam = ycyl(P["pad_x"], CAM_Z + 10, 10, -w, w)         # bottom of cam = CAM_Z
    # grip: lofted ellipses along a rising spline
    path = cq.Edge.makeSpline([cq.Vector(*p) for p in
                               [(-95, 0, PZ), (-140, 0, PZ + 8), (-185, 0, PZ + 32), (-215, 0, PZ + 48)]])
    wires = []
    for i in range(8):
        u = i / 7
        pos, tan = path.positionAt(u), path.tangentAt(u).normalized()
        up = cq.Vector(0, 0, 1)
        major = (up - tan * up.dot(tan)).normalized()
        r = 14 + 3 * u
        flat = 0.72 + 0.28 * u
        wires.append(cq.Wire.assembleEdges([cq.Edge.makeEllipse(r, r * flat, pos, tan, major)]))
    grip = cq.Workplane().add(cq.Solid.makeLoft(wires))
    knob = cq.Workplane().sphere(17).translate(path.positionAt(1))
    part = bar.union(boss).union(cam).union(grip).union(knob)
    return part.cut(ycyl(PX, PZ, P["bushing_od"] / 2, -w - 1, w + 1))


# ------------------------------------------------------------------ assembly
def build():
    y0 = P["hinge_y"]
    parts = {
        "base_board": (base_board(), (0.80, 0.62, 0.42)),
        "lid_board": (lid_board(), (0.86, 0.69, 0.48)),
        "hinge_base_L": (hinge_base_bracket(y0), (0.55, 0.58, 0.62)),
        "hinge_base_R": (mirror_y(hinge_base_bracket(y0)), (0.55, 0.58, 0.62)),
        "hinge_lid_L": (hinge_lid_bracket(y0), (0.35, 0.38, 0.42)),
        "hinge_lid_R": (mirror_y(hinge_lid_bracket(y0)), (0.35, 0.38, 0.42)),
        "front_bracket": (front_bracket(), (0.55, 0.58, 0.62)),
        "pressure_pad": (pressure_pad(), (0.20, 0.22, 0.25)),
        "lever": (lever(), (0.12, 0.13, 0.15)),
    }
    # hinge brackets were built twice (L + mirrored R): dedupe, then add the mirror side
    for b in holes:
        h = list(dict.fromkeys(holes[b]))
        h += [(x, -y, d, n) for (x, y, d, n) in h if x < -50 and y > 30]
        holes[b] = h
    return parts


LID_MOVING = {"lid_board", "hinge_lid_L", "hinge_lid_R", "pressure_pad"}


def pose(parts, lid_deg=0.0, lever_deg=0.0):
    """Return shapes in a given pose: lid opens about the hinge pin, lever about its pivot."""
    out = {}
    for n, (wp, c) in parts.items():
        s = wp.val()
        if n in LID_MOVING and lid_deg:
            s = s.rotate(cq.Vector(HX, 0, HZ), cq.Vector(HX, 1, HZ), -lid_deg)
        if n == "lever" and lever_deg:
            s = s.rotate(cq.Vector(PX, 0, PZ), cq.Vector(PX, 1, PZ), lever_deg)
        out[n] = (s, c)
    return out


def drill_template(board, outline):
    L, W = outline
    wp = cq.Workplane("XY").rect(L, W)
    for (x, y, d, _) in holes[board]:
        wp = wp.moveTo(x, y).circle(d / 2)
    return wp


if __name__ == "__main__":
    out = Path(__file__).parent / "out"
    (out / "parts").mkdir(parents=True, exist_ok=True)
    parts = build()

    # interference check in the closed/pressed pose and the open pose
    for label, kw in [("pressed", {}), ("open", dict(lid_deg=95, lever_deg=176))]:
        shp = pose(parts, **kw)
        names = list(shp)
        clashes = []
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                v = shp[names[i]][0].intersect(shp[names[j]][0]).Volume()
                if v > 1.0:
                    clashes.append(f"{names[i]}/{names[j]}={v:.0f}mm3")
        print(f"{label:8s} interference:", clashes or "none")

    asm = cq.Assembly(name="two_board_press")
    for n, (wp, c) in parts.items():
        s = wp.val()
        print(f"  {n:14s} valid={s.isValid()}  vol={s.Volume() / 1000:6.1f} cm3")
        asm.add(wp, name=n, color=cq.Color(*c))
        if "board" not in n and not n.endswith("_R"):
            cq.exporters.export(wp, str(out / "parts" / f"{n.replace('_L', '')}.step"))
            cq.exporters.export(wp, str(out / "parts" / f"{n.replace('_L', '')}.stl"),
                                tolerance=0.05, angularTolerance=0.2)
    asm.export(str(out / "press_assembly.step"))
    cq.exporters.export(drill_template("base", P["base"][:2]), str(out / "base_board_drill.dxf"))
    cq.exporters.export(drill_template("lid", P["lid"][:2]), str(out / "lid_board_drill.dxf"))

    # mechanical advantage
    a = PX - P["pad_x"]
    Lg = PX - (-215)
    lid_ma = (P["pad_x"] - HX) / (0 - HX)
    print(f"lever MA {Lg / a:.2f} x lid MA {lid_ma:.2f} = {Lg / a * lid_ma:.1f}  "
          f"(200 N on grip -> ~{200 * Lg / a * lid_ma:.0f} N on the dough)")
    for b in holes:
        print(b, sorted((round(x), round(y), d) for x, y, d, _ in holes[b]))
