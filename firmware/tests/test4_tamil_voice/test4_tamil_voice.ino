// MinKaval test 4: ESP32 + PAM8403 + 8 ohm speaker says the Tamil warning
// "Echcharikkai! Thanneeril minsaaram! Aruge sellaatheer!"
// D26 -> 10k -> PAM8403 L.   1k from PAM8403 L to GND.
#include "voice.h"

const int PIN_VOICE = 26;
const int VOLUME = 60;          // 0 to 100. Start at 60.

void sayWarning() {
  uint32_t t0 = micros();
  for (uint32_t i = 0; i < VOICE_LEN; i++) {
    int s = 128 + ((int)VOICE[i] - 128) * VOLUME / 100;
    while (micros() - t0 < i * 125 / 2) {}      // 62.5 us = 16 kHz
    dacWrite(PIN_VOICE, s);
  }
  dacWrite(PIN_VOICE, 128);
}

void setup() {
  Serial.begin(115200);
  for (int v = 0; v <= 128; v++) { dacWrite(PIN_VOICE, v); delay(3); }   // no loud pop
}

void loop() {
  Serial.println("Speaking");
  sayWarning();
  delay(2000);
}
