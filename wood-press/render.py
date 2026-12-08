"""Preview renders (matplotlib, single depth-sorted mesh so occlusion is right)."""
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import cadquery as cq
import press as M

parts = M.build()
light = np.array([0.35, -0.45, 0.82]); light /= np.linalg.norm(light)


def mesh(shapes, tol=0.4):
    tris, cols = [], []
    for s, c in shapes.values():
        v, f = s.tessellate(tol, 0.3)
        v = np.array([p.toTuple() for p in v]); f = np.array(f)
        t = v[f]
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


full = ((-240, 240), (-150, 150), (-30, 230))
fig = plt.figure(figsize=(16, 12), facecolor="white")
panel(fig.add_subplot(2, 2, 1, projection="3d"), M.pose(parts), 24, -40,
      ((-240, 200), (-140, 140), (-25, 110)), "Pressing (closed)")
panel(fig.add_subplot(2, 2, 2, projection="3d"), M.pose(parts), 0, -90,
      ((-240, 200), (-140, 140), (-25, 110)), "Side — class-2 lever, pivot front")
panel(fig.add_subplot(2, 2, 3, projection="3d"), M.pose(parts, lid_deg=95, lever_deg=184), 22, -125,
      ((-260, 380), (-160, 160), (-25, 230)), "Open — lid up, handle parked forward")
# printed / machined parts laid out
lay, x = {}, -200
for n in ["hinge_base_L", "hinge_lid_L", "front_bracket", "pressure_pad"]:
    sh, c = parts[n][0].val(), parts[n][1]
    bb = sh.BoundingBox()
    lay[n] = (sh.translate(cq.Vector(x - bb.xmin, -60 - bb.center.y, -bb.zmin)), c)
    x += bb.xlen + 30
lv = parts["lever"][0].val(); bb = lv.BoundingBox()
lay["lever"] = (lv.translate(cq.Vector(-200 - bb.xmin, 70, -bb.zmin)), parts["lever"][1])
panel(fig.add_subplot(2, 2, 4, projection="3d"), lay, 35, -70,
      ((-210, 190), (-110, 110), (0, 90)), "Non-wood parts (print / machine)")
plt.tight_layout()
plt.savefig(Path(__file__).parent / "out" / "press_preview.png", dpi=110)
print("saved")
