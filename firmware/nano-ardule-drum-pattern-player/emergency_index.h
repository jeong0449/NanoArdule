#pragma once
#include <Arduino.h>

// Compact index: genre is code[0..2], display name replaces underscore.
// Steps per bar are stored in emergency_payload.h; grid follows steps.
// Keep the order synchronized with emergencyPayload.
typedef struct {
  char code[9];
} EmergencyIndexEntry;

const EmergencyIndexEntry emergencyIndex[42] PROGMEM = {
  {"AFC_P020"},
  {"AFC_P021"},
  {"AFC_P022"},
  {"AFC_P023"},
  {"AFC_P024"},
  {"AFC_P901"},
  {"AFC_P902"},
  {"AFC_P903"},
  {"AFC_P904"},
  {"BAL_B028"},
  {"BAL_B029"},
  {"BAL_B030"},
  {"BAL_B031"},
  {"BAL_B032"},
  {"BAL_P001"},
  {"BAL_P002"},
  {"BAL_P003"},
  {"BAL_P004"},
  {"BAL_P005"},
  {"BAL_P006"},
  {"BLU_B009"},
  {"BLU_B012"},
  {"BLU_B019"},
  {"BLU_B020"},
  {"BLU_P001"},
  {"BLU_P002"},
  {"BLU_P003"},
  {"BLU_P004"},
  {"BLU_P005"},
  {"BLU_P006"},
  {"BLU_P007"},
  {"BLU_P008"},
  {"BLU_P010"},
  {"BLU_P011"},
  {"BLU_P013"},
  {"BLU_P014"},
  {"BLU_P015"},
  {"BLU_P016"},
  {"BLU_P017"},
  {"BLU_P018"},
  {"BLU_P021"},
  {"BLU_P901"},
};
