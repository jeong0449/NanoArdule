"""Regression for merged Type 0 tracks with intermediate EOT events.

Synthetic fixtures are always tested. Optionally pass a local SMF file:
    python tests/eot_host_test.py path/to/ONESTOP.MID
No copyrighted or user-provided MIDI file is embedded in this test.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile
import stage3_host_test as stage3

s = stage3.tests
smf = s[s.index("static std::vector<uint8_t> smf("):s.index("void open(")]
tests = r'''
#include <fstream>
#include <iterator>
void start(std::vector<uint8_t> bytes){
 if(playFileOpen)stopAllPlaybackAndReset(true);
 SD.source=File(bytes);emitted.clear();currentUs=0;songTimingError=false;
 songBpm=120;songReferenceBpm=120;
 assert(openCurrentMidiSongFile());playState=PLAYSTATE_PLAYING;playSource=PLAY_SRC_SONG;
}
void at(uint32_t now){currentUs=now;serviceSongPlayback();}
void finish(){
 int i=0;while(playFileOpen && ++i<2000000){
  serviceSongPlayback();
  if(haveNextEvent&&!deadlineReached(currentUs,nextEventUs))currentUs=nextEventUs;
 }
 assert(i<2000000&&!playFileOpen&&!songTimingError);
}
int main(int argc,char **argv){
 // A valid terminal signature permits an intermediate EOT, and both
 // EOTs' deltas must be respected. Multiple zero-delta EOTs are safe.
 start(smf({0,0x90,60,100,10,0xff,0x2f,0,0,0xff,0x2f,0,
            20,0x90,61,100,30,0xff,0x2f,0}));
 assert(midiTrackHasFinalEot);
 uint32_t tickUs=usPerTick;
 at(0);assert(emitted.size()==1);
 at(0);assert(playFileOpen&&haveNextEvent);
 at(10*tickUs-1);assert(playFileOpen&&haveNextEvent);
 at(10*tickUs);assert(playFileOpen&&!haveNextEvent&&emitted.size()==1);
 at(10*tickUs);assert(playFileOpen&&emitted.size()==1);
 at(30*tickUs-1);assert(playFileOpen&&emitted.size()==1);
 at(30*tickUs);assert(emitted.size()==2&&emitted.back()[1]==61);
 at(30*tickUs);at(60*tickUs-1);assert(playFileOpen);
 at(60*tickUs);assert(!playFileOpen&&endOfTrack&&emitted.size()==2);
 // No terminal EOT at the declared boundary -> honor first EOT and
 // do not emit arbitrary trailing bytes, even if they look like MIDI.
 start(smf({0,0x90,60,100,0,0xff,0x2f,0,0,0x90,70,127}));
 assert(!midiTrackHasFinalEot);finish();assert(emitted.size()==1);
 // Check the declared MTrk, not the end of the entire file.
 auto v=smf({0,0xff,0x2f,0,0,0x90,70,127,0,0xff,0x2f,0},0,1,480,8);
 start(v);assert(!midiTrackHasFinalEot);finish();assert(emitted.empty());
 // If an intermediate EOT is present before tempo, sniff the following
 // real tempo only with a final EOT signature inside the track.
 uint16_t bpm=0;
 File f(smf({0,0xff,0x2f,0,0,0xff,0x51,3,0x06,0x1a,0x80,0,0xff,0x2f,0}));
 assert(sniffMidBpm(f,bpm)&&bpm==150);
 File g(smf({0,0xff,0x2f,0,0,0xff,0x51,3,0x06,0x1a,0x80}));
 assert(sniffMidBpm(g,bpm)&&bpm==120);
 // A terminal tail signature cannot bypass malformed events or bounds.
 start(smf({0,0x90,60,100,0,0xff,0x2f,0,0,60,100,0,0xff,0x2f,0}));
 assert(midiTrackHasFinalEot);finish();assert(emitted.size()==1);
 // A successful compat file must not enable compat on the next file.
 start(smf({0,0xff,0x2f,0,0,0x90,70,127}));assert(!midiTrackHasFinalEot);
 finish();assert(emitted.empty());
 std::cout<<"PASS: scheduled terminal/intermediate EOT; strict fallback; MTrk boundary; malformed continuation; tempo sniff.\n";
 if(argc==2){
  std::ifstream in(argv[1],std::ios::binary);
  assert(in.good());
  std::vector<uint8_t> bytes((std::istreambuf_iterator<char>(in)),std::istreambuf_iterator<char>());
  SD.source=File(bytes);File preview(bytes);assert(sniffMidBpm(preview,bpm));
  songBpm=bpm;songReferenceBpm=bpm;currentUs=0;emitted.clear();
  assert(openCurrentMidiSongFile());
  uint32_t pos=playFile.position(),trackEnd=pos+midiTrackRemaining;
  playSource=PLAY_SRC_SONG;playState=PLAYSTATE_PLAYING;
  finish();
  assert(playFile.position()==trackEnd);
  std::cout<<"FILE PASS: "<<currentUs/1000000.0<<" s, "<<emitted.size()
           <<" channel messages, reached declared MTrk end "<<trackEnd<<"/"<<bytes.size()<<" bytes.\n";
 }
}
'''
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("midi", nargs="?", type=Path)
parser.add_argument("--ubsan", action="store_true")
args = parser.parse_args()
flags = ["-fsanitize=undefined", "-fno-sanitize-recover=undefined"] if args.ubsan else []
with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "eot.cpp"
    p.write_text(stage3.prefix + stage3.bpm_vars + stage3.storage + stage3.preview
                 + stage3.open_midi + stage3.beat + stage3.change + stage3.end
                 + stage3.service + smf + tests, encoding="utf-8")
    exe = str(Path(td) / "eot.exe")
    subprocess.run(["g++", "-std=c++11", "-Wall", "-Wextra", "-Wno-unused-function",
                    *flags, "-I", str(stage3.d), str(p), "-o", exe], check=True)
    subprocess.run([exe] + ([str(args.midi.resolve())] if args.midi else []), check=True)
