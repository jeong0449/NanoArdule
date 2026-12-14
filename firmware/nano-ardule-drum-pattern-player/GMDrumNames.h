#pragma once
#include <Arduino.h>

// Consecutive GM notes 35..81: eight bytes per name, no stored note or NUL.
const char DRUM_NAMES[] PROGMEM =
  "AcBasDrm" // 35
  "BassDrm1" // 36
  "SideStck" // 37
  "AcSnare " // 38
  "HandClap" // 39
  "ElSnare " // 40
  "LoFlrTom" // 41
  "ClHiHat " // 42
  "HiFlrTom" // 43
  "PedlHHat" // 44
  "LowTom1 " // 45
  "OpnHiHat" // 46
  "LowTom2 " // 47
  "MidTom  " // 48
  "Crash1  " // 49
  "HiTom   " // 50
  "RideCym1" // 51
  "ChinaCym" // 52
  "RideBell" // 53
  "Tamborin" // 54
  "SplashCy" // 55
  "Cowbell " // 56
  "Crash2  " // 57
  "VibrSlap" // 58
  "RideCym2" // 59
  "HiBongo " // 60
  "LoBongo " // 61
  "MuteCong" // 62
  "OpenCong" // 63
  "HiTumba " // 64
  "LoTumba " // 65
  "HiTimbl " // 66
  "LoTimbl " // 67
  "AgogoHi " // 68
  "AgogoLo " // 69
  "Cabasa  " // 70
  "Maracas " // 71
  "WhistleL" // 72
  "WhistleH" // 73
  "GuiroSt " // 74
  "GuiroLng" // 75
  "Claves  " // 76
  "HiWoodBl" // 77
  "LoWoodBl" // 78
  "MuteTria" // 79
  "CuicaHi " // 80
  "CuicaLo " // 81
  ;

const uint8_t DRUM_NAME_COUNT = (sizeof(DRUM_NAMES) - 1) / 8;

void getDrumName8(uint8_t note, char *out) {
  if (note >= 35 && note < 35 + DRUM_NAME_COUNT) {
    memcpy_P(out, DRUM_NAMES + (uint16_t)(note - 35) * 8, 8);
  } else {
    memset(out, '-', 8);
  }
  out[8] = '\0';
}


struct DrumKitDef {
  uint8_t pc;
  char    name8[9];
};

const DrumKitDef PROGMEM SAM9703_KITS[] = {
  {  1, "STDSET1 "},
  {  9, "ROOMSET "},
  { 17, "POWERSET"},
  { 25, "ELECSET "},
  { 26, "TR808SET"},
  { 33, "JAZZ    "},
  { 41, "BRUSH   "},
  { 49, "ORCHESTR"},
  { 57, "SFXSET  "},
  {127, "CM6432  "},
};
const uint8_t SAM9703_KITS_COUNT = sizeof(SAM9703_KITS) / sizeof(DrumKitDef);

const DrumKitDef PROGMEM SC8820_KITS[] = {
  {  1, "STANDARD"},
  {  2, "STANDARD"},
  {  3, "STANDARD"},
  {  9, "ROOM    "},
  { 10, "HIPHOP  "},
  { 11, "JUNGLE  "},
  { 12, "TECHNO  "},
  { 13, "ROOMLR  "},
  { 14, "HOUSE   "},
  { 17, "POWER   "},
  { 25, "ELECTRON"},
  { 26, "TR808   "},
  { 27, "DANCE   "},
  { 28, "CR78    "},
  { 29, "TR606   "},
  { 30, "TR707   "},
  { 31, "TR909   "},
  { 33, "JAZZ    "},
  { 34, "JAZZLR  "},
  { 41, "BRUSH   "},
  { 42, "BRUSH2  "},
  { 43, "BRUSH2LR"},
  { 49, "ORCHESTR"},
  { 50, "ETHNIC  "},
  { 51, "KICKSNAR"},
  { 52, "KICKSNAR"},
  { 53, "ASIA    "},
  { 54, "CYMBALCL"},
  { 55, "GAMELAN1"},
  { 56, "GAMELAN2"},
  { 57, "SFX     "},
  { 58, "RHYTHMFX"},
  { 59, "RHYTHMFX"},
  { 60, "RHYTHMFX"},
  { 61, "SFX2    "},
  { 62, "VOICE   "},
  { 63, "CYMCLAP "},
};
const uint8_t SC8820_KITS_COUNT = sizeof(SC8820_KITS) / sizeof(DrumKitDef);
