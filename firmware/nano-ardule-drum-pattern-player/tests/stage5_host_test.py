"""R01/R04/S05: real loaders, selection/state transitions, ADP validation.

Requires Python 3 and g++. No actual SD card, Arduino core, or LCD is needed.
Use --ubsan to enable undefined-behavior checks on supported hosts.
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

d = Path(__file__).resolve().parents[1]
m = (d / "nano-ardule-drum-pattern-player.ino").read_text(encoding="utf-8")
s = (d / "ArduleStorage.ino").read_text(encoding="utf-8")
e = (d / "ArduleEngine.ino").read_text(encoding="utf-8")
i = (d / "ArduleInternal.ino").read_text(encoding="utf-8")
u = (d / "ArduleUI.ino").read_text(encoding="utf-8")
packed = (d / "emergency_payload.h").read_text(encoding="utf-8")
def section(source, start, end):
    a = source.index(start)
    return source[a:source.index(end, a)]

prefix = r'''
#include <cstdint>
#include <cstring>
#include <cassert>
#include <vector>
#include <string>
#include <map>
#include <iostream>
#include <algorithm>
#include <strings.h>
#include "ArduleCompact.h"

struct File {
 std::vector<uint8_t> bytes;
 std::vector<File> entries;
 std::string filename;
 uint32_t pos=0;
 size_t entryIndex=0;
 bool opened=false, directory=false;
 int shortReadAt=-1;
 File()=default;
 File(std::vector<uint8_t> v):bytes(v),opened(true){}
 explicit operator bool() const{return opened;}
 int read(uint8_t *p,size_t n) {
  size_t k=0; while(k<n && opened && pos<bytes.size() &&
                    (shortReadAt<0 || pos<uint32_t(shortReadAt))) p[k++]=bytes[pos++];
  return (int)k;
 }
 uint32_t size()const{return (uint32_t)bytes.size();}
 bool isDirectory()const{return directory;}
 const char *name()const{return filename.c_str();}
 File openNextFile(){return entryIndex<entries.size()?entries[entryIndex++]:File();}
 void close(){opened=false;}
};
struct FakeSD {
 std::map<std::string,File> files;
 int opens=0;
 File open(const char *path){++opens;auto it=files.find(path);return it==files.end()?File():it->second;}
} SD;
#define PROGMEM
'''
packed = packed.replace("#pragma once", "").replace("#include <Arduino.h>", "")
prefix += packed
prefix += r'''
// Real built-in bytes, plus an explicitly synthetic dense first record.
bool denseInternal=false;
uint16_t pgm_read_word(const uint16_t *p){return *p;}
uint8_t pgm_read_byte(const uint8_t *p){
 if(denseInternal && p>=emergencyPayload && p<emergencyPayload+147){
  size_t index=p-emergencyPayload;
  if(index==0)return 48;
  if(index==1)return 0xff;
  if(index==2)return 0x0f;
  return 0xaa;
 }
 return *p;
}
enum PlaySource{PLAY_SRC_NONE,PLAY_SRC_PATTERN,PLAY_SRC_SONG};
enum PlayState{PLAYSTATE_IDLE,PLAYSTATE_PLAYING,PLAYSTATE_PAUSED};
enum UiMode{UIMODE_MAIN,UIMODE_PAT_GEN,UIMODE_PAT_LIST,UIMODE_PAT_SINGLE,
 UIMODE_SONGS_ROOT,UIMODE_SONGS_FILELIST,UIMODE_SONG_PLAY};
PlaySource playSource=PLAY_SRC_NONE;
PlayState playState=PLAYSTATE_IDLE;
UiMode uiMode=UIMODE_PAT_LIST;
const uint16_t PATTERN_PPQ=480;
bool sdOK=true,internalBrowserActive=false,internalModePlaying=false,
 previewAllMode=false,patFirstTick=true,playFileOpen=false,currentSongIsADS=false;
uint8_t internalCursor=0,previewLoopCount=0;
uint32_t usPerQuarter=500000,usPerTick=1041,currentMs=0,songListFullUntilMs=0;
bool songListFullActive=false;
int16_t patternBpm=120,songsRootCursor=0,songsFileCursor=0;
char currentFilePath[32]={};
const uint8_t FILEBASE_LEN=9,MAX_GENRES=16,GEN_LEN=4;
struct GenreInfo{char gen[GEN_LEN];uint8_t count;};
GenreInfo genres[MAX_GENRES]={};
uint8_t genreCount=0,genreOrder[MAX_GENRES]={};
uint8_t songCount=0;
bool patternsFreshEntry=false,pendingIndexPrewarm=false;
uint8_t lastGenreForList=255;
int stops=0,panics=0,refreshes=0,notes=0,previewReads=0;
uint32_t millis(){return currentMs;}
void stopAllPlaybackAndReset(bool idle){
 ++stops;++panics;playSource=PLAY_SRC_NONE;playState=idle?PLAYSTATE_IDLE:PLAYSTATE_PAUSED;playFileOpen=false;
}
void startBeatEngine(){playState=PLAYSTATE_PLAYING;}
using __FlashStringHelper = char;
#define F(s) s
std::string lcd1,lcd2;
void lcdPrintLines(const char *a,const char *b){lcd1=a;lcd2=b;++refreshes;}
void showPatternListScreen(){++refreshes;}
void showPatternGenreScreen(){++refreshes;}
void showMainMenuScreen(){++refreshes;}
void showSongsRootScreen(){++refreshes;}
void showSongsFileListScreen(){++refreshes;}
void showSongPlayScreen(){++refreshes;}
void updateSongPreviewBpm(){++previewReads;}
void indicateButtonFeedback(){}
void prewarmPatternIndexOnce(){}
void cycleGenreSortModeAndKeepSelection(){}
'''
globals_ = section(m, "const uint16_t PAT_MAX_EVENTS = ", "// 2마디 기준 비트 엔진")
globals_ += section(m, "struct ADPHeader {", "// ===== INTERNAL MODE")
helpers = section(m, "uint16_t selectedPatternCount() {", "//////////////////// 공통 유틸")
# Use the actual path builders and folder scanner. Only INDEX.TXT name lookup
# is mocked here; the test controls whether the indexed pattern is missing.
helpers += r'''
bool indexLookupOK=true;
bool getPatternFileBaseByGenreIndex_cached(uint8_t gidx,uint8_t nth,char *out,size_t n){
 if(!indexLookupOK || gidx>=genreCount || nth>=genres[gidx].count)return false;
 std::string base="P"+std::to_string(nth);
 if(base.size()+1>n)return false;
 memcpy(out,base.c_str(),base.size()+1);return true;
}
'''
helpers += section(s, "void copyTrimmed(", "void loadPatternIndexFile()")
helpers += section(s, "void stripFileExtension(", "void copyTrimmed(")
helpers += section(s, "void loadSongsFromFolder(", "int readFileByte(")
loaders = section(s, "bool readAdpHeaderAndPayload(", "bool openCurrentMidiSongFile() {")
loaders += section(e, "void beginLoadedPatternPlayback() {", "//////////////////// Beat / BPM")
loaders += section(i, "bool loadInternalPatternIntoMemory(", "void startInternalPatternPlayback(")
loaders += i[i.index("void startInternalPatternPlayback("):]
# Test the exact firmware's error-rendering switch (normal LCD rendering is
# unrelated to load state and depends on the real Arduino LCD library).
errors = section(u, "void showPatternPlayScreen() {", "  char l1[17];").rstrip()
errors += "\n  lcdPrintLines(\"READY\",\"OK\");\n}\n"
engine = section(e, "void startSinglePatternPlayback() {", "void startSongPlayback() {")
# Exercise actual list case blocks, excluding unrelated modes.
loop_source = m[m.index("void loop() {"):]
cases = section(loop_source, "    case UIMODE_PAT_GEN:", "    case UIMODE_PAT_SINGLE:")
cases += section(loop_source, "    case UIMODE_SONGS_FILELIST:", "    case UIMODE_INTERNAL:")
ui = r'''
void stepUI(int16_t delta=0,bool encClick=false,bool playClick=false,bool stopClick=false,
            bool bpmUpClick=false,bool bpmDnClick=false,bool metroClick=false){
 switch(uiMode){
''' + cases + r'''
 default:break;
 }
}
'''

tests = r'''
std::vector<uint8_t> adp(std::vector<uint8_t> payload,uint8_t steps=1,uint8_t slots=12,
                         uint8_t version=22,uint8_t grid=0,uint16_t crc=0x1234){
 uint32_t n=payload.size();
 std::vector<uint8_t> v={'A','D','P','2',version,grid,steps,slots,0xe0,1,0,0,0,0,
      uint8_t(crc),uint8_t(crc>>8),uint8_t(n),uint8_t(n>>8),uint8_t(n>>16),uint8_t(n>>24)};
 v.insert(v.end(),payload.begin(),payload.end());return v;
}
std::vector<uint8_t> hits(size_t n,size_t rests=0,uint8_t steps=48){
 std::vector<uint8_t> p;
 for(uint8_t k=0;k<steps;k++){
  size_t added=std::min(n,size_t(12));
  size_t zeros=std::min(rests,size_t(12)-added);
  p.push_back(uint8_t(added+zeros));
  for(size_t j=0;j<added;j++)p.push_back(uint8_t((j<<2)|2));
  for(size_t j=added;j<added+zeros;j++)p.push_back(uint8_t(j<<2));
  n-=added;rests-=zeros;
 }
 assert(!n&&!rests);return p;
}
void setupPattern(std::vector<uint8_t> bytes){
 SD.files["/PATTERNS/P0.ADP"]=File(bytes);
 strcpy(currentFilePath,"/PATTERNS/P0.ADP");
}
void invalid(std::vector<uint8_t> bytes,PatternLoadError expected){
 setupPattern(bytes);
 // Start with stale loaded data to prove failure sanitizes the buffer state.
 patLoaded=true;patEventCount=2;patEventIndex=1;patLoopLenTicks=3840;
 assert(!loadCurrentPatternIntoMemory());
 assert(patternLoadError==expected&&!patLoaded&&!patEventCount&&!patEventIndex&&!patLoopLenTicks);
}
File directory(std::vector<std::string> names){
 File folder;folder.opened=true;folder.directory=true;
 for(auto &name:names){File f;f.opened=true;f.filename=name;folder.entries.push_back(f);}
 return folder;
}
int main(){
 // Empty navigation keeps cursor zero and never enters nonexistent selections.
 uiMode=UIMODE_PAT_GEN;genreCount=0;patGenreCursor=0;
 for(int k=0;k<100;k++)stepUI(1,true);
 assert(uiMode==UIMODE_PAT_GEN&&patGenreCursor==0);
 stepUI(0,false,false,true);assert(uiMode==UIMODE_MAIN);
 uiMode=UIMODE_PAT_LIST;currentGenreIndex=255;genreCount=1;
 for(int k=0;k<100;k++)stepUI(1,true,true);
 assert(uiMode==UIMODE_PAT_LIST&&patListCursor==0&&playState==PLAYSTATE_IDLE);
 char path[32]={};assert(!buildCurrentPatternFilePath(path,sizeof(path))&&patListCursor==0);
 currentGenreIndex=0;genres[0].count=0;
 stepUI(-1,true,true);assert(uiMode==UIMODE_PAT_LIST&&patListCursor==0);
 genres[0].count=1;stepUI(0,true);assert(uiMode==UIMODE_PAT_SINGLE&&playState==PLAYSTATE_IDLE);
 uiMode=UIMODE_SONGS_FILELIST;songCount=0;songsFileCursor=0;
 for(int k=0;k<100;k++)stepUI(1,true);
 stepUI(-1,true);assert(uiMode==UIMODE_SONGS_FILELIST&&songsFileCursor==0&&!previewReads);
 currentSongIsADS=true;songsFileCursor=100;
 assert(!buildCurrentSongFilePath(path,sizeof(path))&&!currentSongIsADS&&songsFileCursor==0);
 stepUI(0,false,false,true);assert(uiMode==UIMODE_SONGS_ROOT);
 // Reuse the same real song array: DRUM has a file, MULTI is empty, then populated.
 SD.files["/SONGS/DRUM"]=directory({"DRUM.MID","ignore.txt"});
 SD.files["/SONGS/MULTI"]=directory({});
 loadSongsFromFolder("/SONGS/DRUM",songList,songCount);
 assert(songCount==1&&!songList[0].isAds);
 songsRootCursor=0;assert(buildCurrentSongFilePath(path,sizeof(path))&&std::string(path)=="/SONGS/DRUM/DRUM.MID");
 loadSongsFromFolder("/SONGS/MULTI",songList,songCount);songsRootCursor=1;
 assert(songCount==0&&!buildCurrentSongFilePath(path,sizeof(path)));
 SD.files["/SONGS/MULTI"]=directory({"NEW.ADS"});
 loadSongsFromFolder("/SONGS/MULTI",songList,songCount);
 assert(songCount==1&&buildCurrentSongFilePath(path,sizeof(path))&&currentSongIsADS&&std::string(path)=="/SONGS/MULTI/NEW.ADS");
 loadSongsFromFolder("/nonexistent",songList,songCount);assert(songCount==0);
 std::vector<std::string> many(49,"X.MID");
 SD.files["/SONGS/DRUM"]=directory(many);
 loadSongsFromFolder("/SONGS/DRUM",songList,songCount);assert(songCount==MAX_SONGS&&songListFullActive);
 loadSongsFromFolder("/nonexistent",songList,songCount);assert(!songCount&&!songListFullActive);
 // Valid ADP: preserve 2-bar timing, accent mapping, slot order and rest policy.
 setupPattern(adp({3,1,6,11,1,0},2));
 assert(loadCurrentPatternIntoMemory()&&patEventCount==3&&patLoopLenTicks==3840);
 assert(patEvents[0].d1==36&&patEvents[0].d2==64&&patEvents[1].d1==38&&patEvents[1].d2==96&&patEvents[2].d1==42&&patEvents[2].d2==112);
 // The source ADT CRC is provenance, not equal to a payload checksum.
 for(uint16_t crc:{uint16_t(0),uint16_t(0x1234),uint16_t(0xffff)}){
  setupPattern(adp({1,2},1,12,22,0,crc));assert(loadCurrentPatternIntoMemory());
 }
 for(uint8_t grid=0;grid<=2;grid++){setupPattern(adp({1,2},1,12,22,grid));assert(loadCurrentPatternIntoMemory());}
 // Capacity: 127 and 128 sound events pass, 129 fails atomically; encoded rests don't count.
 for(size_t count:{size_t(127),size_t(128)}){
  setupPattern(adp(hits(count,20),48));assert(loadCurrentPatternIntoMemory()&&patEventCount==count);
 }
 invalid(adp(hits(129),48),PAT_LOAD_EVENTS);
 showPatternPlayScreen();assert(lcd2=="EVENT LIMIT 128");
 invalid(adp(hits(1,520),48),PAT_LOAD_PAYLOAD);
 assert(!patLoaded);showPatternPlayScreen();assert(lcd2=="PAYLOAD LIMIT");
 // Header, size, short read, truncated step and hit records, extra bytes, invalid slot.
 invalid({},PAT_LOAD_FORMAT);
 auto v=adp({1,2});v[0]='X';invalid(v,PAT_LOAD_FORMAT);
 invalid(adp({1,2},1,12,23),PAT_LOAD_FORMAT);
 invalid(adp({1,2},1,12,22,3),PAT_LOAD_FORMAT);
 invalid(adp({1,2},0),PAT_LOAD_FORMAT);invalid(adp({1,2},49),PAT_LOAD_FORMAT);
 invalid(adp({1,2},1,0),PAT_LOAD_FORMAT);invalid(adp({1,2},1,13),PAT_LOAD_FORMAT);
 v=adp({1,2});v[16]=3;invalid(v,PAT_LOAD_FORMAT); // declared too long
 v=adp({1,2});v[16]=1;invalid(v,PAT_LOAD_FORMAT); // declared too short
 v=adp({1,2});v.push_back(0);invalid(v,PAT_LOAD_FORMAT); // trailing bytes
 invalid(adp({2,2}),PAT_LOAD_FORMAT); // incomplete hit
 invalid(adp({1,2},2),PAT_LOAD_FORMAT); // missing second step
 invalid(adp({1,2,0},1),PAT_LOAD_FORMAT); // bytes after declared step count
 invalid(adp({1,50},1,12),PAT_LOAD_FORMAT); // invalid slot
 invalid(adp({0}),PAT_LOAD_EMPTY);
 invalid(adp({1,0}),PAT_LOAD_EMPTY);
 setupPattern(adp({1,2}));SD.files[currentFilePath].shortReadAt=21;
 assert(!loadCurrentPatternIntoMemory()&&patternLoadError==PAT_LOAD_FORMAT&&!patLoaded);
 // ALL: valid first pattern, failed next pattern stops instead of stuck PLAYING.
 currentGenreIndex=0;genreCount=1;genres[0].count=2;patListCursor=0;
 sdOK=true;indexLookupOK=true;uiMode=UIMODE_PAT_LIST;internalBrowserActive=false;
 setupPattern(adp({1,2}));
 SD.files["/PATTERNS/P1.ADP"]=File(adp(hits(129),48));
 startAutoPatternPreview();
 assert(playState==PLAYSTATE_PLAYING&&previewAllMode&&uiMode==UIMODE_PAT_SINGLE);
 int before=stops;advanceAutoPatternPreview();
 assert(stops==before+1&&playState==PLAYSTATE_IDLE&&playSource==PLAY_SRC_NONE&&!previewAllMode&&!patLoaded&&patListCursor==1&&lcd2=="EVENT LIMIT 128");
 // Fix the bad file and retry as single. Failure of lookup or open is visible.
 SD.files["/PATTERNS/P1.ADP"]=File(adp({1,6}));
 startSinglePatternPlayback();assert(playState==PLAYSTATE_PLAYING&&patLoaded&&patternLoadError==PAT_LOAD_OK);
 indexLookupOK=false;startSinglePatternPlayback();assert(playState==PLAYSTATE_IDLE&&!patLoaded&&patternLoadError==PAT_LOAD_FILE);
 indexLookupOK=true;SD.files.erase("/PATTERNS/P1.ADP");
 startSinglePatternPlayback();assert(!patLoaded&&patternLoadError==PAT_LOAD_FILE);
 // Normal ALL advances to the correct file and finishes at list.
 SD.files["/PATTERNS/P1.ADP"]=File(adp({1,6}));
 patListCursor=0;startAutoPatternPreview();advanceAutoPatternPreview();
 assert(previewAllMode&&patLoaded&&patEvents[0].d1==38&&patListCursor==1);
 advanceAutoPatternPreview();assert(!previewAllMode&&!patLoaded&&playState==PLAYSTATE_IDLE&&uiMode==UIMODE_PAT_LIST);
 // Real built-in payload: all 42 still decode successfully without SD.
 sdOK=false;internalBrowserActive=true;
 assert(selectedPatternCount()==EMERGENCY_PATTERN_COUNT);uint16_t maxEvents=0;
 for(uint8_t pid=0;pid<EMERGENCY_PATTERN_COUNT;pid++){
  assert(loadInternalPatternIntoMemory(pid));assert(patLoaded&&patLoopLenTicks==1920&&patEventCount>0&&patEventCount<=128);
  maxEvents=std::max(maxEvents,patEventCount);
 }
 denseInternal=true;assert(!loadInternalPatternIntoMemory(0)&&patternLoadError==PAT_LOAD_EVENTS&&!patLoaded&&!patEventCount);
 denseInternal=false;
 assert(!loadInternalPatternIntoMemory(EMERGENCY_PATTERN_COUNT)&&!patLoaded);
 startInternalPatternPlayback(0);assert(internalModePlaying&&playState==PLAYSTATE_PLAYING&&patLoaded);
 startInternalPatternPlayback(EMERGENCY_PATTERN_COUNT);
 assert(!internalModePlaying&&playState==PLAYSTATE_IDLE&&!patLoaded);
 std::cout<<"PASS: empty lists/shared SD folders; ADP header/payload checks and source ADT CRC policy; 127/128/129 events; ALL failure/recovery; "<<EMERGENCY_PATTERN_COUNT<<" internal patterns (max "<<maxEvents<<" events) and dense-record rejection.\n";
}
'''

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--ubsan", action="store_true")
args = parser.parse_args()
flags = ["-fsanitize=undefined", "-fno-sanitize-recover=undefined"] if args.ubsan else []
with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "stage5.cpp"
    p.write_text(prefix + globals_ + helpers + loaders + errors + engine + ui + tests, encoding="utf-8")
    exe = str(Path(td) / "stage5.exe")
    subprocess.run(["g++", "-std=c++11", "-Wall", "-Wextra", "-Wno-unused-function",
                    *flags, "-I", str(d), str(p), "-o", exe], check=True)
    subprocess.run([exe], check=True)
