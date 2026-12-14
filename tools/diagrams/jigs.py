"""Row, slab and jig drawings for the RGB LED Cube, plus 1:1 printable jig templates.

    uv run --with matplotlib tools/diagrams/jigs.py docs/attachments

Writes:
  cube-pinout.png          WS2812D-F8 leg order (long leg = DOUT) next to yotudero's PL9823
  cube-row-build.png       a row in the row jig: leg order, link and rail heights, both row types
  cube-row-jig.png         the row jig and its spacers, dimensioned
  cube-slab-frame.png      the slab frame with a slab in it: blocks, verticals, caps, jumpers, legs
  cube-jumper.png          the bare row-to-row jumper and DIN lead, stepped out of the slab to clear the rails
  cube-slab-pair.png       the two slab types (up and down) and the top-right bridge that chains each pair
  cube-base-layout.png     base top view with every leg hole, and the supply-height side section (HiLight 20 A, 75 mm base)
  cube-jig-templates.pdf   print at 100 %: row jig + comb, slab frame (A4 tiles), base top (A4 tiles)

Every dimension lives in the constants below, so a change of pitch or leg position redraws everything.

Slab coordinates, in mm, seen from the front of the cube:
  x  left -> right. LED i of a row sits at x = 30 i (i = 0..7).
     Slabs come in pairs on one data output (2026-12-14): even slabs (S0, S2, S4, S6) are "up" slabs, fed at the
     bottom-right and ending top-right; a bridge wire there feeds the odd slab behind, a "down" slab that runs
     top-right to bottom-right and has no DIN lead into the base.
  z  bottom -> top. Row k's LED rims sit at z = 30 k; the domes point up, the legs hang down.
  y  front -> back, used only for the leg order: DOUT (long leg) at the back, DIN at the front.
"""
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "."); OUT.mkdir(parents=True, exist_ok=True)

# ---- geometry (mm) -------------------------------------------------------------------------
PITCH, N = 30, 8
SPAN = PITCH * (N - 1)                 # 210, first to last LED centre
LED_D, LED_H, FLANGE_D = 8.0, 10.7, 9.0
LEG_P = 1.27                           # leg pitch
LEG_Y = {"DOUT": 1.5 * LEG_P, "VDD": 0.5 * LEG_P, "GND": -0.5 * LEG_P, "DIN": -1.5 * LEG_P}
WIRE, VERT_WIRE = 0.5, 0.71            # 25 SWG rows, 22 SWG verticals
LINK_H, DATA_TRIM = 6, 8               # data links 6 mm from the rim; data legs cut at 8
RAIL_H, PWR_TRIM = 12, 14              # rails 12 mm from the rim; power legs cut at 14
RAIL_Y = LEG_Y["VDD"] + WIRE, LEG_Y["GND"] - WIRE   # rails sit outside the power legs
VDD_X = (-15, SPAN + 15)               # VDD verticals (back face)
GND_X = (-20, SPAN / 2, SPAN + 20)     # GND verticals (front face)
JUMP_X = (-7, SPAN + 7)                # row-to-row jumpers run just outside the end LEDs
DIN_X = SPAN + 7                       # the slab's DIN lead drops beside the bottom-right LED
JUMP_Y = LEG_Y["DOUT"] + 3.6            # bare jumpers run this far back (y) where they pass the next row's rails
DIN_Y = LEG_Y["DIN"] - 3.1              # the bare DIN lead runs this far forward past the bottom rails
JUMP_CUT, DIN_CUT = 60, 75            # DIN lead +5 mm (2026-12-14): its hole is the furthest from its terminal
LEG_BELOW = 45                         # verticals run this far below the bottom rails
LEG_END = -RAIL_H - LEG_BELOW          # -57
VERT_TOP = PITCH * (N - 1) - RAIL_H + 5
BLOCK_X, BLOCK_W, BLOCK_H = (45, 165), 9, 8
CAP_W = 5.08
LINK_CUT = 34
RAIL_CUT = {"VDD": VDD_X[1] - VDD_X[0] + 10, "GND": GND_X[2] - GND_X[0] + 10}
VERT_CUT = VERT_TOP - LEG_END + 5
BASE, WALL = 300, 12
BASE_H, TERM_H, SUPPLY_H = 75, 15, 42   # base height; leg terminals under the top; HiLight 20 A height (measure it)
TOP_T, SLAB_GAP = 6, 17                  # top panel; spacer between the bottom rails and the top while clamping
TERM_PITCH, TERM_DEPTH = 8, 16           # 5 A PVC connector strip: way pitch and tube length (measure yours)

INK, MUTED, FAINT = "#1f2328", "#6e7781", "#d0d7de"
RED, BLK, BLUE, GRN, GOLD, PURP, WOOD = "#cf222e", "#24292f", "#0969da", "#1a7f37", "#bf8700", "#8250df", "#e9d3b0"
LEGC = {"DOUT": GRN, "VDD": RED, "GND": BLK, "DIN": BLUE}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK})


def led_x(i):
    return PITCH * i


def row_dir(k, down=False):
    """Up slab: row 0 runs right -> left (L), row 1 left -> right (R), and so on.
    Down slab: every row the other way (row 0 R ... row 7 L), so data enters at the top right."""
    return "LR"[(k + down) % 2]


def is_down(s):
    return s % 2 == 1


def base_holes():
    """(X, Y, kind) for every leg hole, base-centred: X right, Y towards the back, slab 0 at the front."""
    holes = []
    for s in range(N):
        ys = PITCH * s - SPAN / 2
        holes += [(x - SPAN / 2, ys - 1.7, "GND") for x in GND_X]
        holes += [(x - SPAN / 2, ys + 1.7, "VDD") for x in VDD_X]
        if not is_down(s):   # down slabs are fed by the bridge at the top, not from the base
            holes.append((DIN_X - SPAN / 2, ys + DIN_Y, "DIN"))
    return holes


# ---- drawing pieces shared by the PNGs and the print templates ---------------------------------

def draw_slab(ax, lw=1.0, print_mode=False):
    """One slab lying flat in the slab frame, front face up, at 1:1 in mm."""
    t = lambda w: w * lw
    for k in range(N):
        z = PITCH * k
        zr = z - RAIL_H
        # locator blocks with the kerf the rails sit in
        for bx in BLOCK_X:
            ax.add_patch(Rectangle((bx - BLOCK_W / 2, zr - BLOCK_H / 2), BLOCK_W, BLOCK_H,
                                   fc=WOOD, ec="#a0815a", lw=t(0.8), zorder=1))
            ax.plot([bx - BLOCK_W / 2, bx + BLOCK_W / 2], [zr, zr], color="#7a5c33", lw=t(0.6), ls=(0, (2, 1)), zorder=2)
        # rails: GND (longer) and VDD, stacked one above the other when the slab lies flat
        ax.plot([GND_X[0], GND_X[2]], [zr - 0.4, zr - 0.4], color=BLK, lw=t(1.4), zorder=3, solid_capstyle="butt")
        ax.plot([VDD_X[0], VDD_X[1]], [zr + 0.4, zr + 0.4], color=RED, lw=t(1.4), zorder=3, solid_capstyle="butt")
        for i in range(N):
            x = led_x(i)
            # legs from the rim down to their cut lengths
            for name, dx, trim in (("DIN", -0.9, DATA_TRIM), ("GND", -0.3, PWR_TRIM), ("VDD", 0.3, PWR_TRIM), ("DOUT", 0.9, DATA_TRIM)):
                ax.plot([x + dx, x + dx], [z, z - trim], color=LEGC[name], lw=t(0.5), zorder=4)
            ax.add_patch(FancyBboxPatch((x - LED_D / 2, z), LED_D, LED_H, boxstyle="round,pad=0,rounding_size=3.6",
                                        fc="#f6f8fa", ec=MUTED, lw=t(0.8), zorder=5))
            ax.plot([x - FLANGE_D / 2, x + FLANGE_D / 2], [z, z], color=MUTED, lw=t(1.2), zorder=5)
        # data links along the row, at link height
        d = row_dir(k)
        for i in range(N - 1):
            ax.plot([led_x(i) + 0.9, led_x(i + 1) - 0.9], [z - LINK_H] * 2, color=GRN, lw=t(0.9), zorder=4)
        dd = row_dir(k, down=True)
        arr = {"L": "←", "R": "→"}
        ax.text(SPAN / 2 + PITCH / 2, z - LINK_H + 1.2, f"row {k}: up slab {d} {arr[d] * 2}  ·  down slab {dd} {arr[dd] * 2}", ha="center", va="bottom",
                fontsize=5.5 if print_mode else 6.5, color=GRN, zorder=6)
        # row cap at the left end, across the VDD and GND verticals
        cx = (VDD_X[0] + GND_X[0]) / 2
        ax.add_patch(FancyBboxPatch((cx - 2.5, zr - 8), 5, 5, boxstyle="round,pad=0,rounding_size=1.5",
                                    fc="#3b82f6", ec="#1e40af", lw=t(0.6), zorder=6))
        ax.plot([VDD_X[0], VDD_X[0]], [zr - 3, zr], color="#1e40af", lw=t(0.6), zorder=6)
        ax.plot([GND_X[0], GND_X[0]], [zr - 3, zr], color="#1e40af", lw=t(0.6), zorder=6)
    # row-to-row jumpers, alternating ends
    for k in range(N - 1):
        z0, z1 = PITCH * k - DATA_TRIM + 1, PITCH * (k + 1) - DATA_TRIM + 1
        if row_dir(k) == "L":   # ends at LED 0, the left end
            xs = [led_x(0) + 0.9, JUMP_X[0], JUMP_X[0], led_x(0) - 0.9]
        else:
            xs = [led_x(N - 1) - 0.9, JUMP_X[1], JUMP_X[1], led_x(N - 1) + 0.9]
        ax.plot(xs, [z0, z0, z1, z1], color=PURP, lw=t(1.0), zorder=7)
    # DIN lead from the bottom-right LED to the base
    ax.plot([led_x(N - 1) - 0.9, DIN_X, DIN_X], [-DATA_TRIM + 1, -DATA_TRIM + 1, LEG_END], color=PURP, lw=t(1.0), zorder=7)
    # verticals, which carry on below the bottom row as the legs
    for x in GND_X:
        ax.plot([x, x], [LEG_END, VERT_TOP], color=BLK, lw=t(1.8), zorder=2)
    for x in VDD_X:
        ax.plot([x, x], [LEG_END, VERT_TOP], color=RED, lw=t(1.8), zorder=2)
    # where the base top sits when the slab is standing (30 mm under the bottom rims)
    ax.plot([GND_X[0] - 12, GND_X[2] + 12], [-30, -30], color=MUTED, lw=t(0.8), ls=(0, (6, 3)), zorder=1)
    ax.text(GND_X[2] + 12, -31.5, "top of the base", ha="right", va="top", fontsize=6.5, color=MUTED)


def draw_base(ax, lw=1.0, print_mode=False):
    t = lambda w: w * lw
    h = BASE / 2
    ax.add_patch(Rectangle((-h, -h), BASE, BASE, fc="none", ec=INK, lw=t(1.2)))
    ax.add_patch(Rectangle((-h + WALL, -h + WALL), BASE - 2 * WALL, BASE - 2 * WALL, fc="none", ec=MUTED, lw=t(0.6), ls=(0, (4, 3))))
    # faint LED grid for orientation
    for s in range(N):
        ys = PITCH * s - SPAN / 2
        ax.plot([GND_X[0] - SPAN / 2, GND_X[2] - SPAN / 2], [ys, ys], color=FAINT, lw=t(0.6), zorder=0)
        for i in range(N):
            ax.add_patch(Circle((led_x(i) - SPAN / 2, ys), LED_D / 2, fc="none", ec=FAINT, lw=t(0.5), zorder=0))
        ax.text(GND_X[0] - SPAN / 2 - 6, ys, f"S{s} {'↓' if is_down(s) else '↑'}", ha="right", va="center", fontsize=7, color=MUTED)
    for X, Y, kind in base_holes():
        c = {"GND": BLK, "VDD": RED, "DIN": PURP}[kind]
        r = 0.5
        ax.add_patch(Circle((X, Y), 1.6, fc="none", ec=c, lw=t(0.6), zorder=3))
        ax.plot([X - 3, X + 3], [Y, Y], color=c, lw=t(0.35), zorder=3)
        ax.plot([X, X], [Y - 3, Y + 3], color=c, lw=t(0.35), zorder=3)
        ax.add_patch(Circle((X, Y), r, fc=c, ec="none", zorder=4))
    ax.text(0, -h + 4, "FRONT  (slab 0, front panel: OLED, knob, button)", ha="center", va="bottom", fontsize=7.5, color=INK)
    ax.text(0, h - 4, "BACK  (IEC inlet, switch, USB, vents)", ha="center", va="top", fontsize=7.5, color=INK)
    ax.plot([-5, 5], [0, 0], color=MUTED, lw=t(0.5)); ax.plot([0, 0], [-5, 5], color=MUTED, lw=t(0.5))
    if print_mode:   # full centre lines, to line the template up with lines ruled on the board
        ax.plot([-h, h], [0, 0], color=MUTED, lw=t(0.4), ls=(0, (8, 3, 1, 3)), zorder=0)
        ax.plot([0, 0], [-h, h], color=MUTED, lw=t(0.4), ls=(0, (8, 3, 1, 3)), zorder=0)
        ax.text(2, -122, "centre line: match the line ruled across the board", fontsize=6, color=MUTED, rotation=90, va="bottom")


def legend_items(ax, items, x, y, dy=9, fs=8):
    for i, (c, label, kind) in enumerate(items):
        yy = y - i * dy
        if kind == "line":
            ax.plot([x, x + 12], [yy, yy], color=c, lw=2)
        else:
            ax.add_patch(Rectangle((x, yy - 2.5), 12, 5, fc=c, ec="none"))
        ax.text(x + 16, yy, label, va="center", fontsize=fs)


# ---- PNG: pinout ------------------------------------------------------------------------------

def pinout():
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 6.4), gridspec_kw={"width_ratios": [1, 1, 0.85]})

    def bottom_view(ax, title, legs, note, flat):
        ax.set_title(title, fontweight="bold", fontsize=13, pad=10)
        ax.add_patch(Circle((0, 0), 5, fc="#eef1f5", ec=INK, lw=2))
        if flat:
            ax.plot([4.2, 4.2], [-2.7, 2.7], color=INK, lw=2.5)
            ax.text(5.6, 0, "flat", rotation=90, va="center", fontsize=10, color=MUTED)
        for j, (name, color) in enumerate(legs):
            x = 2.4 - j * 1.6
            ax.add_patch(Circle((x, 0), 0.62, fc=color, ec=INK, lw=1.2))
            ax.text(x, 1.1, name, rotation=90, ha="center", va="bottom", fontweight="bold", color=color, fontsize=11)
            ax.text(x, -1.2, str(j + 1), ha="center", va="top", color=MUTED, fontsize=10)
        ax.add_patch(Rectangle((-1.6 - 0.95 + 0.8, -0.9), 3.4, 1.8, fc="none", ec=GOLD, lw=2, ls=(0, (3, 2))))
        ax.text(0, -6.2, note, ha="center", fontsize=10, color=MUTED)
        ax.set_xlim(-6.5, 6.5); ax.set_ylim(-7.2, 6.5); ax.set_aspect("equal"); ax.axis("off")

    bottom_view(axs[0], "WS2812D-F8 (this cube)",
                [("DOUT", GRN), ("VDD", RED), ("GND", BLK), ("DIN", BLUE)],
                "bottom view · pin 1 = the LONG leg · no flat on the rim", flat=False)
    axs[0].annotate("long leg", xy=(2.4, -0.7), xytext=(3.3, -3.6), fontsize=10, color=GRN, fontweight="bold",
                    arrowprops=dict(arrowstyle="->", color=GRN))
    bottom_view(axs[1], "PL9823-F5 (yotudero's cube)",
                [("DOUT", GRN), ("GND", BLK), ("VCC", RED), ("DIN", BLUE)],
                "read from the flat side, from his drawing at 00:40", flat=True)

    ax = axs[2]
    ax.set_title("WS2812D-F8 legs (side view)", fontweight="bold", fontsize=13, pad=10)
    ax.add_patch(FancyBboxPatch((-2.2, 9), 4.4, 6, boxstyle="round,pad=0,rounding_size=2", fc="#eef1f5", ec=INK, lw=1.6))
    ax.add_patch(Rectangle((-2.6, 8.4), 5.2, 0.6, fc="#eef1f5", ec=INK, lw=1.2))
    for j, (name, color) in enumerate([("DOUT", GRN), ("VDD", RED), ("GND", BLK), ("DIN", BLUE)]):
        x = 1.5 - j
        length = 8.4 if name == "DOUT" else 6.8
        ax.plot([x, x], [8.4, 8.4 - length], color=color, lw=3)
        ax.text(x, 8.4 - length - 0.3, name, rotation=90, ha="center", va="top", fontweight="bold", color=color, fontsize=10)
    ax.text(2.4, 3.2, "DOUT is the\nlongest leg", fontsize=10, color=GRN, va="center")
    ax.set_xlim(-4, 6); ax.set_ylim(-3.5, 16); ax.set_aspect("equal"); ax.axis("off")

    fig.text(0.5, 0.06, "The power legs are swapped compared with the PL9823: copy yotudero's data wiring, never his rails.",
             ha="center", fontsize=13, fontweight="bold", color=GOLD)
    fig.text(0.5, 0.02, "Bench-checked 2026-11-18: 5 V on the leg next to the long one, GND on the third, data into the fourth.",
             ha="center", fontsize=10, color=MUTED)
    fig.savefig(OUT / "cube-pinout.png", dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---- PNG: a row in the jig --------------------------------------------------------------------

def row_build():
    fig = plt.figure(figsize=(15, 7.6))
    # left: section across the jig, looking along the row
    ax = fig.add_axes([0.02, 0.08, 0.36, 0.84])
    ax.set_title("Section across the row jig (looking along the row)", fontweight="bold", fontsize=11)
    ax.add_patch(Rectangle((-9, -9), 18, 9, fc=WOOD, ec="#a0815a", lw=1))
    ax.add_patch(Rectangle((-FLANGE_D / 2 + 0.25, -9), FLANGE_D - 0.5, 9, fc="white", ec="none"))
    ax.add_patch(FancyBboxPatch((-LED_D / 2, -LED_H + 0.6), LED_D, LED_H - 0.6, boxstyle="round,pad=0,rounding_size=3.6",
                                fc="#f6f8fa", ec=MUTED, lw=1.2))
    ax.add_patch(Rectangle((-FLANGE_D / 2, 0), FLANGE_D, 0.6, fc="#f6f8fa", ec=MUTED, lw=1))
    # In the jig the LED is upside down, so the long leg (DOUT) is on the near side: drawn on the left here.
    order = [("DOUT", -LEG_Y["DOUT"], DATA_TRIM), ("VDD", -LEG_Y["VDD"], PWR_TRIM), ("GND", -LEG_Y["GND"], PWR_TRIM), ("DIN", -LEG_Y["DIN"], DATA_TRIM)]
    for name, y, trim in order:
        ax.plot([y, y], [0.6, trim], color=LEGC[name], lw=2.2, solid_capstyle="butt")
        ax.plot([y, y], [trim, trim + 8], color=LEGC[name], lw=1, ls=":", alpha=0.6)
        ax.text(y, 0.9, name, rotation=90, ha="center", va="bottom", fontsize=7.5, color="white" if name == "GND" else INK,
                fontweight="bold", bbox=dict(boxstyle="square,pad=0.1", fc=LEGC[name], ec="none", alpha=0.85))
    # links and rails in section
    ax.add_patch(Circle((-LEG_Y["DOUT"] - WIRE / 2 - 0.25, LINK_H), WIRE / 2, fc=GRN, ec=INK, lw=0.6))
    ax.add_patch(Circle((-LEG_Y["DIN"] + WIRE / 2 + 0.25, LINK_H), WIRE / 2, fc=GRN, ec=INK, lw=0.6))
    ax.add_patch(Circle((-RAIL_Y[0], RAIL_H), WIRE / 2, fc=RED, ec=INK, lw=0.6))
    ax.add_patch(Circle((-RAIL_Y[1], RAIL_H), WIRE / 2, fc=BLK, ec=INK, lw=0.6))
    # spacer plates: they sit between this LED and the next, so in this section they are outlines behind the legs
    for h, ls in ((LINK_H - WIRE / 2, (0, (3, 2))), (RAIL_H - WIRE / 2, (0, (1, 2)))):
        ax.add_patch(Rectangle((-9, 0), 18, h, fc="none", ec=MUTED, lw=0.9, ls=ls, zorder=0))
    ax.text(-8.6, LINK_H - 1.2, f"{LINK_H} mm spacer\n(data step)", fontsize=6.5, color=MUTED, va="top")
    ax.text(-8.6, RAIL_H - 1.2, f"{RAIL_H} mm spacer\n(rail step)", fontsize=6.5, color=MUTED, va="top")
    # dimension callouts
    for h, label, c in ((LINK_H, f"data links at {LINK_H} mm", GRN), (DATA_TRIM, f"cut DIN/DOUT at {DATA_TRIM} mm", MUTED),
                        (RAIL_H, f"rails at {RAIL_H} mm", RED), (PWR_TRIM, f"cut VDD/GND at {PWR_TRIM} mm", MUTED)):
        ax.plot([2.6, 9.5], [h, h], color=c, lw=0.6, ls=(0, (2, 2)))
    ax.text(9.7, LINK_H, f"data links {LINK_H} mm above the rim", va="center", fontsize=8.5, color=GRN)
    ax.text(9.7, DATA_TRIM, f"then cut DIN and DOUT at {DATA_TRIM} mm", va="center", fontsize=8.5, color=MUTED)
    ax.text(9.7, RAIL_H, f"rails {RAIL_H} mm up, OUTSIDE the power legs", va="center", fontsize=8.5, color=RED)
    ax.text(9.7, PWR_TRIM, f"then cut VDD and GND at {PWR_TRIM} mm", va="center", fontsize=8.5, color=MUTED)
    ax.text(-RAIL_Y[0], RAIL_H + 1.6, "VDD\nrail", ha="center", fontsize=7.5, color=RED, fontweight="bold")
    ax.text(-RAIL_Y[1], RAIL_H + 1.6, "GND\nrail", ha="center", fontsize=7.5, color=BLK, fontweight="bold")
    ax.text(0, -12.3, "near edge of the jig: long leg (DOUT) towards you", ha="center", fontsize=8.5, color=GRN, fontweight="bold")
    ax.text(0, -6, "dome in the hole,\nflange on the wood", ha="center", va="center", fontsize=7.5, color=MUTED)
    ax.text(-9, -10.2, "← towards you", fontsize=7, color=MUTED, ha="left", va="center")
    ax.text(9, -10.2, "away →", fontsize=7, color=MUTED, ha="right", va="center")
    ax.set_xlim(-10, 31); ax.set_ylim(-13.5, 24); ax.set_aspect("equal"); ax.axis("off")

    # right: top views of both row types
    for idx, d in enumerate(("L", "R")):
        ax = fig.add_axes([0.41, 0.52 - idx * 0.46, 0.58, 0.40])
        arrow = "right → left" if d == "L" else "left → right"
        ax.set_title(f"Row type {d}: data runs {arrow} (seen from the cube's front = from the jig's near edge)",
                     fontsize=10.5, fontweight="bold", loc="left")
        ax.add_patch(Rectangle((-20, -14), 4 * PITCH + 40, 28, fc=WOOD, ec="#a0815a", lw=1, alpha=0.6))
        for i in range(4):
            x = PITCH * i
            ax.add_patch(Circle((x, 0), FLANGE_D / 2, fc="#f6f8fa", ec=MUTED, lw=1))
            for name in LEGC:
                ax.add_patch(Circle((x, -LEG_Y[name] * 1.8), 0.75, fc=LEGC[name], ec=INK, lw=0.5, zorder=4))
            ax.text(x, -FLANGE_D / 2 - 1.2, "long leg", ha="center", va="top", fontsize=6.5, color=GRN)
        # rails (y exaggerated x1.8 like the legs so they read)
        ax.plot([-20, 4 * PITCH + 20], [-RAIL_Y[0] * 1.8] * 2, color=RED, lw=1.6, zorder=3)
        ax.plot([-20, 4 * PITCH + 20], [-RAIL_Y[1] * 1.8] * 2, color=BLK, lw=1.6, zorder=3)
        for i in range(3):
            a, b = PITCH * i, PITCH * (i + 1)
            if d == "R":   # DOUT of LED i -> DIN of LED i+1
                ax.annotate("", xy=(b, -LEG_Y["DIN"] * 1.8), xytext=(a, -LEG_Y["DOUT"] * 1.8),
                            arrowprops=dict(arrowstyle="-|>", color=GRN, lw=1.6, shrinkA=1, shrinkB=1), zorder=5)
            else:          # DOUT of LED i+1 -> DIN of LED i
                ax.annotate("", xy=(a, -LEG_Y["DIN"] * 1.8), xytext=(b, -LEG_Y["DOUT"] * 1.8),
                            arrowprops=dict(arrowstyle="-|>", color=GRN, lw=1.6, shrinkA=1, shrinkB=1), zorder=5)
        ax.text(4 * PITCH + 22, -RAIL_Y[0] * 1.8, "VDD rail", va="center", fontsize=8, color=RED)
        ax.text(4 * PITCH + 22, -RAIL_Y[1] * 1.8, "GND rail", va="center", fontsize=8, color=BLK)
        ax.text(-20, -15.5, "near edge (you)", fontsize=7.5, color=MUTED, va="top")
        ax.set_xlim(-24, 4 * PITCH + 48); ax.set_ylim(-19, 15); ax.set_aspect("equal"); ax.axis("off")
    fig.text(0.41, 0.015, "Top views: leg spacing across the row drawn ×1.8 so the four legs read. Green arrows = the 7 separate "
             f"data links ({LINK_CUT} mm pieces), each from one LED's DOUT to the next LED's DIN.", fontsize=8.5, color=MUTED)
    fig.savefig(OUT / "cube-row-build.png", dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---- PNG: the row jig, dimensioned ------------------------------------------------------------

def row_jig():
    L, W = 300, 40
    fig, ax = plt.subplots(figsize=(15, 5.2))
    ax.add_patch(Rectangle((0, 0), L, W, fc=WOOD, ec="#a0815a", lw=1.2))
    x0 = (L - SPAN) / 2
    for i in range(N):
        x = x0 + PITCH * i
        ax.add_patch(Circle((x, W / 2), 4.25, fc="white", ec=INK, lw=1))
        ax.plot([x, x], [W / 2 - 9, W / 2 + 9], color=GRN, lw=0.8)
        ax.add_patch(Circle((x, W / 2 - 7.5), 0.9, fc=GRN, ec="none"))
    ax.text(x0, W / 2 - 13.5, "leg line + long-leg dot\n(pencil on every hole)", fontsize=7.5, color=GRN, ha="center", va="top")
    ax.annotate("", xy=(x0 + SPAN, -9), xytext=(x0, -9), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.8))
    ax.text(x0 + SPAN / 2, -11, f"8 holes at {PITCH} mm  ·  {SPAN} mm first to last centre", ha="center", va="top", fontsize=9)
    ax.annotate("", xy=(x0 + PITCH, W + 4), xytext=(x0, W + 4), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.8))
    ax.text(x0 + PITCH / 2, W + 5.5, f"{PITCH}", ha="center", fontsize=9)
    ax.annotate("", xy=(L + 6, W), xytext=(L + 6, 0), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.8))
    ax.text(L + 8, W / 2, f"{W}", va="center", fontsize=9)
    ax.annotate("", xy=(L, -22), xytext=(0, -22), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.8))
    ax.text(L / 2, -24, f"{L} × {W} × 18–20 mm hardwood or ply strip, holes drilled THROUGH", ha="center", va="top", fontsize=9)
    ax.text(8, W - 5, "← L rows", fontsize=9, color=GRN, fontweight="bold")
    ax.text(L - 8, W - 5, "R rows →", fontsize=9, color=GRN, fontweight="bold", ha="right")
    ax.text(L / 2, 3, "NEAR EDGE: long legs (DOUT) this side", ha="center", fontsize=8.5, color=GRN, fontweight="bold")
    # spacer plates
    sx = L + 30
    for j, (h, n) in enumerate(((LINK_H, "data"), (RAIL_H, "rails"))):
        y = 30 - j * 32
        ax.add_patch(Rectangle((sx, y), 15, 22, fc="#c9d1d9", ec=MUTED, lw=1))
        ax.text(sx + 7.5, y + 11, f"{h} mm\nthick", ha="center", va="center", fontsize=8.5)
        ax.text(sx + 19, y + 11, f"2 × {n} spacer\n15 × 40 mm\n(6 mm MDF, stack 2\nfor 12)" if n == "rails" else
                f"2 × {n} spacer\n15 × 40 mm\n(one layer of 6 mm\nMDF or alu bar)", va="center", fontsize=8)
    ax.text(sx, 56, "Spacers sit between two LEDs,\nthe wire rests on top,\npeg or clip it down",
            fontsize=8.5, va="bottom")
    ax.text(0, 80, "Hole size: dome Ø + 0.3 to 0.5 mm, smaller than the flange (8 mm LED → 8.3–8.5 mm). "
            "Measure your LEDs and try 3 sizes in scrap first.", fontsize=9.5, fontweight="bold")
    ax.set_xlim(-5, L + 110); ax.set_ylim(-32, 86); ax.set_aspect("equal"); ax.axis("off")
    fig.savefig(OUT / "cube-row-jig.png", dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---- PNG: the slab frame ----------------------------------------------------------------------

def slab_frame():
    fig = plt.figure(figsize=(15, 12.5))
    ax = fig.add_axes([0.0, 0.0, 0.68, 0.97])
    ax.add_patch(Rectangle((-60, -75), 330, 320, fc="#f3e7d3", ec="#a0815a", lw=1.2, zorder=0))
    ax.text(-56, 241, "Slab frame: 12–18 mm ply or MDF, ≥ 330 × 320 mm, printed 1:1 template glued on", fontsize=9.5,
            va="top", fontweight="bold")
    draw_slab(ax, lw=1.1)
    for x, lbl, c in ((GND_X[0], "GND", BLK), (VDD_X[0], "VDD", RED), (GND_X[1], "GND", BLK), (VDD_X[1], "VDD", RED), (GND_X[2], "GND", BLK)):
        ax.text(x, VERT_TOP + 2, lbl, rotation=90, ha="center", va="bottom", fontsize=8, color=c, fontweight="bold")
    ax.text(DIN_X + 2, LEG_END + 2, "DIN\nlead\n(up slabs\nonly)", fontsize=7.5, color=PURP, va="bottom")
    ax.annotate("top-right LED: up slab's last DOUT,\ndown slab's first DIN (the bridge)", xy=(led_x(N - 1), PITCH * (N - 1) - DATA_TRIM),
                xytext=(SPAN - 125, PITCH * (N - 1) + 13), va="bottom", fontsize=7.5, color=GRN, arrowprops=dict(arrowstyle="->", color=GRN, lw=0.8))
    # dimensions
    def dim(x0, x1, y, text, vertical=False):
        if vertical:
            ax.annotate("", xy=(y, x1), xytext=(y, x0), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.7))
            ax.text(y - 2, (x0 + x1) / 2, text, rotation=90, ha="right", va="center", fontsize=8)
        else:
            ax.annotate("", xy=(x1, y), xytext=(x0, y), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.7))
            ax.text((x0 + x1) / 2, y - 1.5, text, ha="center", va="top", fontsize=8)
    dim(GND_X[0], GND_X[2], -68, f"GND verticals {GND_X[2] - GND_X[0]:.0f} apart (outermost)")
    dim(VDD_X[0], VDD_X[1], -61, f"VDD verticals {VDD_X[1] - VDD_X[0]:.0f} apart")
    dim(-RAIL_H, LEG_END, -40, f"legs {LEG_BELOW} mm\nbelow the\nbottom rails", vertical=True)
    dim(0, PITCH, -48, f"{PITCH}", vertical=True)
    ax.set_xlim(-62, 272); ax.set_ylim(-77, 247); ax.set_aspect("equal"); ax.axis("off")

    # right: detail of the left edge
    ax2 = fig.add_axes([0.68, 0.48, 0.31, 0.46])
    ax2.set_title("Left edge, one row (detail)", fontweight="bold", fontsize=10.5)
    z = 0; zr = -RAIL_H
    ax2.plot([GND_X[0], 20], [zr - 0.4] * 2, color=BLK, lw=2.4); ax2.plot([VDD_X[0], 20], [zr + 0.4] * 2, color=RED, lw=2.4)
    ax2.plot([GND_X[0]] * 2, [-32, 4], color=BLK, lw=3); ax2.plot([VDD_X[0]] * 2, [-32, 4], color=RED, lw=3)
    ax2.add_patch(FancyBboxPatch((-LED_D / 2, 0), LED_D, LED_H, boxstyle="round,pad=0,rounding_size=3.6", fc="#f6f8fa", ec=MUTED, lw=1))
    for name, dx, trim in (("DIN", -0.9, DATA_TRIM), ("GND", -0.3, PWR_TRIM), ("VDD", 0.3, PWR_TRIM), ("DOUT", 0.9, DATA_TRIM)):
        ax2.plot([dx, dx], [0, -trim], color=LEGC[name], lw=1.2)
    ax2.plot([0.9, 20], [-LINK_H] * 2, color=GRN, lw=1.4)
    cx = (VDD_X[0] + GND_X[0]) / 2
    ax2.add_patch(FancyBboxPatch((cx - 2.5, zr - 8), 5, 5, boxstyle="round,pad=0,rounding_size=1.5", fc="#3b82f6", ec="#1e40af", lw=1))
    ax2.plot([VDD_X[0]] * 2, [zr - 3, zr], color="#1e40af", lw=1.2); ax2.plot([GND_X[0]] * 2, [zr - 3, zr], color="#1e40af", lw=1.2)
    ax2.plot([0.9, JUMP_X[0], JUMP_X[0]], [-DATA_TRIM + 1, -DATA_TRIM + 1, 6], color=PURP, lw=1.8)
    ax2.text(cx - 4, zr - 10, "1 µF radial,\n5.08 mm legs:\none leg on each\nvertical", fontsize=8, color="#1e40af", ha="right", va="top")
    ax2.text(JUMP_X[0] + 0.8, 5, "bare jumper,\nstepped out\nof the slab", fontsize=7.5, color=PURP, va="top")
    ax2.text(VDD_X[0] + 0.6, 3.6, "VDD vert.\n(back face)", fontsize=7.5, color=RED, va="top")
    ax2.text(GND_X[0] - 0.6, 3.6, "GND vert.\n(front face)", fontsize=7.5, color=BLK, va="top", ha="right")
    ax2.text(12, zr + 1, "rails", fontsize=7.5, color=MUTED)
    ax2.set_xlim(-34, 22); ax2.set_ylim(-34, 14); ax2.set_aspect("equal"); ax2.axis("off")

    ax3 = fig.add_axes([0.69, 0.05, 0.30, 0.40]); ax3.axis("off"); ax3.set_xlim(0, 100); ax3.set_ylim(0, 100)
    legend_items(ax3, [(BLK, "GND rail / vertical (front face)", "line"), (RED, "VDD rail / vertical (back face)", "line"),
                       (GRN, f"data links, {LINK_CUT} mm pieces", "line"), (PURP, "row jumpers + DIN lead, bare, stepped out (cube-jumper.png)", "line"),
                       ("#3b82f6", "row cap, 1 µF X7R radial", "box"), (WOOD, f"locator block {BLOCK_W}×{BLOCK_H}, kerf = rail line", "box")],
                 2, 96, dy=8.5, fs=9)
    ax3.text(2, 40, "Order of work:\n1. Rows in, front face up (GND rails on top),\n    rails pressed into the kerfs, tape down.\n"
             "2. Solder the 3 GND verticals.\n3. Flip. Solder the 2 VDD verticals.\n4. Caps, jumpers; DIN lead on up slabs only.\n"
             "5. Test the slab before it leaves the frame.\n\nEverything is symmetric about the middle,\nso the template still lines up after the flip.",
             fontsize=8.6, va="top")
    fig.savefig(OUT / "cube-slab-frame.png", dpi=100, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---- PNG: the bare jumper and DIN lead ---------------------------------------------------------

def jumper():
    """Row k (an L row) ends at LED 0; its jumper climbs to row k+1's LED 0 outside the left end."""
    fig, (axf, axs) = plt.subplots(1, 2, figsize=(14, 7.2), gridspec_kw={"width_ratios": [1.15, 1]})
    zk, zn = 0, PITCH
    for ax, title in ((axf, "Front view (left end of the slab)"), (axs, "Side view, looking along the row from the left")):
        ax.set_title(title, fontweight="bold", fontsize=11)
    # front view: x horizontal, z vertical
    for z in (zk, zn):
        zr = z - RAIL_H
        axf.plot([GND_X[0], 22], [zr - 0.4] * 2, color=BLK, lw=2); axf.plot([VDD_X[0], 22], [zr + 0.4] * 2, color=RED, lw=2)
        axf.add_patch(FancyBboxPatch((-LED_D / 2, z), LED_D, LED_H, boxstyle="round,pad=0,rounding_size=3.6", fc="#f6f8fa", ec=MUTED, lw=1))
        for name, dx, trim in (("DIN", -0.9, DATA_TRIM), ("GND", -0.3, PWR_TRIM), ("VDD", 0.3, PWR_TRIM), ("DOUT", 0.9, DATA_TRIM)):
            axf.plot([dx, dx], [z, z - trim], color=LEGC[name], lw=1.2)
        axf.plot([0.9, 22], [z - LINK_H] * 2, color=GRN, lw=1.2)
    for x, c in ((GND_X[0], BLK), (VDD_X[0], RED)):
        axf.plot([x, x], [-24, 44], color=c, lw=2.6)
    axf.plot([0.9, JUMP_X[0], JUMP_X[0], -0.9], [zk - DATA_TRIM + 1, zk - DATA_TRIM + 1, zn - DATA_TRIM + 1, zn - DATA_TRIM + 1], color=PURP, lw=2.4)
    axf.annotate("crosses row k+1's rails here,\nbut 3–4 mm behind them\n(see the side view)", xy=(JUMP_X[0], zn - RAIL_H), xytext=(-40, 34),
                 fontsize=8.5, color=PURP, arrowprops=dict(arrowstyle="->", color=PURP))
    axf.text(4, zk - DATA_TRIM - 1, "row k: last LED, DOUT", fontsize=8, va="top")
    axf.text(4, zn + LED_H + 1, "row k+1: first LED, DIN", fontsize=8, va="bottom")
    axf.text(VDD_X[0] + 0.6, -24, "VDD\nvert.", fontsize=7.5, color=RED, va="bottom")
    axf.text(GND_X[0] - 0.6, -24, "GND\nvert.", fontsize=7.5, color=BLK, va="bottom", ha="right")
    axf.set_xlim(-48, 26); axf.set_ylim(-27, 46); axf.set_aspect("equal"); axf.axis("off")

    # side view: y horizontal (front left, back right), z vertical
    for z in (zk, zn):
        axs.add_patch(FancyBboxPatch((-LED_D / 2, z), LED_D, LED_H, boxstyle="round,pad=0,rounding_size=3.6", fc="#f6f8fa", ec=FAINT, lw=1))
        for name in LEGC:
            trim = DATA_TRIM if name in ("DIN", "DOUT") else PWR_TRIM
            axs.plot([LEG_Y[name]] * 2, [z, z - trim], color=LEGC[name], lw=1.6, alpha=0.5)
        axs.add_patch(Circle((RAIL_Y[0], z - RAIL_H), WIRE / 2 + 0.15, fc=RED, ec=INK, lw=0.6, zorder=5))
        axs.add_patch(Circle((RAIL_Y[1], z - RAIL_H), WIRE / 2 + 0.15, fc=BLK, ec=INK, lw=0.6, zorder=5))
    y0, y1 = LEG_Y["DOUT"], LEG_Y["DIN"]
    path_y = [y0, JUMP_Y, JUMP_Y, y1, y1]
    path_z = [zk - DATA_TRIM + 1, zk - DATA_TRIM + 1, zn - DATA_TRIM + 1, zn - DATA_TRIM + 1, zn - DATA_TRIM + 1]
    axs.plot(path_y, path_z, color=PURP, lw=2.6, zorder=6, solid_joinstyle="round")
    axs.annotate("", xy=(JUMP_Y, zn - RAIL_H), xytext=(RAIL_Y[0], zn - RAIL_H), arrowprops=dict(arrowstyle="<->", color=PURP, lw=1))
    axs.text(JUMP_Y + 0.6, zn - RAIL_H, f"≈{JUMP_Y - RAIL_Y[0] - WIRE:.0f} mm of air", va="center", fontsize=8.5,
             color=PURP, fontweight="bold")
    axs.text(-9.6, -15, "The top step is 7 mm to the side of the LED, so in reality\nit passes beside row k+1's legs, not through them.",
             fontsize=7.5, color=MUTED, va="top")
    axs.text(JUMP_Y + 0.6, (zk + zn) / 2 - 11, f"steps {JUMP_Y - y0:.1f} mm\nout to the back,\nruns up,\nsteps back in\nabove the rails", fontsize=8.5, color=PURP)
    axs.text(y1 - 0.4, zn - DATA_TRIM + 2, "into DIN\n(row k+1)", fontsize=8, color=BLUE, ha="right")
    axs.text(y0 + 0.4, zk - DATA_TRIM - 0.6, "from DOUT (row k)", fontsize=8, color=GRN, va="top")
    axs.text(RAIL_Y[0] + 0.5, zn - RAIL_H + 0.8, "VDD rail", fontsize=7.5, color=RED)
    axs.text(RAIL_Y[1] - 0.5, zn - RAIL_H + 0.8, "GND rail", fontsize=7.5, color=BLK, ha="right")
    axs.text(-9, -12, "front", fontsize=8, color=MUTED); axs.text(10.5, -12, "back", fontsize=8, color=MUTED, ha="right")
    axs.set_xlim(-10, 15); axs.set_ylim(-20, 43); axs.set_aspect("equal"); axs.axis("off")

    fig.text(0.02, 0.02, f"Bare stretched 0.5 mm copper, cut {JUMP_CUT} mm. Shape it with flat-nose pliers on the slab: 7 mm out sideways, "
             f"{JUMP_Y - y0:.1f} mm back, 30 mm up, back across to DIN. The step is only needed where it passes the rails;\n"
             f"the DIN lead into the base ({DIN_CUT} mm) does the same, stepped {y1 - DIN_Y:.1f} mm to the FRONT past the bottom row's rail ends. "
             "Before painting, check every jumper with a meter (continuity) against both rails.\n"
             "Down slabs (S1, S3, S5, S7) use the same jumpers with the data running downwards: the DOUT end is at the top, so the shape is upside down. "
             "The long step always ends at DIN.", fontsize=9, color=INK)
    fig.savefig(OUT / "cube-jumper.png", dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---- PNG: the two slab types and the bridge ----------------------------------------------------

def slab_pair():
    fig = plt.figure(figsize=(16, 9))

    def face(ax, down, title):
        ax.set_title(title, fontweight="bold", fontsize=10.5)
        pts = []
        rows = range(N - 1, -1, -1) if down else range(N)
        for k in rows:
            xs = [led_x(i) for i in range(N)]
            if row_dir(k, down) == "L":
                xs = xs[::-1]
            pts += [(x, PITCH * k) for x in xs]
        for x, z in pts:
            ax.add_patch(Circle((x, z), LED_D / 2 + 1, fc="#f6f8fa", ec=MUTED, lw=0.8, zorder=2))
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            ax.annotate("", xy=(x1, z1), xytext=(x0, z0), zorder=3,
                        arrowprops=dict(arrowstyle="-|>", color=GRN, lw=1.1, shrinkA=6, shrinkB=6, mutation_scale=9))
        for k in range(N):
            d = row_dir(k, down)
            ax.text(-22, PITCH * k, f"{k} {d}", ha="right", va="center", fontsize=8, color=GRN)
        first, last = pts[0], pts[-1]
        ax.add_patch(Circle(first, LED_D / 2 + 1.5, fc="none", ec=BLUE, lw=2, zorder=4))
        ax.text(first[0] + 9, first[1], "LED 0", ha="left", va="center", fontsize=8, color=BLUE, fontweight="bold")
        if down:
            ax.annotate("DIN from the bridge", xy=(SPAN, SPAN + 6), xytext=(SPAN - 10, SPAN + 34), ha="center", fontsize=8.5,
                        color=PURP, fontweight="bold", arrowprops=dict(arrowstyle="->", color=PURP, lw=1.4))
            ax.text(SPAN + 2, -18, "LED 63: DOUT unused,\ncut short", ha="center", va="top", fontsize=8, color=MUTED)
            ax.text(SPAN / 2, -46, "no DIN lead: 5 legs into the base", ha="center", fontsize=8.5, color=INK)
        else:
            ax.annotate("DIN lead from the base\n(JST pigtail)", xy=(SPAN, -6), xytext=(SPAN - 10, -40), ha="center", fontsize=8.5,
                        color=PURP, fontweight="bold", arrowprops=dict(arrowstyle="->", color=PURP, lw=1.4))
            ax.text(SPAN - 10, SPAN + 18, "LED 63: DOUT → bridge", ha="center", va="bottom", fontsize=8.5, color=PURP, fontweight="bold")
        ax.set_xlim(-45, SPAN + 30); ax.set_ylim(-55, SPAN + 45); ax.set_aspect("equal"); ax.axis("off")

    face(fig.add_axes([0.0, 0.03, 0.31, 0.88]), False, "Up slab: S0, S2, S4, S6 (seen from the front)")
    face(fig.add_axes([0.31, 0.03, 0.31, 0.88]), True, "Down slab: S1, S3, S5, S7 (seen from the front)")

    # seen from the right-hand side: y (front -> back) across, z up
    ax = fig.add_axes([0.64, 0.42, 0.35, 0.5])
    ax.set_title("Seen from the right: 4 outputs, each feeding a pair", fontweight="bold", fontsize=10.5)
    ax.add_patch(Rectangle((-25, -70), 8 * PITCH + 20, 40, fc=WOOD, ec="#a0815a", lw=1))
    ax.text(PITCH * 3.5, -50, "base", ha="center", va="center", fontsize=8.5)
    for s in range(N):
        y = PITCH * s
        ax.plot([y, y], [-30, SPAN], color=FAINT, lw=4, solid_capstyle="butt", zorder=1)
        ax.text(y, SPAN + 30, f"S{s}", ha="center", fontsize=8, color=MUTED)
        ax.annotate("", xy=(y, SPAN - 12 if not is_down(s) else 8), xytext=(y, 8 if not is_down(s) else SPAN - 12),
                    arrowprops=dict(arrowstyle="-|>", color=GRN, lw=1.6, mutation_scale=12), zorder=2)
    for p in range(N // 2):
        y0, y1 = PITCH * 2 * p, PITCH * (2 * p + 1)
        ax.plot([y0, y0 + 2, y1 - 2, y1], [SPAN - 4, SPAN + 8, SPAN + 8, SPAN - 4], color=PURP, lw=2, zorder=3)
        ax.plot([y0, y0], [-30, -62], color=PURP, lw=2, zorder=3)
        ax.text(y0, -66, f"GPIO {16 + p}", ha="center", va="top", fontsize=7.5, color=PURP, rotation=90)
    ax.text(PITCH * 3.5, SPAN + 46, "bridge at the top-right corner, front slab → back slab", ha="center", fontsize=8.5, color=PURP)
    ax.text(-30, SPAN / 2, "front", rotation=90, ha="right", va="center", fontsize=8, color=MUTED)
    ax.text(PITCH * 7 + 22, SPAN / 2, "back", rotation=90, ha="left", va="center", fontsize=8, color=MUTED)
    ax.set_xlim(-45, PITCH * 7 + 35); ax.set_ylim(-110, SPAN + 55); ax.set_aspect("equal"); ax.axis("off")

    # the bridge from above, at the top-right corner of a pair
    ax = fig.add_axes([0.64, 0.02, 0.35, 0.36])
    ax.set_title("The bridge, from above (top row, right end)", fontweight="bold", fontsize=10.5)
    for s, ys in ((0, 0), (1, PITCH)):
        for i in (N - 2, N - 1):
            x = led_x(i)
            ax.add_patch(Circle((x, ys), LED_D / 2, fc="#f6f8fa", ec=MUTED, lw=0.8, zorder=1))
            for name, ly in LEG_Y.items():
                ax.add_patch(Circle((x, ys + ly), 0.45, fc=LEGC[name], ec="none", zorder=3))
        ax.plot([led_x(N - 3), VDD_X[1]], [ys + RAIL_Y[0]] * 2, color=RED, lw=1, zorder=0, alpha=0.6)
        ax.plot([led_x(N - 3), GND_X[2]], [ys + RAIL_Y[1]] * 2, color=BLK, lw=1, zorder=0, alpha=0.6)
        ax.text(led_x(N - 3) - 3, ys, f"S{s}" + (" (up)" if s == 0 else " (down)"), ha="right", va="center", fontsize=8.5)
    y0, y1 = LEG_Y["DOUT"], PITCH + LEG_Y["DIN"]
    ax.plot([SPAN, SPAN + 1.5, SPAN + 1.5, SPAN], [y0, y0 + 1.5, y1 - 1.5, y1], color=PURP, lw=2.2, zorder=4)
    ax.annotate("", xy=(SPAN + 6, y1), xytext=(SPAN + 6, y0), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.7))
    ax.text(SPAN + 8, (y0 + y1) / 2, f"{y1 - y0:.0f} mm between the legs:\none {LINK_CUT} mm link piece,\n"
            f"{LINK_H}–{DATA_TRIM} mm under the rims,\nclear of the rails (12 mm)", va="center", fontsize=8)
    ax.text(SPAN - 2, y0 + 1, "DOUT", ha="right", va="bottom", fontsize=7.5, color=GRN)
    ax.text(SPAN - 2, y1 - 1, "DIN", ha="right", va="top", fontsize=7.5, color=BLUE)
    ax.text(led_x(N - 3) - 30, -10, "front", fontsize=8, color=MUTED); ax.text(led_x(N - 3) - 30, PITCH + 6, "back", fontsize=8, color=MUTED)
    ax.set_xlim(led_x(N - 3) - 32, SPAN + 62); ax.set_ylim(-12, PITCH + 12); ax.set_aspect("equal"); ax.axis("off")

    fig.text(0.01, 0.0, "Build 32 L rows and 32 R rows. An up slab stacks them L, R, L, R … from the bottom; a down slab R, L, R, L …. "
             "Jumpers sit in the same places on both. WLED: one bus of 128 per pair; the odd slab's panel starts top-right.",
             fontsize=9, color=INK)
    fig.savefig(OUT / "cube-slab-pair.png", dpi=100, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---- PNG: base layout -------------------------------------------------------------------------

def base_layout():
    fig = plt.figure(figsize=(16, 10.5))
    ax = fig.add_axes([0.0, 0.03, 0.5, 0.9])
    ax.set_title(f"Base top, {BASE} × {BASE} mm: {len(base_holes())} leg holes (dashed = inside of {WALL} mm walls)",
                 fontweight="bold", fontsize=10.5)
    draw_base(ax, lw=1.1)
    ax.set_xlim(-160, 160); ax.set_ylim(-160, 160); ax.set_aspect("equal"); ax.axis("off")
    ax.text(-150, -158, "Per slab: GND at x = −125, 0, +125 · VDD at −120, +120 · DIN at +112 on the up slabs (↑) only (x from the centre)",
            fontsize=8, color=MUTED, va="bottom")

    # --- plan of one slab line's terminals, the three clusters drawn close together --------------
    ax2 = fig.add_axes([0.52, 0.6, 0.47, 0.34])
    ax2.set_title("Under the top, one slab line (looking down, back is up): legs into cut-down 5 A strips",
                  fontsize=10, fontweight="bold")
    holes = [(X, Y - (PITCH * 0 - SPAN / 2), k) for X, Y, k in base_holes()[:6]]
    tun = {}                                     # hole X -> tunnel X
    for X, _, k in holes:
        tun[X] = {-125: -127, -120: -119, 0: 0, 112: 112, 120: 120, 125: 128}[round(X)]
    clusters = ((-135, -110, 0), (-10, 10, 38), (105, 135, 70))   # (x from, x to, where it's drawn)
    def cx(x):
        for a, b, o in clusters:
            if a - 1 <= x <= b + 1:
                return x - a + o
        raise ValueError(x)
    for a, b, o in clusters:
        ax2.add_patch(Rectangle((o - 1, -9), b - a + 2, 44, fc="#f6f8fa", ec=FAINT, lw=0.6, zorder=0))
        ax2.text(o + (b - a) / 2, -11, f"x = {a} … {b}", ha="center", va="top", fontsize=7, color=MUTED)
    for o in (28, 61):
        ax2.text(o + 2, 13, "…", ha="center", fontsize=14, color=MUTED)
    PW, T0, T1 = TERM_PITCH, 3, 3 + TERM_DEPTH
    pieces = ((-127, -119), (0,), (112, 120, 128))
    for pc in pieces:
        x0 = cx(pc[0]) - PW / 2
        ax2.add_patch(Rectangle((x0, T0), PW * len(pc), T1 - T0, fc="#e5e7eb", ec=INK, lw=1.0, zorder=1))
        for t in pc:
            ax2.plot([cx(t)] * 2, [T0, T1], color="#b08800", lw=2.2, zorder=2)            # brass tube
            for sy in (T0 + 4, T1 - 4):
                ax2.add_patch(Circle((cx(t), sy), 1.4, fc="white", ec=INK, lw=0.7, zorder=3))
    for X, Y, k in holes:
        c = {"GND": BLK, "VDD": RED, "DIN": PURP}[k]
        ax2.add_patch(Circle((cx(X), Y), 1.1, fc="white", ec=c, lw=1.2, zorder=4))
        xt = cx(tun[X])
        ax2.plot([cx(X), xt, xt], [Y, Y + 1.2, T0 + 6], color=c, lw=1.8, zorder=4)
        ax2.text(cx(X), Y - 2.4, k, ha="center", va="top", fontsize=7, color=c, fontweight="bold")
    def feed(x, c, y2, lw=1.8):
        ax2.plot([cx(x)] * 2, [T1 - 4, y2], color=c, lw=lw, zorder=4)
    feed(-119, RED, 33); feed(-127, BLK, 33)
    ax2.text(cx(-123), 34, "feed pair from\nthe busbars", ha="center", va="bottom", fontsize=7.5)
    for x, c, y in ((-127, BLK, 24), (0, BLK, 24), (128, BLK, 24), (-119, RED, 28), (120, RED, 28)):
        feed(x, c, y, 1.3)
    for (a, b, c, y) in ((-127, 0, BLK, 24), (0, 128, BLK, 24), (-119, 120, RED, 28)):
        ax2.plot([cx(a), cx(b)], [y, y], color=c, lw=1.3, ls=(0, (4, 2)), zorder=3)
    ax2.text(cx(-10) + 10, 30.2, "jumpers: VDD left ↔ right, GND left → centre → right", ha="center", va="bottom", fontsize=7.5, color=MUTED)
    feed(112, PURP, 33, 1.3)
    ax2.text(cx(112), 34, "JST pigtail:\ndata + its GND", ha="center", va="bottom", fontsize=7.5, color=PURP)
    ax2.plot([cx(112) + 0.8, cx(112) + 0.8, cx(128) - 0.8, cx(128) - 0.8], [33, 31, 31, T1 - 4], color=BLK, lw=0.8, zorder=4)
    ax2.add_patch(Rectangle((cx(124) - 2.2, 19.6), 4.4, 2.8, fc="#ddf4ff", ec=BLUE, lw=1, zorder=5))
    ax2.plot([cx(120), cx(124) - 2.2], [21.0, 21.0], color=BLUE, lw=0.9, zorder=5)
    ax2.plot([cx(128), cx(124) + 2.2], [21.0, 21.0], color=BLUE, lw=0.9, zorder=5)
    ax2.text(cx(124), 22.8, "1000 µF", ha="center", va="bottom", fontsize=6.5, color=BLUE)
    ax2.text(0.5, -15.5, f"strip pieces: 2-way, 1-way, 3-way ({PW} mm pitch, cut from 12-way 5 A strips) · "
             "GND −125 and +125 jog ~2–3 mm to reach their tubes", fontsize=7.5, color=INK, va="top")
    ax2.set_xlim(-2, 104); ax2.set_ylim(-19, 41); ax2.set_aspect("equal"); ax2.axis("off")

    # --- side detail: one leg through the top into its tube ---------------------------------------
    ax4 = fig.add_axes([0.52, 0.36, 0.47, 0.22])
    ax4.set_title(f"Side detail: a {SLAB_GAP} mm spacer leaves ~{LEG_BELOW - SLAB_GAP - TOP_T} mm of leg under the top",
                  fontsize=10, fontweight="bold")
    ax4.add_patch(Rectangle((-14, -TOP_T), 40, TOP_T, fc=WOOD, ec=INK, lw=1))
    ax4.text(-13, -TOP_T / 2, f"top, {TOP_T} mm", va="center", fontsize=7.5)
    ax4.add_patch(Rectangle((-12, 0), 8, SLAB_GAP, fc="none", ec=MUTED, lw=0.9, hatch="//"))
    ax4.text(-13, SLAB_GAP / 2, f"{SLAB_GAP} mm\nspacer\n(remove)", ha="right", va="center", fontsize=7, color=MUTED)
    ax4.plot([-16, 4], [SLAB_GAP, SLAB_GAP], color=RED, lw=1.6); ax4.text(5, SLAB_GAP, "bottom rails", va="center", fontsize=7.5, color=RED)
    zt = -TOP_T - 4
    ax4.plot([-1.7, -1.7, 2], [SLAB_GAP, zt + 1.5, zt], color=BLK, lw=1.8)
    ax4.plot([2, T0 + 8], [zt, zt], color=BLK, lw=1.8)
    ax4.plot([T0 + 8, T0 + 8.8, T0 + 8], [zt, zt - 0.5, zt - 1.0], color=BLK, lw=1.8)
    ax4.plot([T0 + 8, T0 + 1.5], [zt - 1.0, zt - 1.0], color=BLK, lw=1.8)
    ax4.add_patch(Rectangle((T0, zt - 4), TERM_DEPTH, 8, fc="#e5e7eb", ec=INK, lw=1))
    ax4.add_patch(Rectangle((T0, zt - 1.6), TERM_DEPTH, 3.2, fc="none", ec="#b08800", lw=1.4))
    for sy in (T0 + 4, T1 - 4):
        ax4.add_patch(Rectangle((sy - 1.2, zt - 7), 2.4, 5.5, fc="#d0d7de", ec=INK, lw=0.8))
    ax4.plot([T1 - 5, T1 + 8], [zt + 0.4, zt + 0.4], color=BLK, lw=2.6)
    ax4.text(T1 + 8.5, zt + 0.4, "feed wire", va="center", fontsize=7.5)
    ax4.annotate("leg folded back double\n(not tinned: solder creeps\nunder a screw and loosens)", xy=(T0 + 6, zt - 0.6),
                 xytext=(T1 + 8, zt - 11), fontsize=7.5, arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.7))
    ax4.text(T0 - 1, zt - 5, "screws\nface down", ha="right", va="center", fontsize=7, color=MUTED)
    ax4.set_xlim(-30, 45); ax4.set_ylim(zt - 15, SLAB_GAP + 3); ax4.set_aspect("equal"); ax4.axis("off")

    ax3 = fig.add_axes([0.56, 0.0, 0.41, 0.32])
    ax3.set_title("Side section: the supply has to fit under the leg terminals", fontsize=10, fontweight="bold")
    H = BASE_H
    for ox, sup_h, label, ok in ((0, 50, "40 A fan supply ~50 mm", False), (120, SUPPLY_H, f"HiLight 20 A ~{SUPPLY_H} mm", True)):
        c = GRN if ok else RED
        ax3.add_patch(Rectangle((ox, 0), 100, H, fc="#f6f8fa", ec=INK, lw=1.4))
        ax3.add_patch(Rectangle((ox, H - 6), 100, 6, fc="#57606a", ec="none"))
        ax3.add_patch(Rectangle((ox + 6, H - 6 - TERM_H), 88, TERM_H, fc="#9ec5fe", ec="none"))
        ax3.text(ox + 50, H - 6 - TERM_H / 2, f"terminals ~{TERM_H} mm", ha="center", va="center", fontsize=7.5)
        ax3.add_patch(Rectangle((ox + 12, 3), 76, sup_h, fc="#e6f4ea" if ok else "#fde8e8", ec=c, lw=1.2))
        ax3.text(ox + 50, 3 + sup_h / 2, label, ha="center", va="center", fontsize=7.5, color=c)
        for i in range(8):
            ax3.plot([ox + 8 + i * 12] * 2, [H, H + 20], color=INK, lw=0.8)
        ax3.text(ox + 50, H + 23, f"{H} mm base", ha="center", fontsize=9, fontweight="bold", color=INK)
        ax3.text(ox + 50, -6, "fits" if ok else "clash (fan, too tall)", ha="center", va="top", fontsize=8.5, color=c)
    ax3.set_xlim(-5, 225); ax3.set_ylim(-16, 120); ax3.set_aspect("equal"); ax3.axis("off")
    fig.savefig(OUT / "cube-base-layout.png", dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---- PDF: 1:1 templates -----------------------------------------------------------------------

PAGE_W, PAGE_H = 297, 210            # A4 landscape
M_L, M_R, M_T, M_B = 15, 15, 12, 26  # margins; the bottom one holds the label and the check bars
WIN_W, WIN_H = PAGE_W - M_L - M_R, PAGE_H - M_T - M_B


def page_furniture(ax, title):
    ax.text(M_L, 15, title, fontsize=9, fontweight="bold", va="bottom")
    ax.text(M_L, 10.5, "Print at 100 % / actual size, no 'fit to page'. Both bars must measure exactly 100 mm and 50 mm.",
            fontsize=7, va="bottom", color=MUTED)
    bx = PAGE_W - M_R - 100
    ax.add_patch(Rectangle((bx, 17), 100, 2.5, fc=INK, ec="none"))
    for i in range(11):
        ax.plot([bx + 10 * i] * 2, [17, 15.5], color=INK, lw=0.4)
    ax.text(bx + 50, 14.8, "100 mm", ha="center", va="top", fontsize=6.5)
    ax.add_patch(Rectangle((PAGE_W - M_R + 4, 40), 2.2, 50, fc=INK, ec="none"))
    ax.text(PAGE_W - M_R + 3, 65, "50 mm", rotation=90, ha="right", va="center", fontsize=6.5)


def new_page():
    fig = plt.figure(figsize=(PAGE_W / 25.4, PAGE_H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, PAGE_W); ax.set_ylim(0, PAGE_H); ax.axis("off")
    return fig, ax



def tiled(pdf, draw, x0, x1, y0, y1, title, lw=0.5):
    """Draw a 1:1 figure across as many A4 tiles as it needs, with overlap and registration marks."""
    ov = 15
    nx = max(1, math.ceil((x1 - x0 - ov) / (WIN_W - ov)))
    ny = max(1, math.ceil((y1 - y0 - ov) / (WIN_H - ov)))
    total = nx * ny
    marks = [(mx, my) for mx in range(int(math.floor(x0 / 50) * 50), int(x1) + 1, 50)
             for my in range(int(math.floor(y0 / 50) * 50), int(y1) + 1, 50)]
    n = 0
    for j in range(ny - 1, -1, -1):          # top row first
        for i in range(nx):
            n += 1
            wx0 = x0 + i * (WIN_W - ov)
            wy0 = y0 + j * (WIN_H - ov)
            fig = plt.figure(figsize=(PAGE_W / 25.4, PAGE_H / 25.4))
            ax = fig.add_axes([0, 0, 1, 1])
            ax.set_xlim(wx0 - M_L, wx0 - M_L + PAGE_W); ax.set_ylim(wy0 - M_B, wy0 - M_B + PAGE_H); ax.axis("off")
            draw(ax, lw=lw, print_mode=True)
            for mx, my in marks:
                ax.plot([mx - 3, mx + 3], [my, my], color=GOLD, lw=0.4, zorder=20)
                ax.plot([mx, mx], [my - 3, my + 3], color=GOLD, lw=0.4, zorder=20)
            # white out the margins, then frame the window
            px0, py0 = wx0 - M_L, wy0 - M_B
            for r in ((px0, py0, PAGE_W, M_B), (px0, py0 + PAGE_H - M_T, PAGE_W, M_T),
                      (px0, py0, M_L, PAGE_H), (px0 + PAGE_W - M_R, py0, M_R, PAGE_H)):
                ax.add_patch(Rectangle(r[:2], r[2], r[3], fc="white", ec="none", zorder=30))
            ax.add_patch(Rectangle((wx0, wy0), WIN_W, WIN_H, fc="none", ec=MUTED, lw=0.3, ls=(0, (3, 3)), zorder=31))
            # overlap bands
            if i > 0:
                ax.add_patch(Rectangle((wx0, wy0), ov, WIN_H, fc=GOLD, alpha=0.06, ec="none", zorder=31))
            if j < ny - 1:
                ax.add_patch(Rectangle((wx0, wy0 + WIN_H - ov), WIN_W, ov, fc=GOLD, alpha=0.06, ec="none", zorder=31))
            ax.text(px0 + M_L, py0 + 15, f"{title}  ·  sheet {n} of {total} (row {ny - j}, column {i + 1})",
                    fontsize=9, fontweight="bold", va="bottom", zorder=32)
            ax.text(px0 + M_L, py0 + 10.5, "Print at 100 % / actual size. Overlap the shaded bands so the gold crosses meet, then tape.",
                    fontsize=7, va="bottom", color=MUTED, zorder=32)
            bx = px0 + PAGE_W - M_R - 100
            ax.add_patch(Rectangle((bx, py0 + 17), 100, 2.2, fc=INK, ec="none", zorder=32))
            ax.text(bx + 50, py0 + 15.8, "this bar must measure 100 mm", ha="center", va="top", fontsize=6.5, zorder=32)
            pdf.savefig(fig); plt.close(fig)


def row_jig_page(pdf):
    fig, ax = new_page()
    cx = PAGE_W / 2
    # row jig strip
    y = 140
    ax.add_patch(Rectangle((cx - 132, y - 20), 264, 40, fc="none", ec=MUTED, lw=0.4, ls=(0, (3, 2))))
    ax.plot([cx - 132, cx + 132], [y, y], color=MUTED, lw=0.25)
    for i in range(N):
        x = cx - SPAN / 2 + PITCH * i
        ax.add_patch(Circle((x, y), 4.25, fc="none", ec=INK, lw=0.4))
        ax.plot([x - 6, x + 6], [y, y], color=INK, lw=0.3)
        ax.plot([x, x], [y - 10, y + 10], color=GRN, lw=0.35)
        ax.add_patch(Circle((x, y - 7.5), 0.8, fc=GRN, ec="none"))
        ax.add_patch(Circle((x, y), 0.4, fc=INK, ec="none"))
    ax.text(cx - 132, y + 22, "ROW JIG: tape to the strip, centre-punch every cross, drill through "
            "(Ø 8.3–8.5 mm for an 8 mm LED; test in scrap first)", fontsize=7.5, fontweight="bold", va="bottom")
    ax.text(cx, y - 22, "near edge: long leg (DOUT) on the green dot side   ·   ← L rows        R rows →",
            ha="center", va="top", fontsize=7, color=GRN)
    # comb
    y = 92
    ax.add_patch(Rectangle((cx - 132, y - 7), 264, 14, fc="none", ec=MUTED, lw=0.4, ls=(0, (3, 2))))
    for i in range(N):
        x = cx - SPAN / 2 + PITCH * i
        ax.plot([x, x], [y - 7, y + 7], color=INK, lw=0.4)
    ax.text(cx - 132, y + 9, "ASSEMBLY COMB (make 2): saw a kerf on each line, ~8 mm deep, to hold the standing slabs 30 mm apart",
            fontsize=7.5, fontweight="bold", va="bottom")
    # cut gauges
    y = 55
    ax.text(cx - 132, y + 12, "CUT GAUGES (straightened wire): pin a stop block at 0, cut at the mark", fontsize=7.5,
            fontweight="bold", va="bottom")
    gx = cx - 132
    ax.add_patch(Rectangle((gx, y), LINK_CUT, 3, fc=GRN, ec="none"))
    ax.text(gx + LINK_CUT + 2, y + 1.5, f"data link {LINK_CUT} mm (×448, +4 bridges)", va="center", fontsize=7)
    ax.add_patch(Rectangle((gx + 110, y), JUMP_CUT, 3, fc=PURP, ec="none"))
    ax.text(gx + 112 + JUMP_CUT, y + 1.5, f"row jumper {JUMP_CUT} mm (×56)", va="center", fontsize=7)
    ax.text(gx, y - 6, f"Longer pieces: VDD rail {RAIL_CUT['VDD']:.0f} mm (×64) · GND rail {RAIL_CUT['GND']:.0f} mm (×64) · "
            f"vertical {VERT_CUT:.0f} mm in 22 SWG (×40) · DIN lead {DIN_CUT} mm (×4, up slabs). All in bare copper. Mark these on a board with a steel rule.",
            fontsize=7, va="top")
    page_furniture(ax, "RGB LED Cube · jig templates · sheet 1: row jig, assembly comb, cut gauges")
    pdf.savefig(fig); plt.close(fig)


def templates():
    with PdfPages(OUT / "cube-jig-templates.pdf") as pdf:
        row_jig_page(pdf)
        tiled(pdf, draw_slab, GND_X[0] - 8, GND_X[2] + 8, LEG_END - 4, PITCH * (N - 1) + LED_H + 3,
              "Slab frame template (front face up)")
        tiled(pdf, draw_base, -132, 132, -125, 125, "Base top drilling template, 1 mm holes")
        d = pdf.infodict(); d["Title"] = "RGB LED Cube jig templates"


if __name__ == "__main__":
    pinout(); row_build(); row_jig(); slab_frame(); jumper(); slab_pair(); base_layout(); templates()
    print(f"wrote 7 PNGs and cube-jig-templates.pdf to {OUT}")
    print(f"cut lengths: link {LINK_CUT}, VDD rail {RAIL_CUT['VDD']:.0f}, GND rail {RAIL_CUT['GND']:.0f}, vertical {VERT_CUT:.0f}")
