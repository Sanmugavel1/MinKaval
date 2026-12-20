// MinKaval test 4b: Tamil warning WITHOUT an amplifier (quiet test only)
// D26 -> 100 ohm -> speaker wire 1
// D33 -> 100 ohm -> speaker wire 2      (never leave out the resistors)
#include "voice.h"

const int PIN_A = 26;
const int PIN_B = 33;

void sayWarning() {
  uint32_t t0 = micros();
  for (uint32_t i = 0; i < VOICE_LEN; i++) {
    int v = VOICE[i];
    while (micros() - t0 < i * 125 / 2) {}   // 62.5 us = 16 kHz
    ledcWrite(PIN_A, v);
    ledcWrite(PIN_B, 255 - v);               // opposite direction
  }
  ledcWrite(PIN_A, 0);                       // no current while silent
  ledcWrite(PIN_B, 0);
}

void setup() {
  Serial.begin(115200);
  ledcAttach(PIN_A, 78125, 8);
  ledcAttach(PIN_B, 78125, 8);
}

void loop() {
  Serial.println("Speaking");
  sayWarning();
  delay(2000);
}
