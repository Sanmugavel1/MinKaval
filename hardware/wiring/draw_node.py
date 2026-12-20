#!/usr/bin/env python3
"""Breadboard wiring drawing for the MinKaval PoC NODE (writes node_wiring.svg).

Layout matches firmware/minkaval_node.ino. Every hole used is listed in HOLES
so the picture and the placement table come from the same data.
"""
import math, json, os

P = 36                      # 0.1 inch hole pitch in px
OUT = os.path.dirname(os.path.abspath(__file__))
svg = []
def add(s): svg.append(s)

# ---------------- breadboard geometry ----------------
BX, BY = 760, 360
BW = 60 + 29 * P + 60
OFF = 0                     # first column shown = OFF + 1 (the sound section shows 33-62)
def cx(n): return BX + 60 + (n - 1 - OFF) * P
ROWS = "abcdefghij"
def ry(r):
    i = ROWS.index(r)
    yA = BY + 134
    return yA + i * P if i < 5 else yA + 4 * P + 3 * P + (i - 5) * P
RAIL = {"T-": BY + 34, "T+": BY + 70, "B+": ry("j") + 64, "B-": ry("j") + 100}
BH = RAIL["B-"] + 34 - BY
RAIL_COLS = [n for n in range(1, 31) if n % 6 != 0]
def hole(h):                       # "c12" -> (x, y)
    return cx(int(h[1:])), ry(h[0])
def rail(name, col):               # nearest real rail hole
    c = min(RAIL_COLS, key=lambda k: abs(k - col))
    return cx(c), RAIL[name]

def breadboard():
    add(f'<rect x="{BX+4}" y="{BY+6}" width="{BW}" height="{BH}" rx="10" fill="#c9c3b4"/>')
    add(f'<rect x="{BX}" y="{BY}" width="{BW}" height="{BH}" rx="10" fill="#f3f0e8" stroke="#cfc8b8" stroke-width="2"/>')
    # centre channel
    ce, cf = ry("e"), ry("f")
    add(f'<rect x="{BX+10}" y="{ce+P*0.95}" width="{BW-20}" height="{cf-ce-P*1.9}" fill="#e2ddd0"/>')
    # rail stripes
    for name, col in (("T-", "#2f63c4"), ("T+", "#d23b30"), ("B+", "#d23b30"), ("B-", "#2f63c4")):
        y = RAIL[name]
        off = -17 if name in ("T-", "B+") else 17
        if name == "B+": off = -17
        if name == "B-": off = 17
        add(f'<line x1="{BX+40}" y1="{y+off}" x2="{BX+BW-40}" y2="{y+off}" stroke="{col}" stroke-width="2.5"/>')
        sym = "+" if "+" in name else "−"
        for xx in (BX + 22, BX + BW - 22):
            add(f'<text x="{xx}" y="{y+7}" font-size="22" font-weight="700" fill="{col}" text-anchor="middle">{sym}</text>')
        for c in RAIL_COLS:
            hole_px(cx(c + OFF), y)
    for r in ROWS:
        for n in range(1 + OFF, 31 + OFF):
            hole_px(cx(n), ry(r))
        for xx in (BX + 30, BX + BW - 30):
            add(f'<text x="{xx}" y="{ry(r)+6}" font-size="15" fill="#8a8274" text-anchor="middle">{r}</text>')
    for n in range(1 + OFF, 31 + OFF):
        if n == 1 or n % 5 == 0:
            for yy in (ry("a") - 26, ry("j") + 36):
                add(f'<text x="{cx(n)}" y="{yy}" font-size="14" fill="#8a8274" text-anchor="middle">{n}</text>')

def hole_px(x, y):
    add(f'<rect x="{x-6}" y="{y-6}" width="12" height="12" rx="2" fill="#3b3a36"/>')
    add(f'<rect x="{x-6}" y="{y-6}" width="12" height="3" fill="#1f1e1b"/>')

# ---------------- parts ----------------
BANDS = {"black": "#1b1b1b", "brown": "#7a3b12", "red": "#d1231d", "orange": "#ee7a12",
         "yellow": "#f2d014", "green": "#2a9a3c", "gold": "#c9a227", "blue": "#1f4fc4", "violet": "#8e44ad", "grey": "#8d8d8d"}
CODE = {"1k": ("brown", "black", "red"), "10k": ("brown", "black", "orange"),
        "20k": ("red", "black", "orange"), "1M": ("brown", "black", "green"),
        "220k": ("red", "red", "yellow"), "220": ("red", "red", "brown"), "47": ("yellow", "violet", "black")}
LABEL = {"1k": "1 kΩ", "10k": "10 kΩ", "20k": "20 kΩ", "1M": "1 MΩ", "220k": "220 kΩ", "220": "220 Ω", "47": "47 Ω"}

def lead(x1, y1, x2, y2):
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#9aa0a6" stroke-width="3.2" stroke-linecap="round"/>')
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#e8ebee" stroke-width="1.1" stroke-linecap="round"/>')

def resistor(h1, h2, val, tag_dy=-20):
    (x1, y1), (x2, y2) = hole(h1), hole(h2)
    lead(x1, y1, x2, y2)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    L = 58
    add(f'<g transform="translate({mx},{my})">')
    add(f'<rect x="{-L/2+2}" y="-8" width="{L}" height="18" rx="8" fill="#000" opacity=".18"/>')
    add(f'<rect x="{-L/2}" y="-10" width="{L}" height="20" rx="9" fill="#e3c99a" stroke="#b79c6c"/>')
    add(f'<rect x="{-L/2+5}" y="-8" width="{L-10}" height="5" rx="2" fill="#f4e4c3" opacity=".8"/>')
    for i, b in enumerate(CODE[val] + ("gold",)):
        bx = -L/2 + 10 + i * 9 + (8 if i == 3 else 0)
        add(f'<rect x="{bx}" y="-10" width="5" height="20" fill="{BANDS[b]}"/>')
    add('</g>')
    add(f'<text x="{mx}" y="{my+tag_dy}" font-size="14" font-weight="700" fill="#5a3d10" text-anchor="middle">{LABEL[val]}</text>')

def electrolytic(hneg, hpos, label="10 µF", tag_dy=-30, tag_dx=0):
    (xn, yn), (xp, yp) = hole(hneg), hole(hpos)
    mx, my = (xn + xp) / 2, (yn + yp) / 2
    lead(xn, yn, mx - 10, my); lead(xp, yp, mx + 10, my)
    r = 22
    add(f'<circle cx="{mx+2}" cy="{my+3}" r="{r}" fill="#000" opacity=".2"/>')
    add(f'<circle cx="{mx}" cy="{my}" r="{r}" fill="#1d3f8a" stroke="#122a5e" stroke-width="2"/>')
    # minus stripe on the negative side
    side = -1 if xn < xp else 1
    add(f'<path d="M{mx+side*r*0.45},{my-r*0.89} A{r},{r} 0 0,{0 if side<0 else 1} {mx+side*r*0.45},{my+r*0.89} Z" fill="#c9ced8"/>')
    add(f'<text x="{mx+side*r*0.72}" y="{my+5}" font-size="15" font-weight="700" fill="#1d3f8a" text-anchor="middle">−</text>')
    add(f'<circle cx="{mx}" cy="{my}" r="{r*0.5}" fill="none" stroke="#8fa3cc" stroke-width="1.5"/>')
    add(f'<text x="{mx+tag_dx}" y="{my+tag_dy}" font-size="14" font-weight="700" fill="#1d3f8a" text-anchor="middle">{label}</text>')

def ceramic(h1, h2, code, label, tag_dy=24):
    (x1, y1), (x2, y2) = hole(h1), hole(h2)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    lead(x1, y1, mx - 6, my); lead(x2, y2, mx + 6, my)
    add(f'<ellipse cx="{mx+2}" cy="{my+3}" rx="19" ry="15" fill="#000" opacity=".2"/>')
    add(f'<ellipse cx="{mx}" cy="{my}" rx="19" ry="15" fill="#e0912f" stroke="#a5621a" stroke-width="1.5"/>')
    add(f'<text x="{mx}" y="{my+5}" font-size="12" font-weight="700" fill="#4a2a05" text-anchor="middle">{code}</text>')
    add(f'<text x="{mx}" y="{my+tag_dy}" font-size="14" font-weight="700" fill="#8a4b0f" text-anchor="middle">{label}</text>')

# ---------------- wires ----------------
def rounded(pts, r=16):
    d = f"M{pts[0][0]},{pts[0][1]}"
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        def towards(ax, ay, bx, by, dist):
            L = math.hypot(bx - ax, by - ay) or 1
            dd = min(dist, L / 2)
            return ax + (bx - ax) * dd / L, ay + (by - ay) * dd / L
        ax, ay = towards(x1, y1, x0, y0, r)
        bx, by = towards(x1, y1, x2, y2, r)
        d += f" L{ax:.1f},{ay:.1f} Q{x1},{y1} {bx:.1f},{by:.1f}"
    d += f" L{pts[-1][0]},{pts[-1][1]}"
    return d

WIRE_LAYER = []
def wire(pts, col, name=None, tag_at=None, tag_side="up"):
    d = rounded(pts)
    w = [f'<path d="{d}" fill="none" stroke="#000" stroke-opacity=".22" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" transform="translate(2,3)"/>',
         f'<path d="{d}" fill="none" stroke="{shade(col)}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>',
         f'<path d="{d}" fill="none" stroke="{col}" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/>',
         f'<path d="{d}" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="1.6" stroke-linecap="round" transform="translate(-1,-1.2)"/>']
    for (x, y) in (pts[0], pts[-1]):       # pin ends
        w.append(f'<rect x="{x-5}" y="{y-5}" width="10" height="10" rx="1.5" fill="#55595e" stroke="#2c2f33"/>')
    WIRE_LAYER.extend(w)
    if name and tag_at:
        tag(*tag_at, name, col, tag_side)

def shade(hexcol):
    h = hexcol.lstrip("#")
    r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r*.6), int(g*.6), int(b*.6))

TAGS = []
def tag(x, y, text, col, side="up"):
    w = 9 + 8.6 * len(text)
    dy = {"up": -30, "down": 30, "up2": -58, "down2": 58, "left": 0, "right": 0}[side]
    dx = {"left": -w/2 - 12, "right": w/2 + 12}.get(side, 0)
    tx, ty = x + dx, y + dy
    dark = col.lower() in ("#111111", "#1a1a1a", "#7a3b12", "#4b2a83", "#1f4fc4", "#0b6e4f", "#8a1c1c", "#6b6b6b", "#2a9a3c")
    TAGS.append(f'<rect x="{tx-w/2}" y="{ty-12}" width="{w}" height="24" rx="5" fill="{col}" stroke="{shade(col)}" stroke-width="1.5"/>'
                f'<text x="{tx}" y="{ty+5}" font-size="14" font-weight="700" fill="{"#fff" if dark else "#111"}" text-anchor="middle">{text}</text>')

# ---------------- ESP32 DevKit V1 (30 pin), vertical, antenna up ----------------
EX, EY = 190, 480
LEFT = ["EN", "VP", "VN", "D34", "D35", "D32", "D33", "D25", "D26", "D27", "D14", "D12", "D13", "GND", "VIN"]
RIGHT = ["D23", "D22", "TX0", "RX0", "D21", "D19", "D18", "D5", "TX2", "RX2", "D4", "D2", "D15", "GND", "3V3"]
def epin(side, name):
    lst = LEFT if side == "L" else RIGHT
    return (EX if side == "L" else EX + 10 * P), EY + lst.index(name) * P

def esp32(title="NODE ESP32"):
    x0, y0, w, h = EX - 30, EY - 170, 10 * P + 60, 14 * P + 260
    add(f'<rect x="{x0+5}" y="{y0+7}" width="{w}" height="{h}" rx="10" fill="#000" opacity=".25"/>')
    add(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="10" fill="#1c1d21" stroke="#000"/>')
    # WROOM module
    mx, my, mw, mh = x0 + 62, y0 + 18, w - 124, 300
    add(f'<rect x="{mx}" y="{my}" width="{mw}" height="{mh}" rx="4" fill="#2a2b30"/>')
    add(f'<path d="M{mx+20},{my+18} h{mw-40} v18 h-{mw-60} v18 h{mw-60} v18 h-{mw-60}" fill="none" stroke="#c9a227" stroke-width="5"/>')
    add(f'<rect x="{mx+12}" y="{my+92}" width="{mw-24}" height="{mh-104}" rx="3" fill="#c7ccd1" stroke="#8d949b"/>')
    add(f'<text x="{mx+mw/2}" y="{my+165}" font-size="17" font-weight="700" fill="#3a3f45" text-anchor="middle">ESP-WROOM-32</text>')
    add(f'<text x="{mx+mw/2}" y="{my+190}" font-size="12" fill="#555" text-anchor="middle">(30-pin DevKit V1)</text>')
    # USB + buttons
    ub = y0 + h
    add(f'<rect x="{x0+w/2-40}" y="{ub-38}" width="80" height="44" rx="5" fill="#b8bec5" stroke="#6e757c"/>')
    add(f'<text x="{x0+w/2}" y="{ub+30}" font-size="13" fill="#444" text-anchor="middle">micro-USB (to power bank / laptop)</text>')
    for bx, lab in ((x0 + 74, "EN"), (x0 + w - 74, "BOOT")):
        add(f'<rect x="{bx-17}" y="{ub-70}" width="34" height="26" rx="3" fill="#d9d9d9" stroke="#777"/><circle cx="{bx}" cy="{ub-57}" r="7" fill="#333"/>')
        add(f'<text x="{bx}" y="{ub-78}" font-size="11" fill="#ddd" text-anchor="middle">{lab}</text>')
    add(f'<circle cx="{x0+w/2+60}" cy="{ub-110}" r="6" fill="#4fa3ff"/><text x="{x0+w/2+60}" y="{ub-122}" font-size="11" fill="#ddd" text-anchor="middle">LED GPIO2</text>')
    add(f'<text x="{x0+w/2}" y="{y0-14}" font-size="22" font-weight="700" fill="#111" text-anchor="middle">{title}</text>')
    for side, lst in (("L", LEFT), ("R", RIGHT)):
        for i, nm in enumerate(lst):
            px, py = epin(side, nm)
            add(f'<rect x="{px-8}" y="{py-8}" width="16" height="16" fill="#111" stroke="#c9a227" stroke-width="2"/>')
            add(f'<circle cx="{px}" cy="{py}" r="3.5" fill="#d8b84a"/>')
            tx = px + 16 if side == "L" else px - 16
            add(f'<text x="{tx}" y="{py+5}" font-size="14" font-weight="700" fill="#fff" text-anchor="{"start" if side=="L" else "end"}">{nm}</text>')

# ---------------- NodeMCU V2/V3 (ESP8266, 30 pin), vertical, antenna up ----------------
NM_L = ["A0", "RSV", "RSV", "SD3", "SD2", "SD1", "CMD", "SD0", "CLK", "GND", "3V3", "EN", "RST", "GND", "VIN"]
NM_R = ["D0", "D1", "D2", "D3", "D4", "3V3", "GND", "D5", "D6", "D7", "D8", "RX", "TX", "GND", "3V3"]
def npin(side, name):              # first pin with that name, counted from the antenna end
    lst = NM_L if side == "L" else NM_R
    return (EX if side == "L" else EX + 10 * P), EY + lst.index(name) * P

def nodemcu():
    x0, y0, w, h = EX - 30, EY - 170, 10 * P + 60, 14 * P + 260
    add(f'<rect x="{x0+5}" y="{y0+7}" width="{w}" height="{h}" rx="10" fill="#000" opacity=".25"/>')
    add(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="10" fill="#1f2a44" stroke="#000"/>')
    mx, my, mw, mh = x0 + 100, y0 + 18, w - 200, 300
    add(f'<rect x="{mx}" y="{my}" width="{mw}" height="{mh}" rx="4" fill="#15326b"/>')
    add(f'<path d="M{mx+20},{my+18} h{mw-40} v18 h-{mw-60} v18 h{mw-60} v18 h-{mw-60}" fill="none" stroke="#c9a227" stroke-width="5"/>')
    add(f'<rect x="{mx+12}" y="{my+92}" width="{mw-24}" height="{mh-104}" rx="3" fill="#c7ccd1" stroke="#8d949b"/>')
    add(f'<text x="{mx+mw/2}" y="{my+175}" font-size="17" font-weight="700" fill="#3a3f45" text-anchor="middle">ESP8266MOD</text>')
    add(f'<text x="{mx+mw/2}" y="{my+198}" font-size="12" fill="#555" text-anchor="middle">(ESP-12E / 12F)</text>')
    ub = y0 + h
    add(f'<rect x="{x0+w/2-40}" y="{ub-38}" width="80" height="44" rx="5" fill="#b8bec5" stroke="#6e757c"/>')
    add(f'<text x="{x0+w/2}" y="{ub+30}" font-size="13" fill="#444" text-anchor="middle">USB (to the laptop)</text>')
    for bx, lab in ((x0 + w/2 - 80, "RST"), (x0 + w/2 + 80, "FLASH")):
        add(f'<rect x="{bx-17}" y="{ub-70}" width="34" height="26" rx="3" fill="#d9d9d9" stroke="#777"/><circle cx="{bx}" cy="{ub-57}" r="7" fill="#333"/>')
        add(f'<text x="{bx}" y="{ub-78}" font-size="11" fill="#ddd" text-anchor="middle">{lab}</text>')
    add(f'<text x="{x0+w/2}" y="{y0-14}" font-size="22" font-weight="700" fill="#111" text-anchor="middle">STATION - NodeMCU (ESP8266)</text>')
    for side, lst in (("L", NM_L), ("R", NM_R)):
        for i, nm in enumerate(lst):
            px, py = (EX if side == "L" else EX + 10 * P), EY + i * P
            add(f'<rect x="{px-8}" y="{py-8}" width="16" height="16" fill="#111" stroke="#c9a227" stroke-width="2"/>')
            add(f'<circle cx="{px}" cy="{py}" r="3.5" fill="#d8b84a"/>')
            tx = px + 16 if side == "L" else px - 16
            add(f'<text x="{tx}" y="{py+5}" font-size="14" font-weight="700" fill="#fff" text-anchor="{"start" if side=="L" else "end"}">{nm}</text>')

# ---------------- Ra-02 LoRa (drawn 2x size) ----------------
LX, LY = 250, 1300
LORA_L = ["ANT", "GND", "3.3V", "RESET", "DIO0", "DIO1", "DIO2", "DIO3"]
LORA_R = ["GND", "NSS", "MOSI", "MISO", "SCK", "DIO5", "DIO4", "GND"]
LP = 30
def lpin(side, name, nth=0):
    lst = LORA_L if side == "L" else LORA_R
    idx = [i for i, n in enumerate(lst) if n == name][nth]
    return (LX if side == "L" else LX + 230), LY + 40 + idx * LP

def lora(label="LoRa Ra-02 (SX1278, 433 MHz)"):
    add(f'<rect x="{LX+5}" y="{LY+5}" width="230" height="290" rx="6" fill="#000" opacity=".22"/>')
    add(f'<rect x="{LX}" y="{LY}" width="230" height="290" rx="6" fill="#1e6b3a" stroke="#0f3d20"/>')
    add(f'<rect x="{LX+30}" y="{LY+26}" width="170" height="220" rx="4" fill="#cfd4d9" stroke="#8a9198"/>')
    add(f'<text x="{LX+115}" y="{LY+120}" font-size="22" font-weight="700" fill="#4a5057" text-anchor="middle">Ra-02</text>')
    add(f'<text x="{LX+115}" y="{LY+146}" font-size="13" fill="#4a5057" text-anchor="middle">SX1278</text>')
    add(f'<circle cx="{LX+190}" cy="{LY+268}" r="9" fill="#d8b84a" stroke="#7b6420"/><text x="{LX+168}" y="{LY+273}" font-size="11" fill="#fff" text-anchor="end">IPEX ant.</text>')
    add(f'<text x="{LX+115}" y="{LY+320}" font-size="15" font-weight="700" fill="#111" text-anchor="middle">{label}</text>')
    add(f'<text x="{LX+115}" y="{LY+340}" font-size="12" fill="#555" text-anchor="middle">drawn 2x size · follow the labels printed on your module</text>')
    for side, lst in (("L", LORA_L), ("R", LORA_R)):
        for i, nm in enumerate(lst):
            px, py = (LX if side == "L" else LX + 230), LY + 40 + i * LP
            add(f'<rect x="{px-7}" y="{py-6}" width="14" height="12" rx="2" fill="#d8b84a" stroke="#7b6420"/>')
            add(f'<text x="{px+(12 if side=="L" else -12)}" y="{py+4}" font-size="11" font-weight="700" fill="#fff" text-anchor="{"start" if side=="L" else "end"}">{nm}</text>')

# ---------------- sound section: ESP32 pins -> 6 resistors -> speaker (no amplifier) ----------------
def sound():
    breadboard()
    for a, b, dy in (("b35", "b41", -15), ("c36", "c41", -14), ("d37", "d41", 25),
                     ("i35", "i41", 25), ("h36", "h41", 25), ("g37", "g41", -15)):
        resistor(a, b, "47", dy)
    sx, sy = 2080, (ry("e") + ry("f")) / 2
    add(f'<circle cx="{sx+4}" cy="{sy+5}" r="90" fill="#000" opacity=".2"/><circle cx="{sx}" cy="{sy}" r="90" fill="#2b2b2b" stroke="#111" stroke-width="3"/>')
    add(f'<circle cx="{sx}" cy="{sy}" r="62" fill="#444"/><circle cx="{sx}" cy="{sy}" r="22" fill="#222"/>')
    add(f'<text x="{sx}" y="{sy+120}" font-size="17" font-weight="700" fill="#111" text-anchor="middle">8 Ω speaker</text>')
    s1, s2 = (sx - 30, sy - 78), (sx + 30, sy + 78)
    for pin, h, k, col in (("D32", "a35", 0, C["g16"]), ("D33", "a36", 1, C["g34"]), ("D26", "a37", 2, C["g26"])):
        wire(to_top(epin("L", pin), h, k, LL(k)), col, f"{pin} → {h}", (hole(h)[0] - 150 + 130 * k, TOP(k)), "up")
    wire(to_bot(epin("R", "D4"), "j35", 0, RL(3)), C["g35"], "D4 → j35", (hole("j35")[0] - 150, BOT(0)), "down")
    wire(to_bot(epin("R", "D15"), "j36", 1, RL(2)), C["g21"], "D15 → j36", (hole("j35")[0] - 20, BOT(1)), "down")
    wire(to_bot(epin("L", "D13"), "j37", 2, LL(0)), C["vin"], "D13 → j37", (hole("j35")[0] + 110, BOT(2)), "down")
    (ax, ay), (bx, by) = hole("a41"), hole("j41")
    wire([(ax, ay), (ax, 330), (s1[0], 330), s1], C["red"], "a41 → speaker wire 1", (1500, 330), "up")
    wire([(bx, by), (bx, 1080), (s2[0], 1080), s2], C["blk"], "j41 → speaker wire 2", (1640, 1080), "down")
    return s1, s2

# ---------------- tank with rods (side view) ----------------
TX0, TY0 = 2030, 420
def tank():
    w, h = 470, 560
    add(f'<text x="{TX0+w/2}" y="{TY0-40}" font-size="20" font-weight="700" fill="#111" text-anchor="middle">Model water tank (side view)</text>')
    add(f'<rect x="{TX0}" y="{TY0+170}" width="{w}" height="{h-170}" fill="#cfe6f7"/>')
    add(f'<rect x="{TX0}" y="{TY0}" width="{w}" height="{h}" fill="none" stroke="#7aa3c2" stroke-width="4"/>')
    add(f'<path d="M{TX0},{TY0+170} q30,-8 60,0 t60,0 t60,0 t60,0 t60,0 t60,0 t60,0 t50,0" fill="none" stroke="#5f98c4" stroke-width="2"/>')
    add(f'<text x="{TX0+w-12}" y="{TY0+h-14}" font-size="14" fill="#3f7099" text-anchor="end">water</text>')
    # pillar box
    add(f'<rect x="{TX0+18}" y="{TY0+40}" width="80" height="120" rx="4" fill="#b9c0c8" stroke="#5d6670" stroke-width="2"/>')
    add(f'<text x="{TX0+58}" y="{TY0+30}" font-size="13" font-weight="700" fill="#333" text-anchor="middle">pillar box</text>')
    rods = {}
    for i, (nm, x) in enumerate((("S1", TX0 + 180), ("S2", TX0 + 300), ("REF", TX0 + 420))):
        add(f'<rect x="{x-6}" y="{TY0+60}" width="12" height="{h-110}" rx="3" fill="#9aa2aa" stroke="#626a72"/>')
        add(f'<rect x="{x-4}" y="{TY0+62}" width="3" height="{h-114}" fill="#d9dee3"/>')
        add(f'<text x="{x}" y="{TY0+h+26}" font-size="16" font-weight="700" fill="#111" text-anchor="middle">{nm} rod</text>')
        add(f'<rect x="{x-11}" y="{TY0+66}" width="22" height="16" rx="3" fill="#c0392b"/>')   # croc clip
        rods[nm] = (x, TY0 + 74)
    # fault wire (scrap copper) from pillar box into water
    add(f'<path d="M{TX0+58},{TY0+160} C{TX0+60},{TY0+230} {TX0+80},{TY0+300} {TX0+95},{TY0+380}" fill="none" stroke="#c87533" stroke-width="5"/>')
    add(f'<text x="{TX0+105}" y="{TY0+400}" font-size="13" fill="#7a3d0b">bare copper</text><text x="{TX0+105}" y="{TY0+416}" font-size="13" fill="#7a3d0b">"leak" wire</text>')
    rods["F"] = (TX0 + 58, TY0 + 60)
    add(f'<text x="{TX0+w/2}" y="{TY0+h+52}" font-size="13" fill="#555" text-anchor="middle">rods 8-12 cm apart, same depth, not touching</text>')
    return rods

# ============================ BUILD ============================
C = dict(g25="#ff8c1a", g26="#8e44ad", g34="#f4d03f", g35="#4fc3f7", g16="#2a9a3c", g17="#7bd389",
         g21="#1f4fc4", g22="#90b4ff", red="#d32f2f", blk="#1a1a1a", vin="#8a1c1c",
         sck="#f5f5f5", miso="#7a3b12", mosi="#c39bd3", nss="#9e9e9e", rst="#f48fb1", dio="#0b6e4f")
TOP = lambda k: 272 - k * 18
BOT = lambda k: 1130 + k * 18
RL = lambda k: EX + 10 * P + 34 + k * 16
LL = lambda k: EX - 48 - k * 16

def landing(h, text, col, side):
    """dashed ring on a hole + tag: 'a wire lands here' (used in step 1)."""
    x, y = hole(h)
    TAGS.append(f'<circle cx="{x}" cy="{y}" r="13" fill="none" stroke="{col}" stroke-width="4" stroke-dasharray="5 3"/>')
    tag(x, y, text, col, side)

def build(groups):
    global svg, WIRE_LAYER, TAGS, OFF
    svg, WIRE_LAYER, TAGS = [], [], []
    g = set(groups)
    OFF = 32 if "sound" in g else 0
    if "sound" in g:
        esp32(); sound()
        for s_ in WIRE_LAYER + TAGS: add(s_)
        return "\n".join(svg)
    if "noboard" not in g: board_parts()
    if "esp" in g: esp32()
    if "nodemcu" in g: nodemcu()
    if "lora_mod" in g: lora()
    rods = tank() if "tank" in g else None
    if "station" in g:
        # SPI side: straight down the right-hand side
        for pin, ln, col, k in (("D5", "SCK", C["sck"], 0), ("D6", "MISO", C["miso"], 1),
                                ("D7", "MOSI", C["mosi"], 2), ("D2", "NSS", C["nss"], 3)):
            px, py = npin("R", pin); lx, ly = lpin("R", ln); lane = RL(6 + 2 * k)
            wire([(px, py), (lane, py), (lane, ly), (lx, ly)], col, f"{pin} → {ln}", (px + 32, py), "right")
        # the other four: down the right, under the board, to the left-hand pads
        for pin, ln, col, k in (("GND", "GND", C["blk"], 0), ("3V3", "3.3V", C["red"], 1),
                                ("D1", "DIO0", C["dio"], 2), ("D0", "RESET", C["rst"], 3)):
            px, py = npin("R", pin); lx, ly = lpin("L", ln)
            lane, low, left = RL(14 + 2 * k), 1150 + 22 * k, LL({"GND": 5, "3.3V": 3.5, "RESET": 2, "DIO0": .5}[ln])
            low = {"GND": 1150, "3.3V": 1172, "RESET": 1194, "DIO0": 1216}[ln]
            wire([(px, py), (lane, py), (lane, low), (left, low), (left, ly), (lx, ly)], col,
                 f"{pin} → " + ("LoRa " + ln if ln in ("GND", "3.3V") else ln), (px + 32, py), "right")
        ax, ay = lpin("L", "ANT")
        WIRE_LAYER.append(f'<path d="M{ax},{ay} L{ax-150},{ay-60}" stroke="#c87533" stroke-width="4" fill="none"/>'
                          f'<text x="{ax-150}" y="{ay-70}" font-size="13" fill="#7a3d0b">17 cm antenna wire</text>')
        TAGS.append(f'<rect x="{EX+10*P+375}" y="{EY+470}" width="380" height="110" rx="8" fill="#eef4fb" stroke="#9cb8d8"/>'
                    f'<text x="{EX+10*P+395}" y="{EY+502}" font-size="18" font-weight="700" fill="#1d3f8a">No breadboard needed.</text>'
                    f'<text x="{EX+10*P+395}" y="{EY+530}" font-size="16" fill="#333">USB cable from the NodeMCU to the laptop.</text>'
                    f'<text x="{EX+10*P+395}" y="{EY+557}" font-size="16" fill="#333">Use female-to-female jumper wires.</text>')
    if "noboard" in g:
        for s_ in WIRE_LAYER: add(s_)
        for s_ in TAGS: add(s_)
        return "\n".join(svg)
    _rest(g, rods)
    for s_ in WIRE_LAYER: add(s_)
    for s_ in TAGS: add(s_)
    return "\n".join(svg)

def board_parts():
    breadboard()
    for a in [("R", "c1", "c5", "1k"), ("E", "d7", "d5", "10 µF", 36), ("E", "c9", "c12", "10 µF", 5, -62),
              ("R", "b12", "b16", "20k", -17), ("R", "d12", "d17", "20k", -16), ("R", "e12", "e20", "1k", 26),
              ("C", "b20", "b24", "102", "1 nF", -20), ("R", "c20", "c26", "1M", -14), ("R", "d20", "d24", "1M", 26),
              ("E", "h9", "h12", "10 µF", 5, -62),
              ("R", "i12", "i16", "20k", 26), ("R", "g12", "g17", "20k", 26), ("R", "f12", "f20", "1k", -17),
              ("C", "i20", "i24", "102", "1 nF", 30), ("R", "h20", "h26", "1M", 26), ("R", "g20", "g24", "1M", -15)]:
        k = a[0]
        if k == "R": resistor(a[1], a[2], a[3], *a[4:])
        if k == "E": electrolytic(a[1], a[2], a[3], *a[4:])
        if k == "C": ceramic(*a[1:])
    def jumper(h, railname, colr):
        x, y = hole(h); rx, ryy = rail(railname, int(h[1:]))
        wire([(x, y), (rx, ryy)], colr)
    jumper("a24", "T-", C["blk"]); jumper("a26", "T+", C["red"])
    jumper("j24", "B-", C["blk"]); jumper("j26", "B+", C["red"]);
    for t, b, c, col in (("T+", "B+", 28, C["red"]), ("T-", "B-", 29, C["blk"])):
        wire([(cx(c), RAIL[t]), (cx(c) + 0.01, RAIL[b])], col)

def _rest(g, rods):
    if "landings" in g:
        for h, t, col, s in (("a1", "GPIO25", C["g25"], "up"), ("a7", "leak wire", "#c87533", "up"),
                             ("a9", "S1 rod", "#bdbdbd", "up2"), ("a16", "GPIO16", C["g16"], "up2"),
                             ("a17", "GPIO17", C["g17"], "up"), ("a20", "GPIO34", C["g34"], "up"),
                             
                             ("j9", "S2 rod", "#bdbdbd", "down2"), ("j16", "GPIO22", C["g22"], "down2"),
                             ("j17", "GPIO21", C["g21"], "down"), ("j20", "GPIO35", C["g35"], "down")):
            landing(h, t, col, s)

    if "esp_board" in g:
        wire(to_top(epin("L", "D25"), "a1", 0, LL(0)), C["g25"], "GPIO25", (hole("a1")[0], TOP(0)), "up")
        wire(to_top(epin("R", "RX2"), "a16", 1, RL(5)), C["g16"], "GPIO16", (hole("a16")[0] - 40, TOP(1)), "up")
        wire(to_top(epin("R", "TX2"), "a17", 2, RL(4)), C["g17"], "GPIO17", (hole("a17")[0] + 46, TOP(2)), "up")
        wire(to_top(epin("L", "D34"), "a20", 3, LL(1)), C["g34"], "GPIO34", (hole("a20")[0] + 30, TOP(3)), "up")
        wire(to_bot(epin("L", "D35"), "j20", 3, LL(3)), C["g35"], "GPIO35", (hole("j20")[0] + 30, BOT(3)), "down")
        wire(to_bot(epin("R", "D21"), "j17", 2, RL(1)), C["g21"], "GPIO21", (hole("j17")[0] + 46, BOT(2)), "down")
        wire(to_bot(epin("R", "D22"), "j16", 1, RL(2)), C["g22"], "GPIO22", (hole("j16")[0] - 40, BOT(1)), "down")
        gx, gy = epin("R", "GND"); vx, vy = epin("R", "3V3")
        rgx, rgy = rail("B-", 2); rvx, rvy = rail("B+", 3)
        wire([(gx, gy), (RL(6), gy), (RL(6), rgy), (rgx, rgy)], C["blk"], "GND", (RL(6) + 4, gy - 2), "right")
        wire([(vx, vy), (RL(8), vy), (RL(8), rvy + 0.01), (rvx, rvy)], C["red"], "3V3", (RL(8) + 4, vy + 26), "right")

    if "lora" in g:
        for esp_n, ln, col, k in (("D5", "NSS", C["nss"], 0), ("D23", "MOSI", C["mosi"], 3),
                                  ("D19", "MISO", C["miso"], 2), ("D18", "SCK", C["sck"], 1)):
            px, py = epin("R", esp_n); lx, ly = lpin("R", ln); lane = RL(9 + k)
            gp = {"D5": "GPIO5", "D23": "GPIO23", "D19": "GPIO19", "D18": "GPIO18"}[esp_n]
            wire([(px, py), (lane, py), (lane, ly), (lx, ly)], col, f"{gp}→{ln}", (lane + 8, ly), "right")
        for esp_n, ln, col, k in (("D14", "RESET", C["rst"], 0), ("D27", "DIO0", C["dio"], 1)):
            px, py = epin("L", esp_n); lx, ly = lpin("L", ln); lane = LL(5 + k)
            gp = {"D14": "GPIO14", "D27": "GPIO27"}[esp_n]
            wire([(px, py), (lane, py), (lane, ly), (lx, ly)], col)
            tag(lx - 8, ly - 14, f"{gp}→{ln}", col, "left") if False else None
        tag(118, epin("L", "D14")[1], "GPIO14→RESET", C["rst"], "left") if False else None
        for nm, txt, col in (("D14", "to RESET", C["rst"]), ("D27", "to DIO0", C["dio"])):
            TAGS.append(f'<rect x="{EX-120}" y="{epin("L", nm)[1]-11}" width="84" height="22" rx="5" fill="{col}" stroke="{shade(col)}"/>'
                        f'<text x="{EX-78}" y="{epin("L", nm)[1]+5}" font-size="13" font-weight="700" fill="{"#111" if col==C["rst"] else "#fff"}" text-anchor="middle">{txt}</text>')
        lx3, ly3 = lpin("L", "3.3V"); lxg, lyg = lpin("L", "GND")
        r3x, r3y = rail("B+", 5); rgx2, rgy2 = rail("B-", 4)
        wire([(lx3, ly3), (LL(8), ly3), (LL(8), 1680), (RL(14), 1680), (RL(14), BOT(5)), (r3x, BOT(5)), (r3x, r3y)], C["red"], "LoRa 3.3V → red rail", (r3x + 4, 1010), "right")
        wire([(lxg, lyg), (LL(9), lyg), (LL(9), 1700), (RL(15), 1700), (RL(15), BOT(6)), (rgx2, BOT(6)), (rgx2, rgy2)], C["blk"], "LoRa GND → blue rail", (rgx2 - 4, 1060), "left")
        ax, ay = lpin("L", "ANT")
        WIRE_LAYER.append(f'<path d="M{ax},{ay} L{ax-150},{ay-60}" stroke="#c87533" stroke-width="4" fill="none"/>'
                          f'<text x="{ax-150}" y="{ay-70}" font-size="13" fill="#7a3d0b">17 cm antenna wire</text>')

    if "rods" in g:
        def rodwire(h, key, col, k, top, label):
            hx, hy = hole(h); rx, ryy = rods[key]
            if top: pts = [(hx, hy), (hx, TOP(k)), (rx, TOP(k)), (rx, ryy)]
            else:   pts = [(hx, hy), (hx, 1060), (1975, 1060), (1975, 140), (rx, 140), (rx, ryy)]
            wire(pts, col, label, (rx, TOP(k) if top else 140), "up")
        rodwire("a7", "F", "#c87533", 4, True, "a7 → leak wire")
        rodwire("a9", "S1", "#fafafa", 5, True, "a9 → S1")
        rodwire("j9", "S2", "#bdbdbd", 7, False, "j9 → S2")
        tx_, ty_ = rail("T-", 27)
        wire([(tx_, ty_), (tx_, TOP(6)), (rods["REF"][0], TOP(6)), rods["REF"]], C["blk"], "blue rail → REF", (rods["REF"][0] - 10, TOP(6) - 4), "up")

def to_top(pin, h, k, lane):
    px, py = pin; hx, hy = hole(h)
    return [(px, py), (lane, py), (lane, TOP(k)), (hx, TOP(k)), (hx, hy)]
def to_bot(pin, h, k, lane):
    px, py = pin; hx, hy = hole(h)
    return [(px, py), (lane, py), (lane, BOT(k)), (hx, BOT(k)), (hx, hy)]

STEPS = {
 "step1_parts":  (["landings"],                                   (690, 250, 1290, 840)),
 "step2_esp":    (["esp", "esp_board"],                           (20, 150, 1960, 1080)),
 "step3_lora":   (["esp", "lora_mod", "lora"],                    (-60, 160, 2020, 1600)),
 "step4_sound":  (["sound"],                                      (40, 150, 2160, 1080)),
 "step5_rods":   (["tank", "rods"],                               (690, 70, 1860, 1030)),
 "station":     (["noboard", "nodemcu", "lora_mod", "station"],      (0, 250, 1320, 1410)),
 "overview":     (["esp", "esp_board", "lora_mod", "lora", "tank", "rods"], (-60, 100, 2620, 1640)),
}
for name, (groups, (x, y, w, h)) in STEPS.items():
    body = build(groups)
    open(os.path.join(OUT, f"{name}.svg"), "w").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w}" height="{h}" '
        f'font-family="Liberation Sans, Arial, sans-serif"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff"/>{body}</svg>')
print("ok")
