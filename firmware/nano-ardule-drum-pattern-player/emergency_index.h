#pragma once
#include <Arduino.h>

typedef struct {
  char genre[4];
  char code[13];
  char name[17];
  uint8_t steps;   // steps per bar
  char grid[4];    // "16", "8T", "16T"
} EmergencyIndexEntry;

const EmergencyIndexEntry emergencyIndex[42] PROGMEM = {
  {"AFC", "AFC_P020", "AFC P020", 16, "16"},
  {"AFC", "AFC_P021", "AFC P021", 16, "16"},
  {"AFC", "AFC_P022", "AFC P022", 16, "16"},
  {"AFC", "AFC_P023", "AFC P023", 16, "16"},
  {"AFC", "AFC_P024", "AFC P024", 16, "16"},
  {"AFC", "AFC_P901", "AFC P901", 16, "16"},
  {"AFC", "AFC_P902", "AFC P902", 16, "16"},
  {"AFC", "AFC_P903", "AFC P903", 16, "16"},
  {"AFC", "AFC_P904", "AFC P904", 16, "16"},
  {"BAL", "BAL_B028", "BAL B028", 16, "16"},
  {"BAL", "BAL_B029", "BAL B029", 16, "16"},
  {"BAL", "BAL_B030", "BAL B030", 16, "16"},
  {"BAL", "BAL_B031", "BAL B031", 16, "16"},
  {"BAL", "BAL_B032", "BAL B032", 16, "16"},
  {"BAL", "BAL_P001", "BAL P001", 16, "16"},
  {"BAL", "BAL_P002", "BAL P002", 16, "16"},
  {"BAL", "BAL_P003", "BAL P003", 16, "16"},
  {"BAL", "BAL_P004", "BAL P004", 16, "16"},
  {"BAL", "BAL_P005", "BAL P005", 16, "16"},
  {"BAL", "BAL_P006", "BAL P006", 16, "16"},
  {"BLU", "BLU_B009", "BLU B009", 12, "8T"},
  {"BLU", "BLU_B012", "BLU B012", 12, "8T"},
  {"BLU", "BLU_B019", "BLU B019", 24, "16T"},
  {"BLU", "BLU_B020", "BLU B020", 24, "16T"},
  {"BLU", "BLU_P001", "BLU P001", 12, "8T"},
  {"BLU", "BLU_P002", "BLU P002", 12, "8T"},
  {"BLU", "BLU_P003", "BLU P003", 12, "8T"},
  {"BLU", "BLU_P004", "BLU P004", 12, "8T"},
  {"BLU", "BLU_P005", "BLU P005", 12, "8T"},
  {"BLU", "BLU_P006", "BLU P006", 12, "8T"},
  {"BLU", "BLU_P007", "BLU P007", 12, "8T"},
  {"BLU", "BLU_P008", "BLU P008", 12, "8T"},
  {"BLU", "BLU_P010", "BLU P010", 12, "8T"},
  {"BLU", "BLU_P011", "BLU P011", 12, "8T"},
  {"BLU", "BLU_P013", "BLU P013", 12, "8T"},
  {"BLU", "BLU_P014", "BLU P014", 12, "8T"},
  {"BLU", "BLU_P015", "BLU P015", 12, "8T"},
  {"BLU", "BLU_P016", "BLU P016", 12, "8T"},
  {"BLU", "BLU_P017", "BLU P017", 12, "8T"},
  {"BLU", "BLU_P018", "BLU P018", 12, "8T"},
  {"BLU", "BLU_P021", "BLU P021", 24, "16T"},
  {"BLU", "BLU_P901", "BLU P901", 12, "8T"},
};
