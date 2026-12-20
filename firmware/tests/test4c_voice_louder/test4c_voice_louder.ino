// MinKaval test 4c: LOUDER Tamil warning without an amplifier
// Speaker wire 1 <- D26 and D25, each through its OWN 100 ohm resistor
// Speaker wire 2 <- D33 and D32, each through its OWN 100 ohm resistor
// Works with only D26 and D33 connected too (less loud).
#include "voice.h"

const int SPK1_A = 26, SPK1_B = 25;      // speaker wire 1
const int SPK2_A = 33, SPK2_B = 32;       // speaker wire 2

void drive(int a, int b) {
  ledcWrite(SPK1_A, a); ledcWrite(SPK1_B, a);
  ledcWrite(SPK2_A, b); ledcWrite(SPK2_B, b);
}

void sayWarning() {
  uint32_t t0 = micros();
  for (uint32_t i = 0; i < VOICE_LEN; i++) {
    int v = VOICE[i];
    while (micros() - t0 < i * 125 / 2) {}   // 62.5 us = 16 kHz
    drive(v, 255 - v);
  }
  drive(0, 0);                               // no current while silent
}

void setup() {
  Serial.begin(115200);
  for (int p : {SPK1_A, SPK1_B, SPK2_A, SPK2_B}) ledcAttach(p, 78125, 8);
}

void loop() {
  Serial.println("Speaking");
  uint32_t t = millis();
  sayWarning();
  Serial.printf("took %lu ms (should be about %lu)\n", millis() - t, VOICE_LEN / 16);
  delay(1500);
}
