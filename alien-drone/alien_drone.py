"""
Alien drone body — parametric CAD model (CadQuery / OpenCascade B-rep).

Units: mm.  Axes: +X forward, +Y left, +Z up.
Run:   python alien_drone.py      -> writes STEP + STL to ./out
"""
from math import cos, sin, pi, exp, copysign
from pathlib import Path

import cadquery as cq
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
from OCP.gp import gp_Pnt

# ----------------------------------------------------------------- parameters
P = dict(
    body_len=160.0,          # fuselage length
    body_w=72.0,             # max fuselage width
    body_h_top=24.0,         # max height above centreline
    body_h_bot=14.0,         # max depth below centreline
    ridge=7.0,               # dorsal ridge height
    wall=2.0,                # fuselage wall thickness
    motor_x=78.0,            # motor position |x|, |y|, z  (~245 mm diagonal)
    motor_y=92.0,
    motor_z=4.0,
    duct_r=70.0,             # duct centreline radius (clears a 5.1" / 130 mm prop)
    hub_r=15.0,              # motor hub radius at mount face
    motor_hole_pitch=16.0,   # 16x16 mm M3 pattern (22xx/23xx motors)
    motor_hole_d=3.2,
    shaft_clear_d=7.0,
    eye_r=15.0,              # camera dome radius
)


# ------------------------------------------------------------------- helpers
def spow(v, e):
    return copysign(abs(v) ** e, v)


def loft(wires, start_pt=None, end_pt=None):
    """Smooth B-spline loft through wires, optionally closed by apex points."""
    b = BRepOffsetAPI_ThruSections(True, False, 1e-6)
    b.CheckCompatibility(False)
    if start_pt is not None:
        b.AddVertex(BRepBuilderAPI_MakeVertex(gp_Pnt(*start_pt)).Vertex())
    for w in wires:
        b.AddWire(w.wrapped)
    if end_pt is not None:
        b.AddVertex(BRepBuilderAPI_MakeVertex(gp_Pnt(*end_pt)).Vertex())
    b.Build()
    return cq.Solid(b.Shape()).fix()


def body_section(s, inset=0.0, n_pts=28):
    """Closed spline cross-section of the fuselage at s in [0 (tail) .. 1 (nose)]."""
    x = -P["body_len"] / 2 + s * P["body_len"]
    env = sin(pi * min(max(s, 1e-3), 1) ** 1.35) ** 0.75   # teardrop planform
    w = max(P["body_w"] / 2 * env - inset, 1.0)
    ht = max(P["body_h_top"] * env ** 1.2 - inset, 1.0)
    hb = max(P["body_h_bot"] * env - inset, 1.0)
    zc = 6.0 * (1 - s) ** 3                  # tail sweeps up like a stinger
    ridge = max(P["ridge"] * env - inset, 0.0)
    pts = []
    for i in range(n_pts):
        t = 2 * pi * i / n_pts
        c, sn = cos(t), sin(t)
        z = zc + (ht if sn > 0 else hb) * spow(sn, 0.8)
        if sn > 0:
            z += ridge * exp(-(c / 0.22) ** 2)  # dorsal ridge
        pts.append(cq.Vector(x, w * spow(c, 0.8), z))
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)])


def fuselage():
    ss = [0.04, 0.10, 0.18, 0.28, 0.40, 0.52, 0.64, 0.75, 0.85, 0.93, 0.98]
    tail = (-P["body_len"] / 2 - 14, 0, 9.0)   # stinger tip
    nose = (P["body_len"] / 2 + 2, 0, 1.0)
    return loft([body_section(s) for s in ss], start_pt=tail, end_pt=nose)


def bay():
    """Electronics bay: capped inner loft over the mid-body (wall = P['wall'])."""
    ss = [0.22, 0.30, 0.40, 0.52, 0.64, 0.74]
    return loft([body_section(s, P["wall"]) for s in ss])


def tube_along(path_pts, radii, n=9, flat=0.7):
    """Tapered elliptical tube lofted along a 3D spline (organic limb)."""
    path = cq.Edge.makeSpline([cq.Vector(*p) for p in path_pts])
    wires = []
    for i in range(n):
        u = i / (n - 1)
        pos = path.positionAt(u)
        tan = path.tangentAt(u).normalized()
        up = cq.Vector(0, 0, 1)
        major = (up - tan * up.dot(tan)).normalized()   # major axis stays "vertical"
        r = radii[0] + (radii[1] - radii[0]) * u ** 0.8
        wires.append(cq.Wire.assembleEdges([cq.Edge.makeEllipse(r, r * flat, pos, tan, major)]))
    return loft(wires)


def revolve_profile(rz_pts, top_z):
    """Revolve an (r, z) side spline, closed by a flat top and the axis, about Z."""
    wp = (cq.Workplane("XZ").moveTo(*rz_pts[0]).spline(rz_pts[1:], includeCurrent=True)
          .lineTo(0, top_z).close())
    return wp.revolve(360, (0, 0, 0), (0, 1, 0)).val()


def motor_pod(sx, sy):
    """Teardrop hub with claw spike + aerofoil duct ring + 3 curved stator vanes."""
    top = 10.0
    hub = revolve_profile([(0.01, -26), (3, -16), (10, -6), (P["hub_r"] + 1, 2),
                           (P["hub_r"], top)], top)
    hp = P["motor_hole_pitch"] / 2
    cutter = (cq.Workplane("XY").workplane(offset=top - 8)
              .pushPoints([(hp, hp), (-hp, hp), (hp, -hp), (-hp, -hp)])
              .circle(P["motor_hole_d"] / 2).extrude(9)
              .union(cq.Workplane("XY").workplane(offset=top - 6)
                     .circle(P["shaft_clear_d"] / 2).extrude(7)))
    pod = cq.Workplane().add(hub).cut(cutter)

    duct = (cq.Workplane("XZ").moveTo(P["duct_r"], 2).ellipse(4.0, 11.0)
            .revolve(360, (0, 0, 0), (0, 1, 0)))
    pod = pod.union(duct)

    spin = 1 if sx * sy > 0 else -1              # mirror vane curl per diagonal
    for k in range(3):
        a0 = 2 * pi * k / 3 + pi / 6
        r0, r1 = P["hub_r"] - 3, P["duct_r"] - 2
        am = a0 + spin * 0.25
        a1 = a0 + spin * 0.45
        pts = [(r0 * cos(a0), r0 * sin(a0), -6),
               ((r0 + r1) / 2 * cos(am), (r0 + r1) / 2 * sin(am), -9),
               (r1 * cos(a1), r1 * sin(a1), -6)]
        pod = pod.union(cq.Workplane().add(tube_along(pts, (3.2, 2.2), n=5, flat=0.45)))
    return pod.val().translate(cq.Vector(sx * P["motor_x"], sy * P["motor_y"], P["motor_z"]))


def arm(sx, sy):
    """Arched, tapering limb from fuselage to motor pod."""
    mx, my, mz = sx * P["motor_x"], sy * P["motor_y"], P["motor_z"]
    pts = [(sx * 22, sy * 12, 2),
           (sx * 40, sy * 38, 22),
           (sx * (P["motor_x"] - 8), sy * (P["motor_y"] - 30), 22),
           (mx, my, mz + 4)]
    return tube_along(pts, (13, 7), n=10, flat=0.6)


# ------------------------------------------------------------------- build
def build():
    body = cq.Workplane().add(fuselage())
    for sx in (1, -1):
        for sy in (1, -1):
            body = body.union(cq.Workplane().add(arm(sx, sy)))
            body = body.union(cq.Workplane().add(motor_pod(sx, sy)))

    # hollow electronics bay + bottom battery/stack hatch
    body = body.cut(cq.Workplane().add(bay()))
    body = body.cut(cq.Workplane("XY").workplane(offset=-40).center(5, 0)
                    .slot2D(80, 34).extrude(32))

    # dorsal gill vents either side of the ridge, opening into the bay
    for sy in (1, -1):
        for x in (-28, -16, -4):
            body = body.cut(cq.Workplane("XY").workplane(offset=12)
                            .center(x, sy * 15).slot2D(14, 3.0, angle=sy * 35).extrude(40))

    # camera "eye": spherical socket in the nose + separate 1.5 mm dome shell
    eye_c = cq.Vector(P["body_len"] / 2 - 12, 0, 4)
    body = body.cut(cq.Workplane().sphere(P["eye_r"] + 0.6).translate(eye_c))
    eye = (cq.Workplane().sphere(P["eye_r"])
           .cut(cq.Workplane().sphere(P["eye_r"] - 1.5))
           .translate(eye_c))
    return body, eye


if __name__ == "__main__":
    out = Path(__file__).parent / "out"
    out.mkdir(exist_ok=True)
    frame, eye = build()
    f = frame.val()
    bb = f.BoundingBox()
    print(f"frame valid={f.isValid()}  volume={f.Volume() / 1000:.1f} cm3  "
          f"bbox={bb.xlen:.0f} x {bb.ylen:.0f} x {bb.zlen:.0f} mm")

    cq.exporters.export(frame, str(out / "alien_drone_frame.step"))
    cq.exporters.export(frame, str(out / "alien_drone_frame.stl"), tolerance=0.1, angularTolerance=0.25, opt={"ascii": False})
    cq.exporters.export(eye, str(out / "alien_drone_eye_dome.stl"), tolerance=0.1, angularTolerance=0.25, opt={"ascii": False})
    (cq.Assembly(name="alien_drone")
     .add(frame, name="frame", color=cq.Color(0.16, 0.20, 0.24))
     .add(eye, name="eye_dome", color=cq.Color(0.2, 1.0, 0.55, 0.6))
     .export(str(out / "alien_drone_assembly.step")))
    print("written to", out)
