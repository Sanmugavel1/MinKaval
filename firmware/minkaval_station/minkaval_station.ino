/*
  MinKaval PoC - STATION / RECEIVER
  Board: NodeMCU (ESP8266) + LoRa SX1278 433 MHz, plugged into the laptop by USB
  Arduino board setting: "NodeMCU 1.0 (ESP-12E Module)". Library: LoRa (Sandeep Mistry).

  SX1278 -> NodeMCU
    3.3V -> 3V3 (never VIN / 5 V)     GND  -> GND
    SCK  -> D5                        MISO -> D6
    MOSI -> D7                        NSS  -> D2
    RST  -> D0                        DIO0 -> D1
  Optional LIVE lamp: D8 -> 220 ohm -> LED + , LED - -> GND

  NSS is on D2, not D8: D8 must be LOW while the NodeMCU starts, and the
  SX1278 NSS line can hold it HIGH, which stops the board from booting.

  - Unpacks the node's short packet into one JSON line for dashboard/index.html
    and adds RSSI and SNR.
  - Lines from the laptop that start with "CMD:" go to the node by LoRa,
    e.g.  CMD:1:FAULT:0   CMD:1:MUTE:1   CMD:1:TEST
*/
#include <SPI.h>
#include <LoRa.h>

// ---------------- radio settings: must match the node ----------------
#define LORA_FREQ  433E6
#define LORA_SYNC  0x34
#define LORA_POWER 10      // dBm; enough for a demo, gentle on the 3V3 pin

// ---------------- pins (GPIO numbers, NodeMCU label in the comment) ----------------
#define LORA_SS    4       // D2
#define LORA_RST  16       // D0
#define LORA_DIO0  5       // D1
#define PIN_LED    2       // D4, on-board blue LED, ON when LOW
#define PIN_ALARM 15       // D8, optional lamp
// SPI is fixed on the ESP8266: SCK 14 (D5), MISO 12 (D6), MOSI 13 (D7)

bool live = false;
uint32_t lastPacket = 0;
String line;

#define LORA_SPI 1000000     // 1 MHz: safer with jumper wires than the library's 8 MHz
uint8_t loraReg(uint8_t addr, int value = -1) {          // read, or write if a value is given
  SPI.beginTransaction(SPISettings(LORA_SPI, MSBFIRST, SPI_MODE0));
  digitalWrite(LORA_SS, LOW);
  SPI.transfer(value < 0 ? addr : addr | 0x80);
  uint8_t v = SPI.transfer(value < 0 ? 0 : value);
  digitalWrite(LORA_SS, HIGH);
  SPI.endTransaction();
  return v;
}

// Sends with a time limit (the library's endPacket() can wait for ever).
bool transmit(const String &text) {
  if (!LoRa.beginPacket()) return false;
  LoRa.print(text);
  LoRa.endPacket(true);
  uint32_t t = millis();
  bool ok = false;
  while (!ok && millis() - t < 500) { uint8_t q = loraReg(0x12); ok = q != 0xFF && (q & 0x08); delay(1); }
  loraReg(0x12, 0x08);
  LoRa.receive();
  return ok;
}

bool radioBegin() {
  LoRa.setPins(LORA_SS, LORA_RST, LORA_DIO0);
  LoRa.setSPIFrequency(LORA_SPI);
  if (!LoRa.begin(LORA_FREQ)) return false;
  LoRa.setSyncWord(LORA_SYNC);
  LoRa.setSpreadingFactor(7);   // must match the node
  LoRa.setSignalBandwidth(125E3);
  LoRa.setTxPower(LORA_POWER);
  LoRa.enableCrc();
  pinMode(LORA_DIO0, INPUT);
  LoRa.receive();
  return true;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_ALARM, OUTPUT);
  digitalWrite(PIN_ALARM, LOW);
  while (!radioBegin()) {       // keep trying, so a loose wire can be fixed live
    Serial.println("\n{\"err\":\"LoRa not found - check 3V3, GND, D5 D6 D7 D2 D0\"}");
    for (int i = 0; i < 20; i++) { digitalWrite(PIN_LED, i & 1); delay(100); }
  }
  Serial.println("\n{\"info\":\"station ready\"}");
}

// --- packet begin ---
// Node packet: MK,id,seq,state,v1,v2,v1l,v2l,r,pur,src,mute,up,lim
const int NF = 14;
bool packetToJson(const char *pkt, char *out, size_t size, bool *isLive) {
  static const char *KEY[NF] = {"", "id", "seq", "st", "v1", "v2", "v1l", "v2l",
                                "r", "pur", "src", "mute", "up", "lim"};
  char b[120];
  if (strncmp(pkt, "MK,", 3) != 0 || strlen(pkt) >= sizeof(b)) return false;
  strcpy(b, pkt);
  const char *f[NF];
  int n = 0;
  for (char *p = b; p; ) {
    if (n == NF) return false;
    f[n++] = p;
    p = strchr(p, ',');
    if (p) *p++ = 0;
  }
  if (n != NF) return false;
  for (int i = 1; i < NF; i++) {                 // only plain numbers may pass
    if (i == 3) continue;
    if (!*f[i] || strspn(f[i], "0123456789.") != strlen(f[i])) return false;
  }
  const char *st = !strcmp(f[3], "S") ? "SAFE" : !strcmp(f[3], "C") ? "CHECK"
                 : !strcmp(f[3], "G") ? "GHOST" : !strcmp(f[3], "L") ? "LIVE" : nullptr;
  if (!st) return false;
  size_t k = 0;
  for (int i = 1; i < NF; i++) {
    k += i == 3 ? snprintf(out + k, size - k, ",\"st\":\"%s\"", st)
                : snprintf(out + k, size - k, "%c\"%s\":%s", i == 1 ? '{' : ',', KEY[i], f[i]);
    if (k >= size) return false;
  }
  *isLive = f[3][0] == 'L';
  return true;
}
// --- packet end ---

void pollRadio() {
  if (!(loraReg(0x12) & 0x40)) return;           // ask the chip itself: packet waiting? (DIO0 wire not needed)
  bool dio0 = digitalRead(LORA_DIO0);
  int n = LoRa.parsePacket();
  char pkt[120];
  int k = 0;
  while (LoRa.available()) {
    char c = LoRa.read();
    if (k < (int)sizeof(pkt) - 1) pkt[k++] = c;
  }
  pkt[k] = 0;
  int rssi = LoRa.packetRssi();
  float snr = LoRa.packetSnr();
  LoRa.receive();
  if (!n) return;                                // failed the CRC check
  lastPacket = millis();
  static bool told = false;
  if (!told) {
    told = true;
    Serial.println(dio0 ? "{\"info\":\"first packet received\"}"
                        : "{\"info\":\"first packet received (DIO0-D1 wire not working, but not needed)\"}");
  }
  char js[260];
  if (!packetToJson(pkt, js, sizeof(js), &live)) return;
  Serial.print(js);
  Serial.print(",\"rssi\":"); Serial.print(rssi);
  Serial.print(",\"snr\":");  Serial.print(snr, 1);
  Serial.println("}");
}

// Every 2 s: is the module still listening with our settings? If not, start it again.
void checkRadio() {
  static uint32_t t = 0, said = 0;
  if (millis() - t < 2000) return;
  t = millis();
  uint8_t ver = loraReg(0x42), mode = loraReg(0x01), sync = loraReg(0x39);
  if (ver != 0x12 || mode != 0x85 || sync != LORA_SYNC) {
    Serial.printf("{\"err\":\"LoRa module lost its settings (version %02X mode %02X sync %02X), restarting it\"}\n", ver, mode, sync);
    if (!radioBegin()) Serial.println("{\"err\":\"LoRa not found - check 3V3, GND, D5 D6 D7 D2 D0\"}");
  } else if (millis() - lastPacket > 15000 && millis() - said > 15000) {
    said = millis();
    Serial.printf("{\"info\":\"listening, no packet for %lu s (signal now %d dBm)\"}\n", (millis() - lastPacket) / 1000, loraReg(0x1B) - 164);
  }
}

void loop() {
  pollRadio();
  checkRadio();

  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      line.trim();
      if (line.startsWith("CMD:")) {
        bool ok = transmit(line);
        Serial.print(ok ? "{\"sent\":\"" : "{\"err\":\"could not send "); Serial.print(line); Serial.println("\"}");
      }
      line = "";
    } else if (line.length() < 60) line += c;
  }

  bool on = live && (millis() / 150) % 2;
  digitalWrite(PIN_LED, on ? LOW : HIGH);        // NodeMCU LED is ON when LOW
  digitalWrite(PIN_ALARM, live);
}
