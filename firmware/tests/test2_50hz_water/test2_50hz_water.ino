// MinKaval test: 50 Hz AC, about 2 V rms between GPIO25 and GPIO26

void setup() {
}

void loop() {
  static uint32_t next = micros();
  static int i = 0;

  int s = lround(110 * sin(2 * PI * i / 100));
  while ((int32_t)(micros() - next) < 0) {}
  next += 200;                 // 100 steps x 200 us = 20 ms = 50 Hz

  dacWrite(25, 128 + s);
  dacWrite(26, 128 - s);       // opposite direction
  i = (i + 1) % 100;
}
