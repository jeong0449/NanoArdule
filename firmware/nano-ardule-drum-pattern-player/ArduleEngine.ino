// Ardule Playback Engine module - auto-split from main sketch
// Legacy filename date: 2025-11-30
// Filename normalized: 2026-12-17
//
// Contains:
//  - Beat/BPM timing & beat LED control
//  - Pattern playback loop (2-bar absolute-time engine)
//  - SONG (Type 0 MIDI) streaming playback from SD
//
// Relies on global state & helpers declared in the main sketch:
//  - patternBpm, songBpm, playSource, playState, beatIntervalMs, beatIndex, beatLedPin, beatLedOffAtMs,
//    nextBeatMs, usPerQuarter, usPerTick, songPPQ, patLoaded, patLoopLenTicks, patLoopStartUs,
//    patEventIndex, patEventCount, patEvents[], previewAllMode, previewLoopCount,
//    playFile, playFileOpen, nextEventUs, haveNextEvent, endOfTrack, runningStatus, etc.
//  - enums/consts: PLAY_SRC_PATTERN, PLAY_SRC_SONG, PLAY_SRC_NONE,
//                  PLAYSTATE_PLAYING, PLAYSTATE_IDLE, PLAYSTATE_PAUSED,
//                  BEATS_PER_BAR, TOTAL_BEATS
//  - helpers: sendMidiMessage2/3, sendMidiPanic, buildCurrentPatternFilePath, buildCurrentSongFilePath,
//             loadCurrentPatternIntoMemory, openCurrentMidiSongFile, readMidiDelta, readFileByte,
//             stopBeatEngine(), startBeatEngine(), handleEndOfTrackEvent(), advanceAutoPatternPreview(),
//             updateBeatTimingFromBpm(), showPatternPlayScreen(), showPatternListScreen()
//  - hardware: LED_A0, LED_A1, LED_A2
//

// 패턴 재생 첫 루프 여부 플래그
static bool patFirstTick = true;

// 패턴 재생에서 "직전 플레이 상태"를 기억해서
// PAUSED → PLAYING으로 돌아올 때 루프를 깨끗이 재시작하기 위한 플래그

// MULTI song-start burst guard
//
// Symptom:
// - In MULTI SONG playback, the very beginning can sound like a short "burst"
//   where the first notes feel clumped together.
//
// Cause (typical):
// - SD open / header parsing can take time.
// - If the MIDI event scheduler's time base (nextEventUs) is armed *before*
//   the blocking work finishes, the first service loop tries to "catch up"
//   and quickly emits early events.
//
// Strategy (MULTI only):
// - Re-arm the MIDI scheduler's time base right after the file is opened.
// - During a short warm-up window, clamp large backlogs to avoid catch-up bursts.
static bool     multiSongBurstGuard = false;
static uint32_t multiSongStartUs    = 0;

// 0 = DRUM, 1 = MULTI (defined in the main sketch).
extern int16_t songsRootCursor;

// Forward declarations (needed in some Arduino build setups when code is split
// across multiple .ino files and auto-prototypes are not generated reliably).
void startBeatEngine();

//////////////////// Pattern start helper ////////////////////
// Both SD-based patterns and INTERNAL (built-in) patterns must start
// with the *exact* same timing/reset semantics, otherwise we can get
// an initial "catch-up" burst and LED misalignment.
void beginLoadedPatternPlayback() {
  // 새 패턴을 시작하므로 Preview All 루프 카운트도 리셋
  previewLoopCount = 0;

  // 패턴 이벤트 인덱스/타이밍 리셋
  patEventIndex  = 0;
  patFirstTick   = true;

  // 패턴 재생 + 비트/LED 엔진 시작
  playSource           = PLAY_SRC_PATTERN;
  playState            = PLAYSTATE_PLAYING;

  startBeatEngine();
}

//////////////////// Beat / BPM ////////////////////

void updateBeatTimingFromBpm() {
  if (playSource != PLAY_SRC_SONG && patternBpm < 20) patternBpm = 20;

  if (playSource == PLAY_SRC_PATTERN) {
    // 패턴 프리뷰/싱글 재생: patternBpm 기준
    beatIntervalMs = (uint32_t)(60000UL / (uint32_t)patternBpm);
    if (beatIntervalMs == 0) beatIntervalMs = 1;

    usPerQuarter = 60000000UL / (uint32_t)patternBpm;
    if (usPerQuarter == 0) usPerQuarter = 1;
    usPerTick = usPerQuarter / (uint32_t)PATTERN_PPQ;
    if (usPerTick == 0) usPerTick = 1;
  } else if (playSource == PLAY_SRC_SONG) {
    // SONG 모드는 MIDI 파일의 템포(usPerQuarter)에 맞추어 LED만 맞춤
    beatIntervalMs = (uint32_t)(usPerQuarter / 1000UL);
    if (beatIntervalMs == 0) beatIntervalMs = 1;
  } else {
    // 기타 경우 (혹시 대비)
    beatIntervalMs = (uint32_t)(60000UL / (uint32_t)patternBpm);
    if (beatIntervalMs == 0) beatIntervalMs = 1;
  }
}

void clearBeatLeds() {
  digitalWrite(LED_A0, LOW);
  digitalWrite(LED_A1, LOW);
  digitalWrite(LED_A2, LOW);
  beatLedPin     = -1;
  beatLedOffAtMs = 0;
}

void startBeatEngine() {
  playState = PLAYSTATE_PLAYING;
  beatIndex = 0;
  updateBeatTimingFromBpm();
  uint32_t now = millis();
  nextBeatMs = now;
  clearBeatLeds();
}

void stopBeatEngine(bool toIdle) {
  if(toIdle) playState = PLAYSTATE_IDLE;
  else       playState = PLAYSTATE_PAUSED;
  clearBeatLeds();
}

void serviceBeatEngine() {
  // Requirement: In SONG mode, LEDs are always OFF.
  if (playSource == PLAY_SRC_SONG) {
    digitalWrite(LED_A0, LOW);
    digitalWrite(LED_A1, LOW);
    digitalWrite(LED_A2, LOW);
    beatLedPin = -1;
    return;
  }

  uint32_t now = millis();

  // 비트 LED 끄기
  if(beatLedPin >= 0 && deadlineReached(now, beatLedOffAtMs)) {
    digitalWrite(beatLedPin, LOW);
    beatLedPin = -1;
  }

  if(playState != PLAYSTATE_PLAYING) return;
  if(playSource == PLAY_SRC_SONG)    return; // SONG은 별도(또는 나중에 확장)

  if(deadlineReached(now, nextBeatMs)) {
    clearBeatLeds();

    // 패턴 재생 시 비트 표시
    if(beatIndex == 0) {
      digitalWrite(LED_A0, HIGH);   // 루프 시작(1박)
      beatLedPin = LED_A0;
    } else if(beatIndex == BEATS_PER_BAR) {
      digitalWrite(LED_A2, HIGH);   // 2마디의 1박
      beatLedPin = LED_A2;
    } else {
      digitalWrite(LED_A1, HIGH);   // 그 외 박
      beatLedPin = LED_A1;
    }

    uint32_t pulse = beatIntervalMs / 4;
    if(pulse > 80) pulse = 80;
    if(pulse < 20) pulse = 20;
    beatLedOffAtMs = now + pulse;

    beatIndex    = (beatIndex + 1) % TOTAL_BEATS;
    nextBeatMs   = now + beatIntervalMs;
  }
}

//////////////////// MIDI ////////////////////

void sendMidiByte(uint8_t b) {
  MIDI_SERIAL.write(b);
  digitalWrite(LED_TX, HIGH);
  txLedOffAtMs = millis() + 10;
  txLedActive = true;
}

void sendMidiMessage3(uint8_t st, uint8_t d1, uint8_t d2) {
  sendMidiByte(st);
  sendMidiByte(d1);
  sendMidiByte(d2);
}

void sendMidiMessage2(uint8_t st, uint8_t d1) {
  sendMidiByte(st);
  sendMidiByte(d1);
}

// Shared channel-message dispatch for PATTERN, ADS and MIDI SONG.
static __attribute__((noinline)) void emitChannelMessage(uint8_t status, uint8_t d1, uint8_t d2) {
  uint8_t type = status & 0xF0;
  if (type == 0x80 || type == 0x90 || type == 0xA0 ||
      type == 0xB0 || type == 0xE0) {
    sendMidiMessage3(status, d1, d2);
  } else if (type == 0xC0 || type == 0xD0) {
    sendMidiMessage2(status, d1);
  }
}

void sendMidiPanic() {
  for (uint8_t ch = 0; ch < 16; ch++) {
    sendMidiMessage3(0xB0 | ch, 120, 0);
    sendMidiMessage3(0xB0 | ch, 123, 0);
    sendMidiMessage3(0xB0 | ch, 64, 0);
  }
}

//////////////////// Metronome ////////////////////

// Metronome config/state globals are defined in the main sketch.

void recalcMetronomeInterval() {
  // 현재 구현에서는 BPM 클램프만 수행,
  // 실제 인터벌 계산은 processMetronomeClick()에서 매번 수행.
  if (metroBpm < 30) metroBpm = 30;
  if (metroBpm > 250) metroBpm = 250;
}

void setMetronomeConfig(uint16_t bpm, uint8_t beatsPerCycle, bool useAccent) {
  metroBpm           = bpm;
  metroBeatsPerCycle = beatsPerCycle;
  metroAccentEnabled = useAccent;

  for (uint8_t i = 0; i < METRO_SIG_COUNT; i++) {
    if (METRO_SIGS[i] == metroBeatsPerCycle) {
      metroSigIndex = i;
      break;
    }
  }
  recalcMetronomeInterval();
}

void setMetronomeBpm(uint16_t bpm) {
  metroBpm = bpm;
  recalcMetronomeInterval();
}

void setMetronomeBeatsPerCycle(uint8_t beatsPerCycle) {
  metroBeatsPerCycle = beatsPerCycle;
  recalcMetronomeInterval();
}

void setMetronomeAccent(bool useAccent) {
  metroAccentEnabled = useAccent;
}

void startMetronome() {
  recalcMetronomeInterval();
  metroRunning    = true;
  metroBeatIndex  = 0;
  metroNextBeatMs = millis();
}

void stopMetronome() {
  metroRunning = false;
}

bool isMetronomeRunning() {
  return metroRunning;
}

void processMetronomeClick() {
  uint32_t now = millis();
  if (!metroRunning) return;
  if (!deadlineReached(now, metroNextBeatMs)) return;

  bool isAccent = (metroAccentEnabled && (metroBeatIndex == 0));

  uint8_t note = isAccent ? metroAccentNote : metroBeatNote;
  uint8_t vel  = isAccent ? 120 : 90;
  sendMidiMessage3(0x99, note, vel);

  if (isAccent) {
    digitalWrite(LED_A0, HIGH);
    metroAccentOffAtMs = now + 50;
    metroAccentActive = true;
  }

  metroBeatIndex++;
  if (metroBeatIndex >= metroBeatsPerCycle) {
    metroBeatIndex = 0;
  }

  uint32_t intervalMs = (uint32_t)(60000UL / metroBpm);
  if (intervalMs < 60) intervalMs = 60;
  metroNextBeatMs = now + intervalMs;
}

//////////////////// ADS v0.1 (Ardule Data Stream) ////////////////////
// MetaTime principle: events are absolute tick values; BPM/PPQ are header authority.

struct AdsEvent {
  uint32_t tick;   // absolute tick
  uint8_t  status; // MIDI status (may be type-only 0x90/0x80; channel applied from header)
  uint8_t  d1;
  uint8_t  d2;
};

static uint32_t adsPreviousTick = 0; // last scheduled absolute tick
static AdsEvent adsNextEv;
static bool     adsHaveNext = false;

static uint16_t readU16LE(File &f) {
  int b0 = readFileByte(f); int b1 = readFileByte(f);
  if (b0 < 0 || b1 < 0) return 0;
  return (uint16_t)((uint16_t)b0 | ((uint16_t)b1 << 8));
}

static uint32_t readU32LE(File &f) {
  uint32_t v = 0;
  for (uint8_t i=0;i<4;i++) {
    int b = readFileByte(f);
    if (b < 0) return 0;
    v |= ((uint32_t)(uint8_t)b) << (8*i);
  }
  return v;
}

static bool readNextAdsEvent(uint32_t nowUs) {
  if (!playFileOpen) return false;
  if (adsEventsRead >= adsEventCount) return false;

  uint32_t tick = readU32LE(playFile);
  int st = readFileByte(playFile);
  int d1 = readFileByte(playFile);
  int d2 = readFileByte(playFile);
  int rsv = readFileByte(playFile); // reserved/padding byte (ADS v0.1 uses 8 bytes/event)
  if (st < 0 || d1 < 0 || d2 < 0 || rsv < 0) return false;

  adsNextEv.tick   = tick;
  adsNextEv.status = (uint8_t)st;// Some ADS writers store a compact event type (0..127) instead of a raw MIDI status byte.
// If the high bit is not set, interpret as a simple type code and build a proper MIDI status.
if ((adsNextEv.status & 0x80) == 0) {
  uint8_t t = adsNextEv.status;
  if (t == 0)      adsNextEv.status = (uint8_t)(0x80 | (adsChannel & 0x0F)); // Note Off
  else if (t == 1) adsNextEv.status = (uint8_t)(0x90 | (adsChannel & 0x0F)); // Note On
  else if (t == 2) adsNextEv.status = (uint8_t)(0xB0 | (adsChannel & 0x0F)); // CC
  else if (t == 3) adsNextEv.status = (uint8_t)(0xC0 | (adsChannel & 0x0F)); // Program Change
  else             adsNextEv.status = (uint8_t)(0x90 | (adsChannel & 0x0F)); // Fallback to Note On
}

  adsNextEv.d1     = (uint8_t)d1;
  adsNextEv.d2     = (uint8_t)d2;

  // Apply channel authority if the status byte doesn't include channel nibble.
  if (adsNextEv.status == 0x80 || adsNextEv.status == 0x90) {
    adsNextEv.status = (uint8_t)((adsNextEv.status & 0xF0) | (adsChannel & 0x0F));
  }

  if (adsNextEv.tick < adsPreviousTick ||
      !advanceTickDeadline(nextEventUs, nowUs, adsNextEv.tick - adsPreviousTick, usPerTick)) {
    songTimingError = true;
    return false;
  }
  adsPreviousTick = adsNextEv.tick;
  adsHaveNext  = true;
  adsEventsRead++;
  return true;
}

bool openCurrentAdsSongFile() {
  if (songBpm < 20 || songBpm > 300) return false;
  playFile = SD.open(currentFilePath);
  if (!playFile) return false;
  playFileOpen = true;

  char magic[5] = {0,0,0,0,0};
  for (uint8_t i=0;i<4;i++) {
    int b = readFileByte(playFile);
    if (b < 0) { playFile.close(); playFileOpen=false; return false; }
    magic[i] = (char)b;
  }
  if (strncmp(magic, "ADS0", 4) != 0) {
    playFile.close(); playFileOpen=false; return false;
  }

  adsBpm        = readU16LE(playFile);
  adsPpq        = readU16LE(playFile);
  int ch        = readFileByte(playFile);
    // ADS header channel (0-based 0..15 is recommended by MIDI encoding).
  // Many tools store channel as 0..15 directly. Default to CH10(=9) for drums when missing.
  if (ch < 0) {
    adsChannel = 9;
  } else if (ch <= 15) {
    // Treat as 0-based MIDI channel.
    adsChannel = (uint8_t)ch;
  } else if (ch >= 1 && ch <= 16) {
    // Backward-compat: if someone stored 1..16, convert to 0..15.
    adsChannel = (uint8_t)(ch - 1); // 1-based fallback
  } else {
    adsChannel = 9;                 // safe fallback
  } 
  adsEventCount = readU32LE(playFile);

  if (adsBpm < 20) adsBpm = 20;
  if (adsPpq < 24) adsPpq = 24;

  songPPQ      = adsPpq;
  usPerQuarter = 60000000UL / (uint32_t)songBpm;
  if (usPerQuarter == 0) usPerQuarter = 1;
  usPerTick    = usPerQuarter / (uint32_t)songPPQ;
  if (usPerTick == 0) usPerTick = 1;

  // Keep the user-selected BPM.

  adsEventsRead = 0;
  adsHaveNext   = false;
  endOfTrack    = false;

  adsPreviousTick = 0;
  nextEventUs = micros();

  if (!readNextAdsEvent(nextEventUs)) {
    endOfTrack = true;
    playFile.close();
    playFileOpen = false;
    return false;
  }
  return true;
}

// Change only the remaining wait; do not restart the song or re-read SD.
void changeSongBpm(int8_t delta) {
  if (songBpm <= 0) return;
  int16_t oldBpm = songBpm;
  int16_t newBpm = constrain(oldBpm + delta, 20, 300);
  if (newBpm == oldBpm) return;
  songBpm = newBpm;
  if (playSource != PLAY_SRC_SONG || !playFileOpen) return;
  uint32_t now = (playState == PLAYSTATE_PAUSED) ? songPauseStartUs : micros();
  uint32_t oldTick = usPerTick;
  usPerQuarter = currentSongIsADS ? 60000000UL / (uint16_t)newBpm :
    scaleBpm32(songNativeQuarterUs, songReferenceBpm, (uint16_t)newBpm);
  usPerTick = usPerQuarter / (uint32_t)songPPQ;
  if (!usPerTick) usPerTick = 1;
  if ((currentSongIsADS ? adsHaveNext : haveNextEvent) &&
      !deadlineReached(now, nextEventUs) && oldTick) {
    uint32_t scaled;
    if (!scaleBpm32Checked(nextEventUs - now, (uint16_t)oldBpm, (uint16_t)newBpm, scaled)) {
      songTimingError = true;
      handleEndOfTrackEvent();
      return;
    }
    nextEventUs = now + scaled;
  }
  updateBeatTimingFromBpm();
}

void serviceAdsPlayback() {
  if (playState != PLAYSTATE_PLAYING) return;
  if (playSource != PLAY_SRC_SONG)    return;
  if (!playFileOpen)                  return;
  if (endOfTrack)                     return;

  uint32_t nowUs = micros();

  if (!adsHaveNext) {
    if (!readNextAdsEvent(nowUs)) {
      endOfTrack = true;
      handleEndOfTrackEvent();
      return;
    }
  }

  if (!deadlineReached(nowUs, nextEventUs)) return;

  emitChannelMessage(adsNextEv.status, adsNextEv.d1, adsNextEv.d2);

  adsHaveNext = false;

  if (adsEventsRead >= adsEventCount) {
    endOfTrack = true;
    handleEndOfTrackEvent();
  }
}

//////////////////// 패턴 / SONG 재생 ////////////////////

void startSinglePatternPlayback() {
  resetPatternBuffer(PAT_LOAD_OK);
  if (!sdOK || !buildCurrentPatternFilePath(currentFilePath, sizeof(currentFilePath))) {
    resetPatternBuffer(PAT_LOAD_FILE);
  } else if (loadCurrentPatternIntoMemory()) {
    beginLoadedPatternPlayback();
    return;
  }

  // In particular, failure during automatic ALL advance used to leave
  // PLAYING set while patLoaded was false, with the engine stuck.
  if (playState != PLAYSTATE_IDLE || playSource != PLAY_SRC_NONE)
    stopAllPlaybackAndReset(true);
  previewAllMode = false;
  previewLoopCount = 0;
}

void startAutoPatternPreview() {
  if (!sdOK || !currentGenrePatternCount()) return;
  previewAllMode = true;
  previewLoopCount = 0;
  uiMode = UIMODE_PAT_SINGLE;
  startSinglePatternPlayback();
  showPatternPlayScreen();
}

void advanceAutoPatternPreview() {
  if (!previewAllMode) return;

  uint8_t cnt = currentGenrePatternCount();
  int16_t next = patListCursor + 1;
  if (cnt == 0 || next >= (int16_t)cnt) {
    previewAllMode = false;
    previewLoopCount = 0;
    stopAllPlaybackAndReset(true);
    resetPatternBuffer(PAT_LOAD_OK);
    uiMode = UIMODE_PAT_LIST;
    showPatternListScreen();
    return;
  }

  patListCursor = next;
  previewLoopCount = 0;
  startSinglePatternPlayback();
  showPatternPlayScreen();
}

void startSongPlayback() {
  songTimingError = false;
  if (!sdOK || songBpm < 20 || songBpm > 300) return;
  if (!buildCurrentSongFilePath(currentFilePath, sizeof(currentFilePath))) return;
  if (currentSongIsADS) {
    if (!openCurrentAdsSongFile()) return;
  } else {
    if (!openCurrentMidiSongFile()) return;
  }

  // Enable burst guard ONLY for MULTI songs, and only for Type 0 MIDI playback.
  // (DRUM songs + INTERNAL patterns are left untouched.)
  multiSongBurstGuard = (!currentSongIsADS && (songsRootCursor != 0));
  if (multiSongBurstGuard) {
    // Re-arm the scheduler time base AFTER file-open work.
    // This prevents SD latency from being counted as "song time".
    uint32_t nowUs = micros();
    multiSongStartUs = nowUs;
    nextEventUs      = nowUs;
    haveNextEvent    = false;
    endOfTrack       = false;
    runningStatus    = 0;

    // --- NEW: start delay (MULTI MIDI only) ---
    const uint32_t START_DELAY_US = 200000UL; // 200 ms
    nextEventUs      += START_DELAY_US;
    multiSongStartUs += START_DELAY_US; // keep burst-guard window aligned
  }

  playSource = PLAY_SRC_SONG;
  // SONG의 playState 변경은 startBeatEngine()에서 담당
  startBeatEngine();
}

void resumeSongPlayback() {
  uint32_t pausedSpan = micros() - songPauseStartUs;
  nextEventUs += pausedSpan;
  if (multiSongBurstGuard) multiSongStartUs += pausedSpan;
  playState = PLAYSTATE_PLAYING;
}

void stopAllPlaybackAndReset(bool toIdle) {
  sendMidiPanic();

  if (playFileOpen) {
    playFile.close();
    playFileOpen = false;
  }

  playSource = PLAY_SRC_NONE;
  stopBeatEngine(toIdle);
}

void handleEndOfTrackEvent() {
  if (playSource == PLAY_SRC_PATTERN) {
    // 패턴 루프는 별도로 관리하므로 여기서는 아무것도 안 함
    return;
  } else {
    // SONG 재생 끝: close file, silence MIDI, and restore the idle display.
    endOfTrack = true;
    haveNextEvent = false;
    adsHaveNext = false;
    runningStatus = 0;
    midiTrackRemaining = 0;
    midiTrackHasFinalEot = false;
    stopAllPlaybackAndReset(true);
    if (uiMode == UIMODE_SONG_PLAY) showSongPlayScreen();
  }
}

void servicePatternPlayback() {
  if (playSource != PLAY_SRC_PATTERN) return;
  if (!patLoaded)                     return;

  // F03: ALL resume preserves event index and loop count.
  if (playState != PLAYSTATE_PLAYING) return;

  uint32_t nowUs = micros();

  if (patFirstTick) {
    patLoopStartUs = nowUs;
    patEventIndex  = 0;
    patFirstTick   = false;
  }

  uint32_t loopLenUs = (uint32_t)patLoopLenTicks * usPerTick;
  if (loopLenUs == 0) return;

  // 루프 경계(2마디) 넘었는지 체크
  if ((nowUs - patLoopStartUs) >= loopLenUs) {
    patLoopStartUs += loopLenUs;
    patEventIndex   = 0;

    if (previewAllMode) {
      previewLoopCount++;
      if (previewLoopCount >= PREVIEW_LOOPS_PER_PATTERN) {
        previewLoopCount = 0;
        advanceAutoPatternPreview();
        return;
      }
    }
  }

  // 현재 시각(nowUs)까지 도달한 이벤트를 모두 발사
  uint8_t emitted = 0;
  const uint8_t MAX_EVENTS_PER_SERVICE = 8;
  while (patEventIndex < patEventCount) {
    uint32_t evUs = patLoopStartUs
                  + (uint32_t)patEvents[patEventIndex].tick * usPerTick;

    if (!deadlineReached(nowUs, evUs)) break;


    uint8_t st   = patEvents[patEventIndex].status;
    uint8_t d1   = patEvents[patEventIndex].d1;
    uint8_t d2   = patEvents[patEventIndex].d2;
    emitChannelMessage(st, d1, d2);

    patEventIndex++;
    emitted++;
    if (emitted >= MAX_EVENTS_PER_SERVICE) break;
  }
}

void serviceSongPlayback() {
  if (currentSongIsADS) { serviceAdsPlayback(); return; }
  if (playState != PLAYSTATE_PLAYING) return;
  if (playSource != PLAY_SRC_SONG)    return;
  if (!playFileOpen)                  return;
  if (endOfTrack)                     return;

  uint32_t nowUs = micros();

  // MULTI warm-up: avoid "catch-up" bursts at the very beginning.
  // If SD latency (or any other blocking work) made nextEventUs lag far behind,
  // clamping the backlog once keeps early notes from being emitted too quickly.
  if (multiSongBurstGuard && deadlineReached(nowUs, multiSongStartUs)) {
    uint32_t elapsed = nowUs - multiSongStartUs;
    if (elapsed < 450000UL) { // first 450ms after the start delay
      if (deadlineReached(nowUs, nextEventUs) &&
          (uint32_t)(nowUs - nextEventUs) > 50000UL) { // backlog > 50ms
        nextEventUs = nowUs;
        // Keep haveNextEvent: if a delta was consumed, the event is still pending.
      }
    } else {
      multiSongBurstGuard = false;
    }
  }

  if (!haveNextEvent) {
    uint32_t deltaTicks;
    if (!readMidiDelta(playFile, midiTrackRemaining, deltaTicks)) {
      handleEndOfTrackEvent();
      return;
    }
    if (!advanceTickDeadline(nextEventUs, nowUs, deltaTicks, usPerTick)) {
      songTimingError = true;
      handleEndOfTrackEvent();
      return;
    }
    haveNextEvent = true;
  }

  if (!deadlineReached(nowUs, nextEventUs)) return;

  MidiSongEvent ev;
  if (!readMidiEvent(playFile, midiTrackRemaining, runningStatus, ev)) {
    handleEndOfTrackEvent();
    return;
  }

  haveNextEvent = false;
  if (ev.status == 0xFF && ev.d1 == 0x2F) {
    // Honor terminal EOT at its scheduled time. For merged files with
    // a final EOT signature at the MTrk boundary, consume intermediate
    // EOTs without closing the track; all following reads remain bounded.
    if (!midiTrackRemaining || !midiTrackHasFinalEot)
      handleEndOfTrackEvent();
    return;
  }

  if (ev.tempo) {
    songNativeQuarterUs = ev.tempo;
    usPerQuarter = scaleBpm32(ev.tempo, songReferenceBpm, (uint16_t)songBpm);
    usPerTick = usPerQuarter / (uint32_t)songPPQ;
    if (usPerTick == 0) usPerTick = 1;
    updateBeatTimingFromBpm();
  } else {
    emitChannelMessage(ev.status, ev.d1, ev.d2);
  }
}
