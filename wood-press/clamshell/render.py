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
      ((-160, 210), (-130, 130), (-20, 120)), "Closed — push down on the D-grip")
panel(fig.add_subplot(2, 2, 2, projection="3d"), M.pose(parts, 102), 22, 40,
      ((-160, 210), (-130, 130), (-20, 330)), "Open — lid rests on the printed stop (~102°)")
side = {k: v for k, v in M.pose(parts, 0).items() if not k.endswith("_L")}
panel(fig.add_subplot(2, 2, 3, projection="3d"), side, 0, -90,
      ((-160, 210), (-130, 130), (-20, 100)), "Side — pin level with lid top, grip 27 mm inside the base")
singles = [("handle", parts["handle"]), ("hinge_leaf", parts["hinge_leaf_R"]),
           ("hinge_base", parts["hinge_base_R"]), ("hinge_pin", parts["hinge_pin_R"]),
           ("pin_key", parts["pin_key_R"]), ("dowel", (M.dowel(), M.ACCENT)),
           ("drill_jig", (M.drill_jig(), M.STONE))]
lay, x = {}, 0
for n, (wp, c) in singles:
    sh = wp.val()
    bb = sh.BoundingBox()
    lay[n] = (sh.translate(cq.Vector(-bb.xmin + x, -bb.center.y, -bb.zmin)), c)
    x += bb.xlen + 25
panel(fig.add_subplot(2, 2, 4, projection="3d"), lay, 28, -60,
      ((0, x), (-130, 130), (0, 90)),
      "Every printed part — handle, leaf, base, pin, key, dowel, drill jig")
plt.tight_layout()
plt.savefig(Path(__file__).parent / "out" / "press_preview.png", dpi=110)
print("saved")
