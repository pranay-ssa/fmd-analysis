"""Evidence for the one standalone-vs-gate conflict: the image's boxes and an annotated preview.

Writes:
  evidence/20241206_211701_L25_C1_9610_boxes.csv   every box with its size and status
  evidence/20241206_211701_L25_C1_9610_annotated.png  OBB overlay (Fiber in red)
"""
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / "run/standalone_fix_20261210/evidence"
IMG = EV / "20241206_211701_L25_C1_9610.bmp"
BOXES = ROOT / "run/frozen_store_20261124/labels/boxes_v2.csv"
MD5 = "db6773259650f8e3336e8ea68ba5038c"
SCALE = 15.337
LIMIT = 300.0

FM = {"P3_FM", "P3_FIB", "P3_EP", "P3_HE"}
COLORS = {"P3_FIB": "#d62728", "P3_FM": "#ff7f0e", "P3_EP": "#ff7f0e",
          "P3_HE": "#ff7f0e", "P2_BB": "#1f77b4", "P2_BC": "#1f77b4",
          "P2_WP": "#2ca02c"}


def read(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


rows = [r for r in read(BOXES) if r["picture_key"] == MD5]
out = []
for r in rows:
    w = abs(float(r["xbr"]) - float(r["xtl"]))
    h = abs(float(r["ybr"]) - float(r["ytl"]))
    diag = math.hypot(w, h)
    longest = max(w, h)
    out.append({
        "code": r["code"], "xtl": r["xtl"], "ytl": r["ytl"], "xbr": r["xbr"],
        "ybr": r["ybr"], "rotation": r["rotation"],
        "width_px": round(w, 3), "height_px": round(h, 3),
        "diag_px": round(diag, 3), "diag_um": round(diag * SCALE, 1),
        "longest_px": round(longest, 3), "longest_um": round(longest * SCALE, 1),
        "fmnd_class": int(r["code"] in FM),
        "above_300_diag": int(diag * SCALE > LIMIT),
    })

with open(EV / "20241206_211701_L25_C1_9610_boxes.csv", "w", newline="",
          encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]))
    w.writeheader()
    w.writerows(out)

fib = [r for r in out if r["code"] == "P3_FIB"][0]
print(f"boxes: {len(out)}; Fiber: w={fib['width_px']} h={fib['height_px']} "
      f"diag={fib['diag_px']} px = {fib['diag_um']} um; longest={fib['longest_um']} um")

# --- overlay ---
img = Image.open(IMG)
W, H = img.size
fig, ax = plt.subplots(figsize=(12, 10), dpi=160)
ax.imshow(img, cmap="gray", vmin=0, vmax=255)
for r in out:
    cx = (float(r["xtl"]) + float(r["xbr"])) / 2
    cy = (float(r["ytl"]) + float(r["ybr"])) / 2
    a, b = float(r["width_px"]) / 2, float(r["height_px"]) / 2
    th = math.radians(float(r["rotation"]))
    dx, dy = math.cos(th), math.sin(th)
    corners = [(cx + a * dx - b * dy, cy + a * dy + b * dx),
               (cx + a * dx + b * dy, cy + a * dy - b * dx),
               (cx - a * dx + b * dy, cy - a * dy - b * dx),
               (cx - a * dx - b * dy, cy - a * dy + b * dx)]
    color = COLORS.get(r["code"], "#888888")
    lw = 2.2 if r["code"] == "P3_FIB" else 1.0
    ax.add_patch(Polygon(corners, closed=True, fill=False, edgecolor=color,
                         linewidth=lw))
    if r["code"] == "P3_FIB":
        ax.annotate(f"Fiber  {r['diag_um']:.0f} um diagonal (above 300)",
                    (cx, cy), xytext=(cx + 120, cy - 60), fontsize=9, color=color,
                    arrowprops=dict(arrowstyle="->", color=color, lw=1.2))
ax.set_title("20241206_211701_L25_C1_9610.bmp: P1_PPM + Fiber box (red) and OOI boxes\n"
             f"Fiber box {fib['width_px']} x {fib['height_px']} px, diagonal {fib['diag_um']} um",
             fontsize=11)
ax.set_xlim(0, W)
ax.set_ylim(H, 0)
ax.axis("off")
fig.tight_layout()
fig.savefig(EV / "20241206_211701_L25_C1_9610_annotated.png", dpi=160)
print("saved", EV / "20241206_211701_L25_C1_9610_annotated.png")
