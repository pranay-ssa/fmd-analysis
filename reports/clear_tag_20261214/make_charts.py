"""Charts for the Clear-tag report: training loss and per-tag average precision."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

OUT = "reports/clear_tag_20261214"
RUN = ("experiments/frozen_data_experiments/multilabel_lp10/runs/"
       "20261214_resnet50_224_seed42_lp10clear_frozen_gpu/results/metrics.json")

NAVY = "#1F3864"
LIGHT = "#B4C6E7"
GREY = "#8C8C8C"
INK = "#262626"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.edgecolor": "#BFBFBF",
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def loss_chart():
    hist = json.load(open(RUN))["history"]
    epochs = [h["epoch"] for h in hist]
    losses = [h["train_loss"] for h in hist]
    fig, ax = plt.subplots(figsize=(6.9, 3.0), dpi=220)
    ax.plot(epochs, losses, color=NAVY, linewidth=1.8, solid_capstyle="round")
    ax.fill_between(epochs, losses, color=NAVY, alpha=0.08)
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Training loss")
    ax.set_xlim(1, 50)
    ax.set_ylim(0, max(losses) * 1.08)
    ax.grid(axis="y", color="#E6E6E6", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.plot([epochs[-1]], [losses[-1]], marker="o", color=NAVY, markersize=4)
    ax.annotate(f"final {losses[-1]:.3f}",
                xy=(epochs[-1], losses[-1]), xytext=(-6, 10),
                textcoords="offset points", ha="right", fontsize=8, color=NAVY)
    fig.tight_layout(pad=0.4)
    path = os.path.join(OUT, "fig_loss.png")
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", path, "| final loss", round(losses[-1], 4), "| first", round(losses[0], 4))


def auprc_chart():
    rows = [
        ("Folded Lens", 0.717, 0.767),
        ("View Obstructed", 0.950, 0.977),
        ("Multiple Lens", 0.972, 0.989),
        ("Lens Off Center", 0.914, 0.922),
        ("Cavity Off Center", 0.999, 0.999),
        ("Missing Primary Package", 1.000, 1.000),
        ("No Lens", 0.999, 0.999),
        ("Low Dose", 0.991, 0.989),
        ("Package Misalignment", 0.998, 0.996),
        ("Dirty Camera", 0.985, 0.970),
    ]
    rows.sort(key=lambda r: r[1])
    labels = [r[0] for r in rows]
    with_clear = [r[1] for r in rows]
    without = [r[2] for r in rows]

    fig, ax = plt.subplots(figsize=(6.9, 3.1), dpi=220)
    y = range(len(rows))
    h = 0.36
    ax.barh([i + h / 2 for i in y], with_clear, height=h, color=NAVY, label="With Clear")
    ax.barh([i - h / 2 for i in y], without, height=h, color=LIGHT, label="Without Clear")
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels, fontsize=8.5)
    ax.set_xlim(0.65, 1.06)
    ax.set_xlabel("Average precision (AUPRC), axis starts at 0.65")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.2f}"))
    ax.grid(axis="x", color="#E6E6E6", linewidth=0.8)
    ax.set_axisbelow(True)
    for i, (w, wo) in enumerate(zip(with_clear, without)):
        ax.text(w + 0.004, i + h / 2, f"{w:.3f}", va="center", fontsize=7, color=NAVY)
        ax.text(wo + 0.004, i - h / 2, f"{wo:.3f}", va="center", fontsize=7, color=GREY)
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    fig.tight_layout(pad=0.4)
    path = os.path.join(OUT, "fig_auprc.png")
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", path)


if __name__ == "__main__":
    loss_chart()
    auprc_chart()
