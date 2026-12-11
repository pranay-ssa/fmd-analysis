"""Diagnose the worked-example figure: is the box on the object, and which rotation sign?

Objective check: intensity inside the polygon against a ring around it, for both rotation
signs; plus a contrast-stretched diagnostic image with both candidates drawn.
"""
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

HERE = Path(__file__).parent
W = H = 19.26
ROT = 150.8
XTL, YTL, XBR, YBR = 1359.58, 1183.87, 1378.84, 1203.13
CX, CY = (XTL + XBR) / 2.0, (YTL + YBR) / 2.0


def corners(rot):
    cx, cy = (XTL + XBR) / 2.0, (YTL + YBR) / 2.0
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for dx, dy in ((-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)):
        pts.append((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca))
    return pts


img = mpimg.imread(HERE / "fmd_example_24d54e44.png").astype(float)
print("image shape:", img.shape, "min/max:", img.min(), img.max())

half = 70
crop = img[int(CY) - half:int(CY) + half, int(CX) - half:int(CX) + half]
lo, hi = np.percentile(crop, [2, 99])
stretched = np.clip((crop - lo) / max(hi - lo, 1e-6), 0, 1)
print(f"crop stats: p2={lo:.1f} p99={hi:.1f} mean={crop.mean():.1f}")

yy, xx = np.mgrid[int(CY) - half:int(CY) + half, int(CX) - half:int(CX) + half]
pts_img = np.column_stack([xx.ravel(), yy.ravel()])
for name, rot in (("+rot", ROT), ("-rot", -ROT), ("0", 0.0)):
    poly = corners(rot)
    inside = np.zeros(len(pts_img), dtype=bool)
    for i, (x, y) in enumerate(pts_img):
        inside[i] = True
        cross = []
        for j in range(4):
            x0, y0 = poly[j]
            x1, y1 = poly[(j + 1) % 4]
            cross.append((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0))
        signs = [c > 0 for c in cross]
        inside[i] = all(signs) or not any(signs)
    ring = ~inside & (np.abs(np.hypot(pts_img[:, 0] - CX, pts_img[:, 1] - CY) - W) < 12)
    if inside.sum() and ring.sum():
        print(f"{name}: inside mean={crop.reshape(half*2, half*2)[inside.reshape(half*2, half*2)].mean():.1f} "
              f"ring mean={crop.reshape(half*2, half*2)[ring.reshape(half*2, half*2)].mean():.1f} "
              f"contrast={crop.reshape(half*2, half*2)[inside.reshape(half*2, half*2)].mean() - crop.reshape(half*2, half*2)[ring.reshape(half*2, half*2)].mean():+.1f}")

# global anomaly scan: darkest blob centroid in a 90 px window
win = img[int(CY) - 45:int(CY) + 45, int(CX) - 45:int(CX) + 45]
blur = np.cumsum(np.cumsum(win, 0), 1)  # crude box sum via integral image
from scipy import ndimage  # noqa
low = ndimage.uniform_filter(win, size=9)
ymin, xmin = np.unravel_index(np.argmin(low), low.shape)
print(f"darkest 9px-smoothed spot in window: offset=({xmin - 45:+d},{ymin - 45:+d}) from box center "
      f"value={low[ymin, xmin]:.1f} vs window mean={win.mean():.1f}")

fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), dpi=180)
for ax, name, rot in zip(axes, ("+rot (repo convention)", "-rot (mirrored)", "unstretched +rot"), (ROT, -ROT, ROT)):
    ax.imshow(stretched if rot == ROT else (stretched if name != "unstretched +rot" else crop),
              cmap="gray")
    pts = corners(rot)
    px = [p[0] - int(CX) + half for p in pts]
    py = [p[1] - int(CY) + half for p in pts]
    ax.add_patch(Polygon(list(zip(px, py)), closed=True, fill=False, edgecolor="#FFD24D", lw=2))
    ax.plot([px[0], px[2]], [py[0], py[2]], color="red", lw=1, ls="--")
    ax.set_title(name, fontsize=9)
    ax.set_xticks([])
    ax.set_yticks([])
fig.savefig(HERE / "diag_box_placement.png", bbox_inches="tight")
print("diagnostic saved: diag_box_placement.png")
