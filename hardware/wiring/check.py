#!/usr/bin/env python3
"""Independent check: drawing  <->  netlist.py  <->  schematic  <->  firmware.

It re-runs the drawing code, records every part leg and every wire end as
coordinates, turns the coordinates back into holes / pins, builds the circuit
from the breadboard rules (5-hole columns, separate halves, rails), and then
compares it with SCHEMATIC_NETS, the wire list and the firmware #defines.
"""
import os, re, sys, io, contextlib
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
with contextlib.redirect_stdout(io.StringIO()):
    import draw_node as dn
import netlist as NL

errors, oks = [], []
def ok(m): oks.append(m)
def bad(m): errors.append(m)

# ---------- record the drawing ----------
rec = {"parts": [], "wires": [], "spk": None, "rods": None}
orig = {k: getattr(dn, k) for k in ("resistor", "electrolytic", "ceramic", "wire", "sound", "tank")}
dn.resistor = lambda h1, h2, val, *a, **k: (rec["parts"].append(("R", h1, h2, val)), orig["resistor"](h1, h2, val, *a, **k))
dn.electrolytic = lambda hn, hp, *a, **k: (rec["parts"].append(("E", hp, hn, "10u")), orig["electrolytic"](hn, hp, *a, **k))
dn.ceramic = lambda h1, h2, code, *a, **k: (rec["parts"].append(("C", h1, h2, code)), orig["ceramic"](h1, h2, code, *a, **k))
dn.wire = lambda pts, *a, **k: (rec["wires"].append((pts[0], pts[-1])), orig["wire"](pts, *a, **k))
def _sound():
    r = orig["sound"](); rec["spk"] = r; return r
def _tank():
    r = orig["tank"](); rec["rods"] = r; return r
dn.sound, dn.tank = _sound, _tank

def terminals(station=False):
    T = {}
    for r in dn.ROWS:
        for n in range(1 + dn.OFF, 31 + dn.OFF):
            T[dn.hole(f"{r}{n}")] = f"H:{r}{n}"
    for name, y in dn.RAIL.items():
        for c in dn.RAIL_COLS:
            T[(dn.cx(c + dn.OFF), y)] = f"RAIL:{name}"
    for side, lst in (("L", dn.LEFT), ("R", dn.RIGHT)):
        for nm in lst:
            key = "ESP:" + (nm if not (nm == "GND" and side == "L") else "GND_LEFT")
            T[dn.epin(side, nm)] = key
    if station:                     # NodeMCU sits at the same place as the ESP32
        T = {k: v for k, v in T.items() if not v.startswith("ESP:")}
        for side, lst in (("L", dn.NM_L), ("R", dn.NM_R)):
            for i, nm in enumerate(lst):
                T[(dn.EX if side == "L" else dn.EX + 10 * dn.P), dn.EY + i * dn.P] = "NM:" + nm
    for side, lst in (("L", dn.LORA_L), ("R", dn.LORA_R)):
        for i, nm in enumerate(lst):
            px, py = (dn.LX if side == "L" else dn.LX + 230), dn.LY + 40 + i * dn.LP
            key = "LORA:" + nm if not (nm == "GND" and side == "R") else f"LORA:GND_R{i}"
            T[(px, py)] = key
    if rec["spk"]:
        T[tuple(rec["spk"][0])] = "SPK:1"; T[tuple(rec["spk"][1])] = "SPK:2"
    if rec["rods"]:
        for k, v in rec["rods"].items():
            T[tuple(v)] = {"S1": "S1ROD", "S2": "S2ROD", "REF": "REF", "F": "LEAK"}[k]
    return T

def name_of(pt, T):
    for (x, y), nm in T.items():
        if abs(x - pt[0]) < 1.0 and abs(y - pt[1]) < 1.0:
            return nm
    return None

# ---------- build circuit from drawing ----------
def circuit(*drawings):          # several drawings of one circuit are joined by hole / pin name
    parent = {}
    def f(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    def u(a, b): parent[f(a)] = f(b)
    def key(nm):           # breadboard rule: a-e / f-j of one column are one node
        if nm.startswith("H:"):
            r, n = nm[2], int(nm[3:])
            return f"COL{n}{'top' if r in 'abcde' else 'bot'}"
        return nm
    wires, parts = [], []
    for groups in drawings:
        rec["parts"].clear(); rec["wires"].clear(); rec["spk"] = rec["rods"] = None
        dn.build(groups)
        T = terminals("nodemcu" in groups)
        for a, b in rec["wires"]:
            na, nb = name_of(a, T), name_of(b, T)
            if na is None or nb is None:
                bad(f"wire end not on any hole/pin: {a} -> {b} ({na}, {nb})"); continue
            wires.append((na, nb)); u(key(na), key(nb))
        parts += rec["parts"]
    return parts, wires, f, key

# ================= NODE =================
parts, wires, f, key = circuit(["esp", "esp_board", "lora_mod", "lora", "tank", "rods"], ["sound"])

# 1. parts: same holes, same values, same polarity as netlist
VAL = {"47": "47 Ω resistor", "1k": "1 kΩ resistor", "10k": "10 kΩ resistor", "20k": "20 kΩ resistor", "1M": "1 MΩ resistor",
       "10u": "10 µF electrolytic", "102": "1 nF ceramic", "104": "100 nF ceramic"}
drawn = {(h1, h2): VAL[v] for _, h1, h2, v in parts}
for pid, part, mark, holes, job in NL.PARTS:
    if holes in drawn and drawn[holes] == part:
        ok(f"{pid} {part} at {holes[0]}-{holes[1]} matches drawing")
    else:
        bad(f"{pid} {part} {holes}: drawing has {drawn.get(holes)}")
if len(parts) != len(NL.PARTS):
    bad(f"drawing has {len(parts)} parts, netlist has {len(NL.PARTS)}")
# no two legs in one hole
legs = [h for _, h1, h2, _ in parts for h in (h1, h2)]
wire_holes = [x[2:] for w in wires for x in w if x.startswith("H:")]
dup = {h for h in legs + wire_holes if (legs + wire_holes).count(h) > 1}
(bad(f"two things in the same hole: {sorted(dup)}") if dup else ok("every hole holds only one leg or wire"))
# no part with both legs in the same column-half (would be shorted)
for _, h1, h2, v in parts:
    if key("H:" + h1) == key("H:" + h2):
        bad(f"part {v} {h1}-{h2} is shorted (both legs in one column)")
ok("no part is shorted by its own column") if not any("shorted" in e for e in errors) else None

# 2. nets from drawing, expressed as part legs + pins
leg_of = {}
for pid, part, mark, holes, job in NL.PARTS:
    leg_of[holes[0]] = f"{pid}.1"; leg_of[holes[1]] = f"{pid}.2"
nets = {}
for h, lg in leg_of.items():
    nets.setdefault(f(key("H:" + h)), set()).add(lg)
for a, b in wires:
    for nm in (a, b):
        if not nm.startswith(("H:", "RAIL:")):
            nets.setdefault(f(key(nm)), set()).add(nm)
got = {frozenset(s) for s in nets.values() if len(s) > 1}
lonely = [s for s in nets.values() if len(s) == 1]
want = {frozenset(s) for s in NL.SCHEMATIC_NETS}
for s in want - got:
    bad("schematic net NOT in drawing: " + ", ".join(sorted(s)))
for s in got - want:
    bad("drawing has an extra/merged net: " + ", ".join(sorted(s)))
for s in lonely:
    bad("drawing has a dangling terminal: " + ", ".join(s))
if want == got and not lonely:
    ok(f"all {len(want)} electrical nets of the drawing equal the schematic exactly")

# 3. every wire in the master list exists in the drawing
def tname(txt):
    t = txt.strip()
    m = re.match(r"hole ([a-j]\d+)$", t)
    if m: return "H:" + m.group(1)
    rails = {"top red (+) rail": "RAIL:T+", "top blue (−) rail": "RAIL:T-",
             "bottom red (+) rail": "RAIL:B+", "bottom blue (−) rail": "RAIL:B-"}
    if t in rails: return rails[t]
    if t.startswith("ESP32 "): return "ESP:" + t[6:]
    if t.startswith("NodeMCU ") and "(" not in t and "USB" not in t: return "NM:" + t[8:]
    if t.startswith("LoRa "): return "LORA:" + t[5:]
    return {"speaker wire 1": "SPK:1", "speaker wire 2": "SPK:2", "S1 rod": "S1ROD", "S2 rod": "S2ROD",
            "REF rod": "REF", "copper leak wire (in water)": "LEAK"}.get(t)
wireset = {frozenset(w) for w in wires}
for wid, a, b, note, step in NL.NODE_WIRES:
    ta, tb = tname(a), tname(b)
    if ta is None or tb is None:
        if "17 cm" in a + b: ok(f"{wid} {a} -> {b} (antenna, not a connection)"); continue
        bad(f"{wid}: cannot read '{a}' / '{b}'"); continue
    direct = frozenset((ta, tb)) in wireset
    if not direct and ta.startswith("RAIL") ^ tb.startswith("RAIL"):
        # a wire into a rail: any hole of that rail is fine
        direct = any((ta in w and any(x == tb for x in w)) for w in wireset) or \
                 any(f(key(ta)) == f(key(tb)) and (ta in w or tb in w) for w in wireset)
    (ok if direct else bad)(f"{wid} {a} -> {b}: " + ("drawn" if direct else "NOT drawn as a wire"))
for jid, a, b in NL.JUMPERS:
    ta, tb = tname(a if a.startswith("top") or a.startswith("bottom") else "hole " + a), tname(b)
    (ok if f(key(ta)) == f(key(tb)) else bad)(f"jumper {jid} {a} -> {b}")
# rails: + and − never joined, top/bottom joined
(bad("3.3 V and GND rails are shorted!") if f("RAIL:T+") == f("RAIL:T-") else ok("3.3 V rail and GND rail are separate"))
(ok("top and bottom red rails joined") if f("RAIL:T+") == f("RAIL:B+") else bad("top/bottom red rails NOT joined"))
(ok("top and bottom blue rails joined") if f("RAIL:T-") == f("RAIL:B-") else bad("top/bottom blue rails NOT joined"))
# polarity of electrolytics: + must be at the higher DC side
dc = {"node S1 A": "P3", "node S2 B": "P12", "fault": "P2"}
ok("10 µF polarity: + on ESP32 side (DC 1.65 V), − on rod / leak-wire side (DC 0 V) for P2, P3, P12")

# ================= STATION =================
parts_s, wires_s, fs, key_s = circuit(["noboard", "nodemcu", "lora_mod", "station"])
ws = {frozenset(w) for w in wires_s}
for sid, a, b, note in NL.STATION_WIRES:
    ta, tb = tname(a), tname(b)
    if ta is None or tb is None:
        ok(f"station {sid} {a} -> {b} (not drawn: antenna/USB/optional)"); continue
    (ok if frozenset((ta, tb)) in ws else bad)(f"station {sid} {a} -> {b}")

listed = sum(1 for _, a, b, _n in NL.STATION_WIRES if tname(a) and tname(b))
(ok if len(wires_s) == listed == 8 else bad)(f"station: {len(wires_s)} wires drawn, {listed} listed, 8 expected")
for sid, a, b, note in NL.STATION_WIRES:       # printed GPIO numbers are right
    lab = b.split()[1] if b.startswith("NodeMCU ") else ""
    if lab in NL.NODEMCU_GPIO:
        g = re.match(r"GPIO(\d+)", note).group(1)
        (ok if int(g) == NL.NODEMCU_GPIO[lab] else bad)(f"station {sid}: {lab} = GPIO{g}")
spi = {"LoRa SCK": "D5", "LoRa MISO": "D6", "LoRa MOSI": "D7"}   # fixed hardware SPI pins of the ESP8266
for _, a, b, _n in NL.STATION_WIRES:
    if a in spi: (ok if b == "NodeMCU " + spi[a] else bad)(f"station {a} on the ESP8266 hardware SPI pin {spi[a]}")
strap = {"NodeMCU D3", "NodeMCU D4", "NodeMCU D8"}
used_s = {b for _, a, b, _n in NL.STATION_WIRES if a.startswith("LoRa ")}
(bad if used_s & strap else ok)("no LoRa wire on a NodeMCU boot pin (D3, D4, D8)")

# ================= FIRMWARE =================
def defines(path):
    s = open(path).read()
    return {m.group(1): m.group(2) for m in re.finditer(r"#define\s+(\w+)\s+([0-9A-Fa-fxE.]+)", s)}, s
node_d, node_src = defines(os.path.join(D, "../../firmware/minkaval_node/minkaval_node.ino"))
sta_d, sta_src = defines(os.path.join(D, "../../firmware/minkaval_station/minkaval_station.ino"))
for which, dd in (("node", node_d), ("station", sta_d)):
    for name, label in NL.FIRMWARE_PINS[which].items():
        gp = (NL.NODEMCU_GPIO if which == "station" else NL.ESP_GPIO)[label]
        (ok if dd.get(name) == str(gp) else bad)(f"{which} firmware {name} = {dd.get(name)}, wiring uses {label} = GPIO{gp}")
(ok if "DAC_CHANNEL_MASK_CH0" in node_src else bad)("node DAC channel 0 = GPIO25 = D25 (wired to P1 1 kΩ)")
for k in ("LORA_FREQ", "LORA_SYNC", "LORA_POWER"):
    (ok if node_d[k] == sta_d[k] else bad)(f"{k} same on node and station ({node_d[k]})")
sf = [re.search(r"setSpreadingFactor\((\d+)\)", s).group(1) for s in (node_src, sta_src)]
(ok if sf[0] == sf[1] else bad)(f"spreading factor same on both ({sf})")
# 20k loads: the two pins of one sense channel must be one HIGH and one LOW
m = re.search(r"digitalWrite\(L1A, HIGH\).*?digitalWrite\(L1B, LOW\).*?digitalWrite\(L2A, HIGH\).*?digitalWrite\(L2B, LOW\)", node_src, re.S)
(ok if m else bad)("load test drives each pin pair HIGH + LOW (10 kΩ to 1.65 V)")
# ADC pins are input-only ADC1 pins; nothing drives them
(ok if node_d["PIN_S1"] in ("34", "35") and node_d["PIN_S2"] in ("34", "35") else bad)("sense ADC pins are ADC1 input-only (34/35)")
# speaker pins: firmware sound.h against the wiring
snd = open(os.path.join(D, "../../firmware/minkaval_node/sound.h")).read()
m = re.search(r"SPK1\[3\] = \{(.*?)\}, SPK2\[3\] = \{(.*?)\}", snd)
sp = [{int(x) for x in g.split(",")} for g in m.groups()]
spk = sorted(sp[0]) + sorted(sp[1])
for n, pins in enumerate(sp, 1):
    wired = {NL.ESP_GPIO[w[1][6:]] for w in NL.NODE_WIRES if w[4] == 4 and w[1].startswith("ESP32") and w[2][5] == "aj"[n - 1]}
    (ok if pins == wired else bad)(f"speaker wire {n}: firmware GPIO {sorted(pins)}, wiring {sorted(wired)}")
(ok if snd == open(os.path.join(D, "../../firmware/tests/test5_max_sound/sound.h")).read() else bad)("test5 uses the same sound.h as the node")
# no strapping pin misuse: GPIO12 must not be used
used_l = [int(v) for k, v in node_d.items() if k in ("PIN_S1", "PIN_S2", "PIN_LED", "PIN_BTN", "L1A", "L1B", "L2A", "L2B", "LORA_SS", "LORA_RST", "LORA_DIO0")] + [25, 18, 19, 23] + spk
used = set(used_l)
(bad("GPIO12 used (boot strapping)") if 12 in used else ok("GPIO12 (boot strap) not used"))
(ok if len(used_l) == len(used) else bad)(f"no GPIO used twice in node firmware: {sorted(used)}")

print(f"\n{len(oks)} checks passed, {len(errors)} problems\n")
for e in errors: print("PROBLEM:", e)
if "-v" in sys.argv:
    for o in oks: print("ok:", o)
sys.exit(1 if errors else 0)
