// Ardule Input handling module - auto-split from main sketch
// Legacy filename date: 2025-11-19
// Filename normalized: 2026-12-17
//
// Contains:
//  - Button click debounce helper
//  - Long-press state checker
//  - Button feedback LED helper
//  - Rotary encoder ISR (handleEncoderAInterrupt)
//
// Relies on global state declared in the main sketch:
//  - LongPressState, lpInternal, lpMetro
//  - latchEncBtn, latchPlay, latchStop, latchBpmUp, latchBpmDn
//  - g_encDelta
//  - LED_A0, BTN_LED_MS, btnLedOffAt
//  - ENC_A_PIN, ENC_B_PIN
//

bool readButtonClick(uint8_t pin, bool &latch) {
  bool pressed = (digitalRead(pin) == LOW);
  static uint32_t lastMs[16] = {0};
  uint8_t idx = pin & 0x0F;
  uint32_t now = millis();
  bool fired = false;

  if(pressed && !latch && (now - lastMs[idx] > 30)) {
    latch = true;
    fired = true;
    lastMs[idx] = now;
  }
  if(!pressed) latch = false;
  return fired;
}

void indicateButtonFeedback() {
  digitalWrite(LED_A0, HIGH);
  btnLedOffAt = millis() + BTN_LED_MS;
  btnLedActive = true;
}

// One debounced gesture per D5/A6 press. Short fires on stable release;
// long fires once while held (or on release if a blocking operation missed it).
bool checkLongPressState(uint8_t pin, LongPressState &st, uint32_t nowMs, bool &shortClick) {
  shortClick = false;
  bool down = (digitalRead(pin) == LOW);
  if (down != st.rawDown) {
    st.rawDown = down;
    st.edgeMs = nowMs;
  }

  if (down != st.wasDown && nowMs - st.edgeMs >= 30) {
    st.wasDown = down;
    if (down) {
      st.downMs = st.edgeMs;
      st.longFired = false;
    } else if (!st.longFired) {
      if (st.edgeMs - st.downMs >= LONG_PRESS_MS) return true;
      shortClick = true;
    }
  }

  if (down && st.wasDown && !st.longFired &&
      nowMs - st.downMs >= LONG_PRESS_MS) {
    st.longFired = true;
    return true;
  }
  return false;
}

//////////////////// 인코더 ISR ////////////////////
void handleEncoderAInterrupt() {
  static uint8_t lastA = 0;
  uint8_t a = digitalRead(ENC_A_PIN);
  uint8_t b = digitalRead(ENC_B_PIN);
  if(a != lastA) {
    if(a != b) g_encDelta++;
    else       g_encDelta--;
    lastA = a;
  }
}
