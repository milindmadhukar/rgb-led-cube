"""Power drawings for the RGB LED Cube.

    uv run --with matplotlib tools/diagrams/power.py docs/attachments

Writes:
  cube-power-distribution.png  mains -> fanless 5 V supply -> busbars -> 8 slabs + controller, with the ratings
  cube-base-harness.png        the same wiring as it sits in the base: busbars, slab terminal strips, data pigtails

The plan (2026-12-14): a generic HiLight 5 V 20 A (100 W) perforated-case supply, WLED capped at 12 A, and one
15 A blade fuse on the + run, since a no-name supply's own short protection is unproven.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "."); OUT.mkdir(parents=True, exist_ok=True)

SUPPLY = "HiLight 5 V 20 A\n100 W, no fan"
CAP_A = 12                    # WLED current limit, A
SLAB_A = "≤ 3 A"              # one slab at full white
MAINS_FUSE = "T2A slow-blow"
TRUNK, FEED = "2.5 mm²", "0.75 mm²"
BULK = "1000 µF"

INK, MUTED = "#1f2328", "#6e7781"
RED, BLK, BLUE, BRASS = "#cf222e", "#24292f", "#0969da", "#b08800"


def box(ax, x, y, w, h, text, fc="#f6f8fa", ec=INK, fs=10, bold=False, lw=1.6):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fc, ec=ec, lw=lw))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else None, color=INK)


def wire(ax, xs, ys, c, lw=2.0):
    ax.plot(xs, ys, color=c, lw=lw, solid_capstyle="butt")


def distribution():
    fig, ax = plt.subplots(figsize=(14.5, 8.2))
    ax.set_xlim(0, 14.5); ax.set_ylim(0, 8.6); ax.axis("off")
    ax.text(7.25, 8.35, "Power distribution: one supply, one fuse, two busbars",
            ha="center", fontsize=14, fontweight="bold")

    box(ax, 0.3, 3.6, 2.0, 1.4, f"AC mains\nIEC inlet\n{MAINS_FUSE}\n+ rocker switch", fs=9.5)
    ax.annotate("", xy=(3.0, 4.3), xytext=(2.3, 4.3), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.6))
    ax.text(2.65, 4.45, "L·N·E", ha="center", fontsize=7.5, color=MUTED)
    box(ax, 3.0, 3.4, 2.4, 1.8, SUPPLY, fc="#fff0f0", ec=RED, fs=10.5, bold=True)
    ax.text(4.2, 3.05, "perforated case, ~40 mm tall", ha="center", fontsize=8, color=MUTED)

    # busbars
    ax.add_patch(Rectangle((6.6, 0.75), 0.16, 6.9, fc=RED, ec="none"))
    ax.add_patch(Rectangle((7.35, 0.75), 0.16, 6.9, fc=BLK, ec="none"))
    ax.text(6.68, 7.8, "+", ha="center", fontsize=13, fontweight="bold", color=RED)
    ax.text(7.43, 7.8, "−", ha="center", fontsize=13, fontweight="bold", color=BLK)
    ax.text(7.05, 8.05, "busbars", ha="center", fontsize=9, fontweight="bold", color=INK)
    wire(ax, [5.4, 5.75], [4.6, 4.6], RED, 4.5); wire(ax, [6.25, 6.6], [4.6, 4.6], RED, 4.5)
    ax.add_patch(Rectangle((5.75, 4.45), 0.5, 0.3, fc="#fff8c5", ec=BRASS, lw=1.4))
    ax.text(6.0, 4.6, "15 A", ha="center", va="center", fontsize=8.5, fontweight="bold")
    wire(ax, [5.4, 5.9, 5.9, 7.35], [4.0, 4.0, 0.95, 0.95], BLK, 4.5)
    ax.text(6.0, 4.95, f"{TRUNK}, short", ha="center", fontsize=8.5, color=MUTED)
    ax.text(6.3, 0.55, "12-way brass neutral links (15 A): every +, every − meets here", ha="center", fontsize=8.5, color=MUTED)

    ys = [7.2 - i * 0.74 for i in range(9)]
    for i, y in enumerate(ys):
        slab = i < 8
        wire(ax, [6.76, 9.4], [y + 0.07, y + 0.07], RED)
        wire(ax, [7.51, 9.4], [y - 0.07, y - 0.07], BLK)
        if slab:
            box(ax, 9.4, y - 0.27, 3.1, 0.54, f"slab {i}: VDD ×2 · GND ×3 legs", fs=9.5)
            ax.add_patch(Rectangle((12.7, y - 0.2), 0.22, 0.4, fc="#ddf4ff", ec=BLUE, lw=1.2))
            ax.text(13.0, y, BULK, va="center", fontsize=9, color=BLUE)
        else:
            box(ax, 9.4, y - 0.3, 3.1, 0.6, "controller board (J1)\nESP32 + 2× AHCT125", fc="#ddf4ff", ec=BLUE, fs=9)
    ax.text(8.45, ys[0] + 0.3, f"{FEED} pair each\n{SLAB_A} per slab", ha="center", fontsize=8.5, color=MUTED)

    ax.text(7.25, 0.12,
            f"WLED caps the whole cube at {CAP_A} A (full white would be 19–24 A). One 15 A blade fuse on the + run "
            f"covers a short; the mains fuse is in the inlet.",
            ha="center", fontsize=9, color=MUTED)
    fig.savefig(OUT / "cube-power-distribution.png", dpi=100, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def harness():
    fig, ax = plt.subplots(figsize=(16, 9.4))
    ax.set_xlim(0, 16); ax.set_ylim(-0.3, 9.8); ax.axis("off")
    ax.text(8, 9.55, "Base wiring: inlet → supply → busbars → 8 slab terminal strips + controller",
            ha="center", fontsize=14, fontweight="bold")

    box(ax, 0.3, 7.4, 2.3, 1.4, f"IEC inlet\n{MAINS_FUSE}\n+ rocker switch\n(back wall)", fs=9.5)
    wire(ax, [1.45, 1.45], [7.4, 6.3], "#8a6d1f", 2.5)
    ax.text(1.6, 6.85, "L · N · earth", fontsize=8.5, color="#8a6d1f")
    box(ax, 0.3, 4.1, 2.3, 2.2, "HiLight\n5 V 20 A\nno fan\n(on the floor plate)", fc="#fff0f0", ec=RED, fs=10, bold=True)

    # busbars, drawn as long bars
    ax.add_patch(Rectangle((3.9, 0.45), 0.22, 7.75, fc=BRASS, ec=RED, lw=2))
    ax.add_patch(Rectangle((4.7, 0.45), 0.22, 7.75, fc=BRASS, ec=BLK, lw=2))
    ax.text(4.01, 8.35, "+", ha="center", fontsize=13, fontweight="bold", color=RED)
    ax.text(4.81, 8.35, "−", ha="center", fontsize=13, fontweight="bold", color=BLK)
    wire(ax, [2.6, 2.95], [5.5, 5.5], RED, 5); wire(ax, [3.45, 3.9], [5.5, 5.5], RED, 5)
    ax.add_patch(Rectangle((2.95, 5.35), 0.5, 0.3, fc="#fff8c5", ec=BRASS, lw=1.4))
    ax.text(3.2, 5.5, "15 A", ha="center", va="center", fontsize=8.5, fontweight="bold")
    wire(ax, [2.6, 3.3, 3.3, 4.7], [4.6, 4.6, 1.6, 1.6], BLK, 5)
    ax.text(3.2, 5.8, TRUNK, ha="center", fontsize=8.5, color=MUTED)
    ax.text(0.3, 2.9, "Supply → busbars: two short\n2.5 mm² runs carry the full\n12 A, the + one through a\n15 A blade fuse. The 0.75 mm²\nfeeds each carry one slab (≤ 3 A).",
            fontsize=8.5, color=MUTED, va="top")

    ys = [7.75 - i * 0.82 for i in range(8)]
    for i, y in enumerate(ys):
        wire(ax, [4.12, 8.2], [y + 0.08, y + 0.08], RED)
        wire(ax, [4.92, 8.2], [y - 0.08, y - 0.08], BLK)
        box(ax, 8.2, y - 0.3, 5.0, 0.6, f"slab {i} terminal strip: VDD ×2 · GND ×3 · DIN  + {BULK}", fs=9)
        wire(ax, [13.2, 14.2], [y, y], BLUE, 1.6)
    ax.text(6.55, ys[0] + 0.4, f"{FEED} red/black pair per slab", ha="center", fontsize=8.5, color=MUTED)

    yc = 0.6
    wire(ax, [4.12, 8.6], [yc + 0.08, yc + 0.08], RED)
    wire(ax, [4.92, 8.6], [yc - 0.08, yc - 0.08], BLK)
    box(ax, 8.6, yc - 0.55, 3.0, 1.1, "controller board\n(J1 power in)", fc="#ddf4ff", ec=BLUE, fs=9.5)
    wire(ax, [11.6, 14.2], [yc, yc], BLUE, 3)
    wire(ax, [14.2, 14.2], [yc, ys[0]], BLUE, 3)
    ax.text(14.45, (yc + ys[0]) / 2, "8 data + GND pairs (JST-XH pigtails)\nto each slab's DIN leg", rotation=90,
            ha="left", va="center", fontsize=9, color=BLUE)

    ax.text(8, -0.25, "Every ground returns to the − busbar, which has the one heavy lead to the supply's −V (a star point). "
            "One 15 A fuse on the + run; WLED caps the cube at 12 A.", ha="center", fontsize=9, color=MUTED)
    fig.savefig(OUT / "cube-base-harness.png", dpi=100, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    distribution(); harness()
    print(f"wrote cube-power-distribution.png and cube-base-harness.png to {OUT}")
