#!/usr/bin/env python3
"""Builds wiring_guide.html (one landscape page per step) from the step SVGs."""
import os
D = os.path.dirname(os.path.abspath(__file__))
svg = lambda n: open(os.path.join(D, n + ".svg")).read()

def table(head, rows):
    h = "".join(f"<th>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><tr>{h}</tr>{b}</table>"

def sw(c):  # colour swatch
    return f'<span class="sw" style="background:{c}"></span>'

PAGES = []
PAGES.append(("Step 0 - How a breadboard is connected inside (read this first)", None, """
<div class="two">
<div>
<p>Look at the breadboard with the <b>column numbers 1-30</b> along the long side and the <b>row letters a-j</b> across.</p>
<ol>
<li><b>Each column of 5 holes is one wire inside.</b> a12, b12, c12, d12 and e12 are all joined. Anything pushed into those 5 holes is connected together.</li>
<li><b>The middle channel cuts the board in two.</b> f12-j12 is a separate group from a12-e12.</li>
<li><b>Columns are not joined to each other.</b> c12 and c13 are NOT connected.</li>
<li><b>The long rails</b> at the top and bottom run the full length. In this build:
 red&nbsp;+ rail = <b>3.3 V</b>, blue&nbsp;− rail = <b>GND</b>. Two long jumpers at columns 28-29 join the top rails to the bottom rails.</li>
<li>A part "from c1 to c5" means: one leg in hole <b>c1</b>, the other leg in hole <b>c5</b>. Bend the legs to fit.</li>
</ol>
<p><b>Order of work:</b> Step 1 parts → Step 2 ESP32 wires → Step 3 LoRa → Step 4 speaker (no amplifier) → Step 5 rods → Step 6 station NodeMCU.</p>
<p><b>Wires you need:</b> male-to-male jumpers for the breadboard, male-to-female jumpers from ESP32 pins to the breadboard, female-to-female jumpers from ESP32 to the LoRa module (or solder wires if your Ra-02 has no header pins).</p>
<p><b>Your ESP32 board:</b> these drawings use the common <b>30-pin ESP32 DevKit V1</b>. If your board is different (38-pin), the pin <i>names</i> stay the same - follow the names printed next to the pins, not their position.</p>
</div>
<div>
<p><b>Colour bands - how to tell the resistors apart</b></p>
""" + table(["Value", "Bands (left to right)", "How many"], [
    [sw("#7a3b12") + sw("#1b1b1b") + sw("#d1231d") + " 1 kΩ", "brown, black, red, gold", "3"],
    [sw("#f2d014") + sw("#8e44ad") + sw("#1b1b1b") + " 47 Ω", "yellow, violet, black, gold (speaker)", "6"],
    [sw("#d1231d") + sw("#1b1b1b") + sw("#ee7a12") + " 20 kΩ", "red, black, orange, gold", "4"],
    [sw("#7a3b12") + sw("#1b1b1b") + sw("#2a9a3c") + " 1 MΩ", "brown, black, green, gold", "4"],
    [sw("#d1231d") + sw("#d1231d") + sw("#f2d014") + " 220 kΩ", "red, red, yellow, gold (ghost demo only)", "1"],
]) + """
<p style="margin-top:14px"><b>Capacitors</b></p>
""" + table(["Part", "Looks like", "Side?", "How many"], [
    ["10 µF electrolytic", "small can, stripe with − signs", "<b>YES</b> - stripe leg = −", "3"],
    ["1 nF ceramic", "orange disc printed <b>102</b>", "no", "2"],
]) + """
<p class="warn">If you do not have 20 kΩ: two 10 kΩ in series (one after the other) = 20 kΩ.
If you do not have 1 MΩ: 470 kΩ to 2.2 MΩ also works.</p>
</div></div>"""))


import netlist as NL, subprocess, sys
_r = subprocess.run([sys.executable, "-B", os.path.join(D, "check.py")], capture_output=True, text=True)
if _r.returncode: sys.exit("check.py found problems:\n" + _r.stdout)
NCHECK = _r.stdout.split()[0]
WCOL = {"W1": "#ff8c1a", "W2": "#2a9a3c", "W3": "#7bd389", "W4": "#f4d03f", "W5": "#2a9a3c", "W30": "#1a1a1a", "W6": "#90b4ff",
        "W7": "#1f4fc4", "W8": "#4fc3f7", "W9": "#d32f2f", "W10": "#1a1a1a", "W11": "#d32f2f", "W12": "#1a1a1a",
        "W13": "#f5f5f5", "W14": "#7a3b12", "W15": "#c39bd3", "W16": "#9e9e9e", "W17": "#f48fb1", "W18": "#0b6e4f",
        "W19": "#c87533", "W20": "#f4d03f", "W21": "#8e44ad", "W22": "#4fc3f7", "W23": "#1f4fc4", "W24": "#8a1c1c",
        "W25": "#d32f2f", "W26": "#c87533", "W27": "#eeeeee", "W28": "#bdbdbd", "W29": "#1a1a1a",
        "S1": "#d32f2f", "S2": "#1a1a1a", "S3": "#f5f5f5", "S4": "#7a3b12", "S5": "#c39bd3", "S6": "#9e9e9e", "S7": "#f48fb1", "S8": "#0b6e4f"}
def bold_holes(t):
    import re
    return re.sub(r"\b([a-j]\d{1,2})\b", r"<b>\1</b>", t)
def part_rows(sound=None):      # None = all, True = only the sound section, False = the rest
    rows = []
    for pid, part, mark, holes, job in NL.PARTS:
        if sound is not None and (pid in NL.SOUND_PARTS) != sound: continue
        if "electrolytic" in part:
            l1, l2 = f"<b>+ {holes[0]}</b>", f"<b>− {holes[1]}</b> (stripe)"
        else:
            l1, l2 = f"<b>{holes[0]}</b>", f"<b>{holes[1]}</b>"
        rows.append([pid, part, mark, l1, l2, job.split(":")[0]])
    return rows
def jumper_rows():
    return [[j, bold_holes(a) if a[0] in "aj" else a, b] for j, a, b in NL.JUMPERS]
def wire_rows(step):
    return [[sw(WCOL.get(w, "#fff")) + " " + w, bold_holes(a), bold_holes(b), n] for w, a, b, n, st in NL.NODE_WIRES if st == step]
WH = ["Wire", "From", "To", "Note"]

PAGES.append(("Step 1 - Put the parts on the breadboard (no ESP32 yet)", "step1_parts",
 "<p>Dashed rings show where a wire will go in later steps - leave those holes empty now.</p>" +
 table(["#", "Part", "Marking", "Leg 1", "Leg 2", "Job"], part_rows(False)) +
 "<p style='margin-top:8px'><b>Short jumpers on the board</b></p>" + table(["#", "From", "To"], jumper_rows())))
PAGES.append(("Step 2 - ESP32 to breadboard (9 wires)", "step2_esp",
 "<p>Male-to-female jumpers: female end on the ESP32 pin, male end into the breadboard hole.</p>" +
 table(WH, wire_rows(2)) +
 "<p class='warn'>Use the ESP32's <b>3V3</b> pin for the rail, not VIN. VIN is 5 V and is not used.</p>"))
PAGES.append(("Step 3 - LoRa module to the node ESP32", "step3_lora",
 table(WH, wire_rows(3)) +
 "<p>DIO1-DIO5 and the extra GND pads are left empty. Ra-02 pads are 2 mm apart and do not fit a breadboard: "
 "solder short wires to the pads, or use a Ra-02 adapter board.</p>"))
PAGES.append(("Step 4 - Speaker without an amplifier (loudest safe wiring)", "step4_sound",
 "<p>Put this at columns <b>35-41</b> of the same 63-column breadboard, away from the rod inputs. On a small second board use columns 5-11 instead.</p>" +
 table(["#", "Part", "Marking", "Leg 1", "Leg 2"], [r[:5] for r in part_rows(True)]) + "<br>" +
 table(WH, wire_rows(4)) +
 "<p class='warn'>Every pin needs its <b>own 47 Ω</b> resistor. Never less than 47 Ω, never a pin straight to the speaker: the ESP32 pin can burn. "
 "Neither speaker wire goes to GND or VIN.</p>"
 "<p><b>No 47 Ω?</b> Twist two 100 Ω side by side (parallel) = 50 Ω. Single 100 Ω also works, but quieter.</p>"
 "<p><b>Free extra loudness:</b> fix the speaker over a hole in a closed box or plastic cup so the front and back do not mix. Face the hole to the judges.</p>"
 "<p>Test this step alone with <code>test5_max_sound</code>.</p>"))
PAGES.append(("Step 5 - Rods in the model tank", "step5_rods",
 table(WH, wire_rows(5)) +
 "<p>Order from the leak: <b>leak wire → S1 (5-8 cm) → S2 (8-12 cm further) → REF at the far end</b>. Same depth, never touching. Keep clips and the breadboard dry.</p>"
 "<p><b>Ghost-voltage demo:</b> put the 220 kΩ (red-red-yellow) from <b>b7</b> to <b>b9</b>, lift S1 <b>and</b> S2 out of the water, "
 "leave the leak wire and REF in. The dashboard shows GHOST and the siren stays off. Remove it and put the rods back for LIVE.</p>"))
PAGES.append(("Step 6 - Receiver: NodeMCU + SX1278 (at the laptop)", "station",
 table(WH, [[sw(WCOL.get(i, "#fff")) + " " + i, a, b, n] for i, a, b, n in NL.STATION_WIRES]) +
 "<p class='warn'>Keep LoRa NSS on <b>D2</b>. Many examples use D8, but D8 must be LOW at power-on and the LoRa module can stop the NodeMCU from starting.</p>"
 "<p>The two GND and 3V3 pins on this side are the same; use any of them. Follow the names printed on the board.</p>"
 "<p>Arduino IDE: board <b>NodeMCU 1.0 (ESP-12E Module)</b>, sketch <code>minkaval_station</code>. "
 "Then close the Serial Monitor, open <code>dashboard/index.html</code> in Chrome and click Connect.</p>"))
PAGES.append(("Everything together (node) - for checking only", "overview",
 "<p>Steps 1, 2, 3 and 5 at once. The speaker section (columns 35-41) is on the Step 4 page.</p>"
 "<p class='warn'>Before switching on: LoRa 3.3V on the red rail · antenna fitted · 10 µF stripes toward the rod / leak-wire side · speaker not on GND · all GNDs on the blue rail.</p>"))


def master_page():
    pr = part_rows()
    left = ("<h2>A. Parts on the breadboard (node)</h2>" + table(["#", "Part", "Marking", "Leg 1", "Leg 2", "Job"], pr) +
            "<h2>B. Short jumpers on the breadboard</h2>" + table(["#", "From", "To"], jumper_rows()))
    mid = "<h2>C. Node wires (ESP32, LoRa, speaker, rods)</h2>" + table(["Wire", "From", "To", "Note"],
            [[sw(WCOL.get(w, "#fff")) + " " + w, bold_holes(a), bold_holes(b), n] for w, a, b, n, st in NL.NODE_WIRES])
    mid += "<h2>Ghost demo only (not fixed)</h2>" + table(["Part", "Leg 1", "Leg 2", "When"], [["220 kΩ (red-red-yellow)", "<b>b7</b>", "<b>b9</b>", "S1 and S2 lifted out of water"]])
    right = ("<h2>D. Receiver wires (NodeMCU + SX1278, no breadboard)</h2>" +
             table(["Wire", "From", "To", "Note"], [[sw(WCOL.get(i, "#fff")) + " " + i, a, b, n] for i, a, b, n in NL.STATION_WIRES]) +
             "<h2>E. Not connected (leave empty)</h2><p>" + NL.NOT_CONNECTED_NODE + "</p>" +
             "<h2>F. Settings</h2>" + table(["Item", "Value"], [
                ["Node board", "ESP32 Dev Module"], ["Receiver board", "NodeMCU 1.0 (ESP-12E Module)"],
                ["Library", "LoRa by Sandeep Mistry"],
                ["Node program", "firmware/minkaval_node"], ["Station program", "firmware/minkaval_station"],
                ["LoRa", "SX1278, 433 MHz, SF7, sync word 0x34, 10 dBm (same on both)"],
                ["Serial / dashboard", "115200 baud, Chrome or Edge"],
                ["Rails", "red + = 3.3 V, blue − = GND (top and bottom joined)"],
             ]) +
             "<p class='warn'>Before power-on: LoRa 3.3V on the red rail (never 5 V) · antennas fitted · 10 µF stripes on d7, c9, h9 · "
             "speaker only on a41 / j41, never to GND · nothing in a hole that is not in this table.</p>"
             "<p class='small'>This table, the step pictures and both firmware files were cross-checked by check.py: "
             "@@N@@ checks (every part hole, every wire, every electrical node, firmware pin numbers, LoRa settings).</p>")
    return f"<div class='page'><h1>MinKaval PoC - ALL CONNECTIONS (master table)</h1><div class='m3'><div>{left}</div><div>{mid}</div><div>{right}</div></div></div>"

css = """
@page { size: A3 landscape; margin: 10mm; }
body { font-family: 'Liberation Sans', Arial, sans-serif; color:#111; margin:0; }
.page { page-break-after: always; height: 275mm; display:flex; flex-direction:column; }
h1 { font-size: 22pt; margin: 0 0 4mm; border-bottom: 2px solid #111; padding-bottom: 2mm; }
.row { display:flex; gap: 8mm; flex:1; min-height:0; }
.pic { flex: 1.65; display:flex; align-items:flex-start; justify-content:center; min-width:0; }
.pic svg { width:100%; height:auto; max-height: 250mm; }
.txt { flex: 1; font-size: 11.5pt; }
.step1 .txt table { font-size: 9.6pt; } .step1 .txt th, .step1 .txt td { padding: 2px 5px; }
.full .pic svg { height: 232mm; width: auto; max-width: 100%; }
table { border-collapse: collapse; width:100%; font-size: 11pt; }
th, td { border: 1px solid #999; padding: 4px 6px; text-align:left; vertical-align:top; }
th { background:#eee; }
.sw { display:inline-block; width:22px; height:12px; border:1px solid #555; margin-right:2px; vertical-align:middle; }
.warn { border-left: 4px solid #b00; padding: 4px 8px; background:#fff4f4; }
.two { display:flex; gap: 10mm; font-size: 13pt; } .two > div { flex:1; }
code { background:#f1f1f1; padding:0 3px; }
.m3 { display:flex; gap:6mm; } .m3 > div { flex:1; min-width:0; }
.m3 table { font-size: 9.6pt; } .m3 th, .m3 td { padding: 2px 4px; }
.m3 h2 { font-size: 12pt; margin: 3mm 0 1.5mm; } .m3 p { font-size: 10pt; margin: 1.5mm 0; }
.small { font-size: 9pt !important; color:#444; }
.m3 td:first-child, .m3 td:nth-child(4), .m3 td:nth-child(5) { white-space: nowrap; }
"""
html = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>MinKaval node wiring guide</title><style>{css}</style></head><body>", master_page()]
for title, s, text in PAGES:
    html.append(f"<div class='page'><h1>{title}</h1>")
    if s is None:
        html.append(text)
    elif s == "overview":
        html.append(f"<div class='full'>{text}<div class='pic'>{svg(s)}</div></div>")
    else:
        html.append(f"<div class='row {'step1' if s == 'step1_parts' else ''}'><div class='pic'>{svg(s)}</div><div class='txt'>{text}</div></div>")
    html.append("</div>")
html.append("</body></html>")
open(os.path.join(D, "wiring_guide.html"), "w").write("".join(html).replace("@@N@@", NCHECK))
print("pages", len(PAGES))
