from pathlib import Path
import subprocess
import tempfile
d=Path(__file__).resolve().parents[1]
s=(d/'ArduleStorage.ino').read_text(encoding='utf-8')
e=(d/'ArduleEngine.ino').read_text(encoding='utf-8')
# Extract directly from modified sources, including actual parser and scheduler.
storage=s[s.index('int readFileByte(File &f) {'):s.index('bool readAdpHeaderAndPayload(')]
m=(d/'nano-ardule-drum-pattern-player.ino').read_text(encoding='utf-8')
preview=m[m.index('void updateSongPreviewBpm() {'):m.index('// PREVIEW ALL 모드')]
bpm_vars=m[m.index('int16_t patternBpm ='):m.index('void updateSongPreviewBpm() {')]

# include actual storage start function
open_midi=s[s.index('bool openCurrentMidiSongFile() {'):]
beat=e[e.index('void updateBeatTimingFromBpm() {'):e.index('void clearBeatLeds() {')]
change=e[e.index('void changeSongBpm(int8_t delta) {'):e.index('void serviceAdsPlayback() {')]
end=e[e.index('void handleEndOfTrackEvent() {'):e.index('void servicePatternPlayback() {')]
service=e[e.index('void serviceSongPlayback() {'):]
prefix=r'''
#include <cstdint>
#include <cstring>
#include <cassert>
#include <vector>
#include <iostream>
#include <algorithm>
#include "ArduleCompact.h"
struct File {
 std::vector<uint8_t> bytes; uint32_t pos=0; bool opened=true;
 File()=default; File(std::vector<uint8_t> v):bytes(v){}
 explicit operator bool()const{return opened;}
 int read(){return opened && pos<bytes.size()?bytes[pos++]:-1;}
 int read(uint8_t *p,size_t n){size_t k=0;while(k<n){int x=read();if(x<0)break;p[k++]=x;}return k;}
 uint32_t position(){return pos;}
 uint32_t size(){return bytes.size();}
 bool seek(uint32_t x){if(x>bytes.size())return false;pos=x;return true;}
 void close(){opened=false;}
};
struct FakeSD { File source; File open(const char*){return source;} } SD;
struct MidiSongEvent { uint8_t status,d1,d2; uint32_t tempo; };
enum PlaySource {PLAY_SRC_NONE,PLAY_SRC_PATTERN,PLAY_SRC_SONG};
enum PlayState {PLAYSTATE_IDLE,PLAYSTATE_PLAYING,PLAYSTATE_PAUSED};
enum UiMode {UIMODE_SONG_PLAY,UIMODE_PARAM_MENU};
PlaySource playSource=PLAY_SRC_NONE;
PlayState playState=PLAYSTATE_IDLE;
UiMode uiMode=UIMODE_SONG_PLAY;
bool midiTrackHasFinalEot=false,songTimingError=false,songMidiUnsupported=false,playFileOpen=false,haveNextEvent=false,endOfTrack=false,currentSongIsADS=false,adsHaveNext=false,multiSongBurstGuard=false;
uint8_t runningStatus=0;
uint16_t songPPQ=480,songReferenceBpm=120;
const uint16_t PATTERN_PPQ=480;
bool sdOK=true;
struct SongInfo { bool isAds; };
SongInfo songList[1]={{false}};
uint8_t songCount=1;
int16_t songsFileCursor=0;
bool buildCurrentSongFilePath(char *path,size_t n){if(!songCount || n<2)return false;path[0]='x';path[1]=0;return true;}
uint32_t midiTrackRemaining=0,usPerQuarter=500000,usPerTick=1041,songNativeQuarterUs=500000,nextEventUs=0,songPauseStartUs=0,multiSongStartUs=0,beatIntervalMs=0,currentUs=0;
char currentFilePath[32]={};
File playFile;
uint32_t micros(){return currentUs;}
int constrain(int x,int lo,int hi){return std::min(hi,std::max(lo,x));}
int stops=0,refreshes=0;
void stopAllPlaybackAndReset(bool){++stops;playFile.close();playFileOpen=false;playState=PLAYSTATE_IDLE;playSource=PLAY_SRC_NONE;}
void showSongPlayScreen(){++refreshes;}
std::vector<std::vector<uint8_t>> emitted;
void emitChannelMessage(uint8_t st,uint8_t a,uint8_t b){if(st>=0x80&&st<0xF0)emitted.push_back({st,a,b});}
void serviceAdsPlayback(){}
void handleEndOfTrackEvent();
'''
tests=r'''
static std::vector<uint8_t> smf(std::vector<uint8_t> track,uint16_t fmt=0,uint16_t tracks=1,uint16_t ppq=480,uint32_t declared=0){
 uint32_t n=declared?declared:track.size();
 std::vector<uint8_t> v={'M','T','h','d',0,0,0,6,uint8_t(fmt>>8),uint8_t(fmt),uint8_t(tracks>>8),uint8_t(tracks),uint8_t(ppq>>8),uint8_t(ppq),'M','T','r','k',uint8_t(n>>24),uint8_t(n>>16),uint8_t(n>>8),uint8_t(n)};
 v.insert(v.end(),track.begin(),track.end());return v;
}
void open(std::vector<uint8_t> bytes){SD.source=File(bytes);assert(openCurrentMidiSongFile());playSource=PLAY_SRC_SONG;playState=PLAYSTATE_PLAYING;}
void run(){serviceSongPlayback();}
int main(){
 uint16_t bpm=0;
 // Type 0, real tempo event, running status, default tempo, and a fake tempo signature in text.
 {File f(smf({0,0xff,1,3,0xff,0x51,3,0,0xff,0x51,3,0x06,0x1a,0x80,0,0xff,0x2f,0}));assert(sniffMidBpm(f,bpm)&&bpm==150);}
 {File f(smf({0,0x90,60,100,0,61,100,0,0xff,0x2f,0}));assert(sniffMidBpm(f,bpm)&&bpm==120);}
 {File f(smf({0,0xff,0x2f,0},1,2));assert(!sniffMidBpm(f,bpm)&&songMidiUnsupported);SD.source=File(f.bytes);assert(!openCurrentMidiSongFile()&&!playFileOpen);}
 {File f(smf({0,0xff,0x2f,0},0,2));assert(!sniffMidBpm(f,bpm)&&!songMidiUnsupported);}
 {File f(smf({0,0xff,0x2f,0},0,1,0));assert(!sniffMidBpm(f,bpm));}
 {File f(smf({0,0xff,0x2f,0},0,1,0xe728));assert(!sniffMidBpm(f,bpm));}
 {File f(smf({0,0xff,0x2f,0},0,1,480,99));assert(!sniffMidBpm(f,bpm));}
 // VLQ malformed and truncated, meta overrun, incomplete channel event.
 for(auto t:std::vector<std::vector<uint8_t>>{{0x80,0x80,0x80,0x80,0},{0x81},{0,0xff,1,8,1},{0,0x90,60},{0,0xff,0x2f,1,0},{0,0xff,0x51,3,0,0,0},{0,60,100}}){
  File f(smf(t));assert(!sniffMidBpm(f,bpm));
 }
 // EOT must wait for its own delta, close immediately, never emit trailing content.
 currentUs=100000; open(smf({0,0x90,60,100,0x81,0x70,0xff,0x2f,0,0,0x90,70,127},0,1,240));
 assert(songPPQ==240);run();assert(emitted.size()==1);run();assert(playFileOpen);
 currentUs+=240*usPerTick-1;run();assert(playFileOpen);currentUs++;run();
 assert(!playFileOpen&&endOfTrack&&playState==PLAYSTATE_IDLE&&stops==1&&refreshes==1&&emitted.size()==1);
 // Pattern timing always uses 480 regardless of the preceding song division.
 playSource=PLAY_SRC_PATTERN;patternBpm=120;updateBeatTimingFromBpm();assert(usPerTick==1041&&songPPQ==240);
 // MIDI BPM override before and during playback; native tempo event retains user override.
 playSource=PLAY_SRC_NONE;songBpm=120;changeSongBpm(10);assert(songBpm==130);
 currentUs=0;open(smf({0,0xff,0x51,3,0x07,0xa1,0x20,0x83,0x60,0x90,60,100,0,0xff,0x2f,0}));
 run();assert(songBpm==130&&usPerQuarter==scaleBpm32(500000,120,130));
 run();uint32_t first=nextEventUs;changeSongBpm(10);assert(songBpm==140&&nextEventUs<first);
 playState=PLAYSTATE_PAUSED;songPauseStartUs=0;first=nextEventUs;currentUs+=100000;changeSongBpm(-10);assert(songBpm==130&&nextEventUs>first);
 // ADS timing uses file-specific PPQ; changing BPM preserves the pending event.
 currentSongIsADS=true;adsHaveNext=true;songPPQ=96;songBpm=120;playState=PLAYSTATE_PLAYING;currentUs=0;nextEventUs=500000;
 changeSongBpm(10);assert(usPerTick==(60000000UL/130)/96&&nextEventUs<500000);
 // Malformed playback after valid tempo safely stops rather than reading next chunk.
 currentSongIsADS=false;songBpm=120;currentUs=0;open(smf({0,0xff,0x51,3,7,0xa1,0x20,0,0x90,60}));run();run();assert(!playFileOpen&&endOfTrack);
 // BPM isolation: real SONG selection, adjustment, pattern timing, invalid and ADS selections.
 patternBpm=110;
 SD.source=File(smf({0,0xff,0x51,3,0x06,0x1a,0x80,0,0xff,0x2f,0}));
 updateSongPreviewBpm();assert(songBpm==150&&songReferenceBpm==150&&patternBpm==110);
 changeSongBpm(5);assert(songBpm==155&&patternBpm==110);
 currentUs=0;open(SD.source.bytes);run();assert(songBpm==155&&patternBpm==110);
 run();assert(!playFileOpen);
 playSource=PLAY_SRC_PATTERN;updateBeatTimingFromBpm();assert(usPerQuarter==60000000UL/110&&usPerTick==(60000000UL/110)/480&&songBpm==155);
 patternBpm=112;updateBeatTimingFromBpm();assert(songBpm==155);
 SD.source=File(smf({0,0xff,0x2f,0},1,2));updateSongPreviewBpm();
 assert(songBpm==0&&songMidiUnsupported&&patternBpm==112);
 playSource=PLAY_SRC_PATTERN;updateBeatTimingFromBpm();assert(usPerQuarter==60000000UL/112&&songBpm==0);
 songList[0].isAds=true;SD.source=File({'A','D','S','0',140,0});updateSongPreviewBpm();assert(songBpm==140&&patternBpm==112);
 songCount=0;updateSongPreviewBpm();assert(songBpm==0&&patternBpm==112);
 songCount=1;songList[0].isAds=false;songReferenceBpm=120;songBpm=120;
 // MULTI burst guard must not consume the pending event as a fresh delta.
 currentUs=0;open(smf({0,0x90,64,100,0,0xff,0x2f,0}));multiSongBurstGuard=true;multiSongStartUs=0;nextEventUs=1000;run();assert(haveNextEvent);currentUs=100000;size_t n=emitted.size();run();assert(emitted.size()==n+1&&emitted.back()[1]==64);
 std::cout<<"PASS: Type 0/1/header validation; tempo sniff; VLQ/track boundaries; EOT scheduling/cleanup; PPQN and BPM isolation; MIDI and ADS BPM adjustment; MULTI pending event.\n";
}
'''
if __name__ == "__main__":
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)/'stage3.cpp';p.write_text(prefix+bpm_vars+storage+preview+open_midi+beat+change+end+service+tests, encoding="utf-8")
  subprocess.run(['g++','-std=c++11','-Wall','-Wextra','-Wno-unused-function','-I',str(d),str(p),'-o',str(Path(td)/'stage3.exe')],check=True)
  subprocess.run([str(Path(td)/'stage3.exe')],check=True)
