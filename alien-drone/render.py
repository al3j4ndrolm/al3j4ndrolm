"""Render preview PNGs of the exported STLs (matplotlib, no GPU needed)."""
from pathlib import Path
import numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

out = Path(__file__).parent / "out"
parts = [(trimesh.load(out / "alien_drone_frame.stl"), np.array([0.30, 0.36, 0.42])),
         (trimesh.load(out / "alien_drone_eye_dome.stl"), np.array([0.25, 1.0, 0.6]))]
light = np.array([0.4, -0.3, 0.85]); light /= np.linalg.norm(light)
views = [("Hero", 24, -140), ("Front", 8, 0), ("Top", 89, -90), ("Side", 0, -90)]

fig = plt.figure(figsize=(16, 12), facecolor="#0b0f14")
for i, (name, elev, azim) in enumerate(views):
    ax = fig.add_subplot(2, 2, i + 1, projection="3d", facecolor="#0b0f14")
    for m, base in parts:
        shade = 0.25 + 0.75 * np.clip(m.face_normals @ light, 0, 1)
        cols = np.clip(base[None] * shade[:, None] + 0.08 * (m.face_normals[:, 2:3] > 0.6), 0, 1)
        ax.add_collection3d(Poly3DCollection(m.triangles, facecolors=cols, linewidths=0))
    ax.set_xlim(-150, 150); ax.set_ylim(-165, 165); ax.set_zlim(-55, 55)
    ax.set_box_aspect((300, 330, 110), zoom=1.15); ax.view_init(elev, azim); ax.set_axis_off()
    ax.set_title(name, color="#9fe8c0", fontsize=14)
plt.tight_layout()
plt.savefig(out / "alien_drone_preview.png", dpi=110, facecolor=fig.get_facecolor())
print("saved")
