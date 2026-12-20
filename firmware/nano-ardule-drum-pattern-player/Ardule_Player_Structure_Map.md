# Nano Ardule Drum Pattern Player (Firmware) — Structure Map

**Last updated:** 2026-12-20

**Firmware version:** v2.5f (defined by `FIRMWARE_VERSION` in the main sketch). Module filenames are version-independent.

>
> Target board (per sketch header): **Arduino Nano Every (ATmega4809)**.  
> Key modes: **ADP pattern playback** (2-bar loop engine) + **SONG playback** (Type 0 MIDI + ADS v0.1).

---

## 1. File/Module Tree

```text
nano-ardule-drum-pattern-player/
├─ nano-ardule-drum-pattern-player.ino       # sketch entry: globals, setup(), loop(), state enums
├─ ArduleEngine.ino                          # timing + playback engines (pattern + song) + MIDI send
├─ ArduleStorage.ino                         # SD I/O: index load, ADP parse->event buffer, song file open
├─ ArduleUI.ino                              # LCD UI screens + settings/params rendering
├─ ArduleInput.ino                           # buttons/encoder input handling
├─ ArduleInternal.ino                        # built-in/emergency pattern loader
├─ GMDrumNames.h                             # GM drum note -> 8-char name lookup
├─ ArduleCompact.h                           # bounded formatting and timing arithmetic
└─ tests/                                    # stage3_host_test.py, stage4_host_test.py, stage5_host_test.py, eot_host_test.py, stage6_host_test.py
```

---

## 2. High-level Architecture

### 2.1 Core concepts

- **UI state machine**
  - `UiMode` drives which screen is active (Main / Pattern / Songs / Metronome / Settings / etc.).
  - `enterMetronome()` saves `prevTopMode` and stops existing playback; STOP calls `redrawCurrentScreen()` to render the saved mode (including settings submode, SD retry prompt/failure, param menu, players). ALL/SGL selection remains while the player is stopped; no automatic restart.
  - `enterInternalBrowser()` shares cleanup and list entry between MAIN and D5 shortcuts. MAIN + (D7) and − (D8) move one item, clamped at both ends.
- **Playback state**
  - `PlayState`: `IDLE / PLAYING / PAUSED`
  - `PlaySource`: `NONE / PATTERN / SONG`
- **Two playback engines**
  - **Pattern engine**: absolute-time (tick-based) loop with a single active pattern buffer.
  - **Song engine**: reads Type 0 MIDI events from a file and schedules them using `usPerTick`.
  - **MIDI EOT compatibility (v2.5e)**: `inspectMidiTrackTail()` checks for a canonical EOT marker at the declared MTrk tail and restores the file position. `midiTrackHasFinalEot` permits intermediate EOT events only when that marker is found and track bytes remain. This is a tail-marker heuristic, not full-track validation. The scheduler retains its declared track-boundary and malformed-event protections; BPM preview uses the same compatibility rule.

### 2.2 Data flow (runtime)

```text
[Input (buttons/encoder)]
 (ArduleInput: scan + debounced click/long-press)
          │
          ▼
[UI state machine] ────────► (dispatch input by UiMode; select file / change params / start-stop)
          │
          ▼
[Storage: SD read] ────────► (load ADP -> PatternEvent[], open MIDI song file)
          │
          ▼
[Engine: timing + schedulers] ─► [MIDI OUT] + [metronome/beat LEDs]
```

---

## 3. Key Global Data Structures (defined in `nano-ardule-drum-pattern-player.ino`)

### 3.1 UI / Playback state

- `UiMode uiMode`, `UiMode prevTopMode`
- `SettingsUiMode settingsUiMode`
- `PlayState playState`
- `PlaySource playSource`

### 3.2 Pattern engine buffer (single active buffer)

```cpp
const uint16_t PAT_MAX_EVENTS = 128;

struct PatternEvent {
  uint16_t tick;   // absolute tick from loop start
  uint8_t  status; // MIDI status byte (e.g., 0x99 for CH10 note on)
  uint8_t  d1;     // data1
  uint8_t  d2;     // data2 (velocity)
};

struct PatternEngineState {
  PatternEvent events[PAT_MAX_EVENTS];
  uint16_t     eventCount;
  uint16_t     eventIndex;
  uint16_t     loopLenTicks;
  uint32_t     loopStartUs;
  bool         loaded;
};

PatternEngineState patA;          // single “active only” buffer
PatternEngineState* patCur = &patA;
```

Convenience macros:
- `patEvents`, `patEventCount`, `patEventIndex`, `patLoopLenTicks`, `patLoopStartUs`, `patLoaded`

### 3.3 Fixed “2-bar beat engine” assumptions (current firmware)

```cpp
const uint8_t BEATS_PER_BAR = 4;
const uint8_t BARS_PER_LOOP = 2;
const uint8_t TOTAL_BEATS   = 8; // 4/4 * 2 bars
```

This is an important “fixed-time” assumption for the **beat LED / metronome / bar-cycle** logic.

⚠️ **Note**: This assumption is deeply embedded in beat-LED timing and UI cycle logic. If you ever add
variable-length patterns (e.g., 1-bar or odd meters) to the firmware engine, revisit this section first.

### 3.4 ADP header (binary) representation

The sketch defines an `ADPHeader` struct with fields such as:
- `version`, `gridCode`, `length`, `slots`, `ppqn`, `reserved`, `tempo`, `instrumentSetId`, `adtCrc16`, `payloadBytes`
…and a slot-to-drum-note mapping table `ADP_SLOT_NOTE[12]`.

(ADP parsing and conversion to `PatternEvent[]` happens in the Storage module.)
- `adtCrc16` is the source ADT CRC per ADP v2.2 specification §5.1, **not** the ADP payload checksum. The player validates ADP structure/lengths, not the source ADT CRC.
- `PAT_MAX_EVENTS` remains 128; `adpPayload` remains 512 B. An oversized, malformed, unreadable, or empty-sounding pattern is rejected rather than partially played. Packed rests do not consume event capacity.
- `PatternLoadError` and `resetPatternBuffer()` clear event count/index, loop length, and loaded state on failure. The pattern play UI reports the reason; ALL advance stops safely if the next file cannot load.
- `currentGenrePatternCount()`, `selectedPatternCount()` and `clampListCursor()` bound selection and keep empty-list cursors at zero.

### 3.5 Song playback timing state

Globals include:
- `PATTERN_PPQ` (fixed 480 for ADP and INTERNAL); `songPPQ` (file-specific MIDI/ADS division)
- `patternBpm` (shared user tempo for PATTERNS/INTERNAL, initially 120); `songBpm` (independent tempo reset from the selected MIDI/ADS file)
- `usPerQuarter`, `usPerTick`
- `nextEventUs`, `haveNextEvent`, `endOfTrack`, `runningStatus`, `songTimingError`
- `File playFile`, `playFileOpen`, `currentFilePath[32]`
- `deadlineReached()`, `advanceTickDeadline()`, `scaleBpm32Checked()` (in ArduleCompact.h): wrap-safe deadlines and checked timing arithmetic; single future waits are limited to 0x7FFFFFFF microseconds (including any existing future lead). Invalid waits or descending ADS ticks stop SONG playback with TIMING ERROR.
- `resumeSongPlayback()`: shift both the pending SONG deadline and the MULTI warm-up base across pause/resume.
- `serviceUiTimeouts()`: wrap-safe LED/overlay deadlines; explicit active flags allow deadline zero.

---

## 4. Module-by-module Breakdown

## 4.1 `nano-ardule-drum-pattern-player.ino` (Entry / Orchestration)

**Role**
- Declares global state, structs, and configuration constants.
- Implements EEPROM settings load/save helpers.
- Owns `setup()` and `loop()`.
- Acts as the orchestration layer that binds UI, Storage, and Engine without owning domain logic.

**Notable functions**
- `loadSettingsFromEeprom()`
- `saveModuleTypeToEeprom()`
- `saveMetronomeNotesToEeprom()`
- `setup()`
- `loop()`

**Typical loop responsibilities (conceptually)**
- Poll input / update UI state
- Service pattern playback when `PlaySource == PATTERN`
- Service song playback when `PlaySource == SONG`
- Update metronome/beat engine and UI repaint logic

---

## 4.2 `ArduleEngine.ino` (Timing + Playback + MIDI Out)

**Role**
- Beat engine (LED timing), metronome logic, MIDI send helpers.
- Pattern playback scheduler (absolute tick -> microseconds)
- Song playback scheduler:
  - Type 0 MIDI (delta-time events -> microseconds)
  - ADS v0.1 (absolute tick stream -> microseconds; MetaTime)

**Notable functions (names as found)**
- Beat: `updateBeatTimingFromBpm()`, `clearBeatLeds()`, `startBeatEngine()`, `stopBeatEngine()`, `serviceBeatEngine()`
- MIDI send: `sendMidiByte()`, `sendMidiMessage2()`, `sendMidiMessage3()`, `sendMidiPanic()`
- Metronome: `recalcMetronomeInterval()`, `setMetronomeConfig()`, `setMetronomeBpm()`, `setMetronomeBeatsPerCycle()`, `setMetronomeAccent()`, `startMetronome()`, `stopMetronome()`
- Song (MIDI) scheduler: includes handlers like `handleEndOfTrackEvent()` and a `serviceSongPlayback()` loop
- Song (ADS) scheduler: `openCurrentAdsSongFile()`, `serviceAdsPlayback()`, `readNextAdsEvent()`
- Pattern scheduler: `servicePatternPlayback()`

**Key outputs**
- MIDI OUT stream
- Beat LED / metronome accent LED (if used)

---

## 4.3 `ArduleStorage.ino` (SD Card I/O + Parsing)

**Role**
- Reads and parses SD-card files:
  - Pattern index (`PATTERNS/INDEX.TXT`) into `PatternInfo[]`
  - ADP binary into the in-memory `PatternEvent[]` buffer
  - Type 0 single-track MIDI file open/read helpers for SONG mode; reject Type 1/2
  - ADS v0.1 open/read helpers for SONG mode (.ADS alongside .MID)

**Notable functions (names as found)**
- String/file helpers: `trimLineEnding()`, `stripFileExtension()`, `copyTrimmed()`
- Index and lists: `loadPatternIndex()`, plus helpers for browsing
- ADP parsing: functions include reading header/payload and producing events (e.g., `loadCurrentPatternIntoMemory()`)
- Song files: `openCurrentMidiSongFile()`, `openCurrentAdsSongFile()`
- SONG UI preview: BPM sniff helpers for .MID/.ADS (`readSongBpmFromPath()`); shared bounded MIDI event parser (`readMidiDelta()`, `readMidiEvent()`) for preview and playback

**Important design point**
- The firmware uses a **single active pattern buffer** (“Preview All (no preload, single pattern buffer)” per header comment).
  - This keeps RAM usage low but implies re-load costs on pattern change.

---

## 4.4 `ArduleUI.ino` (LCD UI)

**Role**
- All HD44780 LCD rendering and screen switching.
- Parameter screens (metronome, settings, module parameters).
- Pattern list and song list screens.

**Notable functions (names as found)**
- LCD primitives: `lcdPrintLines()`
- Screens: `showMetronomeScreen()`, `showSettingScreen()`, `showMainScreen()`, etc.
- Pattern UI: `showPatternListScreen()`, `showPatternPlayScreen()`
- Song UI: `showSongsRootScreen()`, `showSongsFileListScreen()`, `showSongPlayScreen()`
- Module params: `getCurrentDrumKitInfo()`, `applyCurrentDrumKitToModule()`, `applyCurrentReverbToModule()`, `showParamMenuScreen()`

---

## 4.5 `ArduleInput.ino` (Buttons / Encoder)

**Role**
- Reads buttons (click/long-press) and encoder movement.
- Provides UI feedback (beep/LED) hooks.

**Notable functions (names as found)**
- `readButtonClick()`
- `indicateButtonFeedback()`
- `checkLongPressState()`: D5/A6 shared debounced gesture classifier; 30 ms stable edge, short on release (<800 ms), long at ≥800 ms once until stable release. Encoder long-press remains separately tracked by `encWasDown`, `encDownMs`, and `encLongFired`.
- `handleEncoderAInterrupt()`

---

## 4.6 `GMDrumNames.h` (GM drum note naming)

**Role**
- Lookup helper returning short (8-char) names for drum notes.

**Notable function**
- `getDrumName8()`

---

## 5. “Harmony” Between ADP Pattern Mode and (Future) ADS Mode — Where to Plug In

Even if ADS does **not** reference ADP, the existing firmware architecture suggests a clean extension point:

- Keep **one Transport/Timebase** in Engine.
- Add a new “Source” beside `PATTERN` and `SONG`, e.g. `PLAY_SRC_ADS`.
- Implement `serviceAdsPlayback()` analogous to `servicePatternPlayback()` / `serviceSongPlayback()`.
- Reuse **the same MIDI send helpers** (`sendMidiMessage*`, `sendMidiPanic`) and beat/metronome outputs.

If the ADS time model differs from the current fixed `2-bar / 8-beat` assumptions, the most sensitive area is:
- beat/metronome cycle calculation (`TOTAL_BEATS` etc.)
- anything that assumes **always 2 bars** for visual/audio accents

---

## 6. Quick “Where is what?” Index

- **Main state enums & global structs**: `nano-ardule-drum-pattern-player.ino`
- **Pattern event buffer + tick scheduler**: `ArduleEngine.ino`
- **ADP decode / INDEX.TXT parsing / SD access**: `ArduleStorage.ino`
- **UI screens and menu logic**: `ArduleUI.ino`
- **Buttons/encoder**: `ArduleInput.ino`
- **Built-in pattern loading**: `ArduleInternal.ino`
- **Drum names**: `GMDrumNames.h`

