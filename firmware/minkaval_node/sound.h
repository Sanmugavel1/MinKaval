// Loudest sound from ESP32 pins alone (no amplifier).
// Speaker wire 1 <- D32, D33, D26     speaker wire 2 <- D4, D15, D13
// EVERY pin needs its OWN 47 ohm resistor (two 100 ohm in parallel are fine).
// One side goes HIGH while the other goes LOW, so the speaker sees 3.3 V both ways.
// About 20 mA per pin. Never use less than 47 ohm.
#pragma once
#include "voice.h"
#include "soc/ledc_struct.h"
#include "driver/gpio.h"

const uint8_t SPK1[3] = {32, 33, 26}, SPK2[3] = {4, 15, 13};
enum SndMode : uint8_t { SND_OFF, SND_TONE, SND_VOICE };
static volatile uint8_t sndMode = SND_OFF;
static volatile uint32_t sndPos = 0;      // place in the voice
static volatile uint8_t sndHalf = 3;      // tone: half period in 1/16000 s (3 = 2667 Hz, 4 = 2000 Hz)
static hw_timer_t *sndTimer = nullptr;

static inline void IRAM_ATTR sndDuty(int ch, uint32_t d) {       // d = 0..256
  LEDC.channel_group[0].channel[ch].duty.duty = d << 4;
  LEDC.channel_group[0].channel[ch].conf0.sig_out_en = 1;
  LEDC.channel_group[0].channel[ch].conf1.duty_start = 1;
}

static void IRAM_ATTR sndIsr() {                                 // 16000 times per second
  static uint8_t cnt = 0;
  static bool hi = false, quiet = false;
  uint32_t a;
  if (sndMode == SND_VOICE && sndPos < VOICE_LEN) {
    a = VOICE[sndPos];
    sndPos = sndPos + 1;
    a += a >> 7;                                                 // 0..255 -> 0..256
  } else if (sndMode == SND_TONE) {
    if (++cnt >= sndHalf) { cnt = 0; hi = !hi; }
    a = hi ? 256 : 0;                                            // full square wave = loudest
  } else {
    sndMode = SND_OFF;
    if (!quiet) { sndDuty(0, 0); sndDuty(1, 0); quiet = true; }  // no current while silent
    return;
  }
  quiet = false;
  sndDuty(0, a);
  sndDuty(1, 256 - a);
}

// Call from the task that owns the sound: the interrupt then runs on that CPU core.
void sndBegin() {
  for (int i = 0; i < 3; i++) {
    ledcAttachChannel(SPK1[i], 78125, 8, 0);                     // 3 pins share channel 0
    ledcAttachChannel(SPK2[i], 78125, 8, 1);                     // 3 pins share channel 1
    gpio_set_drive_capability((gpio_num_t)SPK1[i], GPIO_DRIVE_CAP_3);
    gpio_set_drive_capability((gpio_num_t)SPK2[i], GPIO_DRIVE_CAP_3);
  }
  ledcWrite(SPK1[0], 0);
  ledcWrite(SPK2[0], 0);
  sndTimer = timerBegin(8000000);
  timerAttachInterrupt(sndTimer, &sndIsr);
  timerAlarm(sndTimer, 500, true, 0);                            // 8 MHz / 500 = 16 kHz
}

void sndTone(int hz) { sndHalf = constrain((8000 + hz / 2) / hz, 1, 200); sndMode = SND_TONE; }
void sndVoice()      { sndMode = SND_OFF; sndPos = 0; sndMode = SND_VOICE; }
void sndStop()       { sndMode = SND_OFF; }

// Call often. Siren for 1.5 s, then the Tamil warning, and again while 'want' is true.
void alarmTick(bool want) {
  static uint8_t phase = 0;                                      // 0 off, 1 siren, 2 voice
  static uint32_t t0 = 0;
  if (!want) { if (phase) { sndStop(); phase = 0; } return; }
  if (phase == 0 || (phase == 2 && sndMode != SND_VOICE)) { phase = 1; t0 = millis(); }
  if (phase == 1) {
    uint32_t t = millis() - t0;
    if (t < 1500) sndTone((t / 150) % 2 ? 2667 : 2000);
    else { sndVoice(); phase = 2; }
  }
}
