# Nano Ardule v2.6 — Firmware Memory Optimization and Stabilization

**Original report:** 2026-12-14  
**Updated:** 2026-12-20  
**Hardware:** Arduino Nano Every (ATmega4809)  
**Data format:** ADx v2.2  
**Status:** Eight-step memory optimization and seven-stage defect/behavior improvements completed; v2.6 version promotion. Final v2.6 board compilation and full hardware regression pending.

## 1. Why did we need to optimize the firmware?

While writing a user manual from the existing source code, we discovered a problem: the tempo selected by the user in SONG mode could be overwritten when the LCD screen was refreshed. We also wanted to avoid unnecessary SD card reads (F01 and O01 in the Known Issues document).

After making these changes, the firmware grew to 50,292 bytes. Unfortunately, the Arduino Nano Every has only 49,152 bytes of Flash memory. The improved firmware was too large to fit.

Rather than remove useful features, we decided to make the existing firmware more compact. We set two targets: no more than 45,000 bytes of Flash and 3,816 bytes of global SRAM. We also intended to retain the existing ADx v2.2 format and functionality.

## 2. Two kinds of memory

The Nano Every has two important memory resources:

- **Flash (48 KiB):** stores the program and constant data, including built-in drum patterns.
- **SRAM (6 KiB):** working memory used for variables, lists, buffers and temporary calculations while the program runs.

Think of Flash as a bookshelf and SRAM as a workbench. A smaller program leaves room on the bookshelf for future features. Using fewer permanent buffers leaves more space on the workbench for temporary work.

## 3. Eight small steps toward a smaller firmware

### Step 1 — Use simpler calculations and text formatting

An 8-bit microcontroller needs extra instructions to perform large integer calculations. Where the numerical range permits it, selected 64-bit calculations were replaced with 32-bit calculations. A lightweight text formatter also replaced more general formatting routines where practical.

The aim was to retain the same tempo calculations and LCD output without carrying unnecessary code. Overflow, division by zero, rounding and buffer boundaries still need careful attention.

**Flash saved: 1,496 bytes.**

### Step 2 — Share LCD display routines

Many screens perform similar tasks, such as displaying two lines of text or showing a tempo value. Instead of keeping separate copies of similar instructions, we consolidated common display routines. The intended screen layout and controls remain unchanged.

**Flash saved: 513 bytes.**

### Step 3 — Make the built-in pattern catalogue smaller

Nano Ardule contains 42 INTERNAL drum patterns. Their catalogue originally stored several pieces of information that could be derived from the pattern code or the pattern data itself.

By storing less redundant information and reconstructing it when needed, we reduced the catalogue size without intending to change the pattern names or order.

**Flash saved: 1,284 bytes.**

### Step 4 — Simplify drum names and MIDI identifiers

General MIDI percussion notes 35–81 form a continuous range. This allows the firmware to look up drum names directly by their note number rather than store a separate note number with every name. Repeated checks for MIDI chunk identifiers were also consolidated.

**Flash saved: 376 bytes.**

### Step 5 — Share playback instructions

Different playback modes send similar MIDI messages. Common message-sending and playback routines were brought together to reduce duplicated instructions.

This makes the program smaller, but does not by itself prove that every playback or pause/resume bug has been fixed.

**Flash saved: 194 bytes.**

### Step 6 — Read MIDI headers in a common way

The firmware reads MIDI headers both to preview the tempo and to prepare playback. Sharing the header-reading routines avoids keeping multiple versions of similar code.

This change does not add full support for MIDI Type 1 files.

**Flash saved: 98 bytes.**

### Step 7 — Reuse the same working memory for DRUM and MULTI

The user can browse either the DRUM folder or the MULTI folder, but not both at once. Previously, the firmware kept separate song lists in SRAM. Now it uses one shared list and loads the appropriate folder when the user enters it.

It is like using one notebook for two tasks that are never performed simultaneously. The intended capacity of each folder remains unchanged, but future code must not assume both lists are available at once.

**Flash saved: 198 bytes. SRAM saved: 529 bytes.**

### Step 8 — Store only the drum slots that are actually used

A drum pattern does not necessarily use every available percussion slot. A slot mask records which slots are active, allowing unused slot data to be omitted. For example, if only kick, snare and hi-hat are used, the mask identifies those slots and the other slots need no corresponding data in the compact representation.

The reported internal payload shrank from 1,944 to 727 bytes. An additional 84-byte offset table in Flash makes individual patterns accessible without building that table in SRAM. The intended compression is lossless: the original musical information is retained. This internal representation does not change external ADP v2.2 files.

The development record reports an offline round-trip check of 42 patterns and 663 percussion events; that check was not independently repeated for this document.

**Flash saved: 1,158 bytes. SRAM saved: 85 bytes.**

## 4. What did we achieve?

The following figures are the reported Arduino IDE compilation results, in bytes. Savings in each row are relative to the previous build.

| Build | Flash | Flash saved | Global SRAM | SRAM saved |
|---|---:|---:|---:|---:|
| Original v2.5 | 48,636 | — | 4,338 | — |
| BPM fix, before optimization | 50,292 | — | 4,344 | — |
| Step 1 | 48,796 | 1,496 | 4,344 | 0 |
| Step 2 | 48,283 | 513 | 4,344 | 0 |
| Step 3 | 46,999 | 1,284 | 4,344 | 0 |
| Step 4 | 46,623 | 376 | 4,344 | 0 |
| Step 5 | 46,429 | 194 | 4,344 | 0 |
| Step 6 | 46,331 | 98 | 4,344 | 0 |
| Step 7 | 46,133 | 198 | 3,815 | 529 |
| Step 8 | 44,975 | 1,158 | 3,730 | 85 |
| **Total savings from BPM-fix build** | | **5,317** | | **614** |

At the December 14 optimization checkpoint, both targets were achieved. The Step 8 build occupied 91.50% of Flash and 60.71% of SRAM (global variables).

| Memory | Capacity | Step 8 usage | Remaining |
|---|---:|---:|---:|
| Flash | 49,152 | 44,975 | 4,177 |
| SRAM | 6,144 | 3,730 | 2,414 |

Compared with the original v2.5, before the BPM fix, the firmware now uses 3,661 fewer bytes of Flash and 608 fewer bytes of global SRAM. In other words, we improved the tempo control and still ended up with a smaller program.

The compiler's remaining SRAM figure is not a measurement of peak runtime memory usage: the stack and any dynamic allocations also need space.

## 5. Why stop at eight steps?

A ninth step was considered: removing potentially unused SD card write support. However, changing the standard SD library could introduce compatibility and maintenance problems. Since both memory targets had already been met, we decided to keep the standard library and stop the original eight-step optimization.

The goal is a reliable drum player, not simply the smallest possible program.

## 6. What has been tested, and what remains?

All eight optimized builds compiled successfully according to the development records. Upload read-back verification succeeded for steps 5 and 6 despite recoverable programmer communication errors. Selected intermediate builds also operated normally.

At this checkpoint, full regression testing of the optimized build remained necessary. This includes PATTERNS (SGL/ALL), SONGS (DRUM/MULTI and MIDI/ADS), tempo changes before and during playback and pause, METRONOME, SETTINGS, and all INTERNAL patterns, including operation without an SD card. Empty lists, malformed files, long-running playback and state transitions also require testing.

Intermittent SD initialization failures and programmer communication errors were observed; their causes remain undetermined. Later firmware improvements added bounded SD initialization retries and a manual SD RETRY menu.

Memory optimization is not the same as bug fixing. F01 and O01 were the intended functional fixes. INTERNAL playback already existed and was made more compact. Other issues should continue to be tracked in the Known Issues document.

## 7. Stabilization through v2.6 (December 20, 2026)

The optimization checkpoint created headroom for correctness and stability improvements. The following Nano Every compilation results were reported by the user during later development.

| Build | Flash (B) | Global SRAM (B) |
|---|---:|---:|
| Original v2.5 | 48,636 | 4,338 |
| Step 8 optimization checkpoint | 44,975 | 3,730 |
| v2.5c — checked arithmetic and rollover | 46,989 | 3,750 |
| v2.5d — list bounds and ADP validation | 47,195 | 3,751 |
| v2.5e — intermediate EOT compatibility | 47,609 | 3,752 |
| v2.5f — input and metronome return behavior | 47,891 | 3,755 |
| v2.5g — SD reads and redundant iteration | 47,897 | 3,755 |

Latest measured build (v2.5g): Flash 97.4% (1,255 B free); global SRAM 61.1% (2,389 B remaining before stack and runtime allocations). Compared with the original v2.5, it uses 739 B less Flash and 583 B less global SRAM. Compared with the Step 8 checkpoint it uses 2,922 B more Flash and 25 B more SRAM, reflecting later safety and functionality improvements. The final cleanup from v2.5f to v2.5g added 6 B of Flash and no global SRAM; actual SD latency was not measured.

All 21 tracked items have had their code corrected or intended behavior clarified; this does not mean every hardware regression case has been tested. The user confirmed v2.5g compilation and normal operation of the requested checks. The v2.6 promotion changes only the firmware version string and documentation; all existing host tests passed again. The v2.6 board memory figures require a fresh compilation.

## 8. Where do we go next?

Complete the v2.6 board build and hardware regression, then use v2.6 as the ADx v2.2 baseline. ADx v2.3 development should be a separate step, retaining useful optimizations while reconsidering format-specific structures.

The user manual describes how to operate the device. The Known Issues document tracks what needs fixing. This report explains why and how we reduced memory usage.

## Appendix — Git history

| Step | Confirmed commit | Description |
|---|---|---|
| 3 | `5fbb10c` | Compress internal emergency pattern index |
| 4 | `e2defdb` | Optimize drum names and MIDI header parsing |
| 5 | `91062f1` | Consolidate playback engine logic |
| 6 | `3669bb1` | Consolidate MIDI header parsing |
| 7 | `ceb3df8` | Share song list buffer to reduce SRAM usage |
| 8 | Pending confirmation | Compress internal pattern payload losslessly |

Steps 1–3 also involved integration commits; see the repository history for the complete sequence.

*Documentation note: The historical optimization figures and Git identifiers come from the December 14 development record. The December 20 addendum uses the reported later compiler results and host test results; no v2.6 board build or complete hardware regression has been independently performed. The Step 8 commit identifier was not available in the original report.*
