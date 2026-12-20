"""F05/F06/S03: actual button classifier, shortcut and UI dispatch blocks.

Requires Python 3 and g++. LCD and device I/O are mocked, not a board build.
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

d = Path(__file__).resolve().parents[1]
m = (d / "nano-ardule-drum-pattern-player.ino").read_text(encoding="utf-8")
u = (d / "ArduleUI.ino").read_text(encoding="utf-8")
i = (d / "ArduleInput.ino").read_text(encoding="utf-8")
e = (d / "ArduleEngine.ino").read_text(encoding="utf-8")


def section(s, a, b):
    start = s.index(a)
    return s[start:s.index(b, start)]


def declaration(s, a):
    start = s.index(a)
    return s[start:s.index("};", start) + 2] + "\n"


prefix = r'''
#include <cstdint>
#include <cassert>
#include <cstring>
#include <string>
#include <iostream>
#include "ArduleCompact.h"
using __FlashStringHelper=char;
#define F(s) s
#define memcpy_P memcpy
'''
for name in ("UiMode", "SettingsUiMode", "PlayState", "PlaySource",
             "MainMenuItem", "MetroEditMode", "PatternLoadError"):
    # Skip the forward declaration of PatternLoadError.
    prefix += declaration(m, "enum " + name + " : uint8_t {")
prefix += declaration(m, "struct LongPressState {")
prefix += r'''
UiMode uiMode=UIMODE_MAIN,prevTopMode=UIMODE_MAIN,paramReturnMode=UIMODE_PAT_SINGLE;
SettingsUiMode settingsUiMode=SETTINGS_UI_MENU;
PlayState playState=PLAYSTATE_IDLE;
PlaySource playSource=PLAY_SRC_NONE;
MetroEditMode metroEditMode=METRO_EDIT_BPM;
PatternLoadError patternLoadError=PAT_LOAD_OK;
const uint16_t LONG_PRESS_MS=800;
const int LOW=0,HIGH=1,BTN_INTERNAL=5,BTN_METRO=14;
bool pins[16];
uint32_t currentMs=0;
uint32_t millis(){return currentMs;}
int digitalRead(int pin){return pins[pin]?HIGH:LOW;}
LongPressState lpMetro={},lpInternal={};
bool metroTestRunning=false,internalModePlaying=false,internalBrowserActive=false;
bool previewAllMode=false,patternsFreshEntry=false,pendingIndexPrewarm=false;
bool sdOK=true,sdRetryPrompt=false,playFileOpen=false;
bool metroRunning=false,metroAccentEnabled=true;
uint16_t metroBpm=120;
uint8_t metroBeatsPerCycle=4,metroBeatIndex=0,metroSigIndex=2,previewLoopCount=0;
uint32_t metroNextBeatMs=0;
const uint8_t METRO_SIGS[]={2,3,4,5,7},METRO_SIG_COUNT=5;
int16_t mainCursor=0,patGenreCursor=0,patListCursor=0,songsRootCursor=0,songsFileCursor=0;
int16_t patternBpm=120,songBpm=98;
uint8_t settingsCursor=0,settingsMetroFocus=0,paramFocus=0;
uint8_t internalCursor=0,lastGenreForList=255,currentGenreIndex=0;
const uint8_t FILEBASE_LEN=9,EMERGENCY_PATTERN_COUNT=2;
struct EmergencyIndexEntry{char code[9];};
EmergencyIndexEntry emergencyIndex[]={{"INTERNAL"},{"INTERN_2"}};
struct GenreInfo {char gen[4];uint8_t count;};
GenreInfo genres[]={{"RCK",3}};
uint8_t genreCount=1,genreOrder[]={0};
struct SongInfo{char base[9];};
SongInfo songList[]={{"ONESTOP"},{"OTHER"}};
uint8_t songCount=2;
bool songMidiUnsupported=false,songTimingError=false;
const uint8_t CHAR_PLAY=1,CHAR_INF=0;
std::string lcd1,lcd2;
uint8_t icon=0;
int stops=0,sorts=0,entries=0;
void lcdPrintLines(const char*a,const char*b){lcd1=a;lcd2=b;icon=' ';}
void lcdPrintListLines(const char*a,const char*b){lcdPrintLines(a,b);}
struct FakeLCD { void setCursor(int x,int y){assert(x==15&&y==0);}
                 void write(uint8_t c){icon=c;} } lcd;
void showPatternGenreScreen(){lcdPrintLines("GENRE","");}
void showPatternListScreen(){lcdPrintLines(internalBrowserActive?"INTERNAL LIST":"PATTERN LIST","");}
void showSongsRootScreen(){lcdPrintLines("SONGS ROOT","");}
void showSongsFileListScreen(){lcdPrintLines("SONGS FILES","");}
void showInternalModeScreen(){lcdPrintLines("INTERNAL LEGACY","");}
void showParamMenuScreen(){lcdPrintLines("PARAM","");}
void showSettingsMenuScreen(){lcdPrintLines("SETTINGS","");}
void showSettingsModuleScreen(){lcdPrintLines("MODULE","");}
void showSettingsMetronomeSoundScreen(){lcdPrintLines("METRO SOUND","");}
void indicateButtonFeedback(){}
void stopAllPlaybackAndReset(bool idle){
 assert(idle);++stops;playState=PLAYSTATE_IDLE;playSource=PLAY_SRC_NONE;playFileOpen=false;
}
void rebuildGenreOrder(){}
void prewarmPatternIndexOnce(){}
void cycleGenreSortModeAndKeepSelection(){++sorts;}
void clampListCursor(int16_t &v,uint16_t n){
 if(v<0||!n)v=0;else if(v>=n)v=n-1;
}
uint16_t selectedPatternCount(){return internalBrowserActive?EMERGENCY_PATTERN_COUNT:genres[0].count;}
void startAutoPatternPreview(){++entries;}
bool getPatternFileBaseByGenreIndex_cached(uint8_t g,uint8_t n,char*out,size_t size){
 assert(g==0&&n<genres[0].count);std::string name="PAT"+std::to_string(n);
 assert(name.size()<size);strcpy(out,name.c_str());return true;
}
'''
# Use actual main/player LCD renderers, metronome engine configuration/start/stop,
# shortcut-entry helpers, classifier, and the MAIN, METRO, genre and list cases.
body = section(u, "void showMainMenuScreen() {", "//////////////////// PATTERN GENRE / LIST")
body += section(u, "void showMetronomeScreen() {", "void updateMetronome()")
body += section(u, "void showPatternPlayScreen() {", "//////////////////// SONGS LIST")
body += section(e, "void recalcMetronomeInterval() {", "bool isMetronomeRunning()")
body += section(i, "bool checkLongPressState(", "//////////////////// 인코더 ISR")
body += section(m, "// F05: all INTERNAL entry paths", "void loop() {")
loop = m[m.index("void loop() {"):]
cases = section(loop, "    case UIMODE_MAIN:", "    case UIMODE_SD_RETRY:")
cases += section(loop, "    case UIMODE_METRO:", "    case UIMODE_SETTINGS:")
cases += section(loop, "    case UIMODE_PAT_GEN:", "    case UIMODE_PAT_SINGLE:")
# Pull the exact PARAM MENU STOP branch, avoiding unrelated drum kit code.
param = loop[loop.index("    case UIMODE_PARAM_MENU:"):]
cases += "    case UIMODE_PARAM_MENU:\n" + param[param.index("      if(stopClick) {"):param.index("      break;")]+ "      break;\n"
body += r'''
void step(uint32_t nowMs,bool stopClick=false,bool bpmUpClick=false,bool bpmDnClick=false,
          int16_t delta=0,bool encClick=false,bool playClick=false) {
 currentMs=nowMs;
 bool metroClick=false,internalClick=false;
''' + section(loop, "  bool metroLong    =", "  switch(uiMode) {") + "switch(uiMode){\n" + cases + "\ndefault:break;\n}\n}\n"
tests = r'''
bool starts(const std::string&s,const char*p){return s.rfind(p,0)==0;}
void pin(int p,bool down){pins[p]=!down;}
void resetButtons(){
 lpInternal={};lpMetro={};
 for(auto &p:pins)p=true;
}
void holdA6(uint32_t t){
 pin(BTN_METRO,true);step(t);step(t+30);step(t+799);
 assert(uiMode!=UIMODE_METRO);
 step(t+800);assert(uiMode==UIMODE_METRO&&metroRunning);
}
void releaseA6(uint32_t t){pin(BTN_METRO,false);step(t);step(t+30);}
void roundTrip(UiMode mode,const char *screen,uint32_t t){
 resetButtons();uiMode=mode;playState=PLAYSTATE_PLAYING;playSource=PLAY_SRC_SONG;
 playFileOpen=true;metroTestRunning=true;internalModePlaying=true;previewLoopCount=1;
 holdA6(t);assert(prevTopMode==mode&&playState==PLAYSTATE_IDLE&&playSource==PLAY_SRC_NONE);
 assert(!playFileOpen&&!metroTestRunning&&!internalModePlaying&&!previewLoopCount);
 releaseA6(t+810);step(t+850,true);
 assert(uiMode==mode&&!metroRunning&&starts(lcd1,screen));
 assert(playState==PLAYSTATE_IDLE&&!playFileOpen&&!metroTestRunning);
}
int main(){
 // D5 short releases from MAIN only. Ignore <30 ms chatter, no auto-play.
 resetButtons();uiMode=UIMODE_MAIN;
 pin(BTN_INTERNAL,true);step(0);pin(BTN_INTERNAL,false);step(10);step(40);
 assert(uiMode==UIMODE_MAIN);
 pin(BTN_INTERNAL,true);step(100);step(130);step(300);
 assert(uiMode==UIMODE_MAIN);
 pin(BTN_INTERNAL,false);step(301);step(330);assert(uiMode==UIMODE_MAIN);
 step(331);assert(uiMode==UIMODE_PAT_LIST&&internalBrowserActive&&playState==PLAYSTATE_IDLE);
 step(350,true);assert(uiMode==UIMODE_MAIN&&!internalBrowserActive);
 // Long D5 from another mode: a single jump; STOP while held, bounce on release.
 uiMode=UIMODE_SONG_PLAY;playSource=PLAY_SRC_SONG;playState=PLAYSTATE_PLAYING;playFileOpen=true;
 pin(BTN_INTERNAL,true);step(1000);step(1030);step(1799);assert(uiMode==UIMODE_SONG_PLAY);
 step(1800);assert(uiMode==UIMODE_PAT_LIST&&internalBrowserActive&&!playFileOpen);
 int before=stops;step(1850,true);assert(uiMode==UIMODE_MAIN&&!internalBrowserActive);
 step(2600);step(4000);assert(stops==before&&uiMode==UIMODE_MAIN);
 pin(BTN_INTERNAL,false);step(4100);pin(BTN_INTERNAL,true);step(4105);step(4200);
 assert(stops==before&&uiMode==UIMODE_MAIN);
 pin(BTN_INTERNAL,false);step(4300);step(4330);assert(stops==before&&uiMode==UIMODE_MAIN);
 // New long press works across uint32_t wrap. Short is not dispatched from non-MAIN.
 uiMode=UIMODE_PAT_GEN;pin(BTN_INTERNAL,true);step(0xffffff00u);step(0xffffff1eu);
 step(543);assert(uiMode==UIMODE_PAT_GEN);step(544);assert(uiMode==UIMODE_PAT_LIST);
 pin(BTN_INTERNAL,false);step(600);step(630);step(640,true);assert(uiMode==UIMODE_MAIN);
 uiMode=UIMODE_PAT_GEN;pin(BTN_INTERNAL,true);step(700);step(730);
 pin(BTN_INTERNAL,false);step(750);step(780);assert(uiMode==UIMODE_PAT_GEN);
 // A6 short changes genre sort exactly once; long is never also short.
 resetButtons();uiMode=UIMODE_PAT_GEN;sorts=0;
 pin(BTN_METRO,true);step(1000);step(1030);pin(BTN_METRO,false);step(1050);step(1080);
 assert(sorts==1&&uiMode==UIMODE_PAT_GEN);
 holdA6(2000);step(2850,true);assert(uiMode==UIMODE_PAT_GEN&&!metroRunning);
 step(4000);step(5000);releaseA6(5100);assert(uiMode==UIMODE_PAT_GEN&&sorts==1);
 // If an SD/LCD operation spans the threshold, a held press still fires once
 // on debounced release rather than being incorrectly treated as a short.
 pin(BTN_METRO,true);step(6000);step(6030);
 pin(BTN_METRO,false);step(6900);step(6930);
 assert(uiMode==UIMODE_METRO&&sorts==1);
 step(7000,true);assert(uiMode==UIMODE_PAT_GEN);
 // A6 STOP restores every previous mode and SETTINGS submode, not merely state.
 mainCursor=MM_SETTINGS;
 roundTrip(UIMODE_MAIN,"MENU >",10000);assert(mainCursor==MM_SETTINGS);
 roundTrip(UIMODE_PAT_GEN,"GENRE",12000);
 roundTrip(UIMODE_PAT_LIST,"PATTERN LIST",14000);
 roundTrip(UIMODE_SONGS_ROOT,"SONGS ROOT",16000);
 roundTrip(UIMODE_SONGS_FILELIST,"SONGS FILES",18000);
 roundTrip(UIMODE_INTERNAL,"INTERNAL LEGACY",20000);
 patListCursor=1;previewAllMode=false;patternBpm=165;
 roundTrip(UIMODE_PAT_SINGLE,"READY>",22000);
 assert(starts(lcd2,"SGL")&&patListCursor==1&&patternBpm==165&&icon==' ');
 previewAllMode=true;
 roundTrip(UIMODE_PAT_SINGLE,"READY>",24000);
 assert(starts(lcd2,"ALL")&&previewAllMode&&patListCursor==1&&icon==' ');
 // PAUSED ALL must also become READY, not silently resume.
 playState=PLAYSTATE_PAUSED;playSource=PLAY_SRC_PATTERN;holdA6(26000);
 releaseA6(26810);step(26850,true);assert(uiMode==UIMODE_PAT_SINGLE&&starts(lcd1,"READY>")&&previewAllMode);
 internalBrowserActive=true;internalCursor=1;previewAllMode=false;
 roundTrip(UIMODE_PAT_SINGLE,"READY>",28000);
 assert(starts(lcd2,"INT")&&internalBrowserActive&&internalCursor==1);
 roundTrip(UIMODE_PAT_LIST,"INTERNAL LIST",30000);
 internalBrowserActive=false;
 songsRootCursor=1;songsFileCursor=1;songBpm=180;
 roundTrip(UIMODE_SONG_PLAY,"SONG >",32000);
 assert(songsRootCursor==1&&songsFileCursor==1&&songBpm==180&&lcd1.find("OTHER")!=std::string::npos);
 settingsUiMode=SETTINGS_UI_MENU;settingsCursor=1;
 roundTrip(UIMODE_SETTINGS,"SETTINGS",34000);assert(settingsCursor==1);
 settingsUiMode=SETTINGS_UI_EDIT_MODULE;
 roundTrip(UIMODE_SETTINGS,"MODULE",36000);
 settingsUiMode=SETTINGS_UI_EDIT_METRO_SOUND;settingsMetroFocus=1;
 roundTrip(UIMODE_SETTINGS,"METRO SOUND",38000);assert(settingsMetroFocus==1&&!metroTestRunning);
 paramReturnMode=UIMODE_SONG_PLAY;paramFocus=1;
 roundTrip(UIMODE_PARAM_MENU,"PARAM",40000);assert(paramReturnMode==UIMODE_SONG_PLAY&&paramFocus==1);
 step(40900,true);assert(uiMode==UIMODE_SONG_PLAY&&starts(lcd1,"SONG >"));
 sdRetryPrompt=false;sdOK=false;
 roundTrip(UIMODE_SD_RETRY,"SD INIT FAIL",42000);
 sdRetryPrompt=true;
 roundTrip(UIMODE_SD_RETRY,"SD Retry?",44000);
 // MAIN +/- existing semantics: one step per input, bounds, no SD required.
 uiMode=UIMODE_MAIN;mainCursor=0;step(46000,false,false,true);assert(mainCursor==0);
 for(int n=1;n<MM_COUNT;n++){step(46000+n,false,true);assert(mainCursor==n&&starts(lcd1,"MENU >"));}
 step(46100,false,true);assert(mainCursor==MM_COUNT-1);
 for(int n=MM_COUNT-2;n>=0;n--){step(46200+n,false,false,true);assert(mainCursor==n);}
 step(46300,false,false,false,1);assert(mainCursor==1);
 step(46301,false,false,false,-1);assert(mainCursor==0);
 // Metronome entry from MAIN also uses the shared return path.
 mainCursor=MM_METRONOME;step(46400,false,false,false,0,true);
 assert(uiMode==UIMODE_METRO&&prevTopMode==UIMODE_MAIN&&metroRunning);
 step(46401,true);assert(uiMode==UIMODE_MAIN&&mainCursor==MM_METRONOME&&!metroRunning);
 std::cout<<"PASS: D5/A6 debounced short/long, held STOP, bounce, rollover; all METRO return screens, stopped SGL/ALL/INTERNAL/SONG, settings/PARAM/SD RETRY; MAIN +/- bounds.\n";
}
'''

if __name__ == "__main__":
    arg = argparse.ArgumentParser()
    arg.add_argument("--ubsan", action="store_true")
    args = arg.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        src, exe = Path(tmp)/"stage6.cpp", Path(tmp)/"stage6.exe"
        src.write_text(prefix+body+tests, encoding="utf-8")
        flags = ["-fsanitize=undefined", "-fno-sanitize-recover=all"] if args.ubsan else []
        subprocess.run(["g++", "-std=c++11", "-Wall", "-Wextra", "-O2", *flags,
                        "-I", str(d), str(src), "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
