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


def mesh(shapes, tol=0.4):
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


lim = ((-200, 230), (-190, 190), (-20, 290))
fig = plt.figure(figsize=(16, 13), facecolor="white")
panel(fig.add_subplot(2, 2, 1, projection="3d"), M.pose(parts, 0), 22, 35, lim,
      "Pressed — toggle locked, platen parallel at 2 mm")
panel(fig.add_subplot(2, 2, 2, projection="3d"), M.pose(parts, 141), 22, 35, lim,
      "Open — handle rests back, platen lifted 92 mm")
side = {k: v for k, v in M.pose(parts, 30).items() if not k.endswith("_L") and k != "grip_L"}
panel(fig.add_subplot(2, 2, 3, projection="3d"), side, 0, -90, ((-150, 230), (-190, 190), (-20, 290)),
      "Side — crank + tension link (handle at 30°, dough 5.9 mm)")
lay, x = {}, -200
for n in ["carriage_R", "link_R", "arm_R", "bracket_R", "rod_collar_R", "grip_R"]:
    sh, c = parts[n][0].val(), parts[n][1]
    bb = sh.BoundingBox()
    sh = sh.translate(cq.Vector(-bb.center.x, -bb.center.y, -bb.zmin))
    if n in ("arm_R", "link_R"):
        sh = sh.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 90)       # lay flat
        bb2 = sh.BoundingBox(); sh = sh.translate(cq.Vector(0, 0, -bb2.zmin))
    bb = sh.BoundingBox()
    lay[n] = (sh.translate(cq.Vector(x - bb.xmin, 0, 0)), c)
    x += bb.xlen + 25
panel(fig.add_subplot(2, 2, 4, projection="3d"), lay, 30, -70,
      ((-210, x - 190), (-160, 160), (0, 150)), "Printed parts (x2 each) — no supports")
plt.tight_layout()
plt.savefig(Path(__file__).parent / "out" / "press_preview.png", dpi=110)
print("saved")
