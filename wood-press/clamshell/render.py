"""Preview renders (matplotlib; one depth-sorted mesh)."""
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import cadquery as cq
import press as M

parts = M.build()
light = np.array([0.55, 0.35, 0.76]); light /= np.linalg.norm(light)


def mesh(shapes, tol=0.3):
    tris, cols = [], []
    for s, c in shapes.values():
        v, f = s.tessellate(tol, 0.25)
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


fig = plt.figure(figsize=(16, 13), facecolor="white")
panel(fig.add_subplot(2, 2, 1, projection="3d"), M.pose(parts, 0), 24, 35,
      ((-160, 190), (-130, 130), (-20, 120)), "Closed — push down on the bar grip")
panel(fig.add_subplot(2, 2, 2, projection="3d"), M.pose(parts, 112), 22, 40,
      ((-160, 190), (-130, 130), (-20, 330)), "Open — lid rests on the hinge stop (~112°)")
side = {k: v for k, v in M.pose(parts, 0).items() if not k.endswith("_L")}
panel(fig.add_subplot(2, 2, 3, projection="3d"), side, 0, -90,
      ((-160, 190), (-130, 130), (-20, 100)), "Side — hinge pin level with lid top, grip reaches past the edge")
lay, x = {}, -150
for n in ["hinge_clevis_R", "hinge_tongue_R", "handle_leg_R", "grip_sleeve"]:
    sh, c = parts[n][0].val(), parts[n][1]
    bb = sh.BoundingBox()
    sh = sh.translate(cq.Vector(-bb.xmin + x, -bb.center.y, -bb.zmin))
    lay[n] = (sh, c)
    x += bb.xlen + 30
panel(fig.add_subplot(2, 2, 4, projection="3d"), lay, 28, -60,
      ((-160, x - 160), (-90, 90), (0, 90)), "Printed parts — hinge clevis, hinge tongue, handle leg, grip")
plt.tight_layout()
plt.savefig(Path(__file__).parent / "out" / "press_preview.png", dpi=110)
print("saved")
