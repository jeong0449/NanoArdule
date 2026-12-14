# Nano Ardule v2.5 — Firmware Optimization Report

- Date: 2026-12-14
- Target: Arduino Nano Every (ATmega4809)
- Data format: ADx v2.2
- Status: Eight optimization stages completed; full regression testing pending

## 1. Background and objectives

During source-based preparation of the user manual, a problem was identified in SONG BPM control: the selected tempo could be overwritten during screen refresh. Correcting this behavior and reducing redundant SD accesses (F01 and O01 in the Known Issues document) increased the firmware size to 50,292 bytes, exceeding the available 49,152 bytes of program storage.

The optimization objectives were to retain existing functionality and ADx v2.2 compatibility, reduce Flash usage to 45,000 bytes or less, and reduce global SRAM usage to 3,816 bytes or less. Migration to ADx v2.3 was deliberately excluded from this work.

## 2. Optimization history

The following table records the reported Arduino IDE compilation results. All sizes are in bytes. Savings are relative to the preceding stage.

| Stage | Main change | Flash | Flash saved | Global SRAM | SRAM saved |
|---|---|---:|---:|---:|---:|
| Original v2.5 | Before BPM fix | 48,636 | — | 4,338 | — |
| Baseline | F01/O01 patch before optimization | 50,292 | — | 4,344 | — |
| 1 | Compact arithmetic and string formatting | 48,796 | 1,496 | 4,344 | 0 |
| 2 | Consolidate LCD output routines | 48,283 | 513 | 4,344 | 0 |
| 3 | Compress INTERNAL pattern index | 46,999 | 1,284 | 4,344 | 0 |
| 4 | Compact GM drum names and MIDI chunk parsing | 46,623 | 376 | 4,344 | 0 |
| 5 | Consolidate playback engine logic | 46,429 | 194 | 4,344 | 0 |
| 6 | Consolidate MIDI header parsing | 46,331 | 98 | 4,344 | 0 |
| 7 | Share DRUM/MULTI song list buffer | 46,133 | 198 | 3,815 | 529 |
| 8 | Compress INTERNAL pattern payload losslessly | 44,975 | 1,158 | 3,730 | 85 |
| **Total savings from baseline** | | | **5,317** | | **614** |

## 3. Technical changes

### 3.1 Compact arithmetic and formatting (stage 1)

Replace selected 64-bit arithmetic operations with bounded 32-bit calculations and use lightweight formatting routines instead of general-purpose formatting where practical. Preserve tempo scaling and LCD formatting behavior. Future changes must account for intermediate overflow, zero denominators, rounding and output buffer limits.

### 3.2 LCD output consolidation (stage 2)

Share repeated LCD output and formatting routines across menu and playback screens. The intended user interface and controls remain unchanged.

### 3.3 INTERNAL pattern index (stage 3)

Reduce redundant metadata in the index of 42 built-in patterns. Reconstruct display information from compact pattern codes and obtain step information from the pattern data where appropriate. Preserve pattern identity and ordering.

### 3.4 GM drum names and MIDI chunk parsing (stage 4)

Use compact storage and direct indexing for the contiguous GM percussion note range (35–81). Consolidate repeated MIDI chunk identifier checks.

### 3.5 Playback engine consolidation (stage 5)

Share common MIDI channel-message emission and playback handling routines across playback paths. This is a code-size optimization, not evidence that all playback state-management defects have been resolved.

### 3.6 MIDI header parsing (stage 6)

Consolidate MIDI file and track header parsing used for tempo preview and playback. This does not introduce full MIDI Type 1 support.

### 3.7 Shared song list buffer (stage 7)

DRUM and MULTI song lists are mutually exclusive in the user interface. Replace their separate SRAM buffers with a single shared list and count. Load the appropriate list when entering the corresponding folder rather than retaining both lists simultaneously. The intended per-folder capacity remains unchanged.

This stage reduced global SRAM usage by 529 bytes. Future code must not assume that both lists are simultaneously resident in memory.

### 3.8 Lossless INTERNAL payload compression (stage 8)

Use a slot mask to represent active percussion slots and omit unused slot data from the built-in pattern representation. Store precomputed pattern offsets in program memory rather than constructing an offset table in SRAM.

The reported payload analysis yielded 1,944 bytes before compression and 727 bytes afterward, plus an 84-byte offset table (811 bytes total). The reported offline round-trip check covered all 42 patterns and 663 percussion events. These are development-session verification records, not an independently repeated source audit for this report.

The actual compilation result showed savings of 1,158 bytes of Flash and 85 bytes of global SRAM. This representation is INTERNAL-specific and does not change the external ADP v2.2 file format.

## 4. Final memory usage

| Metric | Baseline after BPM fix | Final | Savings | Final headroom |
|---|---:|---:|---:|---:|
| Flash (49,152 B available) | 50,292 | 44,975 | 5,317 (10.57%) | 4,177 |
| Global SRAM (6,144 B available) | 4,344 | 3,730 | 614 (14.13%) | 2,414 |

Both targets were achieved. Final Flash usage is 91.50% and global SRAM usage is 60.71%. Compared with the original v2.5 firmware before the BPM fix, the final build uses 3,661 fewer bytes of Flash and 608 fewer bytes of global SRAM.

The SRAM headroom reported by the compiler is not a measurement of peak runtime stack or heap usage.

## 5. Git history

The following commit identifiers were confirmed in the development session:

| Stage | Commit | Description |
|---|---|---|
| 3 | `5fbb10c` | Compress internal emergency pattern index |
| 4 | `e2defdb` | Optimize drum names and MIDI header parsing |
| 5 | `91062f1` | Consolidate playback engine logic |
| 6 | `3669bb1` | Consolidate MIDI header parsing |
| 7 | `ceb3df8` | Share song list buffer to reduce SRAM usage |
| 8 | Pending confirmation | Compress internal pattern payload losslessly |

Stages 1–3 also involved integration commits; consult the repository history for the complete sequence. The stage 8 compilation was confirmed, but its commit identifier was not available when this report was prepared.

## 6. Validation and limitations

- All eight optimized builds have reported successful compilation on the Nano Every target.
- Upload read-back verification was reported successful for stages 5 and 6 despite recoverable programmer communication errors.
- Normal operation was reported for selected intermediate builds; this is not a complete regression test of the final build.
- Intermittent SD initialization failures and programmer communication errors were observed during development. Their root causes have not been established.
- Final regression testing should cover PATTERNS (SGL/ALL), SONGS (DRUM/MULTI, MIDI/ADS), BPM changes before and during playback and pause, METRONOME, SETTINGS, and all INTERNAL patterns, including operation without an SD card.
- Empty lists, malformed files, long-running playback and playback state transitions require separate validation.

## 7. Decision to conclude optimization

A ninth stage involving possible removal of unused SD write support was considered but not pursued. Both memory targets had already been achieved, and modifying the SD library would introduce additional compatibility, stability and maintenance risks. Retaining the standard library is preferable at this stage.

## 8. Remaining work and ADx v2.3 migration

Maintain the Known Issues document separately from this report. F01 and O01 were the intended functional fixes; the optimization work does not establish that all other listed issues are resolved. INTERNAL playback was found to have an existing implementation and was optimized rather than newly introduced.

Complete regression testing and address outstanding functional defects before establishing a stable ADx v2.2 firmware baseline. Preserve the useful optimization techniques during subsequent ADx v2.3-only development, while reassessing format-specific data structures and decoding logic.

## 9. Documentation scope

This report records the optimization decisions and compilation measurements from the 2026-12-14 development session. It is a technical development record, not a user manual or a comprehensive verification report. Implementation descriptions are based on the recorded patch history; the complete final source tree was not independently re-audited for this document.
