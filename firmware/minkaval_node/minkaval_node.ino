/*
  MinKaval PoC - FIELD NODE (ESP32 #1, sits next to the miniature pillar box)

  What it does
   1. Makes a small, safe 50 Hz "leak" (DAC GPIO25, about 1 V rms) into the
      model water through a 1 k resistor + 10 uF cap. NO MAINS ANYWHERE.
   2. Measures the 50 Hz voltage on two sense rods (S1 near the box, S2
      farther away) against the REF rod. Only the 50 Hz part of a 0.5 s
      record is kept, so noise and DC drift are ignored.
   3. Ghost test: if a voltage is seen, a 10 k load is switched across the
      sense input (two GPIOs, no transistor). A real leak (low source
      impedance) keeps most of its voltage; a ghost (high impedance pickup)
      collapses. ratio = V_loaded / V_open.
   4. LIVE  -> siren + Tamil warning on an 8 ohm speaker driven by six pins
      (no amplifier, see sound.h), LED blinks.
   5. Sends every reading to the station by LoRa and listens for commands.

  Board: ESP32 Dev Module, Arduino core 3.x. Library: "LoRa" by Sandeep Mistry.
  Radio: SX1278 433 MHz. The receiver is a NodeMCU (minkaval_station).

  Settings taken from the water test of 19-12-2026 (test3_water_sense):
    source OFF 0.2-0.7 mV, source ON 7.6 / 35.5 / 84 mV depending on spacing.
  The old fixed 40 mV limit would have called two of those three leaks SAFE.
*/
#include <SPI.h>
#include <LoRa.h>
#include <math.h>
#include "driver/dac_continuous.h"
#include "sound.h"

enum St { SAFE, CHECK, GHOST, LIVE };   // declared early for Arduino prototypes

// ---------------- settings you may change ----------------
#define LORA_FREQ      433E6   // SX1278 module
#define LORA_SYNC      0x34    // must match the station
#define LORA_POWER     10      // dBm. Plenty for a demo; 17 pulls more from the 3V3 rail
#define NODE_ID        1

// SAFE limit = 5 x the noise measured at power-on (source off), kept inside these two values
const float LIMIT_MIN_MV = 5.0;   // about 4 x the noise expected from the water test
const float LIMIT_MAX_MV = 15.0;  // never higher, so a leak present at power-on is not hidden
const float LIVE_RATIO   = 0.30;  // loaded/open >= this  -> LIVE. Measured in water 19-12-2026: 0.47-0.50
const float GHOST_RATIO  = 0.20;  // loaded/open <  this  -> GHOST. Measured 19-12-2026 with a 220 k ghost: 0.06
const uint32_t SEND_MS   = 2000;  // heartbeat interval

// ---------------- pins ----------------
#define PIN_S1     34   // sense rod 1 (ADC1)
#define PIN_S2     35   // sense rod 2 (ADC1)
// speaker: D32 D33 D26 and D4 D15 D13, each with its own 47 ohm (sound.h)
#define PIN_LED     2   // on-board LED (beacon)
#define PIN_BTN     0   // BOOT button: fault source on/off
#define L1A 16          // S1 load: 2 x 20k to these two pins
#define L1B 17
#define L2A 21          // S2 load
#define L2B 22
#define LORA_SS   5
#define LORA_RST 14
#define LORA_DIO0 27
// SPI: SCK 18, MISO 19, MOSI 23 (ESP32 default VSPI)

// ---------------- 50 Hz fault source (DAC GPIO25, DMA, no CPU) ----------------
static dac_continuous_handle_t dacH = nullptr;
static uint8_t sineBuf[400];      // 400 samples @ 20 kHz = one 50 Hz cycle
static uint8_t flatBuf[400];
bool faultOn = true;

void setSource(bool on) {
  faultOn = on;
  if (!dacH) return;
  dac_continuous_disable(dacH);
  dac_continuous_enable(dacH);
  dac_continuous_write_cyclically(dacH, on ? sineBuf : flatBuf, sizeof(sineBuf), NULL);
}

void startSource() {
  for (int i = 0; i < 400; i++) {
    sineBuf[i] = (uint8_t)(128 + 110 * sin(2 * PI * i / 400.0));  // 1.65 V +/- 1.42 V, same swing as the water test
    flatBuf[i] = 128;
  }
  dac_continuous_config_t cfg = {};
  cfg.chan_mask = DAC_CHANNEL_MASK_CH0;  // GPIO25
  cfg.desc_num  = 4;
  cfg.buf_size  = 400;
  cfg.freq_hz   = 20000;
  cfg.offset    = 0;
  cfg.clk_src   = DAC_DIGI_CLK_SRC_APLL;
  cfg.chan_mode = DAC_CHANNEL_MODE_SIMUL;
  if (dac_continuous_new_channels(&cfg, &dacH) != ESP_OK) {
    Serial.println("DAC init failed");
    dacH = nullptr;
    return;
  }
  dac_continuous_enable(dacH);
  dac_continuous_write_cyclically(dacH, faultOn ? sineBuf : flatBuf, sizeof(sineBuf), NULL);
}

// ---------------- measurement ----------------
// --- measure begin ---
#define FS   2000      // samples per second per channel
#define NS   1000      // 0.5 s = 25 cycles of 50 Hz
#define CYC  (FS / 50) // samples in one cycle
static int16_t b1[NS], b2[NS];

// 50 Hz rms in mV. The Hann window stops slow DC drift (the 10 uF capacitors
// settling after a rod is moved) from showing up as a false 50 Hz reading.
float rms50(const int16_t *x) {
  static float sn[CYC], cs[CYC], win[NS];
  static bool ready = false;
  if (!ready) {
    for (int i = 0; i < CYC; i++) { sn[i] = sinf(2 * PI * i / CYC); cs[i] = cosf(2 * PI * i / CYC); }
    for (int i = 0; i < NS; i++) win[i] = 0.5f - 0.5f * cosf(2 * PI * i / NS);
    ready = true;
  }
  float mean = 0, a = 0, b = 0;
  for (int i = 0; i < NS; i++) mean += x[i];
  mean /= NS;
  for (int i = 0; i < NS; i++) {
    float v = (x[i] - mean) * win[i];
    a += v * sn[i % CYC];
    b += v * cs[i % CYC];
  }
  return 4.0f * sqrtf(a * a + b * b) / NS / 1.41421356f;
}

float totalRms(const int16_t *x) {
  float mean = 0, acc = 0;
  for (int i = 0; i < NS; i++) mean += x[i];
  mean /= NS;
  for (int i = 0; i < NS; i++) { float d = x[i] - mean; acc += d * d; }
  return sqrtf(acc / NS);
}

// --- measure end ---

void sampleBoth() {
  const uint32_t T = 1000000UL / FS;
  uint32_t t = micros();
  int late = 0;
  for (int i = 0; i < NS; i++) {
    while ((uint32_t)(micros() - t) < T) {}
    if ((uint32_t)(micros() - t) > 2 * T) late++;
    t += T;
    b1[i] = analogReadMilliVolts(PIN_S1);
    b2[i] = analogReadMilliVolts(PIN_S2);
  }
  if (late > 10) Serial.println("TIMING PROBLEM: ADC too slow, readings not reliable");
}

void loadOn(bool on) {
  if (on) {               // 20k to 3.3 V || 20k to 0 V = 10 k to the 1.65 V bias
    pinMode(L1A, OUTPUT); digitalWrite(L1A, HIGH);
    pinMode(L1B, OUTPUT); digitalWrite(L1B, LOW);
    pinMode(L2A, OUTPUT); digitalWrite(L2A, HIGH);
    pinMode(L2B, OUTPUT); digitalWrite(L2B, LOW);
  } else {                // high impedance = no load
    pinMode(L1A, INPUT); pinMode(L1B, INPUT);
    pinMode(L2A, INPUT); pinMode(L2B, INPUT);
  }
}

// ---------------- state ----------------
const char *stName[] = {"SAFE", "CHECK", "GHOST", "LIVE"};
volatile St state = SAFE;
St lastRaw = SAFE;
float limitMv = LIMIT_MIN_MV;
float v1 = 0, v2 = 0, v1L = 0, v2L = 0, ratio = 1, purity = 0;
uint32_t seq = 0, lastSend = 0;
volatile bool muted = false, beeping = false;
bool forceTest = false, radioOk = false;

St classify() {
  sampleBoth();
  v1 = rms50(b1);
  v2 = rms50(b2);
  float r = totalRms(b1);
  purity = r > 1 ? fminf(v1 / r, 1.0f) : 0;   // how much of S1 signal is 50 Hz
  float vMax = fmaxf(v1, v2);
  float lim = state == SAFE ? limitMv : 0.7f * limitMv;   // stops flicker at the limit
  if (vMax < lim && !forceTest) { ratio = 1; v1L = v1; v2L = v2; return SAFE; }

  loadOn(true);
  delay(60);              // let it settle
  sampleBoth();
  loadOn(false);
  v1L = rms50(b1);
  v2L = rms50(b2);
  forceTest = false;
  ratio = (v1 >= v2) ? (v1 > 1 ? v1L / v1 : 1) : (v2 > 1 ? v2L / v2 : 1);
  if (vMax < lim) return SAFE;
  if (ratio >= LIVE_RATIO) return LIVE;
  if (ratio < GHOST_RATIO) return GHOST;
  return CHECK;
}

// Source off, take the largest of 3 noise readings, set the SAFE limit from it.
void calibrate() {
  bool was = faultOn;
  setSource(false);
  delay(300);
  float n = 0;
  for (int i = 0; i < 3; i++) {
    sampleBoth();
    n = fmaxf(n, fmaxf(rms50(b1), rms50(b2)));
  }
  limitMv = constrain(5 * n, LIMIT_MIN_MV, LIMIT_MAX_MV);
  Serial.printf("Noise with source OFF: %.2f mV -> SAFE limit %.1f mV\n", n, limitMv);
  if (5 * n > LIMIT_MAX_MV)
    Serial.println("WARNING: high 50 Hz with the source OFF. Rods out of water, pickup, or a real leak?");
  setSource(was);
  delay(300);
}

// ---------------- siren + beacon ----------------
void beep(int f, int ms) {
  beeping = true;
  sndTone(f); delay(ms); sndStop();
  beeping = false;
}

// Runs on the other CPU core, so the sound does not stop during a measurement.
void sirenTask(void *) {
  sndBegin();
  for (;;) {
    bool want = state == LIVE && !muted;
    if (!beeping) alarmTick(want);
    digitalWrite(PIN_LED, want ? (millis() / 150) % 2 : state == GHOST ? (millis() / 1000) % 2 : LOW);
    vTaskDelay(pdMS_TO_TICKS(10));
  }
}

// ---------------- LoRa ----------------
#define LORA_SPI 1000000     // 1 MHz: slower than the library's 8 MHz, safer with jumper wires
uint8_t loraReg(uint8_t addr, int value = -1) {          // read, or write if a value is given
  SPI.beginTransaction(SPISettings(LORA_SPI, MSBFIRST, SPI_MODE0));
  digitalWrite(LORA_SS, LOW);
  SPI.transfer(value < 0 ? addr : addr | 0x80);
  uint8_t v = SPI.transfer(value < 0 ? 0 : value);
  digitalWrite(LORA_SS, HIGH);
  SPI.endTransaction();
  return v;
}

// Sends with a time limit. The library's own endPacket() waits for ever if the module resets.
bool transmit(const char *text) {
  if (!LoRa.beginPacket()) return false;
  LoRa.print(text);
  LoRa.endPacket(true);
  uint32_t t = millis();
  while (millis() - t < 500) {
    uint8_t irq = loraReg(0x12);
    if (irq != 0xFF && (irq & 0x08)) { loraReg(0x12, 0x08); LoRa.receive(); return true; }   // FF = no answer at all
    delay(2);
  }
  // version must be 12; mode 8B = still sending, 09 = the module restarted (weak 3.3 V), 00/FF = wiring
  Serial.printf("LoRa SEND FAILED: version %02X mode %02X irq %02X power %02X\n",
                loraReg(0x42), loraReg(0x01), loraReg(0x12), loraReg(0x09));
  return false;
}

bool radioBegin() {
  LoRa.setPins(LORA_SS, LORA_RST, LORA_DIO0);
  LoRa.setSPIFrequency(LORA_SPI);
  if (!LoRa.begin(LORA_FREQ)) return false;
  LoRa.setSyncWord(LORA_SYNC);
  LoRa.setSpreadingFactor(7);   // must match the station
  LoRa.setSignalBandwidth(125E3);
  LoRa.setTxPower(LORA_POWER);
  LoRa.enableCrc();
  pinMode(LORA_DIO0, INPUT);
  LoRa.receive();
  return true;
}

// --- packet begin ---
// MK,id,seq,state,v1,v2,v1l,v2l,r,pur,src,mute,up,lim   (about 55 letters = 0.1 s on air,
// the old JSON text took 0.27 s). The station turns it back into JSON for the dashboard.
void makePacket(char *p, size_t size) {
  snprintf(p, size, "MK,%d,%lu,%c,%.1f,%.1f,%.1f,%.1f,%.2f,%.2f,%d,%d,%lu,%.1f",
    NODE_ID, (unsigned long)seq++, stName[state][0], v1, v2, v1L, v2L, ratio, purity,
    faultOn ? 1 : 0, muted ? 1 : 0, (unsigned long)(millis() / 1000), limitMv);
}
// --- packet end ---

// Says what the module answered: 12 = fine, 00 or FF = no contact.
void sayRadio() {
  if (radioOk) { Serial.println("LoRa OK"); return; }
  Serial.printf("LoRa not found, it answered %02X %02X %02X (must be 12) - local alarm still works\n",
                loraReg(0x42), loraReg(0x42), loraReg(0x42));
}

void sendReading() {
  char p[120];
  makePacket(p, sizeof(p));
  Serial.println(p);
  lastSend = millis();
  if (!radioOk) {                // no radio: the local siren still works, keep retrying
    radioOk = radioBegin();
    sayRadio();
    if (!radioOk) return;
  }
  if (!transmit(p)) radioOk = false;      // restarted before the next reading
}

void handleCommand(const String &c) {
  Serial.print("CMD "); Serial.println(c);
  if (c == "FAULT:1") setSource(true);
  else if (c == "FAULT:0") setSource(false);
  else if (c == "MUTE:1") muted = true;
  else if (c == "MUTE:0") muted = false;
  else if (c == "TEST") forceTest = true;
  else if (c == "PING") beep(1500, 80);
  lastSend = 0;   // reply soon with the new state
}

// Radio stays in continuous receive and remembers a waiting packet (DIO0 wire not needed),
// so a command that arrives while we are busy sampling is kept, not lost.
void pollLoRa() {
  if (!radioOk || !(loraReg(0x12) & 0x40)) return;   // ask the chip: packet waiting?
  int n = LoRa.parsePacket();
  String s;
  while (LoRa.available()) s += (char)LoRa.read();
  LoRa.receive();
  if (!n) return;
  String pre = "CMD:" + String(NODE_ID) + ":";
  if (s.startsWith(pre)) handleCommand(s.substring(pre.length()));
}

// ---------------- main ----------------
void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_BTN, INPUT_PULLUP);
  loadOn(false);
  analogSetPinAttenuation(PIN_S1, ADC_11db);
  analogSetPinAttenuation(PIN_S2, ADC_11db);
  startSource();
  loadOn(true);          // charges the 10 uF input capacitors in under 1 s (5 s time constant without it)
  delay(800);
  loadOn(false);
  delay(300);
  calibrate();
  xTaskCreatePinnedToCore(sirenTask, "siren", 4096, NULL, 1, NULL, 0);

  radioOk = radioBegin();
  sayRadio();
  beep(1000, 120);
  Serial.println("MinKaval node ready");
}

void loop() {
  // BOOT button toggles the fault source
  static bool lastBtn = HIGH;
  bool b = digitalRead(PIN_BTN);
  if (lastBtn == HIGH && b == LOW) { setSource(!faultOn); beep(faultOn ? 1200 : 600, 60); }
  lastBtn = b;

  pollLoRa();
  St raw = classify();
  // need two equal results in a row before changing state (debounce)
  bool changed = false;
  if (raw == lastRaw && raw != state) { state = raw; changed = true; if (state != LIVE) muted = false; }
  lastRaw = raw;

  pollLoRa();
  if (changed || millis() - lastSend > SEND_MS) sendReading();

  uint32_t t = millis();
  while (millis() - t < 50) { pollLoRa(); delay(5); }
}
