// MinKaval test 6: checks each wire between the ESP32 node and its SX1278
// Wiring: SCK D18, MISO D19, MOSI D23, NSS D5, RST D14, DIO0 D27, 3V3, GND. Antenna fitted.
#include <SPI.h>
#define SS_PIN 5
#define RST_PIN 14
#define DIO0_PIN 27
uint32_t hz = 1000000;

uint8_t reg(uint8_t a, int v = -1) {
  SPI.beginTransaction(SPISettings(hz, MSBFIRST, SPI_MODE0));
  digitalWrite(SS_PIN, LOW); delayMicroseconds(2);
  SPI.transfer(v < 0 ? a : a | 0x80);
  uint8_t r = SPI.transfer(v < 0 ? 0 : v);
  delayMicroseconds(2); digitalWrite(SS_PIN, HIGH);
  SPI.endTransaction();
  return r;
}
void resetChip() { digitalWrite(RST_PIN, LOW); delay(10); digitalWrite(RST_PIN, HIGH); delay(20); }

void spiTest() {
  for (uint32_t f : {100000UL, 1000000UL, 8000000UL}) {
    hz = f;
    int rd = 0, wr = 0;
    for (int i = 0; i < 500; i++) {
      if (reg(0x42) != 0x12) rd++;
      uint8_t v = i * 37 + 11;
      reg(0x39, v);                       // sync word register: free to use as a scratch pad
      if (reg(0x39) != v) wr++;
    }
    Serial.printf("SPI %4lu kHz: read errors %d/500, write errors %d/500\n", f / 1000, rd, wr);
  }
  hz = 1000000;
}

void txTest(int level) {                  // PA_BOOST, level = dBm
  resetChip();
  reg(0x01, 0x00); delay(5); reg(0x01, 0x80); delay(5);              // sleep, LoRa mode
  reg(0x01, 0x81); delay(5);
  reg(0x06, 0x6C); reg(0x07, 0x40); reg(0x08, 0x00);                 // 433 MHz
  reg(0x1D, 0x72); reg(0x1E, 0x74); reg(0x39, 0x34);
  reg(0x09, 0x80 | (level - 2));
  reg(0x40, 0x40);                        // DIO0 = sent
  reg(0x0E, 0); reg(0x0D, 0);
  for (int i = 0; i < 20; i++) reg(0x00, 'T');
  reg(0x22, 20);
  uint8_t m0 = reg(0x01), p0 = reg(0x09);
  reg(0x01, 0x83);
  uint32_t t = millis(); uint8_t irq = 0;
  while (millis() - t < 500 && !((irq = reg(0x12)) & 0x08)) delay(1);
  Serial.printf("SEND %2d dBm: %s after %lu ms | before: mode %02X power %02X | after: mode %02X irq %02X power %02X | DIO0 %s\n",
    level, irq & 0x08 ? "OK" : "FAILED", millis() - t, m0, p0, reg(0x01), irq, reg(0x09), digitalRead(DIO0_PIN) ? "HIGH (good)" : "LOW");
  reg(0x12, 0xFF);
}

void setup() {
  Serial.begin(115200);
  pinMode(SS_PIN, OUTPUT); digitalWrite(SS_PIN, HIGH);
  pinMode(RST_PIN, OUTPUT); pinMode(DIO0_PIN, INPUT_PULLDOWN);
  SPI.begin();
}

void loop() {
  Serial.println("\n--- LoRa wire check ---");
  resetChip();
  Serial.printf("Version %02X (must be 12)\n", reg(0x42));
  reg(0x39, 0x55); uint8_t a = reg(0x39); resetChip(); uint8_t b = reg(0x39);
  Serial.printf("RST wire: wrote %02X, after reset %02X -> %s\n", a, b, b == 0x12 ? "OK" : "NOT working (D14)");
  spiTest();
  for (int l : {2, 10, 17}) txTest(l);
  delay(1500);
}
