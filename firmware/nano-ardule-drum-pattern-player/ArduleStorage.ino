// Ardule Storage / Filesystem module - auto-split from main sketch
// Legacy filename date: 2025-11-19
// Filename normalized: 2026-12-17
//
// Responsibilities:
//  - INDEX.TXT parsing and pattern/genre table loading
//  - SONGS folder scanning and song list loading
//  - Building current pattern/song file paths
//  - ADP (Ardule Drum Pattern) header parsing and pattern loading from SD
//  - Type 0 MIDI song file opening and basic MIDI header parsing
//
// Relies on global state & types defined in the main sketch:
//  - sdOK, patterns[], patternCount, genres[], genreCount, patListCursor, currentGenreIndex
//  - songList[], songCount, songsRootCursor, songsFileCursor
//  - ADPHeader, patEvents[], patEventCount, patEventIndex, patLoopLenTicks, patLoaded
//  - songPPQ, patternBpm, songBpm, currentFilePath, playFile, playFileOpen, runningStatus, usPerQuarter, usPerTick
//  - lcdPrintLines(), sendMidiMessage2/3(), sendMidiPanic(), etc.
//  - SD, File (from <SD.h>)
//

void rebuildGenreOrder();
// --- UI hook for SD-busy indication (implemented in ArduleUI.ino) ---
extern void uiSdBusyBegin();
extern void uiSdBusyEnd();


void trimLineEnding(char *s) {
  int i = 0;
  while(s[i]) {
    if(s[i] == '\r' || s[i] == '\n') {
      s[i] = '\0';
      break;
    }
    i++;
  }
}


// INDEX.TXT is scanned by both genre loading and nth-pattern lookup.
// Share the bounded read/header/row loops, preserving the existing behavior
// on empty reads, missing headers, comments, and malformed rows.
static const uint8_t INDEX_LINE_SIZE = 128;

static __attribute__((noinline)) bool readPatternIndexLine(File &f, char *buf) {
  int len = f.readBytesUntil('\n', buf, INDEX_LINE_SIZE - 1);
  if (len <= 0) return false;
  buf[len] = '\0';
  trimLineEnding(buf);
  return true;
}

static __attribute__((noinline)) bool skipPatternIndexHeader(File &f, char *buf) {
  while (f.available()) {
    if (!readPatternIndexLine(f, buf)) return false;
    if (buf[0] == '#') break;
  }
  return true; // EOF without a header leaves the body empty, as before.
}

static __attribute__((noinline)) bool nextPatternIndexRow(
    File &f, char *buf, char *&tok_file, char *&tok_gen) {
  while (f.available()) {
    if (!readPatternIndexLine(f, buf)) return false;
    if (!buf[0] || buf[0] == ';' || buf[0] == '#') continue;

    char *tok_id = strtok(buf, "|");
    tok_file = strtok(NULL, "|");
    tok_gen  = strtok(NULL, "|");
    if (!tok_id || !tok_file || !tok_gen) continue;
    while (*tok_gen == ' ' || *tok_gen == '\t') tok_gen++;
    return true;
  }
  return false;
}

void stripFileExtension(char *s) {
  for(int i=0; s[i]; i++) {
    if(s[i] == '.') {
      s[i] = '\0';
      break;
    }
  }
}


void copyTrimmed(char *dst, uint8_t dstSize, const char *src) {
  if(dstSize == 0) return;
  uint8_t i=0;
  for(; i<dstSize-1 && src[i]; i++) {
    dst[i] = src[i];
  }
  dst[i] = '\0';
}

void loadPatternIndexFile() {
  patternCount = 0;   // patterns[]는 이제 쓰지 않으니 0으로 유지
  genreCount   = 0;

  if (!sdOK) return;

  // 1) INDEX.TXT 열기 (/PATTERNS 우선)
  File f = SD.open("/PATTERNS/INDEX.TXT");
  if (!f) {
    // 혹시 옛날 구조를 그대로 쓰고 있다면 /SYSTEM/ 도 한 번 더 시도
    f = SD.open("/SYSTEM/INDEX.TXT");
    if (!f) {
      lcdPrintLines(F("INDEX.TXT ERR  "), F("/PATTERNS or SYSTEM"));
      delay(1000);
      return;
    }
  }

  char buf[INDEX_LINE_SIZE];
  if (!skipPatternIndexHeader(f, buf)) {
    f.close();
    return;
  }

  // Rebuild genre counts using the shared row scanner.
  char *tok_file, *tok_gen;
  while (nextPatternIndexRow(f, buf, tok_file, tok_gen)) {
    // 3-1) 이미 등록된 장르인지 확인
    uint8_t gi;
    for (gi = 0; gi < genreCount; gi++) {
      if (strncmp(tok_gen, genres[gi].gen, GEN_LEN - 1) == 0) {
        break;
      }
    }

    // 3-2) 새로운 장르면 genres[]에 추가
    if (gi == genreCount) {
      if (genreCount >= MAX_GENRES) {
        // 더 이상 장르를 수용할 수 없으면 중단
        break;
      }
      copyTrimmed(genres[genreCount].gen, GEN_LEN, tok_gen);
      genres[genreCount].count = 0;
      gi = genreCount;
      genreCount++;
    }

    // 3-3) 해당 장르의 패턴 개수 증가 (255에서 캡)
    if (genres[gi].count < 255) {
      genres[gi].count++;
    }
  }

  f.close();
  // Default genre order: N↓ (count desc)
  rebuildGenreOrder();
}


// Pre-warm SD access for INDEX.TXT once per boot.
// Purpose: avoid a one-time "cold" SD open/read delay being perceived as UI lag
// on the very first click that enters the SD pattern list.
//
// NOTE:
//  - This does NOT cache/parse the whole file; it only opens and reads a small
//    chunk, then closes.
//  - It is intentionally skipped for INTERNAL (emergency) browsing.
static bool g_indexPrewarmed = false;
void prewarmPatternIndexOnce() {
  if (g_indexPrewarmed) return;
  if (!sdOK) return;
  if (internalBrowserActive) return;

  File f = SD.open("/PATTERNS/INDEX.TXT");
  if (!f) {
    f = SD.open("/SYSTEM/INDEX.TXT");
  }
  if (f) {
    char tmp[96];
    (void)f.read(tmp, sizeof(tmp));
    f.close();
  }
  g_indexPrewarmed = true;
}


// 지정한 장르(gidx)의 n번째 패턴 파일 베이스 이름을 가져온다.
// 예: DRM 장르의 0번째 -> "DRM_P001"
bool getPatternFileBaseByGenreIndex(uint8_t gidx, uint8_t nth,
                                    char *outBase, size_t outSize) {
  if (!sdOK) return false;
  if (gidx >= genreCount) return false;

  uiSdBusyBegin();
  File f = SD.open("/PATTERNS/INDEX.TXT");
  if (!f) {
    f = SD.open("/SYSTEM/INDEX.TXT");
    if (!f) { uiSdBusyEnd(); return false; }  // 둘 다 없으면 실패
  }

  char buf[INDEX_LINE_SIZE];
  if (!skipPatternIndexHeader(f, buf)) {
    f.close();
    uiSdBusyEnd();
    return false;
  }

  uint8_t countInGenre = 0;
  char *tok_file, *tok_gen;
  while (nextPatternIndexRow(f, buf, tok_file, tok_gen)) {
    // 장르 코드 비교 (예: "DRM")
    if (strncmp(tok_gen, genres[gidx].gen, GEN_LEN - 1) != 0) continue;

    if (countInGenre == nth) {
      // Only the matching row needs filename whitespace removal.
      while (*tok_file == ' ' || *tok_file == '\t') tok_file++;
      stripFileExtension(tok_file);               // ".ADP" 제거
      copyTrimmed(outBase, outSize, tok_file);    // 결과 복사
      f.close();
      uiSdBusyEnd();
      return true;
    }
    countInGenre++;
  }

  f.close();
  uiSdBusyEnd();
  return false;
}

// -----------------------------------------------------------------------------
// Pattern base-name cache for INDEX.TXT lookups
//
// Purpose:
// - Avoid repeated SD.open() + linear scan of INDEX.TXT for the same (gidx,nth)
//   during UI refresh and PLAY/PAUSE transitions.
//
// Notes:
// - Behavior is unchanged: this is a read-through cache around
//   getPatternFileBaseByGenreIndex().
// - Keep cache tiny (2 entries) because UI commonly needs (nth) and (nth+1).
// -----------------------------------------------------------------------------
struct PatternBaseCacheEntry {
  bool valid;
  uint8_t gidx;
  uint8_t nth;
  uint32_t stamp;
  char base[FILEBASE_LEN];
};

static PatternBaseCacheEntry s_patBaseCache[2];
static uint32_t s_patBaseCacheStamp = 1;

void invalidatePatternBaseCache() {
  s_patBaseCache[0].valid = false;
  s_patBaseCache[1].valid = false;
}

static int findPatternBaseCacheHit(uint8_t gidx, uint8_t nth) {
  for (int i = 0; i < 2; ++i) {
    if (s_patBaseCache[i].valid &&
        s_patBaseCache[i].gidx == gidx &&
        s_patBaseCache[i].nth == nth) {
      return i;
    }
  }
  return -1;
}

static int selectPatternBaseCacheVictim() {
  if (!s_patBaseCache[0].valid) return 0;
  if (!s_patBaseCache[1].valid) return 1;
  return (s_patBaseCache[0].stamp <= s_patBaseCache[1].stamp) ? 0 : 1;
}

bool getPatternFileBaseByGenreIndex_cached(uint8_t gidx, uint8_t nth,
                                           char *outBase, size_t outSize) {
  if (!outBase || outSize == 0) return false;

  int hit = findPatternBaseCacheHit(gidx, nth);
  if (hit >= 0) {
    s_patBaseCache[hit].stamp = s_patBaseCacheStamp++;
    copyTrimmed(outBase, outSize, s_patBaseCache[hit].base);
    return true;
  }

  char tmp[FILEBASE_LEN];
  if (!getPatternFileBaseByGenreIndex(gidx, nth, tmp, sizeof(tmp))) {
    return false;
  }

  int victim = selectPatternBaseCacheVictim();
  s_patBaseCache[victim].valid = true;
  s_patBaseCache[victim].gidx = gidx;
  s_patBaseCache[victim].nth  = nth;
  s_patBaseCache[victim].stamp = s_patBaseCacheStamp++;
  copyTrimmed(s_patBaseCache[victim].base, sizeof(s_patBaseCache[victim].base), tmp);

  copyTrimmed(outBase, outSize, tmp);
  return true;
}

void loadSongsFromFolder(const char *path, SongInfo *arr, uint8_t &count) {
  count = 0;
  songListFullActive = false;
  if(!sdOK) return;

  File dir = SD.open(path);
  if(!dir || !dir.isDirectory()) {
    dir.close();
    return;
  }

  File entry;
  while( (entry = dir.openNextFile()) ) {
    if(entry.isDirectory()) {
      entry.close();
      continue;
    }
    const char *name = entry.name();
    const char *dot = strrchr(name, '.');
    if(dot) {
      bool isMid = (strcasecmp(dot, ".MID") == 0);
      bool isAds = (strcasecmp(dot, ".ADS") == 0);
      if(isMid || isAds) {
        if(count < MAX_SONGS) {
          char tmp[FILEBASE_LEN];
          strncpy(tmp, name, FILEBASE_LEN-1);
          tmp[FILEBASE_LEN-1] = '\0';
          stripFileExtension(tmp);
          copyTrimmed(arr[count].base, FILEBASE_LEN, tmp);
          arr[count].isAds    = isAds;
          arr[count].typeChar = isAds ? 'a' : 'm';
          count++;
        } else {
          // A supported file beyond capacity proves overflow. Further directory
          // reads cannot change the retained list; close and stop scanning.
          songListFullUntilMs = millis() + 2000;
          songListFullActive = true;
          entry.close();
          break;
        }
      }
    }
    entry.close();
  }
  dir.close();
}


bool buildCurrentPatternFilePath(char *outPath, size_t outSize) {
  uint8_t gidx = currentGenreIndex;
  uint8_t cnt = currentGenrePatternCount();
  if (cnt == 0) { patListCursor = 0; return false; }
  if (patListCursor < 0) patListCursor = 0;
  if (patListCursor >= (int16_t)cnt) patListCursor = cnt - 1;

  char base[FILEBASE_LEN];
  if (!getPatternFileBaseByGenreIndex_cached(gidx, (uint8_t)patListCursor,
                                      base, sizeof(base))) {
    return false;
  }

  arduleFormat(outPath, outSize, "/PATTERNS/%s.ADP", base);
  return true;
}


bool buildCurrentSongFilePath(char *outPath, size_t outSize) {
  SongInfo *arr   = songList;
  uint8_t   count = songCount;
  if (count == 0) {
    currentSongIsADS = false;
    songsFileCursor = 0;
    return false;
  }
  if (songsFileCursor < 0) songsFileCursor = 0;
  if (songsFileCursor >= (int16_t)count) songsFileCursor = count - 1;

  const char *subdir = (songsRootCursor == 0) ? "/SONGS/DRUM/" : "/SONGS/MULTI/";
  arduleFormat(outPath, outSize, "%s%s.%s", subdir, arr[songsFileCursor].base,
           arr[songsFileCursor].isAds ? "ADS" : "MID");
  currentSongIsADS = arr[songsFileCursor].isAds;
  return true;
}


int readFileByte(File &f) {
  if (!f) return -1;
  return f.read();
}


// Track-bounded reads: distinguish malformed/truncated data from valid zero.
static int readMidiTrackByte(File &f, uint32_t &remaining) {
  if (!remaining) return -1;
  int b = readFileByte(f);
  if (b >= 0) --remaining;
  return b;
}

bool readMidiDelta(File &f, uint32_t &remaining, uint32_t &value) {
  value = 0;
  for (uint8_t i = 0; i < 4; ++i) {
    int b = readMidiTrackByte(f, remaining);
    if (b < 0) return false;
    value = (value << 7) | (b & 0x7F);
    if (!(b & 0x80)) return true;
  }
  return false; // SMF VLQ is at most four bytes.
}

bool readMidiEvent(File &f, uint32_t &remaining, uint8_t &running,
                   MidiSongEvent &ev) {
  int b = readMidiTrackByte(f, remaining);
  if (b < 0) return false;
  ev.d1 = ev.d2 = 0;
  ev.tempo = 0;

  if (b & 0x80) {
    ev.status = (uint8_t)b;
    if (b >= 0xF0) {
      running = 0;
      uint32_t len;
      if (b == 0xFF) {
        int type = readMidiTrackByte(f, remaining);
        if (type < 0) return false;
        ev.d1 = (uint8_t)type;
      } else if (b != 0xF0 && b != 0xF7) {
        return false;
      }
      if (!readMidiDelta(f, remaining, len) || len > remaining) return false;
      if (b == 0xFF && ev.d1 == 0x2F) return len == 0;
      if (b == 0xFF && ev.d1 == 0x51) {
        if (len != 3) return false;
        for (uint8_t i = 0; i < 3; ++i) {
          int v = readMidiTrackByte(f, remaining);
          if (v < 0) return false;
          ev.tempo = (ev.tempo << 8) | (uint8_t)v;
        }
        return ev.tempo != 0;
      }
      if (len && !f.seek(f.position() + len)) return false;
      remaining -= len;
      return true;
    }
    running = ev.status;
    b = readMidiTrackByte(f, remaining);
  } else {
    ev.status = running;
  }

  if (ev.status < 0x80 || ev.status >= 0xF0 || b < 0 || b >= 0x80) return false;
  ev.d1 = (uint8_t)b;
  uint8_t type = ev.status & 0xF0;
  if (type != 0xC0 && type != 0xD0) {
    b = readMidiTrackByte(f, remaining);
    if (b < 0 || b >= 0x80) return false;
    ev.d2 = (uint8_t)b;
  }
  return true;
}
// ---- MIDI/ADS tempo sniff helpers (for SONG UI preview) ----
static bool sniffAdsBpm(File &f, uint16_t &bpmOut) {
  char magic[4];
  for (uint8_t i = 0; i < 4; i++) {
    int c = readFileByte(f);
    if (c < 0) return false;
    magic[i] = (char)c;
  }
  if (strncmp(magic, "ADS0", 4) != 0) return false;

  // ADS v0.1 header (LE): u16 BPM, u16 PPQ, u8 channel, u32 eventCount
  int lo = readFileByte(f);
  int hi = readFileByte(f);
  if (lo < 0 || hi < 0) return false;
  bpmOut = (uint16_t)((uint16_t)lo | ((uint16_t)hi << 8));
  return true;
}

// Shared four-byte chunk identifier reader for preview and playback.
static __attribute__((noinline)) bool readChunkTag(File &f, const char *expected) {
  char tag[4];
  return f.read((uint8_t*)tag, 4) == 4 && memcmp(tag, expected, 4) == 0;
}

// Shared SMF header reader. Leave the file at the first track.
static __attribute__((noinline)) bool readMidiHeader(File &f, uint16_t &format,
                                                    uint16_t &ntrks, uint16_t &div) {
  uint8_t h[10];
  if (!readChunkTag(f, "MThd") || f.read(h, sizeof(h)) != sizeof(h)) return false;
  uint32_t len = ((uint32_t)h[0] << 24) | ((uint32_t)h[1] << 16) |
                 ((uint32_t)h[2] << 8) | h[3];
  if (len < 6) return false;
  format = ((uint16_t)h[4] << 8) | h[5];
  ntrks = ((uint16_t)h[6] << 8) | h[7];
  div = ((uint16_t)h[8] << 8) | h[9];
  uint32_t extra = len - 6;
  if (f.position() > f.size() || extra > f.size() - f.position()) return false;
  return !extra || f.seek(f.position() + extra);
}

// The player streams one track only; never silently play part of a Type 1 file.
static bool supportedMidiHeader(uint16_t format, uint16_t ntrks, uint16_t div) {
  songMidiUnsupported = (format != 0);
  return !songMidiUnsupported && ntrks == 1 && div != 0 && !(div & 0x8000);
}

static __attribute__((noinline)) bool readMidiTrackHeader(File &f, uint32_t &len) {
  uint8_t h[4];
  if (!readChunkTag(f, "MTrk") || f.read(h, sizeof(h)) != sizeof(h)) return false;
  len = ((uint32_t)h[0] << 24) | ((uint32_t)h[1] << 16) |
        ((uint32_t)h[2] << 8) | h[3];
  return len > 0 && f.position() <= f.size() && len <= f.size() - f.position();
}

// Some merged Type 0 tracks contain intermediate EOT events. Permit a
// continuation only if the declared MTrk ends with a canonical FF 2F 00.
// Check once before scheduling playback; restore the exact stream position.
// This is a bounded tail-signature compatibility check, not a full pre-scan.
static bool inspectMidiTrackTail(File &f, uint32_t remaining, bool &hasFinalEot) {
  hasFinalEot = false;
  if (remaining < 3) return true;
  uint32_t pos = f.position();
  if (!f.seek(pos + remaining - 3UL)) return false;
  uint8_t tail[3];
  bool readOk = f.read(tail, sizeof(tail)) == sizeof(tail);
  if (!f.seek(pos) || !readOk) return false;
  hasFinalEot = tail[0] == 0xFF && tail[1] == 0x2F && tail[2] == 0;
  return true;
}

static bool sniffMidBpm(File &f, uint16_t &bpmOut) {
  // Parse events, not raw byte signatures (which may occur inside meta/SysEx).
  uint16_t format, ntrks, div;
  if (!readMidiHeader(f, format, ntrks, div) ||
      !supportedMidiHeader(format, ntrks, div)) return false;
  uint32_t remaining;
  if (!readMidiTrackHeader(f, remaining)) return false;
  uint8_t running = 0;
  MidiSongEvent ev;
  uint32_t delta;
  while (readMidiDelta(f, remaining, delta) &&
         readMidiEvent(f, remaining, running, ev)) {
    if (ev.tempo) {
      uint32_t bpm = (60000000UL + ev.tempo / 2) / ev.tempo;
      bpmOut = (uint16_t)(bpm > 300 ? 300 : bpm);
      return true;
    }
    if (ev.status == 0xFF && ev.d1 == 0x2F) {
      bool hasFinalEot = false;
      if (!inspectMidiTrackTail(f, remaining, hasFinalEot)) return false;
      if (remaining && hasFinalEot) continue;
      bpmOut = 120; // SMF default tempo if no Set Tempo event exists.
      return true;
    }
  }
  return false;
}

bool readSongBpmFromPath(const char *path, bool isAds, uint16_t &bpmOut) {
  if (!sdOK) return false;
  File f = SD.open(path);
  if (!f) return false;

  bool ok = false;
  if (isAds) ok = sniffAdsBpm(f, bpmOut);
  else       ok = sniffMidBpm(f, bpmOut);

  f.close();
  return ok;
}



bool readAdpHeaderAndPayload(File &f, ADPHeader &hdr, uint16_t &payloadLen) {
  payloadLen = 0;
  patternLoadError = PAT_LOAD_FORMAT;

  uint8_t h[20];
  int n = f.read(h, 20);
  if (n != 20) return false;

  hdr.magic[0]  = h[0];
  hdr.magic[1]  = h[1];
  hdr.magic[2]  = h[2];
  hdr.magic[3]  = h[3];
  hdr.version   = h[4];
  hdr.gridCode  = h[5];
  hdr.length    = h[6];
  hdr.slots     = h[7];
  hdr.ppqn      = (uint16_t)h[8] | ((uint16_t)h[9] << 8);
  hdr.reserved  = h[10];
  hdr.tempo     = (uint16_t)h[11] | ((uint16_t)h[12] << 8);
  hdr.instrumentSetId = h[13];
  // ADP v2.2 specifies CRC of the SOURCE ADT, not this binary payload.
  hdr.adtCrc16     = (uint16_t)h[14] | ((uint16_t)h[15] << 8);
  hdr.payloadBytes =
      (uint32_t)h[16] |
      ((uint32_t)h[17] << 8) |
      ((uint32_t)h[18] << 16) |
      ((uint32_t)h[19] << 24);

  if (hdr.magic[0] != 'A' || hdr.magic[1] != 'D' ||
      hdr.magic[2] != 'P' || hdr.magic[3] != '2') {
    return false;
  }
  if (hdr.version != 22 || hdr.gridCode > 2) return false;
  if (hdr.length == 0 || hdr.length > 48) return false;
  if (hdr.slots == 0 || hdr.slots > 12)   return false;
  // Every step needs at least its count byte. The header's declared payload
  // must match the actual file, not a silently truncated buffer read.
  uint32_t fileSize = f.size();
  if (fileSize < 20UL || hdr.payloadBytes < hdr.length || hdr.payloadBytes != fileSize - 20UL)
    return false;
  if (hdr.payloadBytes > sizeof(adpPayload)) {
    patternLoadError = PAT_LOAD_PAYLOAD;
    return false;
  }
  payloadLen = (uint16_t)hdr.payloadBytes;
  if (f.read(adpPayload, payloadLen) != (int)payloadLen) return false;
  patternLoadError = PAT_LOAD_OK;
  return true;
}


bool loadCurrentPatternIntoMemory() {
  resetPatternBuffer(PAT_LOAD_OK);

  if (!sdOK) return resetPatternBuffer(PAT_LOAD_FILE);

  File f = SD.open(currentFilePath);
  if (!f) return resetPatternBuffer(PAT_LOAD_FILE);

  ADPHeader hdr;
  uint16_t payloadLen = 0;
  bool ok = readAdpHeaderAndPayload(f, hdr, payloadLen);
  f.close();
  if (!ok) return resetPatternBuffer(patternLoadError);

  uint8_t lengthSteps = hdr.length;
  uint8_t slotsUsed   = hdr.slots;

  uint32_t twoBarTicks = (uint32_t)PATTERN_PPQ * 4UL * 2UL;
  if (twoBarTicks > 65535UL) twoBarTicks = 65535UL;
  uint32_t stepTicks = twoBarTicks / (uint32_t)lengthSteps;
  if (stepTicks == 0) stepTicks = 1;

  uint16_t pos = 0;
  // Decode exactly the declared step count, with every packed hit in bounds.
  for (uint8_t step = 0; step < lengthSteps; step++) {
    if (pos >= payloadLen) return resetPatternBuffer(PAT_LOAD_FORMAT);
    uint8_t count = adpPayload[pos++];
    if (count > payloadLen - pos) return resetPatternBuffer(PAT_LOAD_FORMAT);
    uint16_t baseTick = (uint16_t)((uint32_t)step * stepTicks);

    for (uint8_t i = 0; i < count; i++) {
      uint8_t hit = adpPayload[pos++];
      uint8_t slot = (hit >> 2) & 0x0F;
      uint8_t acc = hit & 0x03;
      if (slot >= slotsUsed) return resetPatternBuffer(PAT_LOAD_FORMAT);
      if (acc == 0) continue;  // rest does not consume the event buffer
      if (patEventCount >= PAT_MAX_EVENTS)
        return resetPatternBuffer(PAT_LOAD_EVENTS);

      PatternEvent &ev = patEvents[patEventCount++];
      ev.tick = baseTick;
      ev.status = 0x99;
      ev.d1 = ADP_SLOT_NOTE[slot];
      ev.d2 = (acc >= 3 ? 112 : (acc == 2 ? 96 : 64));
    }
  }
  if (pos != payloadLen) return resetPatternBuffer(PAT_LOAD_FORMAT);
  if (patEventCount == 0) return resetPatternBuffer(PAT_LOAD_EMPTY);
  patLoopLenTicks = (uint16_t)twoBarTicks;

  usPerQuarter = 60000000UL / (uint32_t)patternBpm;
  if (usPerQuarter == 0) usPerQuarter = 1;
  usPerTick    = usPerQuarter / (uint32_t)PATTERN_PPQ;
  if (usPerTick == 0) usPerTick = 1;

//  patLoopStartUs = micros();
//  patEventIndex  = 0;

  patLoaded      = true;
  return true;
}


bool openCurrentMidiSongFile() {
  midiTrackHasFinalEot = false;
  if (songBpm < 20 || songBpm > 300) return false;
  if (playFileOpen) {
    playFile.close();
    playFileOpen = false;
  }

  playFile = SD.open(currentFilePath);
  if (!playFile) return false;

  uint16_t format, ntrks, div;
  if (!readMidiHeader(playFile, format, ntrks, div)) {
    playFile.close();
    return false;
  }

  if (!supportedMidiHeader(format, ntrks, div)) {
    playFile.close();
    return false;
  }
  uint32_t trackLen;
  if (!readMidiTrackHeader(playFile, trackLen)) {
    playFile.close();
    return false;
  }

  if (!inspectMidiTrackTail(playFile, trackLen, midiTrackHasFinalEot)) {
    playFile.close();
    return false;
  }
  songPPQ = div;
  midiTrackRemaining = trackLen;
  songNativeQuarterUs = 500000UL; // SMF default before tempo events
  usPerQuarter = scaleBpm32(songNativeQuarterUs, songReferenceBpm, (uint16_t)songBpm);
  if (usPerQuarter == 0) usPerQuarter = 1;
  usPerTick = usPerQuarter / (uint32_t)songPPQ;
  if (usPerTick == 0) usPerTick = 1;

  uint32_t nowUs = micros();
  nextEventUs   = nowUs;
  haveNextEvent = false;
  endOfTrack    = false;
  runningStatus = 0;

  playFileOpen = true;
  return true;
}
