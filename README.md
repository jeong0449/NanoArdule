# Nano Ardule — Arduino Nano-based MIDI/Drum Player

**Current drum player firmware: v2.6 (ADx v2.2)** · December 20, 2026

**Nano Ardule** is an Arduino Nano-based project focused on self-contained embedded
MIDI and drum pattern playback.

The repository concentrates on firmware and hardware documentation. Pattern
authoring, MIDI analysis, conversion, editing, arrangement, validation, and
PC/Web playback are developed in the companion
[**Ardule**](https://github.com/jeong0449/Ardule) project.

**Ardule prepares and manages musical data; Nano Ardule plays it on embedded hardware.**

## Firmware

| Firmware | Target board | Purpose |
|---|---|---|
| **[Nano Ardule Drum Pattern Player](./firmware/nano-ardule-drum-pattern-player/)** | Arduino Nano Every (ATmega4809) | ADP drum patterns, ADS performance streams, Standard MIDI Files (SMF Type 0), and metronome |
| **Nano Ardule MIDI Controller** | Classic Arduino Nano | Real-time MIDI control, program changes, layering, and splitting; experimental SMF Type 0 playback |
| **[Ardule USB MIDI Host](./firmware/ardule_usb_midi_host/)** | Arduino UNO + USB Host Shield (MAX3421E) | USB MIDI ingress for Nano Ardule |

The Drum Pattern Player and MIDI Controller share the Nano Ardule hardware
lineage but have different purposes and board requirements.

## Nano Ardule Drum Pattern Player v2.6

Version 2.6 consolidates the v2.5 development series, including seven stages
of functional improvements, stability work, and code cleanup. It establishes
the ADx v2.2 baseline for the next generation of firmware.

### Features

- **PATTERNS:** SD-based ADP v2.2 playback, genre browsing and sorting,
  single-pattern looping (SGL), sequential two-loop playback (ALL),
  tempo control, and immediate pattern switching.
- **SONGS:** Standard MIDI File Type 0 and ADS v0.1 playback, organized into
  DRUM and MULTI folders, with tempo control and pause/resume.
- **INTERNAL:** 42 built-in drum patterns stored in compressed form in Flash
  memory, available even without an SD card.
- **METRONOME:** Independent tempo, time signature, and accent settings;
  immediate playback on entry and return to the previous screen on STOP.
- **SETTINGS:** MIDI sound module selection (SAM9703 or SC-8820) and
  configurable metronome sounds, with EEPROM-backed settings.
- **SD RETRY:** Bounded initialization retries and manual SD recovery without
  preventing access to SD-independent functions.

The firmware implements its own playback and timing engines without an
external MIDI playback library.

### Improvements in v2.6

- Compact firmware and shared working buffers.
- Corrected end-of-track handling, including compatibility with the
  intermediate EOT events in the ONESTOP.MID regression case.
- Independent tempo state for PATTERNS/INTERNAL, SONGS, and METRONOME.
- Improved pause/resume, playback termination, and mode transitions.
- Checked timing arithmetic, timer rollover handling, and explicit rejection
  of unsupported or malformed pattern files.
- Improved button gestures, menu return behavior, INDEX.TXT parsing,
  and SD access efficiency.

All 21 tracked issues have received code changes or specification clarification.
Host regression tests passed on the v2.6 source; the v2.5g build also passed
compilation and user checks of the targeted functions. Complete board-level
regression testing remains separate from issue resolution.

### Memory footprint

Latest measured Arduino Nano Every build: **v2.5g**, the immediate
predecessor of v2.6.

| Memory | Used | Capacity | Remaining |
|---|---:|---:|---:|
| Flash | 47,897 B (97.4%) | 49,152 B | 1,255 B |
| Global SRAM | 3,755 B (61.1%) | 6,144 B | 2,389 B |

The v2.6 promotion changes only the version string in the firmware source.
A fresh v2.6 board compilation is needed to confirm its exact memory usage.
The remaining SRAM figure does not measure peak runtime memory use.

## Hardware

Nano Ardule is built on a hand-wired perfboard using a socketed Arduino Nano
form-factor board, MIDI output, an SD card interface, an I²C LCD, buttons,
a rotary encoder, and status LEDs.

See [Hardware documentation](./docs/hardware.md) for the original
schematics and implementation notes. The
[wiring diagram](./firmware/nano-ardule-drum-pattern-player/NanoArdule_Wiring.png)
is also included with the v2.6 user manual.

## Getting started

Clone the repository:

```sh
git clone https://github.com/jeong0449/NanoArdule.git
cd NanoArdule
```

### Upload the Drum Pattern Player

1. Install the Arduino IDE and the Arduino megaAVR Boards package.
2. Install the Arduino SD and hd44780 libraries if not already available.
3. Open [nano-ardule-drum-pattern-player.ino](./firmware/nano-ardule-drum-pattern-player/nano-ardule-drum-pattern-player.ino)
   from its sketch directory, keeping the accompanying source files together.
4. Select **Arduino Nano Every**, choose the correct port, and compile/upload.
5. Confirm that the LCD displays `NanoArdule v2.6` at startup.

The classic Nano is the target of the MIDI Controller, not the v2.6
Drum Pattern Player.

### SD card layout

```text
microSD/
├── PATTERNS/
│   ├── INDEX.TXT
│   └── RCK_P001.ADP
├── SYSTEM/
│   └── INDEX.TXT       (optional legacy fallback)
└── SONGS/
    ├── DRUM/
    │   └── SONG0001.MID
    └── MULTI/
        └── SONG0002.ADS
```

The player looks for INDEX.TXT in PATTERNS first and SYSTEM second.
ADP files reside in PATTERNS. Use 8.3 filenames for the SD card.
Each SONGS folder supports up to 48 recognized files.
Do not remove or insert the SD card while the device is powered on.

INTERNAL and METRONOME are available without an SD card. For detailed
controls, format restrictions, and troubleshooting, consult the user manual.

## Documentation and tests

| Document | Description |
|---|---|
| [User manual v0.3 (Korean, HTML)](./firmware/nano-ardule-drum-pattern-player/NanoArdule_v2.6_UserManual_KR_v0.3.html) | Operating instructions and an interactive hardware test checklist; open the downloaded HTML in a browser |
| [User manual v0.3 (Korean, Markdown)](./firmware/nano-ardule-drum-pattern-player/NanoArdule_v2.6_UserManual_KR_v0.3.md) | GitHub-readable operating instructions |
| [Known Issues and Improvements (Korean)](./firmware/nano-ardule-drum-pattern-player/Nano_Ardule_v2.6_Known_Issues_KO.md) | Issue history, verification results, and remaining tests |
| [Firmware Structure Map](./firmware/nano-ardule-drum-pattern-player/Ardule_Player_Structure_Map.md) | Architecture and source module responsibilities |
| [Memory Optimization Report](./firmware/nano-ardule-drum-pattern-player/Nano_Ardule_v2.6_Optimization_Report.md) | Optimization history and memory measurements |
| [Host tests](./firmware/nano-ardule-drum-pattern-player/tests/) | Python-driven C++ regression tests (Python 3 and g++ required) |

Run the host tests from the Drum Pattern Player sketch directory:

```sh
python tests/stage3_host_test.py
python tests/stage4_host_test.py
python tests/stage5_host_test.py
python tests/stage6_host_test.py
python tests/stage7_host_test.py
python tests/eot_host_test.py
```

The EOT test also accepts an optional path to a MIDI sample such as
ONESTOP.MID, which is not included in the firmware package.
Host tests use simulated hardware interfaces and do not replace compilation
or physical testing on an Arduino Nano Every.

## Data formats and development roadmap

| Format | Role | v2.6 firmware |
|---|---|---|
| ADT | Human-readable pattern definition | Authoring/conversion in Ardule |
| ADP | Compact binary runtime pattern | **v2.2** playback |
| ARR | Human-readable arrangement or chain | Authoring/compilation in Ardule |
| ADS | Compiled performance stream | **v0.1** playback |
| SMF | Standard MIDI File | **Type 0**, single track, PPQN-based timing |

The letter **D** in the Ardule data formats now stands for *Data*, reflecting
their broader, instrument-agnostic purpose and the MetaTime principle.

**Next development milestone: ADx v2.3.** Format evolution and associated
tools are developed in the [Ardule specifications](https://github.com/jeong0449/Ardule/tree/main/specs).
The next Nano Ardule firmware will adopt the new format while retaining
SMF playback. v2.6 does **not** implement ADP v2.3.

## Historical materials

The earlier Ardule Pattern Studio (APS) and ADC MIDI-to-ADT/ADP toolchain
formed the original pattern creation and analysis environment. Their
responsibilities have moved to the Ardule project. Legacy materials are
being retained under [unsupported/](./unsupported/) for historical reference
rather than deleted; they are no longer actively maintained here.

The original ADP v2.2 workflow and the fixed two-bar, 12-slot pattern
representation reflect the design constraints of the original AVR hardware.
The v2.6 player retains that format for its embedded playback baseline;
this does not imply that the newer Ardule data formats have the same limits.

## Contributing and license

Bug reports, suggestions, and pull requests are welcome through GitHub Issues
and Pull Requests.

MIT License.
