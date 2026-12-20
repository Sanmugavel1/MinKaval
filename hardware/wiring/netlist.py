"""MinKaval PoC - the ONE list of every connection.

make_pages.py builds every table in the PDF from this file.
check.py checks the drawing (draw_node.py) and both firmware files against it.
"""

# ESP32 DevKit (30-pin) printed label -> GPIO number
ESP_GPIO = {"D25": 25, "D26": 26, "D34": 34, "D35": 35, "RX2": 16, "TX2": 17, "D21": 21, "D22": 22,
            "D18": 18, "D19": 19, "D23": 23, "D5": 5, "D14": 14, "D27": 27, "D2": 2, "D4": 4,
            "D32": 32, "D33": 33, "D13": 13, "D15": 15}

# ---------------- parts on the breadboard ----------------
# id, part, marking / colour bands, leg holes, job.  Electrolytic: holes are (+, -).
PARTS = [
 ("P1",  "1 kΩ resistor",        "brown-black-red",    ("c1", "c5"),   "fault source: DAC to capacitor"),
 ("P2",  "10 µF electrolytic",   "stripe = −",         ("d5", "d7"),   "fault source: + on d5, − (stripe) on d7"),
 ("P3",  "10 µF electrolytic",   "stripe = −",         ("c12", "c9"),  "S1 input: + on c12, − (stripe) on c9"),
 ("P4",  "20 kΩ resistor",       "red-black-orange",   ("b12", "b16"), "S1 load (to GPIO16)"),
 ("P5",  "20 kΩ resistor",       "red-black-orange",   ("d12", "d17"), "S1 load (to GPIO17)"),
 ("P6",  "1 kΩ resistor",        "brown-black-red",    ("e12", "e20"), "S1 to ADC side"),
 ("P7",  "1 nF ceramic",         "printed 102",        ("b20", "b24"), "S1 filter to GND"),
 ("P8",  "1 MΩ resistor",        "brown-black-green",  ("c20", "c26"), "S1 bias to 3.3 V"),
 ("P9",  "1 MΩ resistor",        "brown-black-green",  ("d20", "d24"), "S1 bias to GND"),
 ("P12", "10 µF electrolytic",   "stripe = −",         ("h12", "h9"),  "S2 input: + on h12, − (stripe) on h9"),
 ("P13", "20 kΩ resistor",       "red-black-orange",   ("i12", "i16"), "S2 load (to GPIO22)"),
 ("P14", "20 kΩ resistor",       "red-black-orange",   ("g12", "g17"), "S2 load (to GPIO21)"),
 ("P15", "1 kΩ resistor",        "brown-black-red",    ("f12", "f20"), "S2 to ADC side"),
 ("P16", "1 nF ceramic",         "printed 102",        ("i20", "i24"), "S2 filter to GND"),
 ("P17", "1 MΩ resistor",        "brown-black-green",  ("h20", "h26"), "S2 bias to 3.3 V"),
 ("P18", "1 MΩ resistor",        "brown-black-green",  ("g20", "g24"), "S2 bias to GND"),
]
# sound section: columns 35-41, away from the sense inputs
PARTS += [
 (pid, "47 Ω resistor", "yellow-violet-black", (a, b), f"speaker wire {n} (from {pin})")
 for pid, a, b, n, pin in (
  ("P19", "b35", "b41", 1, "D32"), ("P20", "c36", "c41", 1, "D33"), ("P21", "d37", "d41", 1, "D26"),
  ("P22", "i35", "i41", 2, "D4"),  ("P23", "h36", "h41", 2, "D15"), ("P24", "g37", "g41", 2, "D13"))
]
SOUND_PARTS = {"P19", "P20", "P21", "P22", "P23", "P24"}

# ---------------- short jumpers on the breadboard ----------------
JUMPERS = [
 ("J1", "a24", "top blue (−) rail"),
 ("J2", "a26", "top red (+) rail"),
 ("J4", "j24", "bottom blue (−) rail"),
 ("J5", "j26", "bottom red (+) rail"),
 ("J6", "top red (+) rail", "bottom red (+) rail"),
 ("J7", "top blue (−) rail", "bottom blue (−) rail"),
]

# ---------------- node: every wire ----------------
# id, from, to, note, step
NODE_WIRES = [
 ("W1",  "ESP32 D25",  "hole a1",  "GPIO25 - 50 Hz fault source (DAC)", 2),
 ("W2",  "ESP32 RX2",  "hole a16", "GPIO16 - S1 load switch", 2),
 ("W3",  "ESP32 TX2",  "hole a17", "GPIO17 - S1 load switch", 2),
 ("W4",  "ESP32 D34",  "hole a20", "GPIO34 - S1 measure (ADC)", 2),
 ("W6",  "ESP32 D22",  "hole j16", "GPIO22 - S2 load switch", 2),
 ("W7",  "ESP32 D21",  "hole j17", "GPIO21 - S2 load switch", 2),
 ("W8",  "ESP32 D35",  "hole j20", "GPIO35 - S2 measure (ADC)", 2),
 ("W9",  "ESP32 3V3",  "bottom red (+) rail",  "3.3 V supply for the board", 2),
 ("W10", "ESP32 GND",  "bottom blue (−) rail", "ground", 2),
 ("W11", "LoRa 3.3V",  "bottom red (+) rail",  "never 5 V", 3),
 ("W12", "LoRa GND",   "bottom blue (−) rail", "use the GND pad next to 3.3V", 3),
 ("W13", "LoRa SCK",   "ESP32 D18", "GPIO18", 3),
 ("W14", "LoRa MISO",  "ESP32 D19", "GPIO19", 3),
 ("W15", "LoRa MOSI",  "ESP32 D23", "GPIO23", 3),
 ("W16", "LoRa NSS",   "ESP32 D5",  "GPIO5", 3),
 ("W17", "LoRa RESET", "ESP32 D14", "GPIO14", 3),
 ("W18", "LoRa DIO0",  "ESP32 D27", "GPIO27", 3),
 ("W19", "LoRa ANT",   "17 cm straight wire", "fit before power-on", 3),
 ("W5",  "ESP32 D32",  "hole a35", "GPIO32", 4),
 ("W20", "ESP32 D33",  "hole a36", "GPIO33", 4),
 ("W21", "ESP32 D26",  "hole a37", "GPIO26", 4),
 ("W22", "ESP32 D4",   "hole j35", "GPIO4", 4),
 ("W23", "ESP32 D15",  "hole j36", "GPIO15", 4),
 ("W24", "ESP32 D13",  "hole j37", "GPIO13", 4),
 ("W25", "hole a41",   "speaker wire 1", "", 4),
 ("W30", "hole j41",   "speaker wire 2", "never to GND", 4),
 ("W26", "hole a7",  "copper leak wire (in water)", "the fake leaking cable", 5),
 ("W27", "hole a9",  "S1 rod", "near the leak", 5),
 ("W28", "hole j9",  "S2 rod", "farther from the leak", 5),
 ("W29", "top blue (−) rail", "REF rod", "far end of the tank", 5),
]
NOT_CONNECTED_NODE = "ESP32: EN, VP, VN, D12, D2, TX0, RX0, VIN, left GND. LoRa: DIO1-DIO5, other GND pads."

# station = NodeMCU (ESP8266) + SX1278.  Printed label -> GPIO number
NODEMCU_GPIO = {"D0": 16, "D1": 5, "D2": 4, "D4": 2, "D5": 14, "D6": 12, "D7": 13, "D8": 15}

STATION_WIRES = [
 ("S1", "LoRa 3.3V",  "NodeMCU 3V3", "never VIN / 5 V"),
 ("S2", "LoRa GND",   "NodeMCU GND", ""),
 ("S3", "LoRa SCK",   "NodeMCU D5", "GPIO14"),
 ("S4", "LoRa MISO",  "NodeMCU D6", "GPIO12"),
 ("S5", "LoRa MOSI",  "NodeMCU D7", "GPIO13"),
 ("S6", "LoRa NSS",   "NodeMCU D2", "GPIO4 (not D8)"),
 ("S7", "LoRa RESET", "NodeMCU D0", "GPIO16"),
 ("S8", "LoRa DIO0",  "NodeMCU D1", "GPIO5"),
 ("S9", "LoRa ANT",   "17 cm straight wire", "fit before power-on"),
 ("S10", "NodeMCU USB", "laptop USB", "power + data to the dashboard"),
 ("S11", "NodeMCU D8 (optional)", "220 Ω resistor → LED + → LED − → GND", "LIVE lamp at the station"),
]

# ---------------- what the circuit must be (written from the schematic, not from the holes) ----------------
# Each set is one electrical node. Part legs are "P#.1"/"P#.2" in the order of PARTS holes
# (for electrolytics .1 = + and .2 = −).
SCHEMATIC_NETS = [
 {"ESP:D25", "P1.1"},
 {"P1.2", "P2.1"},
 {"P2.2", "LEAK"},
 {"S1ROD", "P3.2"},
 {"P3.1", "P4.1", "P5.1", "P6.1"},                     # node A (S1)
 {"P4.2", "ESP:RX2"},
 {"P5.2", "ESP:TX2"},
 {"P6.2", "P7.1", "P8.1", "P9.1", "ESP:D34"},          # node A' (S1) -> ADC
 {"ESP:D32", "P19.1"}, {"ESP:D33", "P20.1"}, {"ESP:D26", "P21.1"},
 {"P19.2", "P20.2", "P21.2", "SPK:1"},                 # speaker wire 1
 {"ESP:D4", "P22.1"}, {"ESP:D15", "P23.1"}, {"ESP:D13", "P24.1"},
 {"P22.2", "P23.2", "P24.2", "SPK:2"},                 # speaker wire 2
 {"S2ROD", "P12.2"},
 {"P12.1", "P13.1", "P14.1", "P15.1"},                 # node B (S2)
 {"P13.2", "ESP:D22"},
 {"P14.2", "ESP:D21"},
 {"P15.2", "P16.1", "P17.1", "P18.1", "ESP:D35"},      # node B' (S2) -> ADC
 {"P8.2", "P17.2", "ESP:3V3", "LORA:3.3V"},            # 3.3 V
 {"P7.2", "P9.2", "P16.2", "P18.2", "ESP:GND", "LORA:GND", "REF"},  # GND
 {"ESP:D18", "LORA:SCK"}, {"ESP:D19", "LORA:MISO"}, {"ESP:D23", "LORA:MOSI"},
 {"ESP:D5", "LORA:NSS"}, {"ESP:D14", "LORA:RESET"}, {"ESP:D27", "LORA:DIO0"},
]

# firmware pin -> which net it must be on (checked by check.py)
FIRMWARE_PINS = {
 "node": {"PIN_S1": "D34", "PIN_S2": "D35", "L1A": "RX2", "L1B": "TX2",
          "L2A": "D21", "L2B": "D22", "LORA_SS": "D5", "LORA_RST": "D14", "LORA_DIO0": "D27"},
 "station": {"LORA_SS": "D2", "LORA_RST": "D0", "LORA_DIO0": "D1", "PIN_LED": "D4", "PIN_ALARM": "D8"},
}
