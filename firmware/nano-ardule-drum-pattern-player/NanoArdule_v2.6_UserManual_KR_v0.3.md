# Nano Ardule Drum Pattern Player v2.6

사용설명서 v0.3 (KR) · 2026-12-20

Arduino Nano Every용 펌웨어 v2.6 · ADx v2.2 (ADP v2.2, ADS v0.1) 및 Standard MIDI File Type 0 지원.

v2.5a~g에서 개선한 기능을 통합한 버전이다. 본 설명서는 v2.6 소스와 v2.5g까지의 사용자 시험 기록에 맞춰 전체 현행화하였다. LCD의 파일명과 개수는 예시이며, v2.6 최종 보드 컴파일 및 전체 실기 회귀 시험은 별도로 수행한다.

## 1. 조작부

![Fritzing 배치도](NanoArdule_Wiring.png)

| 배치도 명칭 | 설명서 명칭 | 핀 |
|---|---|---|
| Rotary encoder | ENCODER | D2–D4 |
| LOAD/− | − | D8 |
| SAVE/+ | + | D7 |
| PLAY/PAUSE | PLAY | A3 |
| STOP/EXIT | STOP | D6 |
| SPLIT | INTERNAL 단축키 | D5 |
| PART SELECT | METRO 단축키 / 장르 정렬 | A6 |

인코더는 회전과 클릭을 구분한다. 길게 누르기 기준은 800 ms이며 ENCODER, D5, A6에 적용된다. D5/A6 짧게 누르기는 놓을 때, 길게 누르기는 누른 상태에서 한 번만 처리한다. D5/A6를 계속 누른 상태에서 STOP으로 복귀해도 같은 누름으로 재진입하지 않는다.

## 2. 전체 메뉴 구조

```text
MAIN
├─ PATTERNS → GENRE → PTTRN
│                     ├─ 클릭 → SGL (READY)
│                     └─ PLAY → ALL (즉시 재생)
├─ SONGS → DRUM / MULTI → FILE → SONG (대기)
├─ METRONOME → BPM / SIG / ACC (즉시 시작)
├─ INTERNAL → 내장 패턴 목록 → INT (READY)
├─ SETTINGS
│  ├─ Module Type
│  └─ Metronome Snd
└─ SD RETRY → 재초기화 확인

SGL / ALL / INT / SONG
  └─ ENCODER 길게 누르기 → DrumKit / Reverb
```

## 3. 전원 및 MAIN

```lcd
NanoArdule v2.6
 Ready to Play!
```

```lcd
MENU > PATTERNS
       SONGS
```

SD 초기화 성공 후 MAIN으로 진입한다. 인코더 회전 또는 +(D7)/−(D8)로 PATTERNS → SONGS → METRONOME → INTERNAL → SETTINGS → SD RETRY를 선택하고 클릭으로 진입한다. +는 다음 항목, −는 이전 항목으로 한 칸씩 이동하며 양 끝에서 멈춘다.

SD 초기화는 최대 3회 시도하며 시도 사이 250 ms 대기한다. 실패 시 다음 화면이 나타난다.

```lcd
SD INIT FAIL
ENC:Retry STOP
```

인코더를 클릭하면 재시도한다. STOP을 누르면 MAIN으로 이동하여 SD 카드 없이도 INTERNAL과 METRONOME을 사용할 수 있다. SD RETRY 메뉴 또는 SD 미인식 상태에서 PATTERNS/SONGS 선택 시 `SD Retry?` 확인 화면으로 진입한다. 장르가 없을 때 PATTERNS를 선택해도 이 화면을 표시한다. 클릭으로 SD 및 목록/캐시를 다시 초기화하고, STOP으로 MAIN에 복귀할 수 있다. 카드 탈착은 전원을 끈 상태에서 수행한다.

## 4. PATTERNS

### 4.1 장르 선택

```lcd
GENRE> RCK (24)
N↓     JAZ (18)
```

인코더 회전 또는 +/−로 장르 선택, 클릭으로 패턴 목록 진입, STOP으로 MAIN 복귀. A6 짧게 누르기로 N↓(개수 내림차순), N↑(오름차순), A>Z(알파벳순), Z<A(역순)를 전환한다. 정렬 변경 시 첫 항목으로 이동한다.

### 4.2 패턴 목록

```lcd
PTTRN> RCK_P001
       RCK_P002
```

인코더 회전 또는 +/−로 패턴 선택(양 끝에서 멈춤). 인코더 클릭은 SGL 준비, PLAY는 선택한 패턴부터 ALL 즉시 시작, STOP은 GENRE 복귀.

### 4.3 SGL — 단일 패턴

```lcd
READY> RCK P001
SGL 1/24 BPM120
```

- PLAY로 반복 재생을 시작하거나 정지한다. 다시 시작하면 처음부터 재생한다(SGL에는 일시정지/재개 기능이 없다).
- 인코더 회전으로 20~300 BPM 조절. +/−는 BPM이 아니라 다음/이전 패턴 이동이며 목록 양 끝에서 순환한다. READY에서는 선택만 변경하고, 재생 중이면 새 패턴을 처음부터 즉시 재생한다.
- 인코더 길게 누르기로 DrumKit/Reverb 진입. STOP으로 패턴 목록 복귀.

PATTERNS와 INTERNAL은 공통 연습 BPM(초기 120)을 사용한다. ADP 파일의 헤더 BPM이나 SONG의 BPM으로 덮어쓰지 않는다. 전원 재투입 시 연습 BPM은 초기화된다.

### 4.4 ALL — 연속 재생

```lcd
PLAY > RCK P001∞
ALL 1/24 BPM120
```

선택 패턴부터 장르의 마지막 패턴까지 각각 두 번 반복한다. PLAY로 일시정지/재개하며 일시정지 시 MIDI 음을 소거한다. 인코더로 BPM 조절, +/−로 다음/이전 패턴 이동(순환). 일시정지 중 +/−를 누르면 새 패턴을 즉시 재생한다. STOP은 목록 복귀이며, 마지막 패턴 종료 시에도 자동으로 목록으로 복귀한다.

## 5. SONGS

```lcd
SONGS> DRUM
       MULTI
```

DRUM은 `/SONGS/DRUM/`, MULTI는 `/SONGS/MULTI/`. 인코더 또는 +/−로 선택 후 클릭한다. 두 폴더는 목록 버퍼를 공유하며 선택한 폴더만 읽는다.

```lcd
FILE > SONG0001m
       SONG0002a
```

m은 MID, a는 ADS 파일을 뜻한다. 인코더 회전 또는 +/−로 파일 선택, 클릭으로 재생 준비. 파일 목록의 PLAY는 기능이 없다. STOP은 DRUM/MULTI 선택으로 복귀한다.

```lcd
SONG > SONG0001
BPM  120
```

- 실제 파일 선택 시에만 파일의 BPM을 처음 읽는다. 정상 MIDI에 템포 이벤트가 없으면 120 BPM을 사용한다. ADS는 헤더 BPM을 사용한다.
- PLAY로 재생/일시정지/재개, STOP으로 파일 목록 복귀. 곡이 끝나면 SONG 대기 화면에 남으며 다시 PLAY하면 처음부터 재생한다.
- +/−로 20~300 BPM 조절(준비, 재생, 일시정지 상태). 화면 갱신이나 DrumKit/Reverb 메뉴 복귀 때문에 사용자 BPM이 원래 값으로 되돌아가지 않는다. 파일을 다시 선택하면 파일 BPM으로 초기화한다. 인코더 회전은 기능 없음.
- 인코더 길게 누르기로 DrumKit/Reverb 진입. MIDI 파일 내 템포 변화는 사용자 설정 BPM에 대한 상대적 변화로 반영된다.
- Type 0 단일 트랙 PPQN 기반 MIDI 및 ADS v0.1 지원. Type 1/2는 `TYPE 0 ONLY`로 거부한다. 잘못된 타이밍은 `TIMING ERROR`, BPM을 읽지 못하면 `BPM ----`가 표시될 수 있으며 정상 재생 대상이 아니다.
- 최대 48개 지원 파일을 폴더 검색 순서대로 표시한다. 49번째 지원 파일이 확인되면 `SONG LIST FULL` 경고를 표시하고 탐색을 종료한다. 빈 목록에서는 재생할 수 없다.

ONESTOP.MID처럼 트랙 끝에 최종 EOT 표지가 있으면서 중간 EOT를 포함하는 파일도 호환 처리한다. 잘못된 트랙 경계와 이벤트 읽기는 방어하지만 모든 비표준 MIDI 파일의 재생을 보장하지 않는다.

## 6. METRONOME

```lcd
>BPM   SIG   ACC
 120   4/4   ON
```

MAIN 선택 또는 A6 길게 누르기로 진입 즉시 시작하며, 기존 재생은 중단된다. 기본값은 120 BPM, 4/4, ACC ON이다. 인코더 클릭으로 BPM/SIG/ACC 전환, 회전으로 선택한 값 변경, +/−로 BPM 변경(30~250). SIG는 2/4, 3/4, 4/4, 5/4, 7/4, ACC는 첫 박 강조 여부를 지정한다.

METRONOME 화면의 PLAY에는 시작/일시정지 기능이 없다. **STOP으로 메트로놈을 종료**하고 직전 화면과 선택을 복원한다. 기존 재생/일시정지 및 설정 음색 미리듣기는 자동 재개하지 않는다. ALL/SGL/INT는 READY, SONG은 대기 상태로 복귀한다. 메트로놈 BPM은 연습 및 SONG BPM과 독립적이다.

## 7. INTERNAL

```lcd
PTTRN> AFC_P020
       AFC_P021
```

내장 데이터 42개(AFC 9, BAL 11, BLU 22). MAIN의 INTERNAL 선택, MAIN에서 D5 짧게 누른 뒤 놓기, 또는 다른 화면에서 D5 길게 누르기로 목록에 진입한다. 이미 INTERNAL 브라우저 안에서는 D5 긴 누름을 무시한다. 기존 재생은 중단된다.

목록에서 인코더 또는 +/−로 선택, 클릭으로 INT READY 화면 진입, PLAY로 시작/정지. 목록의 PLAY는 무동작이며 ALL 연속재생은 없다. INT 플레이 화면에서는 인코더 BPM 조절, +/−로 다음/이전 패턴 순환 이동(SGL과 같은 규칙), 인코더 길게 누르기로 DrumKit/Reverb 진입. STOP으로 목록, 다시 STOP으로 MAIN 복귀. SD 카드 없이도 사용 가능하다.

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

회전으로 모듈 변경, 클릭으로 EEPROM 저장, STOP으로 SETTINGS 복귀. 클릭 없이 STOP을 누르면 현재 실행 중의 설정은 바뀔 수 있으나 EEPROM에는 저장하지 않는다.

### Metronome Snd

```lcd
>Bea 37 SideStk
 Acc 56 Cowbell
```

클릭으로 Bea/Acc 전환, 회전으로 MIDI Note 35~81 선택. 120 BPM으로 미리 듣기. 기본값은 Beat 37(Side Stick), Accent 56(Cowbell). STOP으로 두 음색을 EEPROM에 저장하고 복귀한다.

## 9. DrumKit / Reverb

```lcd
>DrumKit  Reverb
 Standard  Rv 4
```

SGL/ALL/INT/SONG 플레이 화면에서 인코더 길게 누르기로 진입한다. 메뉴 자체는 재생을 일시정지하지 않는다. 클릭으로 항목 전환, 회전으로 변경, STOP으로 이전 화면 복귀. DrumKit은 채널 10 Program Change, Reverb는 CC91(0~7 단계, 단계당 16, 기본 레벨 4 = 64). EEPROM에 저장하지 않는다.

## 10. 전체 조작 요약

| 화면 | 회전 | 클릭 | +/− | PLAY | STOP |
|---|---|---|---|---|---|
| MAIN | 이동 | 진입 | 이동 | — | — |
| SD RETRY | — | 재시도 | — | — | MAIN |
| GENRE | 이동 | 진입 | 이동 | — | MAIN |
| PTTRN | 이동 | SGL | 이동 | ALL 시작 | GENRE |
| SGL | BPM | — | 패턴 이동 | 시작/정지 | PTTRN |
| ALL | BPM | — | 패턴 이동 | 일시정지/재개¹ | PTTRN |
| SONGS | 이동 | 진입 | 이동 | — | MAIN |
| FILE | 이동 | 진입 | 이동 | — | SONGS |
| SONG | — | — | BPM | 시작/일시정지/재개 | FILE |
| METRO | 값 변경 | 항목 전환 | BPM | — | 이전 화면 |
| INTERNAL 목록 | 이동 | INT READY | 이동 | — | MAIN |
| INT | BPM | — | 패턴 이동 | 시작/정지 | INTERNAL 목록 |
| SETTINGS | 이동 | 진입 | — | — | MAIN |
| Module Type | 변경 | 저장 | — | — | SETTINGS |
| Metronome Snd | 변경 | 항목 전환 | — | — | 저장/복귀 |
| DrumKit/Reverb | 변경 | 항목 전환 | — | — | 이전 화면 |

¹ 메트로놈 복귀 후 ALL READY 상태에서는 PLAY로 새로 시작한다. 길게 누르기 단축키는 1절, 6~7절, 9절 참조.

## 11. SD 카드 구조 및 재생 제한

```text
microSD/
├── PATTERNS/
│   ├── INDEX.TXT
│   └── RCK_P001.ADP
├── SYSTEM/
│   └── INDEX.TXT (대체 경로, 선택)
└── SONGS/
    ├── DRUM/
    │   └── SONG0001.MID
    └── MULTI/
        └── SONG0002.ADS
```

INDEX.TXT는 PATTERNS 경로 우선, 없으면 SYSTEM 경로를 사용한다. ADP 파일은 PATTERNS에 둔다. 파일명은 영문·숫자·밑줄을 사용한 8.3 형식을 권장한다. 장르는 최대 16개, 장르별 패턴 집계는 최대 255개다.

ADP v2.2(ADP2, 버전 코드 22)는 4/4 두 마디, 최대 12 슬롯, 최대 48 스텝, 페이로드 512 B, 최대 재생 이벤트 128개를 지원한다(무음 슬롯은 이벤트 수에서 제외). INTERNAL은 별도 압축된 한 마디 패턴을 사용한다. ADP의 원본 ADT CRC는 바이너리 페이로드 CRC가 아니므로 펌웨어에서 재계산하지 않으며, 파일 구조와 길이를 검증한다.

| LCD 오류 | 의미 및 조치 |
|---|---|
| PATTERN ERROR / EVENT LIMIT 128 | 재생 이벤트 한도 초과. 패턴을 편집하여 이벤트 수를 줄인다. |
| PATTERN ERROR / PAYLOAD LIMIT | 페이로드 버퍼 한도 초과. 패턴을 줄인다. |
| PATTERN ERROR / BAD PATTERN DATA | 헤더, 길이 또는 데이터 구조 오류. ADP v2.2 파일을 다시 생성한다. |
| PATTERN ERROR / NO EVENTS | 재생할 타격 없음. 패턴을 확인한다. |
| PATTERN ERROR / FILE READ ERROR | 파일 또는 SD 접근 실패. 경로와 카드 상태 확인, 필요시 SD RETRY. |
| TYPE 0 ONLY | MIDI Type 0으로 변환한다. |
| TIMING ERROR / BPM ---- | 파일의 타이밍·형식·읽기 상태 확인. |
| SONG LIST FULL | 폴더의 지원 파일 수를 48개 이하로 줄인다. |
| SD INIT FAIL / SD Retry? | 인코더로 재시도 또는 STOP으로 MAIN 복귀. |

## 12. v2.6 최종 동작 검증 체크리스트

아래는 새로운 v2.6 빌드에서 사용할 체크리스트이다. 기존 시험의 성공 기록은 Known Issues 문서에 보존하며, 여기에는 새 시험 결과를 기록한다.

### 기본 조작 및 SD

- [ ] NanoArdule v2.6 시작 화면 및 MAIN 6항목
- [ ] MAIN 인코더와 +/− 이동, 양 끝 정지
- [ ] 정상 SD 부팅 및 SD RETRY
- [ ] SD 없는 부팅, STOP 복귀 및 수동 재시도, INTERNAL/METRONOME 사용
- [ ] 빈 장르/폴더에서 안전하게 목록 복귀

### PATTERNS

- [ ] 장르 개수, 네 가지 정렬과 목록 이동
- [ ] SGL READY, 반복 재생, 정지 및 재시작
- [ ] 인코더 BPM 변경 및 곡 재생 후 연습 BPM 유지
- [ ] READY/재생 중 +/− 패턴 이동과 양 끝 순환
- [ ] ALL 각 두 번 반복, 패턴 이동, 일시정지/재개 및 음 소거
- [ ] ALL 일시정지 중 패턴 이동, 마지막 패턴 자동 종료, STOP 복귀
- [ ] ADP 128/129개 이벤트, 잘못된 파일 및 페이로드 초과 처리

### SONGS

- [ ] DRUM/MULTI 전환, m/a 파일 표시 및 빈 목록
- [ ] 48개/49개 파일 목록 한도 및 경고
- [ ] Type 0 MID와 ADS 재생, Type 1/2 거부
- [ ] ONESTOP.MID 1분 5초 이후 및 곡 끝까지 재생
- [ ] BPM 변경(준비/재생/일시정지), 메뉴 복귀 후 유지
- [ ] 일시정지/재개, 곡 종료 후 대기 및 다시 PLAY
- [ ] STOP으로 파일 목록 복귀

### METRONOME

- [ ] MAIN 및 A6 길게 누르기 즉시 시작
- [ ] BPM 30~250, 다섯 박자, ACC 전환
- [ ] STOP으로 진입 전 화면·선택 복원, 기존 재생 자동 재개 없음
- [ ] A6를 계속 누른 상태에서 STOP 후 재진입 없음

### INTERNAL

- [ ] MAIN 및 D5 단축키 진입
- [ ] 목록/READY에서 자동 재생 없음, PLAY로 시작
- [ ] 42개 내장 패턴 이름·순서·타격 및 BPM 확인
- [ ] +/− 이동, STOP 단계별 복귀, D5 계속 누른 상태에서 재진입 없음
- [ ] SD 정상/미삽입 상태에서 동작

### SETTINGS / DrumKit / Reverb

- [ ] 모듈 선택과 클릭 저장, 전원 재투입 후 유지
- [ ] Beat/Accent 변경 및 미리 듣기, STOP 저장, 재부팅 후 유지
- [ ] DrumKit/Reverb 변경 및 이전 화면 복귀
- [ ] METRONOME 단축키로 설정 하위 화면 복원

## 13. 개발 및 검증 상태

7차 개선판 v2.5g까지 21개 문제 항목의 코드 수정 또는 명세 확인이 완료되었으며 사용자 보고에 따라 v2.5g 컴파일 및 대상 기능 동작이 확인되었다. v2.6 승격에서는 펌웨어 버전 문자열만 변경한다. ADx v2.3 전환은 이후 별도 단계이며 현재 파일 형식과 재생 로직은 유지한다. 상세 이력과 남은 시험은 Known Issues 및 Optimization Report를 참조한다.

## 14. 자료 및 한계

분석 기준: 최신 첨부 펌웨어(검증된 v2.5g 기반 v2.6)와 기존 Fritzing 배치도. 배치도는 기존 HTML 설명서에 포함된 원본을 그대로 사용하였다. 이 매뉴얼의 LCD는 예시이며 소스 분석/호스트 시험은 실제 기기에서의 최종 회귀 시험을 대신하지 않는다.
