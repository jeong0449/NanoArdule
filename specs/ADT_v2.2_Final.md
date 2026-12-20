# ADT v2.2 Final Specification
**Ardule Drum Text Format**

- Format version: **2.2** (existing v2.2a syntax; v2.2b clarification)
- Status: Consolidated legacy specification
- Documentation revision: 2026-12-21
- Scope: Nano Ardule / ADx v2.2

This document consolidates `ADT_v2.2a.md` (stable public specification,
revised 2026-07-31) and `ADT_v2.2b_specification.md` (meter-generalized
clarification). It corrects documentation inconsistencies without changing
the existing file format. "Final" identifies this consolidated document,
not a new on-disk version or a required change to existing version comments.

## 1. Purpose and model

ADT is a human-readable text format for drum patterns. It describes musical
metadata, a regular rhythmic grid, instrument slots and relative accents,
rather than a stream of MIDI events. A pattern conventionally represents two
bars. ADP v2.2 is its compact binary representation for playback; see
[ADP v2.2 Final](ADP_v2.2_Final.md).

ADT is not inherently restricted to 4/4. Different meters can be represented
with the existing fields, subject to the chosen grid and length. This is a
property of the data model, not a claim that every editor, converter or
player implements every representable pattern.

## 2. File structure

An ADT file consists of:

1. Header fields in `KEY=VALUE` form.
2. Slot definitions.
3. Pattern body.

Comment lines begin with `;`. The existing version comment
`; ADT v2.2a` remains unchanged.

## 3. Header fields

| Field | Meaning |
|---|---|
| `NAME` | Pattern identifier |
| `TIME_SIG` | Musical time signature, e.g. `4/4`, `3/4`, `6/8` |
| `GRID` | Rhythmic resolution |
| `LENGTH` | Total number of stored time steps |
| `SLOTS` | Number of instrument slots / slot definitions |
| `KIT` | Drum kit identifier |
| `ORIENTATION` | `STEP` or `SLOT` |

`TIME_SIG` is musical metadata intended for readability, editing,
visualization and optional validation. The v2.2b clarification also refers
to `TS` as an alternative name; `TIME_SIG` is used in the documented
examples. Acceptance of aliases by particular existing parsers is not
established here.

If the meter is omitted, applications may assume 4/4 for legacy compatibility.
Playback engines should derive the regular step timing from the rhythmic
grid and use `LENGTH` as the authoritative stored step count, rather than
branching on the time signature.

## 4. GRID and LENGTH

`GRID` represents rhythmic note resolution relative to a quarter note,
not a count of subdivisions of an arbitrary notated beat.

| GRID | Meaning | Steps per quarter note | Steps per whole note |
|---|---|---:|---:|
| `16` | Straight sixteenth notes | 4 | 16 |
| `8T` | Eighth-note triplets | 3 | 12 |
| `16T` | Sixteenth-note triplets | 6 | 24 |

`LENGTH` is the number of stored steps, not the number of bars. For a
two-bar pattern in a meter with numerator `n` and denominator `d`, the
expected length is:

```text
steps_per_whole_note = 4 × steps_per_quarter_note
expected_LENGTH = 2 × n × steps_per_whole_note / d
```

The result must be an integral number of steps for a two-bar pattern whose
duration is exactly represented by that grid. The expression is for
authoring and validation; the stored `LENGTH` remains the authoritative
size of the pattern body.

| TIME_SIG | GRID | LENGTH (two bars) |
|---|---|---:|
| 4/4 | 16 | 32 |
| 4/4 | 8T | 24 |
| 4/4 | 16T | 48 |
| 3/4 | 16 | 24 |
| 3/4 | 8T | 18 |
| 5/4 | 16 | 40 |
| 7/8 | 16 | 28 |
| 6/8 | 16 | 24 |
| 6/8 | 8T | 18 |
| 9/8 | 16 | 36 |
| 12/8 | 16 | 48 |

The formula replaces the denominator-independent approximation in the v2.2b
document. For meters with denominator 4, the result is unchanged.

A format-representable meter or length is not necessarily supported by a
particular application. In particular, Nano Ardule firmware v2.6 retains its
existing eight-quarter-note playback loop; see the implementation notes in
the ADP specification.

## 5. Slot definitions

ADT v2.2 supports up to 12 independent rhythmic slots, conventionally
numbered from 0 through `SLOTS - 1`. A slot is a rhythmic role, not a
mandatory fixed instrument. Each slot is assigned an instrument by the
authoring environment or user.

```text
SLOTn=<SHORT>@<MIDI>,<LONG>
```

For example:

```text
SLOT0=KK@36,KICK
SLOT1=SN@38,SNARE
```

The number of slots is fixed within a pattern. Different ADT files may
assign different MIDI notes to their slots.

### Editor-level reassignment (non-normative)

An editor may reassign an unused slot when editing a pattern, provided the
total slot count and pattern structure are maintained and the slot contains
no hits throughout the pattern. Core slots may be protected by editor
policy. This is an editor behavior, not a syntax change or an additional
file-format requirement.

**ADP conversion caveat:** ADP v2.2 does not embed these MIDI-note
definitions. A converter and player must share the intended instrument
mapping for the resulting binary to reproduce the ADT's instrumentation.
An arbitrary ADT slot assignment is not automatically reproducible by an
ADP player with a fixed slot map.

## 6. Velocity symbols

| Symbol | Meaning | ADP accent value |
|---|---|---:|
| `.` | Rest | 0 |
| `-` | Soft / ghost | 1 |
| `x` or `X` | Medium | 2 |
| `o` or `O` | Strong | 3 |

The alphabetic symbols are case-insensitive. These symbols encode relative
emphasis, not absolute MIDI velocity; the rendering engine selects the
representative velocity.

## 7. Pattern body

The orientation determines which dimension is represented by each row.
Whitespace outside pattern symbols is ignored.

| ORIENTATION | Number of rows | Symbols per row |
|---|---:|---:|
| `STEP` | LENGTH | SLOTS |
| `SLOT` | SLOTS | LENGTH |

In STEP orientation, row order is chronological and character position
identifies the slot. In SLOT orientation, row order identifies the slot and
character position identifies the time step. Both orientations represent the
same logical matrix of LENGTH time steps by SLOTS instrument slots.

## 8. Complete example (STEP orientation)

The example contains 32 rows of 12 symbols each: a two-bar 4/4 pattern
on the straight sixteenth-note grid.

```text
; ADT v2.2a
NAME=AFC_B015
TIME_SIG=4/4
GRID=16
LENGTH=32
SLOTS=12
KIT=GM_STD
ORIENTATION=STEP
SLOT0=KK@36,KICK
SLOT1=SN@38,SNARE
SLOT2=CH@42,HH_CL
SLOT3=OH@46,HH_OP
SLOT4=LT@45,TOM_L
SLOT5=MT@47,TOM_M
SLOT6=HT@50,TOM_H
SLOT7=RD@51,RIDE
SLOT8=CR@49,CRASH
SLOT9=RM@37,RIM
SLOT10=CL@39,CLAP
SLOT11=PH@44,HH_PED
o.x.........
............
..-.........
............
.ox.........
............
..-.........
............
o.x.........
............
..-.........
............
.ox.........
............
..-.........
............
o.x.........
............
..-.........
............
.ox.........
............
..-.........
............
o.x.........
............
..-.........
............
.ox.........
............
..-.........
............
```

## 9. Parsing and validation

A parser reads the header and slot definitions, interprets the grid,
decodes the relative velocity symbols, and checks the body dimensions
according to the declared orientation. Editors and converters are encouraged
to compare the declared length against the expected two-bar length when
meter and grid are present.

The written `LENGTH` determines the stored time dimension. Neither an
editor nor a player should silently reinterpret the pattern body as 32
steps merely because the default meter is 4/4.

## 10. Compatibility and revision history

- v2.2a (2026-07-31 documentation revision): existing syntax, grid,
  slot definitions and accent vocabulary.
- v2.2b: clarification of meter, length and flexible slot semantics;
  no new file structure.
- v2.2 Final (2026-12-21): consolidation, quarter-note-based meter formula,
  orientation-specific dimensions, complete example and clarification of
  ADP conversion and player-specific limits.

No new fields, grid types, accent symbols, binary formats or extension
mechanisms are introduced by this document.

## 11. License

Released under the same license as the Ardule project.
