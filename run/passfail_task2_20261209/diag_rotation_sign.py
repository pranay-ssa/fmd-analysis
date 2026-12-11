"""Decide the CVAT rotation sign objectively: segment the bubble blob and measure
which candidate polygon (repo convention +rot, or mirrored -rot) contains it."""
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon
from scipy import ndimage

HERE = Path(__file__).parent
W = H = 19.26
ROT = 150.8
XTL, YTL, XBR, YBR = 1359.58, 1183.87, 1378.84, 1203.13
CX, CY = (XTL + XBR) / 2.0, (YTL + YBR) / 2.0
HALF = 60

img = mpimg.imread(HERE / "fmd_example_24d54e44.png").astype(float)
crop = img[int(CY) - HALF:int(CY) + HALF, int(CX) - HALF:int(CX) + HALF]
lo, hi = np.percentile(crop, [2, 99])
st = np.clip((crop - lo) / max(hi - lo, 1e-6), 0, 1)

# segment the dark blob: threshold, keep the component under the box centre
thr = np.percentile(st, 25) * 0.75
mask = st < thr
lab, n = ndimage.label(mask)
centre_lab = lab[HALF, HALF]
blob = lab == centre_lab
print(f"crop {crop.shape} thr={thr:.3f} components={n} blob px={blob.sum()} "
      f"centre label={centre_lab}")
ys, xs = np.nonzero(blob)
print(f"blob extent x {xs.min() - HALF:+d}..{xs.max() - HALF:+d}, "
      f"y {ys.min() - HALF:+d}..{ys.max() - HALF:+d} (offsets from box centre)")


def corners(rot):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for dx, dy in ((-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)):
        pts.append((CX + dx * ca - dy * sa - (int(CX) - HALF),
                    CY + dx * sa + dy * ca - (int(CY) - HALF)))
    return pts


def inside_mask(poly):
    yy, xx = np.mgrid[0:2 * HALF, 0:2 * HALF]
    pts = np.column_stack([xx.ravel(), yy.ravel()])
    out = np.zeros(len(pts), dtype=bool)
    for i, (x, y) in enumerate(pts):
        signs = []
        for j in range(4):
            x0, y0 = poly[j]
            x1, y1 = poly[(j + 1) % 4]
            signs.append((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0) > 0)
        out[i] = all(signs) or not any(signs)
    return out.reshape(2 * HALF, 2 * HALF)


by, bx = np.nonzero(blob)
blob_pts = np.column_stack([bx, by])
for name, rot in (("+rot repo", ROT), ("-rot mirrored", -ROT)):
    poly = corners(rot)
    m = inside_mask(poly)
    contained = m[by, bx].mean()
    inter = (m & blob).sum()
    union = (m | blob).sum()
    print(f"{name}: blob pixels inside={contained * 100:.1f}%  IoU={inter / union:.3f}")

fig, axes = plt.subplots(1, 2, figsize=(9, 4.8), dpi=180)
for ax, name, rot in zip(axes, ("+rot (repo convention)", "-rot (mirrored)"), (ROT, -ROT)):
    ax.imshow(st, cmap="gray")
    poly = corners(rot)
    ax.add_patch(Polygon(poly, closed=True, fill=False, edgecolor="#FFD24D", lw=2))
    ax.contour(blob, levels=[0.5], colors=["#00E5FF"], linewidths=1.0)
    ax.plot([HALF], [HALF], marker="+", color="white", ms=8)
    ax.set_title(f"{name}  (cyan = segmented bubble, + = box centre)", fontsize=8.5)
    ax.set_xticks([])
    ax.set_yticks([])
fig.savefig(HERE / "diag_rotation_sign.png", bbox_inches="tight")
print("saved diag_rotation_sign.png")
