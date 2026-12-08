"""Preview renders (matplotlib; one depth-sorted mesh so occlusion is right)."""
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import cadquery as cq
import press as M

parts = M.build()
light = np.array([0.55, 0.35, 0.76]); light /= np.linalg.norm(light)


def mesh(shapes, tol=0.35):
    tris, cols = [], []
    for s, c in shapes.values():
        v, f = s.tessellate(tol, 0.3)
        t = np.array([p.toTuple() for p in v])[np.array(f)]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        shade = 0.35 + 0.65 * np.abs(n @ light)
        tris.append(t); cols.append(np.clip(np.array(c)[None] * shade[:, None], 0, 1))
    return np.concatenate(tris), np.concatenate(cols)


def panel(ax, shapes, elev, azim, lim, title):
    t, c = mesh(shapes)
    ax.add_collection3d(Poly3DCollection(t, facecolors=c, linewidths=0))
    (x0, x1), (y0, y1), (z0, z1) = lim
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_zlim(z0, z1)
    ax.set_box_aspect((x1 - x0, y1 - y0, z1 - z0)); ax.view_init(elev, azim)
    ax.set_axis_off(); ax.set_title(title, fontsize=13, color="#333")


fig = plt.figure(figsize=(16, 12), facecolor="white")
panel(fig.add_subplot(2, 2, 1, projection="3d"), M.pose(parts, lever_deg=25), 26, 35,
      ((-150, 150), (-160, 230), (-25, 140)), "Pressing — user stands at front, pushes down on the right")
panel(fig.add_subplot(2, 2, 2, projection="3d"), M.pose(parts), 0, 0,
      ((-150, 150), (-160, 230), (-25, 120)), "User's view — lever closed (2 mm)")
panel(fig.add_subplot(2, 2, 3, projection="3d"), M.pose(parts, lid_deg=100, lever_deg=186), 24, 40,
      ((-150, 150), (-400, 160), (-25, 230)), "Loading — lever parked on table, lid opens away")
lay, x = {}, -190
for n in ["hinge_base_L", "hinge_lid_L", "clevis", "roller_bracket", "bearing_608"]:
    sh, c = parts[n][0].val(), parts[n][1]
    bb = sh.BoundingBox()
    lay[n] = (sh.translate(cq.Vector(x - bb.xmin, -70 - bb.center.y, -bb.zmin)), c)
    x += bb.xlen + 35
for n, dy in (("lever", 40), ("grip", 40)):
    sh = parts[n][0].val()
    sh = sh.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), -90)        # lever along X
    lay[n] = (sh, parts[n][1])
bb = cq.Compound.makeCompound([lay["lever"][0], lay["grip"][0]]).BoundingBox()
for n in ("lever", "grip"):
    lay[n] = (lay[n][0].translate(cq.Vector(-190 - bb.xmin, 60 - bb.center.y, -bb.zmin)), lay[n][1])
panel(fig.add_subplot(2, 2, 4, projection="3d"), lay, 38, -65,
      ((-200, 200), (-120, 120), (0, 90)), "All printed parts — flat profiles, no supports")
plt.tight_layout()
plt.savefig(Path(__file__).parent / "out" / "press_preview.png", dpi=110)
print("saved")
