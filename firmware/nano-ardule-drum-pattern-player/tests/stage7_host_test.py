"""O02/O01: execute the actual INDEX scanner/cache, folder enumeration,
genre sorter, song selection and render code with mock SD/LCD/tempo sniff.

Requires Python 3 and g++. --ubsan enables undefined-behavior checks.
This is not an AVR build or a measurement of Flash/SRAM or physical SD delay.
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

d = Path(__file__).resolve().parents[1]
m = (d / "nano-ardule-drum-pattern-player.ino").read_text(encoding="utf-8")
s = (d / "ArduleStorage.ino").read_text(encoding="utf-8")
u = (d / "ArduleUI.ino").read_text(encoding="utf-8")


def section(source, start, stop):
    a = source.index(start)
    return source[a:source.index(stop, a)]


def decl(source, start):
    a = source.index(start)
    return source[a:source.index("};", a)+2] + "\n"


prefix = r'''
#include <cstdint>
#include <cstring>
#include <cassert>
#include <string>
#include <vector>
#include <map>
#include <algorithm>
#include <numeric>
#include <random>
#include <iostream>
#include <strings.h>
#include "ArduleCompact.h"
#define F(s) s

int nextCalls=0,dirCloses=0,entryCloses=0,fileCloses=0,lineReads=0;
struct File {
 std::string bytes,name_;
 std::vector<File> entries;
 size_t pos=0,entryIndex=0;
 bool opened=false,directory=false,entry=false;
 explicit operator bool() const{return opened;}
 bool available() const{return opened&&pos<bytes.size();}
 size_t readBytesUntil(char terminator,char* buf,size_t len){
  ++lineReads;
  size_t n=0;
  while(n<len && pos<bytes.size() && opened){
   char c=bytes[pos++];
   if(c==terminator)break;
   buf[n++]=c;
  }
  return n;
 }
 int read(char* buf,size_t len){
  size_t n=0;while(n<len&&pos<bytes.size()&&opened)buf[n++]=bytes[pos++];
  return int(n);
 }
 bool isDirectory()const{return directory;}
 const char* name()const{return name_.c_str();}
 File openNextFile(){
  ++nextCalls;
  if(entryIndex>=entries.size())return File{};
  File f=entries[entryIndex++];f.entry=true;return f;
 }
 void close(){
  if(opened){
   if(entry)++entryCloses;
   else if(directory)++dirCloses;
   else ++fileCloses;
   opened=false;
  }
 }
};
File data(std::string text){File f;f.opened=true;f.bytes=text;return f;}
File item(std::string name,bool dir=false){
 File f;f.opened=true;f.name_=name;f.directory=dir;return f;
}
File directory(std::vector<File> entries){
 File f;f.opened=true;f.directory=true;f.entries=entries;return f;
}
struct SDMock{
 std::map<std::string,File> files;
 std::vector<std::string> opens;
 File open(const char* path){
  opens.emplace_back(path);auto it=files.find(path);return it==files.end()?File{}:it->second;
 }
} SD;
'''
prefix += decl(m, "enum UiMode : uint8_t {")
prefix += decl(m, "enum PlayState : uint8_t {")
prefix += decl(m, "enum GenreSortMode : uint8_t {")
for k in ("MAX_GENRES", "GEN_LEN", "FILEBASE_LEN", "MAX_SONGS"):
    start = m.index("const uint8_t " + k)
    prefix += m[start:m.index(";", start)+1] + "\n"
prefix += decl(m, "struct GenreInfo {")
prefix += decl(m, "struct SongInfo {")
prefix += r'''
GenreInfo genres[MAX_GENRES]={};
uint8_t genreCount=0,patternCount=0,genreOrder[MAX_GENRES]={};
GenreSortMode genreSortMode=SORT_COUNT_DESC;
SongInfo songList[MAX_SONGS]={};
uint8_t songCount=0;
bool sdOK=true,internalBrowserActive=false,songListFullActive=false,currentSongIsADS=false;
bool songMidiUnsupported=false,songTimingError=false;
uint32_t currentMs=0,songListFullUntilMs=0;
uint16_t songReferenceBpm=120;
int16_t songsRootCursor=0,songsFileCursor=0,patListCursor=0,songBpm=120;
uint8_t currentGenreIndex=0;
UiMode uiMode=UIMODE_SONGS_ROOT;
PlayState playState=PLAYSTATE_IDLE;
std::string lcd1,lcd2;
int busyBegins=0,busyEnds=0,previewReads=0;
std::vector<std::string> previewPaths;
std::map<std::string,uint16_t> tempo;
uint32_t millis(){return currentMs;}
void delay(uint32_t ms){currentMs+=ms;}
void lcdPrintLines(const char*a,const char*b){lcd1=a;lcd2=b;}
void uiSdBusyBegin(){++busyBegins;}
void uiSdBusyEnd(){++busyEnds;}
void showMainMenuScreen(){lcdPrintLines("MAIN","");}
void indicateButtonFeedback(){}
void clampListCursor(int16_t &cursor,uint16_t count){
 if(cursor<0||!count)cursor=0;else if(cursor>=count)cursor=count-1;
}
uint8_t currentGenrePatternCount(){return currentGenreIndex<genreCount?genres[currentGenreIndex].count:0;}
bool readSongBpmFromPath(const char* path,bool isAds,uint16_t &bpm){
 ++previewReads;previewPaths.emplace_back(path);
 assert(isAds==(previewPaths.back().substr(previewPaths.back().size()-4)==".ADS"));
 auto it=tempo.find(path);
 if(it==tempo.end())return false;
 bpm=it->second;return true;
}
'''
body = section(u, "void rebuildGenreOrder() {", "void cycleGenreSortModeAndKeepSelection()")
body += section(s, "void trimLineEnding(", "int readFileByte(")
body += section(m, "void updateSongPreviewBpm() {", "// PREVIEW ALL 모드")
body += section(u, "static void __attribute__((noinline)) lcdPrintListLines(", "// --- SD-busy hooks")
body += section(u, "void showSongPlayScreen() {", "//////////////////// INTERNAL MODE")
loop = m[m.index("void loop() {"):]
cases = section(loop, "    case UIMODE_SONGS_ROOT:", "    case UIMODE_INTERNAL:")
body += r'''
void step(int16_t delta=0,bool encClick=false,bool playClick=false,bool stopClick=false,
          bool bpmUpClick=false,bool bpmDnClick=false) {
 switch(uiMode){
''' + cases + r'''
 default:break;
 }
}
'''
tests = r'''
void clearSD(){
 SD.files.clear();SD.opens.clear();invalidatePatternBaseCache();
 nextCalls=dirCloses=entryCloses=fileCloses=lineReads=0;busyBegins=busyEnds=0;
 currentMs=100;
}
bool starts(const std::string&s,const char*p){return s.rfind(p,0)==0;}
std::string row(int n,const std::string& name,const std::string& genre){
 return std::to_string(n)+" | "+name+" | "+genre+" | 48 | 0\r\n";
}
const std::string header="; Ardule index\r\n#ID | FILE | GEN | LEN | GRID\r\n";
void indexTests(){
 clearSD();genreSortMode=SORT_COUNT_DESC;
 SD.files["/PATTERNS/INDEX.TXT"]=data(header+
  "; comment\r\n"+row(1,"  RCK_P001.ADP"," \tRCK ")+
  "malformed\r\n\r\n# second comment\r\n"+
  row(2,"JAZ_P002.ADP","JAZ")+row(3,"RCK_P003.ADP","RCK"));
 loadPatternIndexFile();
 assert(patternCount==0&&genreCount==2);
 assert(std::string(genres[0].gen)=="RCK"&&genres[0].count==2);
 assert(std::string(genres[1].gen)=="JAZ"&&genres[1].count==1);
 assert(genreOrder[0]==0&&genreOrder[1]==1&&fileCloses==1);
 char name[FILEBASE_LEN]={};
 assert(getPatternFileBaseByGenreIndex(0,0,name,sizeof(name))&&std::string(name)=="RCK_P001");
 assert(getPatternFileBaseByGenreIndex(0,1,name,sizeof(name))&&std::string(name)=="RCK_P003");
 assert(getPatternFileBaseByGenreIndex(1,0,name,sizeof(name))&&std::string(name)=="JAZ_P002");
 assert(!getPatternFileBaseByGenreIndex(0,2,name,sizeof(name)));
 assert(busyBegins==busyEnds&&busyBegins==4&&fileCloses==5);
 size_t opens=SD.opens.size();assert(!getPatternFileBaseByGenreIndex(2,0,name,sizeof(name)));
 assert(SD.opens.size()==opens);
 // Repeated LCD/cache lookups must not rescan INDEX; invalidation must reload.
 assert(getPatternFileBaseByGenreIndex_cached(0,0,name,sizeof(name)));
 assert(getPatternFileBaseByGenreIndex_cached(0,1,name,sizeof(name)));
 opens=SD.opens.size();
 for(int k=0;k<10;k++){
  assert(getPatternFileBaseByGenreIndex_cached(0,0,name,sizeof(name)));
  assert(getPatternFileBaseByGenreIndex_cached(0,1,name,sizeof(name)));
 }
 assert(SD.opens.size()==opens);
 invalidatePatternBaseCache();assert(getPatternFileBaseByGenreIndex_cached(0,1,name,sizeof(name)));
 assert(SD.opens.size()==opens+1);
 // Old /SYSTEM path and missing index: read order/error and balanced hooks.
 clearSD();SD.files["/SYSTEM/INDEX.TXT"]=data(header+row(1,"  BAL_P001.ADP","BAL"));
 loadPatternIndexFile();assert(genreCount==1&&std::string(genres[0].gen)=="BAL");
 assert(SD.opens==std::vector<std::string>({"/PATTERNS/INDEX.TXT","/SYSTEM/INDEX.TXT"}));
 assert(getPatternFileBaseByGenreIndex(0,0,name,sizeof(name))&&std::string(name)=="BAL_P001");
 SD.files.clear();assert(!getPatternFileBaseByGenreIndex(0,0,name,sizeof(name)));
 assert(busyBegins==busyEnds);
 loadPatternIndexFile();assert(genreCount==0&&starts(lcd1,"INDEX.TXT ERR"));
 opens=SD.opens.size();sdOK=false;loadPatternIndexFile();assert(SD.opens.size()==opens);sdOK=true;
 // Preserve existing empty-read/no-header policies rather than expanding the format.
 clearSD();SD.files["/PATTERNS/INDEX.TXT"]=data(row(1,"RCK_P001","RCK"));
 loadPatternIndexFile();assert(genreCount==0);
 SD.files["/PATTERNS/INDEX.TXT"]=data("\n"+header+row(1,"RCK_P001","RCK"));
 loadPatternIndexFile();assert(genreCount==0);
 SD.files["/PATTERNS/INDEX.TXT"]=data(header+row(1,"RCK_P001","RCK")+"\n"+row(2,"RCK_P002","RCK"));
 loadPatternIndexFile();assert(genreCount==1&&genres[0].count==1);
 assert(!getPatternFileBaseByGenreIndex(0,1,name,sizeof(name)));
 // Cap genre count and per-genre count as before.
 std::string many=header;
 for(int j=0;j<MAX_GENRES+1;j++){
  std::string g="G"+std::to_string(100+j).substr(1);
  many+=row(j,"NAME",g);
 }
 many+=row(99,"AGAIN","G00");
 SD.files["/PATTERNS/INDEX.TXT"]=data(many);loadPatternIndexFile();
 assert(genreCount==MAX_GENRES&&genres[0].count==1);
 many=header;for(int j=0;j<260;j++)many+=row(j,"P"+std::to_string(j)+".ADP","RCK");
 SD.files["/PATTERNS/INDEX.TXT"]=data(many);loadPatternIndexFile();
 assert(genreCount==1&&genres[0].count==255);
 assert(getPatternFileBaseByGenreIndex(0,254,name,sizeof(name))&&std::string(name)=="P254");
}
void sortTests(){
 std::mt19937 rng(714);
 for(int n=0;n<=MAX_GENRES;n++){
  genreCount=n;
  for(int trial=0;trial<30;trial++){
   for(int j=0;j<n;j++){
    // Deliberate duplicate names and counts exercise stability.
    std::string g="G"+std::to_string(100+(rng()%5)).substr(1);
    strcpy(genres[j].gen,g.c_str());genres[j].count=rng()%4;
   }
   for(auto mode:{SORT_COUNT_DESC,SORT_COUNT_ASC,SORT_ALPHA_ASC,SORT_ALPHA_DESC}){
    genreSortMode=mode;std::vector<uint8_t> expected(n);std::iota(expected.begin(),expected.end(),0);
    std::stable_sort(expected.begin(),expected.end(),[=](uint8_t a,uint8_t b){
     int alpha=strncmp(genres[a].gen,genres[b].gen,3);
     if(mode==SORT_ALPHA_ASC)return alpha<0;
     if(mode==SORT_ALPHA_DESC)return alpha>0;
     if(genres[a].count==genres[b].count)return alpha<0;
     return mode==SORT_COUNT_DESC?genres[a].count>genres[b].count:genres[a].count<genres[b].count;
    });
    rebuildGenreOrder();
    assert(std::equal(expected.begin(),expected.end(),genreOrder));
   }
  }
 }
}
void folderTests(){
 clearSD();std::vector<File> entries;
 for(int j=0;j<MAX_SONGS;j++)entries.push_back(item("S"+std::to_string(j)+".MID"));
 entries.push_back(item("anotherdir",true));entries.push_back(item("README.TXT"));
 SD.files["/SONGS/DRUM"]=directory(entries);
 loadSongsFromFolder("/SONGS/DRUM",songList,songCount);
 assert(songCount==MAX_SONGS&&!songListFullActive&&nextCalls==MAX_SONGS+3);
 assert(entryCloses==MAX_SONGS+2&&dirCloses==1);
 // First *supported* item past capacity sets warning; skip remaining tail.
 entries.push_back(item("EXTRA.ADS"));
 for(int j=0;j<100;j++)entries.push_back(item("T"+std::to_string(j)+".MID"));
 SD.files["/SONGS/DRUM"]=directory(entries);nextCalls=entryCloses=dirCloses=0;
 loadSongsFromFolder("/SONGS/DRUM",songList,songCount);
 assert(songCount==MAX_SONGS&&songListFullActive&&songListFullUntilMs==currentMs+2000);
 assert(nextCalls==MAX_SONGS+3&&entryCloses==nextCalls&&dirCloses==1);
 for(int j=0;j<MAX_SONGS;j++)
  assert(std::string(songList[j].base)=="S"+std::to_string(j)&&!songList[j].isAds);
 loadSongsFromFolder("/missing",songList,songCount);
 assert(songCount==0&&!songListFullActive);
}
void songTests(){
 clearSD();previewReads=0;previewPaths.clear();tempo.clear();
 SD.files["/SONGS/DRUM"]=directory({item("FIRST.MID"),item("SECOND.ADS"),item("IGNORE.TXT")});
 SD.files["/SONGS/MULTI"]=directory({item("MIXED.MID")});
 tempo["/SONGS/DRUM/FIRST.MID"]=120;
 tempo["/SONGS/DRUM/SECOND.ADS"]=170;
 tempo["/SONGS/MULTI/MIXED.MID"]=145;
 uiMode=UIMODE_SONGS_ROOT;songsRootCursor=0;
 step(0,true);assert(uiMode==UIMODE_SONGS_FILELIST&&songCount==2&&previewReads==0);
 assert(starts(lcd1,"FILE >"));
 step(1);assert(songsFileCursor==1&&previewReads==0);
 step(0,true);assert(uiMode==UIMODE_SONG_PLAY&&previewReads==1&&currentSongIsADS);
 assert(previewPaths.back()=="/SONGS/DRUM/SECOND.ADS"&&songBpm==170&&songReferenceBpm==170);
 // Redraws and changed user tempo must not trigger a file re-read or overwrite BPM.
 songBpm=155;size_t opens=SD.opens.size();
 for(auto state:{PLAYSTATE_IDLE,PLAYSTATE_PLAYING,PLAYSTATE_PAUSED}){
  playState=state;for(int k=0;k<8;k++)showSongPlayScreen();
  assert(lcd2.find("155")!=std::string::npos);
 }
 assert(previewReads==1&&songBpm==155&&SD.opens.size()==opens);
 // Back out and select MULTI: shared list rebuilt, no speculative read.
 uiMode=UIMODE_SONGS_FILELIST;step(0,false,false,true);
 assert(uiMode==UIMODE_SONGS_ROOT);
 step(1);step(0,true);assert(songCount==1&&previewReads==1);
 step(0,true);assert(previewReads==2&&songBpm==145&&!currentSongIsADS);
 // Failed preview must reset previous BPM; an empty list must not read at all.
 tempo.clear();uiMode=UIMODE_SONGS_FILELIST;step(0,true);
 assert(previewReads==3&&songBpm==0&&starts(lcd2,"BPM ----"));
 SD.files["/SONGS/MULTI"]=directory({});
 uiMode=UIMODE_SONGS_ROOT;step(0,true);assert(songCount==0&&previewReads==3);
 step(0,true);assert(uiMode==UIMODE_SONGS_FILELIST&&previewReads==3);
}
int main(){
 indexTests();sortTests();folderTests();songTests();
 std::cout<<"PASS: shared INDEX scan, fallback/header/row policies, bounds/cache, all stable genre sorts; directory early exit after first supported overflow; SONG reads only on selection, redraw preserves user BPM.\n";
}
'''
if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ubsan", action="store_true")
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        src, exe = Path(tmp)/"stage7.cpp", Path(tmp)/"stage7.exe"
        src.write_text(prefix + body + tests, encoding="utf-8")
        flags = ["-fsanitize=undefined", "-fno-sanitize-recover=all"] if args.ubsan else []
        subprocess.run(["g++", "-std=c++11", "-Wall", "-Wextra", "-O2", *flags,
                        "-I", str(d), str(src), "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
