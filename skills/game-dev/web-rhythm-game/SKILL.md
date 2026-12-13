---
name: web-rhythm-game
description: 브라우저(HTML5 캔버스)로 2D 리듬 게임을 만들거나 고칠 때 사용. 박자 분석·채보 자동 생성, 판정·점수·게이지·랭크 밸런스, 난이도 곡선, 타격감·콤보 연출(juice), 오디오 동기화, 모바일 성능·메모리 최적화, 자동 플레이 테스트. web rhythm game, beatmap/chart generation, BPM detection, judgement timing, hit feedback, combo effects, osu/taiko/DJMAX style.
metadata:
  category: game-dev
  tags: [rhythm-game, 리듬게임, html5, canvas, web-audio, beat-detection, 채보, 판정, juice, 타격감, playwright, mobile]
  version: 1.2.0
  status: stable
  source: https://github.com/kosj/gawibawi-beat
---

# 웹 리듬 게임 만들기

웹캠 가위바위보 리듬 게임 **가위바위비트**(kosj/gawibawi-beat)를 만들며 검증한 구조·수치·도구를 정리한 스킬입니다.
입력 방식(키보드·터치·카메라)과 상관없이 쓸 수 있고, 카메라 손동작 입력은 `webcam-hand-gesture` 스킬, itch.io 출시는 `itch-io-html5-release` 스킬과 함께 씁니다.

## 언제 쓰나

- "리듬 게임 만들어줘", "음악에 맞춰 노트가 내려오는 게임", "채보 자동 생성", "BPM 분석", "판정이 안 맞아"
- 콤보·타격감 연출을 키우거나("빵빵 터지게"), 난이도·밸런스를 잡을 때
- 리듬 게임이 폰에서 느리거나 메모리를 많이 쓸 때

## 준비물

- 정적 웹 페이지(빌드 도구 없이 ES 모듈로 충분). 로컬 확인은 `python3 -m http.server`
- 채보 굽기: Node 18+, ffmpeg
- 자작 음악: Python 3 + numpy (`scripts/synth.py`)
- 테스트: `pip install playwright && playwright install chromium`

## 들어 있는 코드 (`scripts/`)

| 파일 | 하는 일 |
|---|---|
| `analyzer.js` | 모노 PCM → BPM·박 위치·첫 강박·박별 에너지. 브라우저(내 음악 불러오기)와 Node에서 같은 코드 |
| `chart.js` | 분석 결과 → 난이도별 노트(마디 셀 패턴·난이도 곡선·모티프·홀드·동시 노트·한 손 모드), 판정 범위·게이지·점수·랭크 표(`DIFFS`, `SCORE`, `rankOf`) |
| `bake.mjs` | 곡 목록을 ffmpeg로 디코드해 분석·채보 통계를 `songs-data.js`로 굽는다(게임 시작 때 분석 대기 없음) |
| `audio-engine.js` | Web Audio 시계(`now()`, `songTimeAt()`), 곡 재생·일시정지, 효과음 합성(타격·콤보 고지·도장·틱), 아나운서 음성(우선순위·음악 줄이기), 미리듣기 스트리밍 |
| `juice.js` | 타격·콤보 고지·PERFECT 연속·콤보 끊김·점수 날리기·곡 끝 연출 모듈(캔버스 2D, 의존성 없음). 화면 전체 번쩍임은 `overlay` 옵션으로 DOM 레이어에(권장). `juice-demo.html`로 바로 확인(`?canvas=1`은 캔버스에 그리는 옛 방식) |
| `synth.py` | 템포를 정확히 아는 자작곡 렌더러(킥·스네어·베이스·리드·패드) — 저작권 걱정 없는 기본 곡 |
| `subset_fonts.py` | 한글 웹 글꼴을 화면에 쓰는 글자만 남겨 줄이기(700KB → 190KB) |
| `range_server.py` | Range 요청을 지원하는 시험용 정적 서버(음원 미리듣기 건너뛰기 확인용) |

## 작업 순서

1. **틀 정하기.** 레인 수, 입력 방식(키보드·터치·카메라), 노트 종류(탭·홀드·동시), 화면 방향(폰 세로 우선이면 레인을 세로로).
   카메라 입력이면 판정 범위를 넓히고(아래 표), 터치·키보드는 `PRECISE_INPUT_SCALE`(0.7)로 좁힌다.
2. **음악 확보.** 우선순위: 자작(`synth.py`) → 생성 AI 음원(요금제의 상업적 이용 조건 확인) → 무료 음원(CC0/CC-BY, 출처 표기).
   자세히: [references/audio-and-music.md](references/audio-and-music.md)
3. **박자 분석·채보 굽기.** `node scripts/bake.mjs songs.json <웹 루트>` → 난이도별 `Lv`, 노트 수, 초당 노트(nps), 최고 밀도(peak), 구간별 곡선이 출력된다.
   쉬움 nps 1~1.3, 보통 1.7~2, 어려움 2.4~2.8 정도가 카메라 입력 기준 무난했다. 자작곡은 `exact`(bpm·offset)를 넣어 분석 오차를 없앤다.
   자세히: [references/charting-and-balance.md](references/charting-and-balance.md)
4. **게임 루프.** 시간은 항상 오디오 시계(`audio.now()`)로 재고, 입력 시각은 `songTimeAt(event.timeStamp)`로 곡 시간에 맞춘다. 노트 상태: 대기 → (홀드 중) → 판정 완료.
   보정값(입력 지연)은 설정에서 고치게 하고 자동 보정(메트로놈에 맞춘 짧은 보정 판의 평균 오차)을 제공한다.
   자세히: [references/architecture.md](references/architecture.md)
5. **판정·점수·게이지.** `chart.js`의 표를 그대로 시작점으로 쓰고, 테스트 플레이로 조정한다.
6. **연출.** `juice.js`의 단계(타격 → 콤보 고지 → PERFECT 연속 → 곡 끝 → 결과 도장)를 붙인다. 잘했을 때 피드백은 "작은 성공은 짧고 자주, 큰 성공은 크고 드물게".
   자세히: [references/feedback-juice.md](references/feedback-juice.md)
7. **화면·다국어.** 세로·가로·낮은 높이(가로 폰 360px 안팎)에서 버튼이 잘리지 않게 `@media (max-height:520px)`와 가로 배치를 따로 둔다. 문구는 `data-i18n` 사전으로 분리(영어 기본, `?lang=ko`).
8. **성능·메모리.** 픽셀 예산으로 DPR을 정하고, 정적 레이어는 캐시, `shadowBlur`·`backdrop-filter` 금지, 디코딩한 곡은 하나만 남긴다.
   자세히: [references/performance-mobile.md](references/performance-mobile.md)
9. **테스트.** `?auto=1`(자동 연주) 훅을 넣고 Playwright로 스크린샷·성능·결과 화면을 확인한다.
   자세히: [references/testing.md](references/testing.md)
10. **배포.** GitHub Pages(`.nojekyll`, main 루트) 또는 itch.io(`itch-io-html5-release` 스킬).

## 핵심 수치(가위바위비트 기준 시작점)

| 난이도 | 판정 ms (PERFECT/GREAT/GOOD) | 노트 접근 시간 | 미스 게이지 감소(PERFECT 대비) |
|---|---|---|---|
| EASY | 110 / 180 / 280 | 2.3초 | 2.5배 |
| NORMAL | 90 / 150 / 240 | 1.9초 | 4배 |
| HARD | 70 / 120 / 200 | 1.55초 | 5.5배 |

- 위는 카메라 입력 기준. 터치·키보드는 ×0.7.
- 점수 1,000,000 = 정확도 95% + 최대 콤보 5%. 랭크 S+ 99만, S 95만, A 88만, B 78만, C 65만.
- 게이지 50%에서 시작, 전부 PERFECT면 곡의 40% 지점에서 가득, 70% 이상으로 끝나면 클리어.
- 콤보 고지 10·25·50·75·100·150…, 피버 단계 10/25/50/100.

## 관문

앞 단계의 관문을 통과하기 전에는 다음 단계로 넘어가지 않는다.

| 단계 | 통과 기준 | 확인 방법 |
|---|---|---|
| 3 채보 | 쉬움 첫 30초에 동시 노트와 빠른 전환이 없다 | `scripts/bake.mjs` 출력의 curve |
| 4 게임 루프 | 모든 시간 계산이 오디오 시계 기준이고, 입력 지연 보정값과 자동 보정이 있다 | 코드에서 rAF 시간·Date 사용 찾기, 보정 판 자동 연주([references/testing.md](references/testing.md)) |
| 7 화면 | 폰 세로·가로·데스크톱에서 모든 버튼이 화면 안에 있다 | Playwright 화면 크기 테스트 |
| 8 성능 | CPU 4배 느리게에서 30fps 이상, 곡을 여러 개 넘겨도 메모리는 한 곡 분량, 배경·카메라·화면 전체 번쩍임을 캔버스에 매 프레임 그리지 않는다 | Playwright 성능·메모리 테스트, [references/performance-mobile.md](references/performance-mobile.md) '레이어로 나누기' |
| 9 테스트 | 자동 연주로 연출과 결과 화면이 겹치지 않고 순서대로 나온다 | `?auto=1` + Playwright 스크린샷 |
| 10 배포 | 쓴 라이브러리·글꼴·음원·이미지가 모두 목록에 있다 | `THIRD_PARTY_NOTICES.md`, `game-dev/itch-io-html5-release`의 관문 |

## 확인 목록

- [ ] 모든 시간 계산이 오디오 시계 기준(rAF 시간·Date 금지)
- [ ] 입력 지연 보정값 + 자동 보정이 있다
- [ ] 쉬움 첫 30초에 동시 노트·빠른 전환이 없다(bake 출력의 curve 확인)
- [ ] 좋은 판정·콤보 고지·곡 끝에 소리+화면+진동이 함께 있고, 흔들림은 설정에서 끌 수 있다(prefers-reduced-motion 존중)
- [ ] 폰 세로·가로·데스크톱에서 버튼이 잘리지 않는다
- [ ] 폰 성능 흉내(CPU 4배 느리게)에서 30fps 이상
- [ ] 곡 여러 개를 넘겨 봐도 메모리가 한 곡 분량만 늘어난다
- [ ] 사용한 라이브러리·글꼴·음원·이미지의 라이선스를 `THIRD_PARTY_NOTICES.md`에 적었다

## 참고 자료

- [references/architecture.md](references/architecture.md) — 시계·루프·노트 수명·입력·보정·홀드
- [references/charting-and-balance.md](references/charting-and-balance.md) — 박자 분석 원리, 채보 생성 규칙, 난이도 곡선, 밸런스 조정법
- [references/feedback-juice.md](references/feedback-juice.md) — 타격감·콤보·결과 연출 단계와 타이밍
- [references/performance-mobile.md](references/performance-mobile.md) — 렌더링·메모리·로딩 최적화, 모바일 화면
- [references/audio-and-music.md](references/audio-and-music.md) — 오디오 엔진, 음악·효과음·음성 만들기(VARCO Sound 포함), 라이선스
- [references/testing.md](references/testing.md) — 자동 연주 훅, Playwright 테스트 패턴, 성능 측정
- `lessons.yaml` — 겪은 문제, 반영한 곳, 겪은 횟수. 새 작품을 시작할 때 먼저 훑고, 같은 문제를 다시 겪으면 횟수를 올린다
