# MinKaval (மின்காவல்)

**Finds live current in flood water and warns people in Tamil.**

[![Watch the demo video](docs/images/video_thumbnail.jpg)](https://youtu.be/ZKMkEnUFZq8)

**[Watch the 89-second demo on YouTube](https://youtu.be/ZKMkEnUFZq8)**

Every monsoon, snapped wires and submerged pillar boxes make street water live. The danger is invisible, the leak is often too small to blow the fuse, and the electricity office learns of it only after someone is hurt.

MinKaval ("electricity guard" in Tamil) is a pole-mounted sensor for such places. It measures the 50 Hz voltage in the water, checks whether the leak is real, warns people on the spot, and reports by LoRa radio, which needs no mobile network.

> **Status: proof of concept (TRL 3).** The bench model in this repository works with a safe low-voltage source. It is not a safety product. Do not use it to decide whether real flood water is safe.

## What we measured

Tested in water on 19 December 2026, using a low-voltage 50 Hz signal from the ESP32 itself. No mains voltage was used in the water.

| Test | No load | With 10 kΩ load | Load ratio | Result |
|---|---|---|---|---|
| Leak in the water | 540 mV | 269 mV | **0.50** | **LIVE**: siren and Tamil voice |
| Emulated ghost voltage | 664 mV | 37 mV | **0.06** | **GHOST**: no alarm |

| Leak in the water | Ghost voltage |
|---|---|
| ![Dashboard showing LIVE](docs/images/dashboard_live.png) | ![Dashboard showing GHOST](docs/images/dashboard_ghost.png) |

## How it works

A meter can show a high "ghost" voltage that cannot drive a dangerous current. A simple voltage alarm would ring for it, and people would stop trusting the alarm. MinKaval therefore connects a small load and measures again:

- **Real leak:** much of the voltage stays, so the alarm sounds.
- **Ghost voltage:** the voltage collapses, so there is no alarm.

```mermaid
flowchart LR
    W[Probes in the water] --> M[ESP32 node<br/>50 Hz measurement]
    M --> L{Load test<br/>ratio}
    L -- "0.30 or more" --> A[LIVE<br/>siren + Tamil voice]
    L -- "below 0.20" --> G[GHOST<br/>no alarm]
    L -- "between" --> C[CHECK<br/>no alarm]
    M -- LoRa 433 MHz --> R[NodeMCU receiver]
    R -- USB --> D[Dashboard in the browser]
    D -. commands .-> R -. LoRa .-> M
```

| Sensing node | Receiver station |
|---|---|
| ![Sensing node](docs/images/node.jpg) | ![Receiver station](docs/images/receiver.jpg) |

## Try it

**Without hardware:** download the repository, open `dashboard/index.html` in Chrome or Edge, and choose **Demo data**.

**With hardware:**

1. Build the node with the [step-by-step wiring guide (PDF)](hardware/wiring/MinKaval_Node_Wiring_Guide.pdf).
2. In the Arduino IDE, install the **LoRa** library by Sandeep Mistry.
3. Flash `firmware/minkaval_node` to the ESP32 (board: *ESP32 Dev Module*, core 3.x).
4. Flash `firmware/minkaval_station` to the NodeMCU (board: *NodeMCU 1.0*).
5. Plug in the receiver, open the dashboard, and click **Connect station (USB)**.

The test steps and calibration are in [docs/SETUP_AND_DEMO.md](docs/SETUP_AND_DEMO.md).

### Parts

| Part | Quantity |
|---|---|
| ESP32 DevKit (30-pin) | 1 |
| NodeMCU ESP8266 | 1 |
| SX1278 LoRa module, 433 MHz, with antenna | 2 |
| 8 Ω speaker, driven from six ESP32 pins | 1 |
| Probes | 3, plus 1 leak wire |
| Breadboard, resistors, capacitors, jumper wires | see the wiring guide |

## What is in this repository

```
firmware/
  minkaval_node/       ESP32 node: measuring, load test, siren, Tamil voice, LoRa
  minkaval_station/    NodeMCU receiver: LoRa to USB
  tests/               small sketches to check one part at a time
dashboard/             one-page dashboard, no installation needed
hardware/wiring/       wiring guide, drawings, and a script that checks them against the code
simulation/            Python models and their saved results
docs/                  setup guide and pictures
```

## Simulations

These results come from computer models, not from field measurements.

| Model | Result |
|---|---|
| Field in flood water around a bare 230 V conductor | Leak of 1.1 to 8.3 A; danger zone (above 12 V/m) up to 2.3 m |
| Classifier with 227 parameters, 9,000 synthetic signals | 99.1 % of real leaks found, 0.7 % false alarms |
| Same data, plain voltage threshold | 65.5 % false alarms |
| Same data, classifier without the load test | 9.3 % false alarms |
| Finding the leaking pillar box, 4 nodes on a 60 m street | Correct in 90 % of 1,500 trials |

![False alarms with and without the load test](docs/images/sim_classifier.png)

To run them (NumPy needed; the full set takes several minutes):

```bash
cd simulation
python3 sim1_field.py
python3 sim2_classifier.py
python3 sim3_localise_link.py
```

## Limits today

- The bench model decides with a **fixed ratio limit**. The small AI model exists only in simulation.
- The ghost voltage was **copied with a 220 kΩ resistor**, not found on a street.
- LoRa was tested **inside one room**. Street range is only an estimate.
- The dashboard's green "SAFE" means "no leak found in this test". It never means that water is safe to touch.

## Next steps

1. Record real data on an isolated test rig at 24 V or less.
2. Train the classifier on that data and run it on an ESP32-S3.
3. Build four solar-powered nodes and a gateway (865–867 MHz LoRa).
4. Run a flood test on campus. A street trial would need written permission from the electricity board.

![Planned installation](docs/images/installation.png)

*Planned installation (illustration).*

## Safety

Never test with mains electricity in water. During floods, stay away from water near pillar boxes, poles and fallen wires, and report them to the electricity board.

## Team

Sanmugavel B, Sanjeevi Sriram G and Yuvan Karthikeyan L P  
Department of Electronics Engineering, MIT Campus, Anna University, Chennai  
Mentor: Dr. M. Vasim Babu

Team VAI_F_01, CEG Vaidharma AI Lab Student Innovative Project Grant Call 2026–27.
