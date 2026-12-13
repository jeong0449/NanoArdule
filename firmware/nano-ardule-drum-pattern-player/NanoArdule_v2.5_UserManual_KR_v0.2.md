# Nano Ardule Drum Pattern Player v2.5

사용설명서 v0.2 (KR) · 2026-12-13

현행 펌웨어 동작 검증용. LCD의 파일명과 개수는 예시이며 실제 기기 시험 및 컴파일 검증은 하지 않았다.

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

길게 누르기 기준은 800 ms. ENCODER와 METRO에 적용된다.

## 2. 전체 메뉴 구조

```mermaid
flowchart TD
 M[MAIN] --> P[PATTERNS] --> G[GENRE] --> L[PTTRN]
 L --> S[SGL]
 L --> A[ALL]
 M --> O[SONGS] --> D[DRUM / MULTI] --> F[FILE] --> Y[SONG]
 M --> T[METRONOME] --> B[BPM / SIG / ACC]
 M --> I[INTERNAL: 미구현]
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

SD 초기화 성공 후 MAIN으로 진입한다. 인코더 회전으로 PATTERNS → SONGS → METRONOME → INTERNAL → SETTINGS 선택, 클릭으로 진입한다. +/−는 목록 이동에 사용하지 않는다.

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

MAIN 선택 또는 A6 길게 누르기로 즉시 시작. 기존 재생은 중단된다. 클릭으로 BPM/SIG/ACC 전환, 회전으로 값 변경, +/−로 BPM 변경. SIG는 2/4, 3/4, 4/4, 5/4, 7/4. STOP으로 이전 UI 상태 복귀(자동 재생 재개 없음).

## 7. INTERNAL

```lcd
INTERNAL MODE
Built-in Pattern
```

내장 데이터 42개(AFC 9, BAL 11, BLU 22)가 있으나 현행 코드에서 재생은 미구현으로 판단된다. MAIN 또는 D5로 진입. SD 정상일 때 STOP으로 MAIN 복귀, SD 실패 시 화면 유지. 실제 기기에서 확인 필요.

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
| MAIN | 이동 | 진입 | — | — | — |
| GENRE | 이동 | 진입 | — | — | MAIN |
| PTTRN | 이동 | SGL | — | ALL | GENRE |
| SGL | BPM | — | BPM | 시작/정지 | PTTRN |
| ALL | BPM | — | 패턴 이동 | 일시정지/재개 | PTTRN |
| SONGS | 이동 | 진입 | — | — | MAIN |
| FILE | 이동 | 진입 | — | — | SONGS |
| SONG | — | — | 검증 필요 | 재생/일시정지 | FILE |
| METRO | 값 변경 | 항목 전환 | BPM | — | 이전 상태 |
| INTERNAL | — | — | — | — | MAIN (SD 정상) |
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
- [ ] PLAY 미작동
- [ ] SD 정상 STOP 복귀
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
| INTERNAL | 내장 데이터와 재생 기능 연결 |
| SONG BPM | 화면 갱신 시 원래 BPM으로 복원 여부 |
| METRONOME | 종료 후 LCD 복원 |
| ALL 종료 | playState 초기화 |
| ALL 일시정지 | MIDI 음 소거 |
| 빈 목록 | 선택 범위 검사 |
| +/− | 메뉴 이동 지원 여부 |

## 14. 자료 및 한계

분석 기준: nano-ardule-drum-pattern-player(1).zip 및 Fritzing 배치도. 이전 대화에서 작성한 v0.2 설명서를 파일용으로 재구성하였다. 정적 분석 결과는 실제 기기에서 확인해야 하며 LCD 예시는 실제 화면과 다를 수 있다.
