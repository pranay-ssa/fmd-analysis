"""Figures for the pass/fail write-up (map: Task 2, ticket 051).

F1: rule-flow diagram. F2: the real example image with the object box, zoom inset and
both measurements. F3: geometry sketch of the same square under both measuring options.

Scale note: every micron figure uses 15.337 microns per pixel (the working midpoint).
Run: env -u PYTHONPATH .venv/Scripts/python.exe run/passfail_task2_20261209/make_figures.py
"""
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon

HERE = Path(__file__).parent
NAVY = "#1F3864"
BLUE = "#2E5C8A"
GREY = "#595959"
RED = "#A61C1C"
GREEN = "#2E7D32"
FILL = "#EAF1FB"
SCALE = 15.337
CUT_UM = 300.0

# the worked-example box (from boxes_v2.csv, picture 24d54e44...)
W = H = 19.26          # unrotated rectangle sides, px
ROT = 150.8            # CVAT rotation, degrees
XTL, YTL, XBR, YBR = 1359.58, 1183.87, 1378.84, 1203.13
CX, CY = (XTL + XBR) / 2.0, (YTL + YBR) / 2.0
SIDE = max(W, H)
DIAG = math.hypot(W, H)


def rot_corners(xtl, ytl, xbr, ybr, rot):
    """The repo's verified CVAT convention (experiments/annotations/audit_updated_annotations.py)."""
    cx, cy = (xtl + xbr) / 2.0, (ytl + ybr) / 2.0
    w, h = xbr - xtl, ybr - ytl
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        pts.append((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca))
    return pts


def corners(cls):
    return rot_corners(XTL, YTL, XBR, YBR, ROT)


# ---------------------------------------------------------------- F1: rule flow
fig, ax = plt.subplots(figsize=(9.2, 6.0), dpi=200)
ax.set_xlim(0, 13.2)
ax.set_ylim(0, 9.3)
ax.set_aspect("equal")
ax.axis("off")


def box(x, y, w, h, text, fc, ec, fs=8.6, lw=1.2, ls="-", tc="black", bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12",
                                facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color=tc, fontweight="bold" if bold else "normal", wrap=True)


def arrow(x0, y0, x1, y1, color=GREY, lw=1.2, ls="-"):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                 mutation_scale=11, color=color, linewidth=lw, linestyle=ls))


box(3.2, 7.9, 5.8, 1.1, "Inspection image", "white", NAVY, bold=True, fs=10)
box(3.2, 5.8, 5.8, 1.6, "1  Lens check\nMissing Lens or Multiple Lenses present?", FILL, NAVY)
box(3.2, 3.6, 5.8, 1.6, "2  Size flag check\na Foreign Matter, Fiber, Extraneous Polymer\nor HEMA object carries its size flag?", FILL, NAVY)
box(3.2, 1.4, 5.8, 1.6, "3  Measured size  (proposed)\nthe largest Bubble, Bubble Cluster or Wet\nPackage box above 300 microns?", "white", BLUE, ls="--")
box(10.2, 3.7, 1.6, 1.5, "Fail", "#FDECEC", RED, bold=True, fs=11)
box(4.6, 0.0, 3.0, 0.95, "Pass", "#EAF6EC", GREEN, bold=True, fs=11)

arrow(6.1, 7.9, 6.1, 7.45)                       # image -> check 1
arrow(6.1, 5.8, 6.1, 5.25)                       # 1 no -> 2
arrow(6.1, 3.6, 6.1, 3.05)                       # 2 no -> 3
arrow(6.1, 1.4, 6.1, 1.0, color=GREEN)           # 3 no -> Pass
arrow(9.0, 6.6, 10.15, 4.9, color=RED)           # 1 yes -> Fail
arrow(9.0, 4.4, 10.15, 4.45, color=RED)          # 2 yes -> Fail
arrow(9.0, 2.2, 10.15, 4.0, color=RED)           # 3 yes -> Fail
ax.text(6.25, 5.5, "no", fontsize=8, color=GREY)
ax.text(6.25, 3.3, "no", fontsize=8, color=GREY)
ax.text(6.25, 1.15, "no", fontsize=8, color=GREEN)
ax.text(9.25, 5.9, "yes", fontsize=8, color=RED)
ax.text(9.25, 4.6, "yes", fontsize=8, color=RED)
ax.text(9.25, 2.9, "yes", fontsize=8, color=RED)
ax.text(0.4, 0.2, "Any fail condition fails the image, whatever passes beside it.",
        fontsize=8.6, color=GREY, style="italic")
fig.savefig(HERE / "fig1_rule_flow.png", bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- F2: real example
img = mpimg.imread(HERE / "fmd_example_24d54e44.png")
pts = corners(None)
px = [p[0] for p in pts] + [pts[0][0]]
py = [p[1] for p in pts] + [pts[0][1]]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 4.6), dpi=200)
half = 230


def stretch(crop):
    lo, hi = np.percentile(crop, [2, 99])
    return np.clip((crop - lo) / max(hi - lo, 1e-6), 0, 1)


wide = img[int(CY) - half:int(CY) + half, int(CX) - half:int(CX) + half]
ax1.imshow(stretch(wide), cmap="gray")
ax1.add_patch(Polygon([(p[0] - (CX - half), p[1] - (CY - half)) for p in pts],
                      closed=True, fill=False, edgecolor="#FFD24D", linewidth=1.6))
ax1.set_xlim(0, 2 * half)
ax1.set_ylim(2 * half, 0)
ax1.set_title("The image region around the object (boxed)", fontsize=9, color=NAVY)
ax1.set_xticks([])
ax1.set_yticks([])

zhalf = 52
zoom = img[int(CY) - zhalf:int(CY) + zhalf, int(CX) - zhalf:int(CX) + zhalf]
ax2.imshow(stretch(zoom), cmap="gray")
ax2.add_patch(Polygon([(p[0] - (CX - zhalf), p[1] - (CY - zhalf)) for p in pts],
                      closed=True, fill=False, edgecolor="#FFD24D", linewidth=2.0))
# the diagonal, corner to corner
ax2.plot([pts[0][0] - (CX - zhalf), pts[2][0] - (CX - zhalf)],
         [pts[0][1] - (CY - zhalf), pts[2][1] - (CY - zhalf)],
         color=RED, linewidth=1.4, linestyle="--")
ax2.annotate(f"diagonal  {DIAG:.2f} px = {DIAG * SCALE:.1f} um  (above 300)",
             xy=(pts[2][0] - (CX - zhalf), pts[2][1] - (CY - zhalf)),
             xytext=(-zhalf + 8, zhalf - 14), fontsize=7.6, color=RED)
ax2.annotate(f"side  {SIDE:.2f} px = {SIDE * SCALE:.1f} um  (below 300)",
             xy=(pts[1][0] - (CX - zhalf), pts[1][1] - (CY - zhalf)),
             xytext=(-zhalf + 8, -zhalf + 6), fontsize=7.6, color=GREEN)
ax2.set_xlim(0, 2 * zhalf)
ax2.set_ylim(2 * zhalf, 0)
ax2.set_title("The object's box, magnified", fontsize=9, color=NAVY)
ax2.set_xticks([])
ax2.set_yticks([])
fig.tight_layout()
fig.savefig(HERE / "fig2_example_image.png", bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- F3: geometry sketch
fig, ax = plt.subplots(figsize=(6.0, 4.6), dpi=200)
s = 3.0
sq = [(1, 1), (1 + s, 1), (1 + s, 1 + s), (1, 1 + s)]
ax.add_patch(Polygon(sq, closed=True, fill=True, facecolor="#F4F7FC",
                     edgecolor=NAVY, linewidth=1.8))
ax.annotate("", xy=(1 + s, 0.82), xytext=(1, 0.82),
            arrowprops=dict(arrowstyle="<->", color=GREEN, lw=1.4))
ax.text(1 + s / 2, 0.58, f"largest dimension  {SIDE:.2f} px = {SIDE * SCALE:.1f} um",
        ha="center", fontsize=9, color=GREEN)
ax.plot([1, 1 + s], [1, 1 + s], color=RED, linewidth=1.5, linestyle="--")
ax.annotate(f"diagonal  {DIAG:.2f} px = {DIAG * SCALE:.1f} um",
            xy=(1 + s * 0.82, 1 + s * 0.82), xytext=(1 + s * 0.55, 1 + s * 0.35),
            fontsize=9, color=RED,
            arrowprops=dict(arrowstyle="->", color=RED, lw=1.0))
ax.plot([1, 1 + s], [1 + s, 1 + s], color=BLUE, linewidth=1.2)
ax.text(1 + s / 2, 1 + s + 0.16, "the same square box", ha="center", fontsize=9.5,
        color=NAVY)
ax.text(1 + s / 2, 0.18, "both numbers describe one box; only the measured length differs",
        ha="center", fontsize=8.2, color=GREY, style="italic")
ax.set_xlim(0.2, 4.8)
ax.set_ylim(0.0, 4.6)
ax.set_aspect("equal")
ax.axis("off")
fig.savefig(HERE / "fig3_geometry.png", bbox_inches="tight", facecolor="white")
plt.close(fig)

print("figures written:",
      *(str(p.name) for p in sorted(HERE.glob("fig*.png"))),
      f"| side {SIDE:.2f} px = {SIDE * SCALE:.1f} um | diag {DIAG:.2f} px = {DIAG * SCALE:.1f} um")
