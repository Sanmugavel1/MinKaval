// MinKaval test 5: loudest sound without an amplifier (siren, then Tamil warning)
// Speaker wire 1 <- D32, D33, D26     speaker wire 2 <- D4, D15, D13
// Each pin through its OWN 47 ohm resistor. Board: ESP32 Dev Module.
#include "sound.h"

void setup() {
  Serial.begin(115200);
  sndBegin();
  Serial.println("Siren + Tamil warning, repeating");
}

void loop() {
  alarmTick(true);
  delay(10);
}
