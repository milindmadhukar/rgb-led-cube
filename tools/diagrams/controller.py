"""Controller-board perfboard layout for the RGB LED Cube.

    uv run --with matplotlib tools/diagrams/controller.py docs/attachments [--rows 0.9] [--wire-list]

Writes, for a 7 x 9 cm perfboard (30 columns x 24 rows of holes), both seen from the parts side:
  cube-controller-perfboard.png   which part goes in which hole
  cube-controller-wiring.png      the same, plus every connection drawn hole to hole and numbered
--wire-list prints the numbered wire list as Markdown, for the Obsidian note.
--rows 0.9 redraws for an ESP32 whose header rows are 0.9" (9 holes) apart instead of 1.0".

Holes are named like a chessboard: a row letter (A = top row, X = bottom row) and a column
number (1 = left, 30 = right), as seen from the parts side.
Everything below is in hole coordinates: x = 0..29 left to right, y = 0..23 bottom to top.
"""
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle, Wedge

args = [a for a in sys.argv[1:]]
WIRE_LIST = "--wire-list" in args
ROW_GAP = 9 if ("--rows" in args and args[args.index("--rows") + 1] == "0.9") else 10
pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--rows")]
OUT = Path(pos[0] if pos else "."); OUT.mkdir(parents=True, exist_ok=True)

C, R = 30, 24
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWX"
INK, MUTED = "#1f2328", "#6e7781"
RED, BLK, BLUE, PURP, ORNG, GRN, GOLD = "#cf222e", "#24292f", "#0969da", "#8250df", "#d4580b", "#1a7f37", "#bf8700"
BARE_EDGE, BARE = "#57606a", "#d0d7de"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK})


def hole(p):
    x, y = p
    return f"{LETTERS[R - 1 - round(y)]}{round(x) + 1}"


# ============================================================================ parts and pins
PIN = {}     # ref -> (x, y, short label, long description)
PARTS = []   # drawing info


def pin(ref, x, y, short, desc):
    assert (x, y) not in [(p[0], p[1]) for p in PIN.values()], f"hole {hole((x, y))} used twice ({ref})"
    PIN[ref] = (x, y, short, desc)


# ESP32 DevKit V1 (30-pin), USB pointing at the right edge, chip side up.
UP, LO = 13, 13 - ROW_GAP
ESP_UP = ["23", "22", "TX", "RX", "21", "19", "18", "5", "17", "16", "4", "2", "15", "GND", "3V3"]
ESP_LO = ["EN", "36", "39", "34", "35", "32", "33", "25", "26", "27", "14", "12", "13", "GND", "VIN"]
for i, l in enumerate(ESP_UP):
    pin("E:" + (l if l != "GND" else "GNDu"), 14 + i, UP, l, "ESP32 " + (f"GPIO{l}" if l.isdigit() else l))
for i, l in enumerate(ESP_LO):
    pin("E:" + (l if l != "GND" else "GNDl"), 14 + i, LO, l, "ESP32 " + (f"GPIO{l}" if l.isdigit() else l))
PARTS.append(("esp",))

# SN74AHCT125 level shifters in DIP-14 sockets, notch toward the right edge.
DIP = {1: "1OE", 2: "1A", 3: "1Y", 4: "2OE", 5: "2A", 6: "2Y", 7: "GND", 8: "3Y", 9: "3A", 10: "3OE", 11: "4Y",
       12: "4A", 13: "4OE", 14: "VCC"}
CHIPS = {"U2": 6, "U1": 18}
for u, x0 in CHIPS.items():
    for p in range(8, 15):
        pin(f"{u}.{p}", x0 + p - 8, 15, DIP[p], f"{u} pin {p} ({DIP[p]})")
    for p in range(1, 8):
        pin(f"{u}.{p}", x0 + 7 - p, 18, DIP[p], f"{u} pin {p} ({DIP[p]})")
    PARTS.append(("dip", u, x0))

# Slab outputs: connector position k (left to right) carries slab 7-k.
SLAB_X = {7 - k: 1 + 3 * k for k in range(8)}
for s, x in SLAB_X.items():
    pin(f"R{s + 1}.lo", x, 20, f"R{s + 1}", f"R{s + 1} lower lead")
    pin(f"R{s + 1}.hi", x, 21, "", f"R{s + 1} upper lead")
    pin(f"J{s + 2}.D", x, 22, "D", f"J{s + 2} DATA (slab {s})")
    pin(f"J{s + 2}.G", x + 1, 22, "G", f"J{s + 2} GND")
    PARTS.append(("res", s, x)); PARTS.append(("jst", s, x))

# Power: J1 screw terminal, C1 bulk cap, D1 Schottky, C2/C3 shifter decoupling.
pin("J1.+", 26, 21, "+5V", "J1 +5V"); pin("J1.-", 28, 21, "GND", "J1 GND")
pin("C1.+", 26, 17, "+", "C1 +"); pin("C1.-", 28, 17, "−", "C1 − (stripe)")
pin("D1.A", 29, 22, "A", "D1 anode"); pin("D1.K", 29, 18, "K", "D1 cathode (band)")
pin("C2.a", 25, 15, "", "C2 (U1 100 nF)"); pin("C2.b", 25, 14, "", "C2 other lead")
pin("C3.a", 13, 15, "", "C3 (U2 100 nF)"); pin("C3.b", 13, 14, "", "C3 other lead")
PARTS += [("j1",), ("c1",), ("d1",), ("cap", "C2", 25, 14.5, True), ("cap", "C3", 13, 14.5, True)]

# Front-panel plugs along the bottom edge.
HEADERS = {
    "J12": (11, ["GND", "VCC", "SCL", "SDA"], "OLED", ORNG),
    "J13": (16, ["3V3", "WIPER", "GND"], "knob", ORNG),
    "J10": (19, ["SD", "GND", "L/R", "3V3", "SCK", "WS"], "mic", PURP),
    "J11": (26, ["SW", "GND"], "button", GRN),
}
for j, (x0, pins_, what, col) in HEADERS.items():
    for i, l in enumerate(pins_):
        pin(f"{j}.{l}", x0 + i, 0, l, f"{j} pin {i + 1} ({what} {l})")
    PARTS.append(("hdr", j, x0, len(pins_), what, col))
pin("C4.a", 17, 1, "", "C4 (knob 100 nF), wiper side"); pin("C4.b", 18, 1, "", "C4 GND side")
PARTS.append(("cap", "C4", 17.5, 1, False))


def P(ref):
    return PIN[ref][:2] if isinstance(ref, str) else ref


# ============================================================================ wiring
# kind: "bare" = tinned wire / bent lead on the solder side; "wire" = insulated hook-up wire.
WIRES = []


def wire(kind, a, b, col, via=(), what="", at=0.5):
    """at: where along the wire's longest segment its number tag goes (0 = start, 1 = end)."""
    WIRES.append(dict(kind=kind, a=a, b=b, col=col, via=list(via), what=what, at=at))


# --- bare: buses and links (do these first)
wire("bare", (8, 14), (2, 23), BLK, [(28, 14), (28, 23)], "GND bus: row K from K9 to K29, up column 29, along row A to A3")
wire("bare", "U1.14", "J1.+", RED, [(26, 15)], "+5V: U1 VCC → C2 → along column 27 to C1 + and J1 +")
wire("bare", "E:34", "J13.WIPER", ORNG, [], "knob wiper: GPIO34 → C4 → J13 WIPER")
wire("bare", "E:GNDl", "J11.GND", BLK, [], "GND for the front plugs: ESP32 GND → J11 GND")
for s, x in SLAB_X.items():
    wire("bare", f"R{s + 1}.hi", f"J{s + 2}.D", BLUE, [], "R upper lead → J DATA")
for s, x in SLAB_X.items():
    wire("bare", f"J{s + 2}.G", (x + 1, 23), BLK, [], "J GND → GND bus")
for u, x0 in CHIPS.items():
    wire("bare", f"{u}.10", (x0 + 2, 14), BLK, [], f"{u} 3OE → GND bus")
    wire("bare", f"{u}.13", (x0 + 5, 14), BLK, [], f"{u} 4OE → GND bus")
wire("bare", "U2.14", "C3.a", RED, [], "U2 VCC → C3")
wire("bare", "E:GNDu", (27, 14), BLK, [], "ESP32 GND → GND bus")
wire("bare", "J10.L/R", "J10.GND", BLK, [], "mic L/R → mic GND (left channel)")
wire("bare", "C4.b", "J13.GND", BLK, [], "C4 → knob GND")
# top-row Y outputs sit right under their resistors
for u, s, p in (("U2", 5, 6), ("U2", 4, 3), ("U1", 1, 6), ("U1", 0, 3)):
    wire("bare", f"{u}.{p}", f"R{s + 1}.lo", BLUE, [], f"{u} {DIP[p]} → R{s + 1} (slab {s})")

# --- insulated: shifter enables, power, data, front panel
for u, x0 in CHIPS.items():
    wire("wire", f"{u}.7", f"{u}.10", BLK, [], f"{u} GND pin → 3OE (tied low)", at=0.8)
    wire("wire", f"{u}.4", f"{u}.10", BLK, [], f"{u} 2OE → 3OE (tied low)", at=0.8)
    wire("wire", f"{u}.1", f"{u}.13", BLK, [], f"{u} 1OE → 4OE (tied low)", at=0.8)
wire("wire", "C1.+", "U2.14", RED, [(12, 17)], "+5V to U2 VCC")
wire("wire", "J1.+", "D1.A", RED, [], "+5V to D1 anode")
wire("wire", "D1.K", "E:VIN", RED, [(29, LO)], "D1 cathode to ESP32 VIN")
# data: GPIO -> shifter input
wire("wire", "E:16", "U1.2", BLUE, [(23.5, 14), (23.5, 16.5)], "slab 0 in")
wire("wire", "E:17", "U1.5", BLUE, [(21.5, 15)], "slab 1 in", at=0.75)
wire("wire", "E:18", "U1.9", BLUE, [], "slab 2 in")
wire("wire", "E:19", "U1.12", BLUE, [], "slab 3 in")
wire("wire", "E:23", "U2.2", BLUE, [(13.5, 13.5), (13.5, 16.5)], "slab 4 in")
wire("wire", "E:25", "U2.5", BLUE, [(13, 11), (8.5, 15)], "slab 5 in")
wire("wire", "E:26", "U2.9", BLUE, [(14, 11)], "slab 6 in")
wire("wire", "E:27", "U2.12", BLUE, [(15, 11)], "slab 7 in")
# data: bottom-row shifter outputs -> resistor
wire("wire", "U1.8", "R3.lo", BLUE, [], "slab 2 out")
wire("wire", "U1.11", "R4.lo", BLUE, [(21, 16), (13, 16)], "slab 3 out")
wire("wire", "U2.8", "R7.lo", BLUE, [], "slab 6 out")
wire("wire", "U2.11", "R8.lo", BLUE, [(9, 16), (1, 16)], "slab 7 out")
# front panel
wire("wire", "E:32", "J10.SD", PURP, [], "mic SD")
wire("wire", "E:14", "J10.SCK", PURP, [], "mic SCK")
wire("wire", "E:15", "J10.WS", PURP, [(25.5, 12.5), (25.5, LO - 0.5)], "mic WS")
wire("wire", "E:13", "J11.SW", GRN, [], "button")
wire("wire", "E:22", "J12.SCL", ORNG, [(14.5, 12.5), (14.5, LO - 0.5)], "OLED SCL")
wire("wire", "E:21", "J12.SDA", ORNG, [(15.5, 10), (15.5, LO - 0.5)], "OLED SDA")
wire("wire", "J11.GND", "J10.GND", BLK, [(26.6, -0.45), (20.4, -0.45)], "GND chain → mic")
wire("wire", "J10.GND", "J13.GND", BLK, [(19.6, -0.45), (18.4, -0.45)], "GND chain → knob")
wire("wire", "J13.GND", "J12.GND", BLK, [(17.6, -0.45), (11.4, -0.45)], "GND chain → OLED")
wire("wire", "E:3V3", "J10.3V3", PURP, [(27.5, 12.5), (27.5, -0.95), (22.4, -0.95)], "3V3 → mic")
wire("wire", "J10.3V3", "J13.3V3", PURP, [(21.6, -0.95), (16.4, -0.95)], "3V3 → knob")
wire("wire", "J13.3V3", "J12.VCC", PURP, [(15.6, -0.95), (12.4, -0.95)], "3V3 → OLED")

BARES = [w for w in WIRES if w["kind"] == "bare"]
INSUL = [w for w in WIRES if w["kind"] == "wire"]
for i, w in enumerate(BARES):
    w["id"] = f"B{i + 1}"
for i, w in enumerate(INSUL):
    w["id"] = f"W{i + 1}"


def path(w):
    return [P(w["a"])] + w["via"] + [P(w["b"])]


def length(w):
    pts = path(w)
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


# ============================================================================ checks
def seg_dist(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.dist(p, (ax + t * dx, ay + t * dy))


def lint():
    pads = {r: v[:2] for r, v in PIN.items()}
    bad = 0
    for w in WIRES:
        ends = {P(w["a"]), P(w["b"])}
        pts = path(w)
        for r, p in pads.items():
            if p in ends:
                continue
            # bare wires may pass through holes of their own net only via explicit waypoints
            if any(seg_dist(p, pts[i], pts[i + 1]) < (0.45 if w["kind"] == "bare" else 0.3) for i in range(len(pts) - 1)):
                if w["kind"] == "bare" and p in [tuple(v) for v in w["via"]]:
                    continue
                if w["kind"] == "bare" and r in ("C4.a",) and w["a"] == "E:34":
                    continue  # C4's wiper lead sits on the wiper link on purpose
                if w["kind"] == "bare" and r in ("C2.a", "C1.+") and w["a"] == "U1.14":
                    continue  # C2 and C1 + sit on the +5V link on purpose
                if w["kind"] == "bare" and r in ("J1.-", "C1.-", "C2.b", "C3.b") and w["id"] == "B1":
                    continue  # these leads sit on the GND bus on purpose
                print(f"lint: {w['id']} ({w['what']}) passes over {r} at {hole(p)}", file=sys.stderr)
                bad += 1
    return bad + check_nets()


# What the board must connect, pad by pad. check_nets() rebuilds the nets from the drawn
# wires (a bare wire joins every hole it runs over; an insulated one joins only its two ends)
# and compares.
GND = ["E:GNDu", "E:GNDl", "J1.-", "C1.-", "C2.b", "C3.b", "C4.b", "J10.GND", "J10.L/R", "J11.GND", "J12.GND",
       "J13.GND"] + [f"J{s + 2}.G" for s in range(8)] + [f"{u}.{p}" for u in CHIPS for p in (1, 4, 7, 10, 13)]
NETS = [GND,
        ["J1.+", "C1.+", "C2.a", "U1.14", "U2.14", "C3.a", "D1.A"],
        ["D1.K", "E:VIN"],
        ["E:3V3", "J10.3V3", "J12.VCC", "J13.3V3"],
        ["E:32", "J10.SD"], ["E:14", "J10.SCK"], ["E:15", "J10.WS"], ["E:13", "J11.SW"],
        ["E:22", "J12.SCL"], ["E:21", "J12.SDA"], ["E:34", "C4.a", "J13.WIPER"]]
# slab s: GPIO -> shifter A, shifter Y -> R(s+1), R(s+1) -> J(s+2) DATA
SLAB_IO = {0: ("16", "U1", 2, 3), 1: ("17", "U1", 5, 6), 2: ("18", "U1", 9, 8), 3: ("19", "U1", 12, 11),
           4: ("23", "U2", 2, 3), 5: ("25", "U2", 5, 6), 6: ("26", "U2", 9, 8), 7: ("27", "U2", 12, 11)}
for s, (g, u, a, y) in SLAB_IO.items():
    NETS += [[f"E:{g}", f"{u}.{a}"], [f"{u}.{y}", f"R{s + 1}.lo"], [f"R{s + 1}.hi", f"J{s + 2}.D"]]


def check_nets():
    parent = {}

    def find(h):
        parent.setdefault(h, h)
        while parent[h] != h:
            parent[h] = parent[parent[h]]
            h = parent[h]
        return h

    def join(a, b):
        parent[find(a)] = find(b)

    for w in WIRES:
        pts = path(w)
        if w["kind"] == "wire":
            join(pts[0], pts[-1])
            continue
        for (ax_, ay_), (bx_, by_) in zip(pts, pts[1:]):
            n = round(max(abs(bx_ - ax_), abs(by_ - ay_)))
            holes = [(round(ax_ + (bx_ - ax_) * i / n), round(ay_ + (by_ - ay_) * i / n)) for i in range(n + 1)]
            for h in holes[1:]:
                join(holes[0], h)
    # The ESP32's two GND pins are joined on the module itself; the front-panel plugs take their
    # GND from the lower one (B4), so they reach the main bus through the module.
    join(P("E:GNDu"), P("E:GNDl"))
    pad_net = {r: find(v[:2]) for r, v in PIN.items()}
    bad = 0
    expected = {}
    for i, net in enumerate(NETS):
        for r in net:
            expected[r] = i
        roots = {pad_net[r] for r in net}
        if len(roots) > 1:
            print(f"nets: {net} is split into {len(roots)} pieces", file=sys.stderr); bad += 1
    by_root = {}
    for r, root in pad_net.items():
        by_root.setdefault(root, []).append(r)
    for members in by_root.values():
        if len({expected.get(r, ("alone", r)) for r in members}) > 1:
            print(f"nets: short between {sorted(members)}", file=sys.stderr); bad += 1
    return bad


# ============================================================================ drawing
def board(ax, mirror):
    X = (lambda x: C - 1 - x) if mirror else (lambda x: x)
    ax.add_patch(FancyBboxPatch((-1.3, -1.6), C + 1.6, R + 2.0, boxstyle="round,pad=0.05", fc="#e9dcc0",
                                ec="#9a8455", lw=2, zorder=0))
    for x in range(C):
        for y in range(R):
            ax.add_patch(Circle((X(x), y), 0.2, fc="#c8a96b" if mirror else "#c9b78f", ec="none", zorder=1))
    for x in range(C):
        ax.text(X(x), R + 0.15, str(x + 1), ha="center", va="bottom", fontsize=6.5, color=MUTED)
        ax.text(X(x), -2.0, str(x + 1), ha="center", va="top", fontsize=6.5, color=MUTED)
    for y in range(R):
        for side in (-1.65, C + 0.65):
            ax.text(side, y, LETTERS[R - 1 - y], ha="center", va="center", fontsize=6.5, color=MUTED)
    return X


def draw_parts(ax, X, faint):
    """faint=True draws the parts see-through so the connections on top stay readable."""
    ec, ls = INK, "-"
    fa = 0.28 if faint else 1.0

    def box(x0, y0, x1, y1, fc, lw=1.3, z=2, **kw):
        xa, xb = sorted((X(x0), X(x1)))
        ax.add_patch(Rectangle((xa, y0), xb - xa, y1 - y0, fc=matplotlib.colors.to_rgba(fc, fa), ec=ec, lw=lw,
                               ls=ls, zorder=z, **kw))

    def label(x, y, t, **kw):
        kw.setdefault("fontsize", 8)
        kw.setdefault("ha", "center"); kw.setdefault("va", "center")
        col = kw.pop("color", INK)
        if faint and col in ("white", "#c9d1d9"):
            col = "#1e3a5f"
        ax.text(X(x), y, t, color=col, zorder=8 if not faint else 3, alpha=1.0 if not faint else 0.6, **kw)

    for part in PARTS:
        t = part[0]
        if t == "esp":
            box(10.0, LO - 0.6, 30.4, UP + 0.6, "#1e3a5f", z=1.5)
            box(13.5, UP - 0.45, 28.5, UP + 0.45, "#2d333b", lw=1)
            box(13.5, LO - 0.45, 28.5, LO + 0.45, "#2d333b", lw=1)
            box(28.6, 7.0, 30.4, 9.4 if ROW_GAP == 10 else 8.9, "#c0c4c8", lw=1)
            label(20.5, (UP + LO) / 2 + 1.2, "ESP32 DevKit V1 (30-pin)\non 2 × 1×15 female headers", fontsize=10,
                  fontweight="bold", color="white")
            label(20.5, (UP + LO) / 2 - 1.2, "chip side up · USB → right edge\nantenna end to the left",
                  fontsize=8, color="#c9d1d9")
            label(11.6, (UP + LO) / 2, "antenna", fontsize=7, rotation=90, color="#c9d1d9")
        elif t == "dip":
            _, u, x0 = part
            box(x0 - 0.45, 14.55, x0 + 6.45, 18.45, "#ddf4ff")
            nx = X(x0 + 6.45)
            ax.add_patch(Wedge((nx, 16.5), 0.4, 90, 270, fc="#9fb3c8", ec=ec, zorder=3))
            if faint:
                label(x0 + 3, 16.5, u, fontsize=13, fontweight="bold")
            else:
                label(x0 + 3, 16.5, f"{u}  SN74AHCT125\nnotch → right" if u == "U1" else "U2: leave off\n(4 outputs)",
                      fontsize=8, fontweight="bold", color=INK if u == "U1" else "#8c959f")
        elif t == "res":
            _, s, x = part
            box(x - 0.32, 19.7, x + 0.32, 21.3, "#fff8c5", lw=1.1)
            label(x - 0.75, 20.5, f"R{s + 1}", fontsize=6.8, rotation=90, color=GOLD)
        elif t == "jst":
            _, s, x = part
            box(x - 0.55, 21.55, x + 1.55, 23.45, "#f6f8fa", lw=1.2)
            # 4 outputs since 2026-12-14: J2-J5 each feed a slab pair at its up slab; J6-J9 (and U2) are left off
            text = f"J{s + 2}\nS{2 * s}+{2 * s + 1}" if s < 4 else f"J{s + 2}\nleave off"
            label(x + 0.5, 24.55, text, fontsize=7, fontweight="bold", va="bottom", color=INK if s < 4 else "#8c959f")
        elif t == "j1":
            box(25.4, 19.9, 28.6, 22.5, "#fff1f1")
            label(27, 20.35, "J1  5 V in", fontsize=7, color=RED, fontweight="bold")
        elif t == "c1":
            ax.add_patch(Circle((X(27), 17), 1.55, fc=matplotlib.colors.to_rgba("#ddf4ff", fa), ec=ec, lw=1.3,
                                zorder=2))
            label(27, 17.0, "C1\n470 µF", fontsize=7)
        elif t == "d1":
            box(28.6, 18.6, 29.4, 21.4, "#57606a")
            box(28.6, 18.6, 29.4, 19.0, "#c0c4c8")
            label(29.85, 20, "D1", fontsize=7, rotation=90, color=RED)
        elif t == "cap":
            _, n, x, y, vert = part
            if vert:
                box(x - 0.3, y - 0.35, x + 0.3, y + 0.35, "#ffe8a3", lw=1)
                label(x + 0.6, y, n, fontsize=6.5, rotation=90)
            else:
                box(x - 0.35, y - 0.3, x + 0.35, y + 0.3, "#ffe8a3", lw=1)
                label(x, y + 0.6, n, fontsize=6.5)
        elif t == "hdr":
            _, j, x0, n, what, col = part
            box(x0 - 0.45, -0.45, x0 + n - 0.55, 0.45, "#f6f8fa", lw=1.2)
            label(x0 + (n - 1) / 2, -1.25, f"{j} {what}", fontsize=7.5, fontweight="bold", color=col)


def draw_pads(ax, X, solder):
    """solder=True: label style for the busy wiring view (dark text on white tags)."""
    for ref, (x, y, short, desc) in PIN.items():
        ax.add_patch(Circle((X(x), y), 0.3, fc="white", ec=INK, lw=1.0, zorder=6))
        if not short:
            continue
        if ref.startswith("E:"):
            dy = -0.62 if y == UP else 0.62
            ax.text(X(x), y + dy, short, ha="center", va="center", fontsize=6.3, zorder=9, family="DejaVu Sans Mono",
                    fontweight="bold", color="white" if not solder else INK,
                    bbox=None if not solder else dict(boxstyle="round,pad=0.08", fc="white", ec="none", alpha=0.85))
        elif ref[:2] in ("U1", "U2"):
            dy = -0.55 if y == 15 else 0.55
            ax.text(X(x), y + dy, short, ha="center", va="center", fontsize=5.6, zorder=9,
                    color=INK, bbox=dict(boxstyle="round,pad=0.05", fc="white", ec="none", alpha=0.85))
        elif ref.startswith(("J10", "J11", "J12", "J13")):
            ax.text(X(x), 0.62, short, ha="center", va="center", fontsize=5.6, zorder=9, rotation=90,
                    bbox=dict(boxstyle="round,pad=0.05", fc="white", ec="none", alpha=0.85))
        elif short in ("D", "G"):
            ax.text(X(x), y - 0.55, short, ha="center", va="center", fontsize=5.6, zorder=9, color=MUTED)
        elif ref.startswith(("J1", "C1", "D1")):
            ax.text(X(x) + 0.5, y + 0.5, short, fontsize=6,
                    ha="center", zorder=9, color=RED if short in ("+", "+5V", "A") else INK)


def draw_wires(ax, X):
    for w in BARES:
        pts = [(X(x), y) for x, y in path(w)]
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color=BARE_EDGE, lw=6.2, solid_capstyle="round", solid_joinstyle="round", zorder=4)
        ax.plot(xs, ys, color=BARE, lw=4.0, solid_capstyle="round", solid_joinstyle="round", zorder=4.1)
        ax.plot(xs, ys, color=w["col"], lw=1.0, alpha=0.8, zorder=4.2)
    for w in INSUL:
        pts = [(X(x), y) for x, y in path(w)]
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color="white", lw=5.0, solid_capstyle="round", solid_joinstyle="round", zorder=5)
        ax.plot(xs, ys, color=w["col"], lw=2.4, solid_capstyle="round", solid_joinstyle="round", zorder=5.1)
    # labels last, at the middle of each wire's longest segment
    for w in WIRES:
        pts = [(X(x), y) for x, y in path(w)]
        segs = [(math.dist(pts[i], pts[i + 1]), i) for i in range(len(pts) - 1)]
        L, i = max(segs)
        if w["kind"] == "bare" and length(w) < 1.6:
            continue
        f = w["at"]
        mx, my = pts[i][0] + f * (pts[i + 1][0] - pts[i][0]), pts[i][1] + f * (pts[i + 1][1] - pts[i][1])
        ax.text(mx, my, w["id"], ha="center", va="center", fontsize=6.6, fontweight="bold", zorder=12,
                color=w["col"] if w["kind"] == "wire" else INK,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=w["col"], lw=1.1))


def legend(ax, items, y):
    x = -1.0
    for kind, col, text in items:
        if kind == "bare":
            ax.plot([x, x + 1.0], [y, y], color=BARE_EDGE, lw=6.2); ax.plot([x, x + 1.0], [y, y], color=BARE, lw=4)
        else:
            ax.plot([x, x + 1.0], [y, y], color=col, lw=2.6)
        ax.text(x + 1.25, y, text, va="center", fontsize=8.3)
        x += 1.6 + len(text) * 0.19


def figure(title):
    fig, ax = plt.subplots(figsize=(17, 15.6))
    ax.set_xlim(-2.4, C + 1.4); ax.set_ylim(-4.6, R + 2.6); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, fontsize=13.5, fontweight="bold")
    return fig, ax


def save(fig, name):
    fig.savefig(OUT / name, dpi=140, bbox_inches="tight", pad_inches=0.2, facecolor="white")
    plt.close(fig)
    print("wrote", OUT / name, file=sys.stderr)


def placement():
    fig, ax = figure("Controller board, parts side: put each part in the holes shown  "
                     f"(ESP32 header rows {ROW_GAP} holes apart)")
    X = board(ax, mirror=False)
    draw_parts(ax, X, faint=False)
    draw_pads(ax, X, solder=False)
    ax.text(C / 2 - 0.5, -3.3, "Rows A–X top to bottom, columns 1–30 left to right. Resistors stand upright: body on "
            "the lower hole, lead bent over to the upper one.\nThe connections are on the next drawing and in "
            "the wire list.", ha="center", va="top", fontsize=8.6, color=MUTED)
    save(fig, "cube-controller-perfboard.png")


def wiring():
    fig, ax = figure("Controller board, parts side: placement and every connection")
    X = board(ax, mirror=False)
    draw_parts(ax, X, faint=True)
    draw_wires(ax, X)
    draw_pads(ax, X, solder=True)
    legend(ax, [("bare", None, "bare tinned wire / bent lead (B#)"), ("wire", BLUE, "LED data"),
                ("wire", RED, "+5 V"), ("wire", BLK, "GND"), ("wire", PURP, "mic / 3V3"),
                ("wire", ORNG, "OLED / knob"), ("wire", GRN, "button")], -3.3)
    ax.text(C / 2 - 0.5, -4.1, "Same view as the placement drawing. Each line is one connection between the two holes "
            "it touches. Grey B# = bare link (tinned wire or a bent lead), coloured W# = insulated wire.\n"
            "Do the B# links first, then W1 onward, ticking them off in the wire list.", ha="center", va="top",
            fontsize=8.6, color=MUTED)
    save(fig, "cube-controller-wiring.png")


COLNAME = {BLUE: "blue", RED: "red", BLK: "black", PURP: "purple", ORNG: "orange", GRN: "green"}


def wire_list():
    print("**Bare links** (tinned wire, or a component lead bent over to the next hole). Do these first.\n")
    print("| # | From | To | What |")
    print("|---|---|---|---|")
    for w in BARES:
        a, b = P(w["a"]), P(w["b"])
        da = PIN[w["a"]][3] if isinstance(w["a"], str) else "bus"
        db = PIN[w["b"]][3] if isinstance(w["b"], str) else "GND bus"
        via = " → ".join(hole(v) for v in w["via"])
        print(f"| {w['id']} | {da} **{hole(a)}** | {db} **{hole(b)}** | {w['what']}"
              + (f" (via {via})" if via else "") + " |")
    print("\n**Insulated wires** (cut lengths include ~5 mm strip at each end).\n")
    print("| # | From | To | Colour | Cut | What |")
    print("|---|---|---|---|---|---|")
    for w in INSUL:
        a, b = P(w["a"]), P(w["b"])
        cut = 5 * math.ceil((length(w) * 2.54 + 12) / 5)
        print(f"| {w['id']} | {PIN[w['a']][3]} **{hole(a)}** | {PIN[w['b']][3]} **{hole(b)}** | "
              f"{COLNAME[w['col']]} | {cut} mm | {w['what']} |")


if __name__ == "__main__":
    n = lint()
    if WIRE_LIST:
        wire_list()
    else:
        placement()
        wiring()
    if n:
        sys.exit(f"lint: {n} problem(s)")
