"""R02/R03: execute actual firmware functions against uint32_t fake clocks.

Requires Python 3 and g++. This is not an Arduino Nano Every build or
a substitute for a physical MIDI/SD regression test.
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

import stage3_host_test as stage3

d, e, m = stage3.d, stage3.e, stage3.m
def section(source, start, end):
    return source[source.index(start):source.index(end, source.index(start))]

# Reuse the stage3 File/SD and playback state mocks, but use the real ADS
# reader, beat/metro engines, note/LED output, and pause/resume paths.
prefix = stage3.prefix.replace("adsHaveNext=false,", "")
prefix = prefix.replace("void serviceAdsPlayback(){}", "")
prefix = prefix.replace(
    "void stopAllPlaybackAndReset(bool){++stops;playFile.close();playFileOpen=false;playState=PLAYSTATE_IDLE;playSource=PLAY_SRC_NONE;}",
    "void stopAllPlaybackAndReset(bool);",
)
prefix += r'''
uint32_t currentMs=0;
uint32_t millis(){return currentMs;}
enum {LOW=0,HIGH=1,LED_A0=0,LED_A1=1,LED_A2=2,LED_TX=3,ENC_BTN_PIN=4};
bool pins[5]={};
void digitalWrite(int pin,int state){assert(pin>=0&&pin<5);pins[pin]=state;}
int digitalRead(int pin){return pins[pin]?HIGH:LOW;}
struct FakeMidi {
 std::vector<uint8_t> bytes;
 void write(uint8_t b){bytes.push_back(b);}
} MIDI_SERIAL;
uint32_t txLedOffAtMs=0,btnLedOffAt=0,metroAccentOffAtMs=0,songListFullUntilMs=0;
bool txLedActive=false,btnLedActive=false,metroAccentActive=false,songListFullActive=false;
const uint16_t BTN_LED_MS=40,LONG_PRESS_MS=800;
struct LongPressState { bool wasDown; uint32_t downMs; };
LongPressState lpEnc={};
uint32_t encDownMs=0;
bool encLongFired=false;
uint32_t beatLedOffAtMs=0,nextBeatMs=0,metroNextBeatMs=0;
int8_t beatLedPin=-1;
uint8_t beatIndex=0;
const uint8_t BEATS_PER_BAR=4,TOTAL_BEATS=8;
uint16_t metroBpm=120;
uint8_t metroBeatsPerCycle=4,metroBeatIndex=0,metroAccentNote=56,metroBeatNote=37,metroSigIndex=2;
bool metroRunning=false,metroAccentEnabled=true;
const uint8_t METRO_SIGS[]={2,3,4,5,7},METRO_SIG_COUNT=5;
uint16_t adsBpm=120,adsPpq=480;
uint8_t adsChannel=9;
uint32_t adsEventsRead=0,adsEventCount=0;
int16_t songsRootCursor=0;
struct PatternEvent {uint16_t tick;uint8_t status,d1,d2;};
PatternEvent patEvents[128];
uint16_t patEventCount=0,patEventIndex=0,patLoopLenTicks=0;
uint32_t patLoopStartUs=0;
bool patLoaded=false,patFirstTick=true,previewAllMode=false;
uint8_t previewLoopCount=0;
const uint8_t PREVIEW_LOOPS_PER_PATTERN=2;
int advances=0;
void advanceAutoPatternPreview(){++advances;}
bool metroTestRunning=true,metroTestIsAccent=false;
uint32_t metroTestNextMs=0;
const uint16_t METRO_TEST_BPM=120;
'''
# The real engine emits pattern/SONG messages into the shared emitted recorder.
# Metronome/TX uses the actual sendMidiMessage3/sendMidiByte and simulated UART.
beat = section(e, "void updateBeatTimingFromBpm() {", "// Shared channel-message dispatch")
metro = section(e, "void sendMidiPanic() {", "//////////////////// 패턴 / SONG 재생")
song = e[e.index("void startSongPlayback() {"):]
ui = section(m, "void serviceUiTimeouts(", "void loop() {")
encoder = section(m, "  bool encLong = false;", "  bool metroLong")
metrotest = section(m, "        uint32_t nowMs2 = millis();", "        if(delta != 0) {")
inp = (d / "ArduleInput.ino").read_text(encoding='utf-8')
button = section(inp, "void indicateButtonFeedback() {", "bool checkLongPressState(")
extra = "bool testEncoderLong(uint32_t nowMs) {\n" + encoder + "return encLong;\n}\n"
extra += "void testMetroSound() {\n" + metrotest + "}\n"

smf = section(stage3.tests, "static std::vector<uint8_t> smf(", "void open(")
tests = r'''
static std::vector<uint8_t> ads(std::initializer_list<uint32_t> ticks,
                               uint16_t bpm=120,uint16_t ppq=480){
 std::vector<uint8_t> v={'A','D','S','0',uint8_t(bpm),uint8_t(bpm>>8),
   uint8_t(ppq),uint8_t(ppq>>8),9,uint8_t(ticks.size()),0,0,0};
 uint8_t note=60;
 for(uint32_t t:ticks){
  v.insert(v.end(),{uint8_t(t),uint8_t(t>>8),uint8_t(t>>16),uint8_t(t>>24),
    0x99,note++,100,0});
 }
 return v;
}
void start(std::vector<uint8_t> bytes,bool isAds=false,int root=0){
 if(playFileOpen)stopAllPlaybackAndReset(true);
 emitted.clear();SD.source=File(bytes);currentSongIsADS=isAds;songsRootCursor=root;
 songBpm=120;songReferenceBpm=120;startSongPlayback();
}
void service(){serviceSongPlayback();}
void at(uint32_t us){currentUs=us;service();}
int main(){
 // Boundary ordering, valid zero deadlines, checked multiplication and scaling.
 assert(!deadlineReached(0xffffffffu,0u)&&deadlineReached(0u,0u));
 assert(deadlineReached(0u,0xffffffffu));
 assert(!deadlineReached(0u,0x80000000u));
 uint32_t due=0xfffffffeu;
 assert(advanceTickDeadline(due,due,2,1)&&due==0);
 assert(advanceTickDeadline(due,due,MAX_TIMER_WAIT,1)&&due==MAX_TIMER_WAIT);
 due=0;assert(!advanceTickDeadline(due,0,MAX_TIMER_WAIT+1u,1)&&due==0);
 assert(!advanceTickDeadline(due,0,0x40000000u,4)&&due==0);
 assert(!advanceTickDeadline(due,0,1,0)&&due==0);
 due=200000;assert(!advanceTickDeadline(due,0,MAX_TIMER_WAIT,1)&&due==200000);
 due=0x80000000u;assert(!advanceTickDeadline(due,0,0,1));
 uint32_t result=123;
 assert(!scaleBpm32Checked(1,1,0,result)&&result==123);
 assert(scaleBpm32Checked(MAX_TIMER_WAIT,1,1,result)&&result==MAX_TIMER_WAIT);
 assert(!scaleBpm32Checked(MAX_TIMER_WAIT,300,20,result));
 // Compare ordinary and extreme 32-bit scaling against a 64-bit reference.
 for(uint32_t v: {0u,1u,1041u,500000u,0x7fffffffu,0xffffffffu})
  for(uint16_t n: {uint16_t(0),uint16_t(20),uint16_t(120),uint16_t(300),uint16_t(65535)})
   for(uint16_t den: {uint16_t(1),uint16_t(20),uint16_t(120),uint16_t(300),uint16_t(65535)}){
    uint64_t expected=uint64_t(v)*n/den;
    bool ok=scaleBpm32Checked(v,n,den,result);
    assert(ok==(expected<=MAX_TIMER_WAIT));
    if(ok)assert(result==expected);
   }
 // MIDI event and EOT both cross micros rollover, no early note.
 currentUs=0xfffffff0u;
 start(smf({1,0x90,60,100,1,0xff,0x2f,0}));
 assert(playFileOpen);service();assert(emitted.empty()&&haveNextEvent);
 due=nextEventUs;at(due-1);assert(emitted.empty());at(due);assert(emitted.size()==1);
 service();due=nextEventUs;at(due-1);assert(playFileOpen);at(due);
 assert(!playFileOpen&&endOfTrack&&!songTimingError&&emitted.size()==1);
 // MIDI overdue event immediately after rollover (deadline before rollover).
 currentUs=0xfffffff0u;start(smf({0,0x90,60,100,0,0xff,0x2f,0}));
 at(10);assert(emitted.size()==1);service();assert(!playFileOpen);
 // Huge legal VLQ delta / very low division: no wrap into an early note.
 currentUs=10;start(smf({0xff,0xff,0xff,0x7f,0x90,60,100,0,0xff,0x2f,0},0,1,1));
 service();assert(songTimingError&&!playFileOpen&&emitted.empty());
 // ADS: actual file reader across wrap, first/last pending scheduling.
 currentUs=0xfffffff0u;start(ads({1,2}),true);
 assert(playFileOpen&&adsHaveNext);due=nextEventUs;at(due-1);assert(emitted.empty());
 at(due);assert(emitted.size()==1);service();due=nextEventUs;at(due-1);assert(emitted.size()==1);
 at(due);assert(!playFileOpen&&emitted.size()==2&&!songTimingError);
 // ADS descending ticks, oversized delta at first/later event.
 currentUs=100;start(ads({2,1}),true);at(nextEventUs);service();
 assert(!playFileOpen&&songTimingError&&emitted.size()==1);
 start(ads({0xffffffffu}),true);assert(songTimingError&&!playFileOpen&&emitted.empty());
 start(ads({0,0xffffffffu}),true);service();service();
 assert(songTimingError&&!playFileOpen&&emitted.size()==1);
 // Existing ADS PPQ compatibility clamp avoids divide-by-zero; invalid SONG BPM
 // may not open either file reader even if called outside startSongPlayback.
 start(ads({0},120,0),true);assert(songPPQ==24&&usPerTick>0);service();
 songBpm=0;assert(!openCurrentAdsSongFile()&&!openCurrentMidiSongFile());
 // Paused SONG: preserve remaining wait during BPM change across rollover.
 currentUs=0xfffffff0u;start(smf({0x83,0x60,0x90,60,100,0,0xff,0x2f,0}));
 service();assert(haveNextEvent);playState=PLAYSTATE_PAUSED;songPauseStartUs=currentUs;
 uint32_t remain=nextEventUs-currentUs;currentUs=10000;changeSongBpm(30);
 assert(nextEventUs-songPauseStartUs==uint64_t(remain)*120/150);
 remain=nextEventUs-songPauseStartUs;resumeSongPlayback();
 assert(nextEventUs-currentUs==remain);due=nextEventUs;at(due-1);assert(emitted.empty());
 at(due);assert(emitted.size()==1);service();
 // Slowing a pending wait beyond the horizon is a deliberate safe stop.
 currentUs=100;start(smf({0,0x90,60,100,0,0xff,0x2f,0}));
 haveNextEvent=true;nextEventUs=currentUs+MAX_TIMER_WAIT;changeSongBpm(-1);
 assert(songTimingError&&!playFileOpen&&emitted.empty());
 // MULTI start delay crosses rollover; warm-up guard must stay armed.
 currentUs=0xffff0000u;start(smf({0,0x90,64,100,0,0xff,0x2f,0}),false,1);
 uint32_t startUs=multiSongStartUs;
 service();assert(multiSongBurstGuard&&haveNextEvent&&emitted.empty());
 at(startUs-1);assert(multiSongBurstGuard&&emitted.empty());
 at(startUs+60000u);assert(emitted.size()==1&&emitted.back()[1]==64&&nextEventUs==currentUs);
 service();assert(!playFileOpen);
 // MULTI pause during start delay preserves both clocks.
 currentUs=0xffff0000u;start(smf({0,0x90,64,100,0,0xff,0x2f,0}),false,1);
 service();songPauseStartUs=currentUs;playState=PLAYSTATE_PAUSED;currentUs=10;
 resumeSongPlayback();assert(multiSongStartUs==currentUs+200000u&&nextEventUs==multiSongStartUs);
 at(nextEventUs-1);assert(emitted.empty());at(nextEventUs);assert(emitted.size()==1);service();
 // PATTERNS (3840 tick, 2 bars) and INTERNAL (1920 tick, 1 bar) share scheduler.
 for(uint16_t ticks:{uint16_t(3840),uint16_t(1920)}){
  emitted.clear();playSource=PLAY_SRC_PATTERN;playState=PLAYSTATE_PLAYING;
  patLoaded=true;patFirstTick=true;patLoopLenTicks=ticks;usPerTick=1000;
  patEventCount=2;patEvents[0]={0,0x99,36,100};patEvents[1]={1,0x99,38,100};
  currentUs=0xfffffff0u;servicePatternPlayback();assert(emitted.size()==1);
  currentUs=patLoopStartUs+999;servicePatternPlayback();assert(emitted.size()==1);
  ++currentUs;servicePatternPlayback();assert(emitted.size()==2);
  currentUs=patLoopStartUs+uint32_t(ticks)*usPerTick;servicePatternPlayback();
  assert(emitted.size()==3&&patEventIndex==1);
 }
 // Pattern ALL resume: unsigned pause span moves the loop and beat deadlines.
 // Exercise the exact resume statements from loop() in testPatternResume().
 currentUs=0xfffffff0u;patFirstTick=true;emitted.clear();servicePatternPlayback();
 songPauseStartUs=currentUs;patternPauseStartMs=0xfffffff0u;nextBeatMs=patternPauseStartMs+500;
 playState=PLAYSTATE_PAUSED;currentUs=40;currentMs=40;testPatternResume();
 assert(patLoopStartUs==currentUs&&nextBeatMs==540u);
 servicePatternPlayback();assert(emitted.size()==1); // already emitted first event, no duplicate
 currentUs+=1000;servicePatternPlayback();assert(emitted.size()==2);
 // Beat and metro LEDs, including exact zero off deadlines and settings preview.
 playSource=PLAY_SRC_PATTERN;playState=PLAYSTATE_PLAYING;patternBpm=120;
 currentMs=0xffffffb0u;startBeatEngine();serviceBeatEngine();assert(beatLedPin==LED_A0&&beatLedOffAtMs==0);
 currentMs=0xffffffffu;serviceBeatEngine();assert(pins[LED_A0]);
 currentMs=0;serviceBeatEngine();assert(!pins[LED_A0]);
 currentMs=nextBeatMs-1;serviceBeatEngine();assert(!pins[LED_A1]);
 ++currentMs;serviceBeatEngine();assert(pins[LED_A1]);
 playSource=PLAY_SRC_NONE;playState=PLAYSTATE_IDLE;clearBeatLeds();
 currentMs=0xffffffceu;startMetronome();size_t count=MIDI_SERIAL.bytes.size();
 processMetronomeClick();assert(MIDI_SERIAL.bytes.size()==count+3&&metroAccentOffAtMs==0);
 currentMs=0xffffffffu;processMetronomeClick();serviceUiTimeouts(currentMs);assert(metroAccentActive&&pins[LED_A0]);
 currentMs=0;serviceUiTimeouts(currentMs);assert(!metroAccentActive&&!pins[LED_A0]);
 currentMs=metroNextBeatMs-1;processMetronomeClick();assert(MIDI_SERIAL.bytes.size()==count+3);
 ++currentMs;processMetronomeClick();assert(MIDI_SERIAL.bytes.size()==count+6);stopMetronome();
 currentMs=0xfffffff6u;sendMidiByte(0x99);assert(txLedOffAtMs==0&&txLedActive);
 serviceUiTimeouts(0xffffffffu);assert(pins[LED_TX]);serviceUiTimeouts(0);assert(!pins[LED_TX]&&!txLedActive);
 currentMs=0xffffffd8u;indicateButtonFeedback();assert(btnLedOffAt==0&&btnLedActive);
 serviceUiTimeouts(0xffffffffu);assert(pins[LED_A0]);serviceUiTimeouts(0);assert(!pins[LED_A0]&&!btnLedActive);
 songListFullUntilMs=0;songListFullActive=true;serviceUiTimeouts(0xffffffffu);
 assert(songListFullActive);serviceUiTimeouts(0);assert(!songListFullActive);
 currentMs=0xffffff00u;metroTestNextMs=currentMs;count=MIDI_SERIAL.bytes.size();testMetroSound();
 assert(MIDI_SERIAL.bytes.size()==count+3);currentMs=metroTestNextMs-1;testMetroSound();
 assert(MIDI_SERIAL.bytes.size()==count+3);++currentMs;testMetroSound();assert(MIDI_SERIAL.bytes.size()==count+6);
 // Encoder long press starting at exact clock zero or spanning rollover.
 pins[ENC_BTN_PIN]=LOW;assert(!testEncoderLong(0));assert(!testEncoderLong(799));
 assert(testEncoderLong(800));assert(!testEncoderLong(1600));pins[ENC_BTN_PIN]=HIGH;
 assert(!testEncoderLong(1601));pins[ENC_BTN_PIN]=LOW;
 assert(!testEncoderLong(0xffffff00u));assert(!testEncoderLong(543));assert(testEncoderLong(544));
 std::cout<<"PASS: checked timing arithmetic; MIDI/ADS rollover and invalid waits; MULTI start/pause; PATTERNS/INTERNAL and ALL resume; millis rollover for beat/metro/LED/UI/encoder.\n";
}
'''
prefix += "\nuint32_t patternPauseStartMs=0;\n"
resume = section(m, "            patLoopStartUs += micros()", "          } else {\n            // IDLE")
extra += "void testPatternResume(){\n" + resume + "}\n"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--ubsan", action="store_true", help="Enable UBSan (requires a supported g++ runtime)")
args = parser.parse_args()
flags = ["-fsanitize=undefined", "-fno-sanitize-recover=undefined"] if args.ubsan else []

with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "stage4.cpp"
    p.write_text(prefix + stage3.bpm_vars + stage3.storage + stage3.preview
                 + stage3.open_midi + beat + metro + song + ui + button
                 + extra + smf + tests, encoding="utf-8")
    subprocess.run(["g++", "-std=c++11", "-Wall", "-Wextra", "-Wno-unused-function",
                    *flags, "-I", str(d), str(p), "-o", str(Path(td) / "stage4.exe")], check=True)
    subprocess.run([str(Path(td) / "stage4.exe")], check=True)
