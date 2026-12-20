# Setup and demo

Hardware used: 1 x ESP32 (node), 1 x NodeMCU ESP8266 (receiver), 2 x LoRa SX1278 433 MHz, 1 x 8 ohm speaker (no amplifier), 6 x 47 ohm,
3 x rods, plus resistors and capacitors. Nothing here touches mains voltage. The "leak" is
a ~1 V rms 50 Hz sine made by the node ESP32's own DAC.

## 1. Rods in the tank

```
 pillar box                                                     
   [fault wire]   S1 (near)        S2 (farther)            REF (far end)
      |            |                 |                       |
  ~~~~~~~~~~~~~~~~ water ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
```
* **Fault wire** is a stripped piece of solid copper wire (scrap, free). It comes out of the
  miniature pillar box into the water. This is the "leaking cable".
* **S1, S2, REF** are the 3 bought rods. Keep them 8-12 cm apart, the same depth.
* **REF** goes to ESP32 GND.

## 2. Node ESP32 (next to the model)

**Follow `../hardware/wiring/MinKaval_Node_Wiring_Guide.pdf`.** It shows every hole on the breadboard, step by step.
In short: GPIO25 goes through 1 kΩ and 10 µF to the leak wire. Each sense rod goes through 10 µF to node A.
Node A has 2 x 20 kΩ to two GPIOs (16/17 for S1, 21/22 for S2) and 1 kΩ to node A'.
Node A' has 1 MΩ to 3V3, 1 MΩ to GND, 1 nF to GND and the ADC pin (34 for S1, 35 for S2).

**Speaker, no amplifier.** D32, D33 and D26 each go through their own 47 Ω to speaker wire 1.
D4, D15 and D13 each go through their own 47 Ω to speaker wire 2. Neither speaker wire touches GND.
Never use less than 47 Ω. Two 100 Ω in parallel (50 Ω) are fine. Put the speaker over a hole in a closed box: it is clearly louder.
Test it alone with `firmware/tests/test5_max_sound`.

## 3. LoRa SX1278 wiring

| SX1278 | Node (ESP32) | Receiver (NodeMCU) |
|---|---|---|
| 3.3V | 3V3 (never 5 V) | 3V3 (never VIN) |
| GND | GND | GND |
| SCK | D18 | D5 (GPIO14) |
| MISO | D19 | D6 (GPIO12) |
| MOSI | D23 | D7 (GPIO13) |
| NSS | D5 | **D2** (GPIO4) |
| RST | D14 | D0 (GPIO16) |
| DIO0 | D27 | D1 (GPIO5) |

The label D5 means a different job on each board: NSS on the ESP32, SCK on the NodeMCU.
Do not put NSS on NodeMCU D8: D8 must be LOW at power-on, and the module can stop the board from starting.
Optional lamp on the receiver: D8 -> 220 ohm -> LED -> GND.
Fit an antenna on both modules before power-on (17 cm straight wire).

## 4. Flash (Arduino IDE)

| Sketch | Board | Port |
|---|---|---|
| `minkaval_node` | ESP32 Dev Module | the ESP32's port |
| `minkaval_station` | NodeMCU 1.0 (ESP-12E Module) | the NodeMCU's port |

Flash both: the LoRa message format changed, so an old node sketch will not work with the new receiver.
Library: LoRa by Sandeep Mistry. Both sketches were run together on the hardware on 19 December 2026.

## 5. Laptop

Plug the NodeMCU into the laptop and close the Serial Monitor. Open `../dashboard/index.html` in Chrome or Edge,
click **Connect station (USB)**, and pick the port. "Demo data" lets you rehearse with no hardware.

## 6. Demo script (about 3 minutes)

1. **Safe.** Click Fault OFF. The dashboard shows SAFE, with S1 and S2 at a few mV.
2. **Live leak.** Click Fault ON (or press BOOT on the node). S1 rises, S2 is lower (step
   voltage shown), the load ratio stays high, the banner goes LIVE, the siren and the Tamil warning sound at the model
   and the alarm reaches the laptop by LoRa.
3. **Ghost voltage.** Put the 220 kΩ resistor (red-red-yellow) from hole **b7** to hole **b9**.
   Lift **S1 and S2** out of the water, and leave the leak wire and REF in.
   The open reading stays high, but under the 10 k load it collapses, so the banner shows GHOST and no siren sounds.
   Say it plainly: "this is an emulated ghost source".
4. **Remote control.** Mute the siren and run a load test from the laptop. This shows the LoRa link is two-way.
5. **Link health.** Point out the RSSI and SNR, the lost-packet count, the OFFLINE warning
   (unplug the node for 10 s), and the CSV log download.

## 7. First-time calibration (5 minutes)

* Put the rods in the water **before** powering the node. It switches the source off, measures the noise,
  and sets the SAFE limit itself (5 x noise, between 5 and 15 mV). Serial Monitor prints the result.
  After moving the setup, press EN to repeat it.
* "WARNING: high 50 Hz with the source OFF" means a rod is out of the water, there is pickup, or a real leak. Find out which.
* With Fault ON, note the ratio (we measured 0.50; the circuit simulation gave 0.67-0.95). Do the ghost step and note its ratio (we measured 0.06; simulated 0.04-0.11).
* If the numbers overlap, change `LIVE_RATIO` / `GHOST_RATIO` at the top of the node sketch.

Why not a fixed 40 mV limit: on 19-12-2026 the water test gave 7.6, 35.5 and 84 mV with the source ON
(0.2-0.7 mV OFF). A 40 mV limit would have called the first two SAFE.
