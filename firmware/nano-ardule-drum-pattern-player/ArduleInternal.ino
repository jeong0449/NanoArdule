// Built-in (Emergency) Pattern support
// Legacy filename date: 2026-01-15
// Filename normalized: 2026-12-17
//
// Purpose:
//  - Keep a small, always-available set of patterns in flash (PROGMEM)
//  - Allow the user to browse + play them even when SD init fails
//
// Data sources:
//  - emergency_index.h    : human-readable list (genre/code/steps)
//  - emergency_payload.h  : packed 2-bit grid records

#include "emergency_index.h"
#include "emergency_payload.h"

// Externs provided by the main sketch
// PATTERN_PPQ is defined in the main sketch.
extern int16_t patternBpm;
extern uint32_t usPerQuarter;
extern uint32_t usPerTick;

// Pattern engine state is exposed in the main sketch via macros:
//   patEvents, patEventCount, patEventIndex, patLoopLenTicks, patLoaded
// We intentionally do NOT redeclare them here, because they are macros.

extern PlaySource playSource;
extern PlayState  playState;
extern void startBeatEngine();
extern void stopAllPlaybackAndReset(bool toIdle);
extern void beginLoadedPatternPlayback();

// Public UI globals
uint8_t internalCursor = 0;
bool    internalModePlaying = false;

bool loadInternalPatternIntoMemory(uint8_t pid) {
  resetPatternBuffer(PAT_LOAD_OK);
  if (pid >= EMERGENCY_PATTERN_COUNT) return resetPatternBuffer(PAT_LOAD_EMPTY);

  uint16_t base = pgm_read_word(&emergencyOffsets[pid]);
  const uint8_t *record = emergencyPayload + base;
  uint8_t stepsInBar = pgm_read_byte(record);
  if (stepsInBar == 0 || (stepsInBar & 3u)) return resetPatternBuffer(PAT_LOAD_FORMAT);
  uint16_t slotMask = pgm_read_byte(record + 1);
  slotMask |= (uint16_t)pgm_read_byte(record + 2) << 8;
  uint8_t stride = stepsInBar >> 2;

  // IMPORTANT:
  // The emergency payload encodes **1 bar** patterns (variable steps per bar).
  // Map steps to ticks within a single 4/4 bar, exactly like SD-based ADP.
  // (The previous implementation incorrectly spread 1-bar grids across 2 bars,
  // which made INTERNAL playback feel slow and desynced LEDs at the start.)
  uint32_t barTicks = (uint32_t)PATTERN_PPQ * 4UL; // 1 bar (4 quarter notes)
  if (barTicks > 65535UL) barTicks = 65535UL;
  uint32_t stepTicks = barTicks / (uint32_t)stepsInBar;
  if (stepTicks == 0) stepTicks = 1;

  for (uint8_t step = 0; step < stepsInBar; step++) {
    uint32_t baseTick32 = (uint32_t)step * stepTicks;
    if (baseTick32 > barTicks) baseTick32 = barTicks;
    uint16_t baseTick = (uint16_t)baseTick32;

    const uint8_t *grid = record + 3 + (step >> 2);
    uint16_t mask = slotMask;
    uint8_t shift = (step & 3u) * 2u;
    for (uint8_t slot = 0; slot < EMERGENCY_SLOTS; slot++, mask >>= 1) {
      if (!(mask & 1u)) continue;
      uint8_t acc = (pgm_read_byte(grid) >> shift) & 3u;
      grid += stride;
      if (acc == 0) continue;
      if (patEventCount >= PAT_MAX_EVENTS) return resetPatternBuffer(PAT_LOAD_EVENTS);

      uint8_t note = ADP_SLOT_NOTE[slot];
      uint8_t vel  = (acc >= 3 ? 112 : (acc == 2 ? 96 : 64));

      PatternEvent &ev = patEvents[patEventCount++];
      ev.tick   = baseTick;
      ev.status = 0x99;   // ch10 note on
      ev.d1     = note;
      ev.d2     = vel;
    }
  }

  patLoopLenTicks = (uint16_t)barTicks;
  if (patEventCount == 0) return resetPatternBuffer(PAT_LOAD_EMPTY);

  // BPM timing for pattern preview
  usPerQuarter = 60000000UL / (uint32_t)patternBpm;
  if (usPerQuarter == 0) usPerQuarter = 1;
  usPerTick    = usPerQuarter / (uint32_t)PATTERN_PPQ;
  if (usPerTick == 0) usPerTick = 1;

  patLoaded = true;
  return true;
}

void startInternalPatternPlayback(uint8_t pid) {
  stopAllPlaybackAndReset(true);
  internalModePlaying = false;
  previewAllMode = false;
  previewLoopCount = 0;
  if (!loadInternalPatternIntoMemory(pid)) return;

  internalModePlaying = true;
  // Ensure the INTERNAL path starts with the same timing reset semantics as SD patterns.
  beginLoadedPatternPlayback();
}
