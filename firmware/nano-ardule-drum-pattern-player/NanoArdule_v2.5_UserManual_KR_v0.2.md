# Nano Ardule Drum Pattern Player v2.5

사용설명서 v0.2 (KR) · 2026-12-13

v0.2 초안에 2026-12-20 v2.5f의 MAIN/D5/A6/메트로놈 관련 동작만 부분 반영하였다. 나머지 절은 기존 초안이며 전체 현행화는 v0.3에서 수행한다. LCD의 파일명과 개수는 예시이고 v2.5f 실기 검증은 남아 있다.

## 1. 조작부

![Fritzing 배치도](NanoArdule_Wiring.png)

| 배치도 명칭 | 설명서 명칭 | 핀 |
|---|---|---|
| Rotary encoder | ENCODER | D2–D4 |
| LOAD/− | − | D8 |
| SAVE/+ | + | D7 |
| PLAY/PAUSE | PLAY | A3 |
| STOP/EXIT | STOP | D6 |
| SPLIT | INTERNAL | D5 |
| PART SELECT | METRO | A6 |

길게 누르기 기준은 800 ms. ENCODER, INTERNAL(D5), METRO(A6)에 적용된다. D5/A6 짧게 누르기는 놓을 때, 길게 누르기는 누른 상태에서 한 번만 처리한다. 버튼을 계속 누른 상태에서 STOP으로 복귀해도 다시 진입하지 않는다.

## 2. 전체 메뉴 구조

```mermaid
flowchart TD
 M[MAIN] --> P[PATTERNS] --> G[GENRE] --> L[PTTRN]
 L --> S[SGL]
 L --> A[ALL]
 M --> O[SONGS] --> D[DRUM / MULTI] --> F[FILE] --> Y[SONG]
 M --> T[METRONOME] --> B[BPM / SIG / ACC]
 M --> I[INTERNAL] --> IL[내장 패턴 목록] --> IR[READY]
 M --> E[SETTINGS]
 E --> U[Module Type]
 E --> V[Metronome Snd]
 S -. 길게 클릭 .-> K[DrumKit / Reverb]
 A -. 길게 클릭 .-> K
 Y -. 길게 클릭 .-> K
```

## 3. 전원 및 MAIN

```lcd
Nano Ardule v2.5
ADP singleBuf
```

```lcd
MENU > PATTERNS
       SONGS
```

SD 초기화 성공 후 MAIN으로 진입한다. 인코더 회전 또는 +(D7)/−(D8)로 PATTERNS → SONGS → METRONOME → INTERNAL → SETTINGS → SD RETRY를 선택하고 클릭으로 진입한다. +는 다음 항목, −는 이전 항목으로 한 칸씩 이동하며 양 끝에서 멈춘다.

## 4. PATTERNS

### 4.1 장르 선택

```lcd
GENRE> RCK (24)
N↓     JAZ (18)
```

인코더 회전으로 장르 선택, 클릭으로 패턴 목록 진입, STOP으로 MAIN 복귀. A6 짧게 누르기로 N↓(개수 내림차순), N↑(오름차순), A>Z(알파벳순), Z<A(역순) 전환. 정렬 변경 시 첫 항목으로 이동한다.

### 4.2 패턴 목록

```lcd
PTTRN> RCK_P001
       RCK_P002
```

인코더 클릭은 SGL 준비, PLAY는 ALL 즉시 시작, STOP은 GENRE 복귀.

### 4.3 SGL

```lcd
READY> RCK_P001
SGL 1/24 BPM120
```

PLAY로 반복 재생 및 정지. 다시 시작하면 처음부터 재생한다. 인코더 회전 및 +/−로 20~300 BPM 조절. 인코더 길게 누르면 DrumKit/Reverb. STOP으로 패턴 목록 복귀.

### 4.4 ALL

```lcd
PLAY > RCK_P001∞
ALL 1/24 BPM120
```

선택 패턴부터 마지막까지 각 패턴을 두 번 반복한다. PLAY는 일시정지/재개, 인코더는 BPM, +/−는 다음/이전 패턴, STOP은 목록 복귀. 마지막 패턴 종료 후 목록으로 돌아간다.

## 5. SONGS

```lcd
SONGS> DRUM
       MULTI
```

DRUM은 `/SONGS/DRUM/`, MULTI는 `/SONGS/MULTI/`. 인코더로 선택 후 클릭한다.

```lcd
FILE > SONG0001m
       SONG0002a
```

m은 MID, a는 ADS. 인코더 클릭으로 재생 준비. 파일 목록에서 PLAY는 기능 없음.

```lcd
SONG > SONG0001
BPM  120
```

PLAY로 재생/일시정지/재개, STOP으로 파일 목록 복귀. 인코더 길게 누르면 DrumKit/Reverb. 인코더 회전은 기능 없음. +/− BPM 변경은 화면 갱신 시 원래 값으로 덮이는 문제를 검증해야 한다.

## 6. METRONOME

```lcd
>BPM   SIG   ACC
 120   4/4   ON
```

MAIN 선택 또는 A6 길게 누르기로 즉시 시작. 기존 재생은 중단된다. 클릭으로 BPM/SIG/ACC 전환, 회전으로 값 변경, +/−로 BPM 변경. SIG는 2/4, 3/4, 4/4, 5/4, 7/4. STOP으로 직전 화면(재생 화면, 설정 하위 메뉴 등)과 선택을 복원한다. 기존 재생 및 음색 미리듣기는 자동 재개하지 않는다. ALL/SGL/INTERNAL은 READY, SONG은 대기 상태로 돌아간다.

## 7. INTERNAL

```lcd
PTTRN> AFC_P020
       AFC_P021
```

내장 데이터 42개(AFC 9, BAL 11, BLU 22). MAIN의 INTERNAL 선택 또는 MAIN에서 D5 짧게 누른 뒤 놓기, 다른 화면에서 D5 길게 누르기로 패턴 목록에 진입한다. 이미 INTERNAL 브라우저 안에서는 긴 누름을 무시한다. 목록에서 인코더 클릭으로 READY 화면에 진입하고 PLAY로 재생한다. STOP은 READY에서 목록으로, 목록에서 MAIN으로 복귀한다(SD 카드 없이도 가능).

## 8. SETTINGS

```lcd
>Module Type
 Metronome Snd
```

### Module Type

```lcd
>SAM9703
 SC-8820
```

회전으로 모듈 변경, 클릭으로 EEPROM 저장, STOP으로 복귀. 클릭 없이 STOP을 누르면 EEPROM에 저장하지 않는다.

### Metronome Snd

```lcd
>Bea 37 SideStk
 Acc 56 Cowbell
```

클릭으로 Bea/Acc 전환, 회전으로 MIDI Note 35~81 선택. 120 BPM으로 미리 듣기. STOP으로 EEPROM 저장 및 복귀.

## 9. DrumKit / Reverb

```lcd
>DrumKit  Reverb
 Standard  Rv 4
```

SGL/ALL/SONG 화면에서 인코더 길게 누르기로 진입. 클릭으로 항목 전환, 회전으로 변경, STOP으로 복귀. DrumKit은 채널 10 Program Change, Reverb는 CC91 (0~7 단계, 단계당 16, 기본 64). EEPROM에 저장하지 않는다.

## 10. 전체 조작 요약

| 화면 | 회전 | 클릭 | +/− | PLAY | STOP |
|---|---|---|---|---|---|
| MAIN | 이동 | 진입 | 이동 | — | — |
| GENRE | 이동 | 진입 | — | — | MAIN |
| PTTRN | 이동 | SGL | — | ALL | GENRE |
| SGL | BPM | — | BPM | 시작/정지 | PTTRN |
| ALL | BPM | — | 패턴 이동 | 일시정지/재개 | PTTRN |
| SONGS | 이동 | 진입 | — | — | MAIN |
| FILE | 이동 | 진입 | — | — | SONGS |
| SONG | — | — | 검증 필요 | 재생/일시정지 | FILE |
| METRO | 값 변경 | 항목 전환 | BPM | — | 이전 상태 |
| INTERNAL 목록 | 이동 | READY | 이동 | — | MAIN |
| SETTINGS | 이동 | 진입 | — | — | MAIN |
| Module Type | 변경 | 저장 | — | — | SETTINGS |
| Metronome Snd | 변경 | 항목 전환 | — | — | 저장/복귀 |
| DrumKit/Reverb | 변경 | 항목 전환 | — | — | 이전 화면 |

## 11. SD 카드 구조

```text
microSD/
├── PATTERNS/
│   ├── INDEX.TXT
│   └── RCK_P001.ADP
└── SONGS/
    ├── DRUM/
    │   └── SONG0001.MID
    └── MULTI/
        └── SONG0002.ADS
```

## 12. 동작 검증 체크리스트

### 기본 조작

- [ ] 시작 화면
- [ ] MAIN 다섯 항목
- [ ] 인코더 이동
- [ ] MAIN +/− 미작동

### PATTERNS

- [ ] 장르 개수
- [ ] 정렬 네 가지
- [ ] READY 표시
- [ ] SGL 반복
- [ ] SGL 정지 및 재시작
- [ ] BPM 변경
- [ ] ALL 두 번 반복
- [ ] ALL 패턴 이동
- [ ] ALL 일시정지/재개
- [ ] ALL 자동 종료
- [ ] STOP 후 목록 복귀

### SONGS

- [ ] DRUM/MULTI 선택
- [ ] m/a 표시
- [ ] MID 재생
- [ ] ADS 재생
- [ ] 일시정지/재개
- [ ] STOP 복귀
- [ ] BPM 변경 여부

### METRONOME

- [ ] 즉시 시작
- [ ] A6 길게 진입
- [ ] BPM 변경
- [ ] 다섯 박자
- [ ] ACC 전환
- [ ] STOP 복귀 및 LCD 복원

### INTERNAL

- [ ] MAIN 진입
- [ ] D5 진입
- [ ] 목록에서는 자동 재생하지 않고 READY에서 PLAY로 재생
- [ ] SD 정상/미삽입 상태에서 STOP 복귀
- [ ] SD 없이 부팅

### SETTINGS

- [ ] 모듈 변경 및 저장
- [ ] 음색 미리 듣기
- [ ] STOP 음색 저장
- [ ] 전원 재투입 후 유지
- [ ] DrumKit 변경
- [ ] Reverb 변경
- [ ] STOP 복귀

## 13. 개선 및 검증 필요 사항

| 항목 | 검증 내용 |
|---|---|
| INTERNAL | 내장 패턴 재생 및 D5를 누른 상태에서 STOP 복귀 후 재진입 방지 |
| SONG BPM | 화면 갱신 시 원래 BPM으로 복원 여부 |
| METRONOME | A6 길게 누름 후 STOP, 직전 LCD 복원 및 재생 미재개 |
| ALL 종료 | playState 초기화 |
| ALL 일시정지 | MIDI 음 소거 |
| 빈 목록 | 선택 범위 검사 |
| +/− | MAIN D7/D8 한 칸 이동 및 양 끝 정지 실기 확인 |

## 14. 자료 및 한계

분석 기준: nano-ardule-drum-pattern-player(1).zip 및 Fritzing 배치도. 이전 대화에서 작성한 v0.2 설명서를 파일용으로 재구성하였다. 정적 분석 결과는 실제 기기에서 확인해야 하며 LCD 예시는 실제 화면과 다를 수 있다.
