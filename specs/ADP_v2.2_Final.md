# ADP v2.2 Final Specification
**Ardule Drum Pattern Binary Format**

- Format version: **2.2** (magic `ADP2`; version byte 22 decimal)
- Status: Consolidated legacy specification
- Documentation revision: 2026-12-21
- Scope: Nano Ardule / ADx v2.2

This document consolidates the existing ADP v2.2 specification
(`ADP_specification.md`, revision 2026-07-27) and the already-defined
Instrument Set ID information formerly repeated in `ADP_extensions.md`.
The earlier binary layout was verified against the APS reference
implementation (`aps_core.py`) as reported in the original document.
The Nano Ardule v2.6 implementation profile below was checked against the
v2.6 firmware source. No change to the binary format is introduced.

## 1. Purpose and design

ADP is a compact binary pattern cache derived from ADT. It represents one
grid-based drum pattern, optimized for fast SD-card loading, small memory
footprint, deterministic playback and simple decoding on microcontrollers.

- ADT: human-editable drum pattern (authoring format).
- ADP: binary cache of one pattern (playback format).
- ARR: pattern arrangement and structure.
- ADS: time-ordered stream (song/sequence playback format).

ADP is not a streaming format, an arbitrary-length sequence, or a tempo
automation format. A pattern is stored as a fixed number of discrete
steps and is inherently loop-oriented. The time signature is not stored in
ADP; the data model describes step count and grid, not bars or meters.

## 2. File structure

A file contains:

```text
20-byte header
variable-length event payload
```

All multi-byte numeric fields are little-endian. Header offsets are byte
offsets from the beginning of the file, independent of native C/C++
structure padding.

## 3. File header

| Offset | Size (bytes) | Field | Meaning |
|---:|---:|---|---|
| 0x00 | 4 | Magic | ASCII `ADP2` |
| 0x04 | 1 | Version | 22 decimal (v2.2) |
| 0x05 | 1 | Grid Code | 0 = 16, 1 = 8T, 2 = 16T |
| 0x06 | 1 | Length | Number of pattern steps |
| 0x07 | 1 | Slots | Number of drum slots |
| 0x08 | 2 | PPQN | Pulses per quarter note |
| 0x0A | 1 | Reserved | Write 0 |
| 0x0B | 2 | Tempo | Optional tempo; 0 if unspecified |
| 0x0D | 1 | Instrument Set ID | 0 = Legacy UI 12; 1 = APS Default 12 |
| 0x0E | 2 | ADT CRC | CRC of the source ADT |
| 0x10 | 4 | Payload Bytes | Length of event payload in bytes |

The Length field stores a step count, not a bar count. Its one-byte
representation is distinct from any smaller implementation-specific
loading limit. Likewise, the on-disk Payload Bytes field is four bytes;
a player's available buffer may be much smaller.

### 3.1 Grid codes

| Grid code | ADT GRID | Steps per quarter note |
|---:|---|---:|
| 0 | `16` | 4 |
| 1 | `8T` | 3 |
| 2 | `16T` | 6 |

### 3.2 ADT CRC

The 16-bit field records the CRC of the **source ADT**. It is provenance
information, not a checksum of the ADP header or event payload. An
ADP-only player cannot recompute or compare this source CRC without the
source ADT. The original v2.2 material does not fully specify the CRC
parameters or source-byte canonicalization; this consolidation does not
introduce a new CRC algorithm or verification requirement.

## 4. Event payload

The payload consists of Length consecutive step records in chronological
order:

```text
u8 hit_count
hit_count × u8 packed_hit
```

A silent step can be represented by a zero count byte. Each hit occupies
one byte:

| Bits | Meaning |
|---|---|
| 7–6 | Reserved |
| 5–2 | Slot index (encoded range 0–15) |
| 1–0 | Accent value (0–3) |

Example decoding:

```text
slot_index = (packed_hit >> 2) & 0x0F
accent     = packed_hit & 0x03
```

The four-bit slot field can encode 16 indices; this is not a guarantee that
all such indices are usable. ADT v2.2 defines up to 12 slots and an ADP
slot index must be within the declared slot count and the effective mapping
supported by the player.

A stored accent of zero denotes a rest, not a sounding hit. The Nano Ardule
v2.6 decoder skips such entries.

## 5. Instrument interpretation

Only slot indices and accents are encoded in hit records. The ADP file
does not embed the MIDI-note mapping of every slot. The converter and
player must share the appropriate instrument ordering.

The header's existing Instrument Set ID field identifies a predefined
percussion layout. The original v2.2 documentation defines:

| ID | Layout name |
|---:|---|
| 0 | Legacy UI 12 |
| 1 | APS Default 12 |

Other IDs remain reserved in that documentation. The ID definitions do not
establish support for multiple layouts in a particular firmware.

The following 12-slot default ordering was documented in the original
ADP specification and matches the fixed table in Nano Ardule v2.6:

| Slot | MIDI note | Instrument |
|---:|---:|---|
| 0 | 36 | Kick |
| 1 | 38 | Snare |
| 2 | 42 | Closed Hi-Hat |
| 3 | 46 | Open Hi-Hat |
| 4 | 45 | Low Tom |
| 5 | 47 | Mid Tom |
| 6 | 50 | High Tom |
| 7 | 51 | Ride Cymbal |
| 8 | 49 | Crash Cymbal |
| 9 | 37 | Rim Shot |
| 10 | 39 | Hand Clap |
| 11 | 44 | Pedal Hi-Hat |

The table describes the existing default playback mapping; it does not
turn the ADT slots into permanently fixed instruments.

**Mapping namespace caution:** the separately retained
`slot_map_definitions.json` is not an authoritative replacement for the
ADP2 Instrument Set ID table. In the supplied JSON, ID 1 is named RAP
rather than APS Default 12, and its ID 0 LEGACY map uses MIDI note 43
for slot 4 rather than 45. Do not reinterpret existing ADP2 files using
these numeric JSON IDs, or replace the legacy table, without explicit
compatibility analysis. This documentation revision does not alter that
JSON file or resolve the mapping difference by changing data or code.

## 6. Accent values and MIDI velocity

| Accent | ADT symbol | Meaning | Originally recommended MIDI velocity |
|---:|---|---|---:|
| 0 | `.` | Rest | 0 |
| 1 | `-` | Soft / ghost | 32 |
| 2 | `x` / `X` | Medium | 80 |
| 3 | `o` / `O` | Strong | 120 |

ADP v2.2 stores two-bit accent values, not original MIDI velocities.
The representative MIDI velocity remains implementation-specific. The
recommended values above are inherited from the original specification;
they are not mandatory values and differ from the actual v2.6 mapping
shown below.

## 7. Playback semantics

Step records are decoded in sequence. ADP is a loop-oriented pattern
format and does not contain an end-of-pattern event. Length defines the
total number of steps. Grid Code defines the musical resolution.

For a grid-aware playback engine, the intended step duration is determined
by the grid and quarter-note tempo:

```text
step_ticks = PPQN / steps_per_quarter_note
loop_ticks = Length × step_ticks
```

The equations describe musical timing (with appropriate precision when
necessary); they are not a statement that Nano Ardule v2.6 already uses
this calculation. A grid-aware engine need not interpret the time signature
or assume 4/4. Runtime tempo ownership and pattern chaining are
higher-level concerns. ADP does not define tempo changes or song structure.

## 8. Nano Ardule firmware v2.6 implementation profile (informative)

This section records the behavior of the existing stable firmware rather
than adding restrictions to the ADP v2.2 file format. It is based on static
inspection of the saved `nano-ardule-drum-pattern-player-v2.6.zip`:
`ArduleStorage.ino` (`readAdpHeaderAndPayload()`,
`loadCurrentPatternIntoMemory()`) and
`nano-ardule-drum-pattern-player.ino` (`ADP_SLOT_NOTE`,
`PATTERN_PPQ`, `PAT_MAX_EVENTS`, `adpPayload`).

### 8.1 Loader and limits

| Item | v2.6 behavior |
|---|---|
| Magic / version | Requires ADP2 / 22 |
| Grid Code | Accepts 0–2 |
| Length | Accepts 1–48 steps |
| Slots | Accepts 1–12 |
| Payload size | At most 512 bytes |
| Sounding events | At most 128; rest entries do not count |
| Fully silent pattern | Does not start playback |
| Structure checks | Validates header, declared and actual payload sizes, step records, hit boundaries, slot bounds, and complete payload consumption |
| Source ADT CRC | Reads the field but does not compare it to the ADP payload |

These are firmware resource and behavior limits, not a change to the stored
field widths or the legacy format.

### 8.2 Timing

v2.6 retains the historical fixed two-bar 4/4 loop:

```text
PATTERN_PPQ = 480
twoBarTicks = 480 × 4 × 2 = 3840
stepTicks = floor(3840 / Length)
loopTicks = 3840
```

The player validates Grid Code but does not use it to compute the step
interval. It uses its own fixed PPQ rather than the stored PPQN and uses
the runtime pattern BPM rather than the optional header tempo.

For ordinary two-bar 4/4 data (GRID 16 with LENGTH 32, GRID 8T with
LENGTH 24, or GRID 16T with LENGTH 48), this reproduces the intended
grid spacing.

Other meters may pass the loader's structural checks but are stretched or
compressed to an eight-quarter-note loop. For example:

| Source pattern | Intended duration | v2.6 loop duration |
|---|---:|---:|
| 4/4, GRID 16, LENGTH 32 | 8 quarter notes | 8 quarter notes |
| 3/4, GRID 16, LENGTH 24 | 6 quarter notes | 8 quarter notes |
| 5/4, GRID 16, LENGTH 40 | 10 quarter notes | 8 quarter notes |
| 7/8, GRID 16, LENGTH 28 | 7 quarter notes | 8 quarter notes |

General meter-aware timing is therefore not fully implemented by v2.6,
even though the legacy file model can represent such patterns.

### 8.3 Instruments and accents

v2.6 reads the Instrument Set ID but does not select a layout based on
that value. It always uses the fixed 12-slot MIDI table in Section 5.
Its actual MIDI velocities are:

| Accent | v2.6 MIDI velocity |
|---:|---:|
| 0 | No event |
| 1 | 64 |
| 2 | 96 |
| 3 | 112 |

Slot-map switching and different velocity rendering must not be assumed
from the general format definition. The stable v2.6 implementation is
preserved unchanged by this documentation revision.

## 9. Compatibility and scope

ADP files carry explicit magic and version identifiers. Unsupported file
families or major versions must not be interpreted as ADP v2.2.

This consolidated document covers the established legacy ADP2 format only.
The formerly proposed FLM sidecar had no finalized binary structure in the
input documentation and is not part of this core legacy specification.
No new extension, timing engine, slot mapping, accent encoding or checksum
has been introduced.

## 10. Revision history

- 2026-07-27: original ADP v2.2 documentation revision, preserving the
  existing binary layout.
- 2026-12-21: consolidated Final documentation, retaining the Instrument Set
  ID definitions, clarifying timing, provenance CRC, and mapping semantics,
  and recording the observed Nano Ardule v2.6 implementation profile.

## 11. License

Released under the same license as the Nano Ardule project repository.
