// MinKaval test 3: ESP32 makes 50 Hz in water AND measures it
// Source: D25 (through 1k) and D26.  Sense: D34 and D35.  No mains, no 32 V supply.

bool sourceOn = true;

void setup() {
  Serial.begin(115200);
}

// runs the 50 Hz source for 1 second, returns 50 Hz mV (rms) between D34 and D35
float measure() {
  float s = 0, c = 0;
  int late = 0;
  uint32_t next = micros();
  for (int n = 0; n < 5000; n++) {          // 5000 x 200 us = 1 second
    float a = 2 * PI * (n % 100) / 100;     // 100 steps = one 50 Hz cycle
    float sa = sinf(a), ca = cosf(a);
    int v = sourceOn ? lroundf(110 * sa) : 0;

    while ((int32_t)(micros() - next) < 0) {}
    if ((int32_t)(micros() - next) > 200) late++;
    next += 200;

    dacWrite(25, 128 + v);
    dacWrite(26, 128 - v);

    // even steps read D34, odd steps read D35 (subtracted)
    float mv = (n & 1) ? -(float)analogReadMilliVolts(35) : (float)analogReadMilliVolts(34);
    s += mv * sa;
    c += mv * ca;
  }
  if (late > 50) Serial.println("TIMING PROBLEM");
  return 2.0f * sqrtf(s * s + c * c) / 2500 / 1.4142f;
}

void loop() {
  sourceOn = true;
  measure();                                // settle
  float on = measure();
  sourceOn = false;
  measure();
  float off = measure();
  Serial.printf("Source ON: %.1f mV   Source OFF: %.1f mV\n", on, off);
}
