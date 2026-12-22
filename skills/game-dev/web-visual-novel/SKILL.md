---
name: web-visual-novel
description: 브라우저에서 하는 비주얼 노벨(웹 VN, 선택지·멀티 엔딩 스토리 게임)을 기획부터 출시까지 만들거나 고칠 때 사용. 대본 문법과 변환, 단일 HTML 엔진, 한·영·일 번역과 줄 번호 다시 연결, AI 장면·표정 그림, Live2D처럼 숨 쉬고 고개 돌리는 캐릭터(WebGL), 깊이 있는 2.5D 배경, 손으로 하는 연출(길게 누르기·문지르기·속마음 보기), 배경음·효과음, 자동 플레이 테스트, 장면 순서 대조표, 출시용 스크린샷, GitHub Pages·itch.io 출시.
metadata:
  category: game-dev
  tags: [visual-novel, web-game, html5, branching-story, i18n, playwright, varco, elevenlabs, itch.io, github-pages, webgl, live2d-style, parallax, depth, interactive]
  version: 1.5.0
  status: stable
  source: "https://github.com/kosj/novel-farther (완성작, 엔진 원본)"
---

# 웹 비주얼 노벨 만들기

'우리 아빠'(17장, 선택지 72개, 엔딩 4개, 장면 129장 + 컷 115장, 표정 14세트 × 16종, 한·영·일)를 만들고 출시하며 검증한 절차다.
'무명검'(서장+6장, 엔딩 4개, 움직이는 스탠딩 5명, 3D 전투 7회)에서 시작 키트에 스탠딩 무대·멈추는 연출·먹 번짐 전환을 더했다.
대본 한 벌로 웹 게임, 3개 국어, 그림, 소리, 자동 테스트, itch.io 출시까지 이어진다.

```
대본(작가) ─ 변환·검사 ─ 번역 ┐
캐릭터 시트 ─ 장면·컷 ─ 검수 ├─ 빌드(index.html 하나) ─ 자동 플레이 ─ GitHub Pages · itch.io
소리 목록 ─ 음악·효과음      ┘
```

## 언제 쓰나

- 새 웹 비주얼 노벨을 시작한다.
- 진행 중인 작품의 대본·그림·번역·엔진을 고친다.
- 출시 전 점검, 출시 후 수정 빌드를 올린다.

## 준비물

- **시작 키트 `assets/starter/`**: 엔진(`tools/engine.html`), 빌드(`tools/build.py`), 자리표시 그림·소리(`tools/placeholders.py`), 설정 `game.json`, 예제 대본(2장, 엔딩 2개, 한·영·일 번역). 작품마다 바뀌는 것은 모두 `game.json`·`script/`·`i18n/strings.json`에 있다. 사용법은 `assets/starter/README.md`.
- 이 스킬의 `scripts/playtest.py`(자동 플레이), `scripts/layout_check.py`(휴대폰 세로·가로 화면 배치 검사), `scripts/scene_sheet.py`(장면 순서 대조표), `scripts/store_shots.py`(출시 스크린샷), `scripts/depth_map.py`(2.5D 배경 깊이 지도), `scripts/perf.py`(휴대폰 흉내 성능 측정: 용량·첫 화면·프레임·메모리, `references/engine.md`, 병목 찾기는 `scripts/perf_trace.py`), `scripts/stage_probe.py`(스탠딩 움직임 측정: 고개 범위·자세 바뀜 간격·깜박임·저크, `references/living-stage.md`), `scripts/stage_film.py`(실제 속도 30fps 촬영), `scripts/make_cutout.py`(스탠딩을 몸 판과 머리·머리카락 가림으로 오리기)
- 캐릭터 스탠딩을 투명하게: `art-animation/anime-sprite-matting`
- 그림: 원본 + 레퍼런스를 받는 이미지 편집 도구(VARCO 등). 절차는 `art-animation/ai-character-consistency`
- 소리: ElevenLabs 등. `references/sound.md`
- 출시: `game-dev/itch-io-html5-release`, 모바일 다듬기: `web-frontend/web-game-mobile-polish`

```bash
pip install pillow numpy opencv-python-headless playwright pillow-avif-plugin && playwright install chromium
```

## 작업 원칙

- 사용자 언어로 답한다.
- 이야기와 연출 판단은 작가 몫이다. Claude는 엔진, 변환, 번역, 그림 생성·수정, 테스트, 출시 준비를 맡는다.
- 그림을 고치면 항상 수정 전후 비교 이미지를 보여 준다.
- 공개(Publish), 결제, 커밋·푸시는 사용자가 요청했을 때만 한다. 같은 흐름으로 요청받은 수정은 빌드·배포까지 이어서 한다.
- 순서: 결정 → 대본 1장으로 엔진 검증 → 그림 → 번역 → 테스트 → 출시. 그림은 늦게 고칠수록 비싸다.
- 이 저장소 사용자의 규칙(2026-12-20): 그림은 VARCO로만 만든다(파츠 분리·가려진 부분 채우기도 VARCO 편집). 외부 생성·분리 서비스 대신 필요한 도구는 직접 만들어 쓴다.

## 작업 순서

### 0. 새 작품 시작

```bash
cp -r assets/starter ~/내게임 && cd ~/내게임 && git init
python3 tools/build.py && python3 tools/placeholders.py && python3 tools/build.py   # 예제가 끝까지 도는지 먼저 확인
```

그다음 `game.json`의 `id`, `ui.title`·`tagline`, 인물, 장면, 엔딩을 새 작품으로 바꾸고 `script/`의 예제 대본을 지운다. 예제 그림·소리는 자리표시라 지워도 된다(빌드 뒤 `placeholders.py`가 다시 만든다).

### 1. 먼저 정할 것

1. 화풍 하나, 해상도 1280×720(16:9).
2. 인물 × 나이대 캐릭터 시트(`jw30`, `sy7` …)와 고유 소품. 시간이 흐르는 이야기면 나이대마다 모습을 하나로 정하고 상대역과 어울리는지 시험한다(`art-animation/ai-character-consistency` 1~2번).
3. 점수 축 하나(예: 자존감)와 엔딩을 가를 플래그, 엔딩 조건.
4. 지원 언어와 이름 표기.

### 2. 대본

`references/script-grammar.md`의 문법으로 장마다 파일 하나를 쓴다. 모든 대사에 표정 키를 적고, 대사 10~15줄마다 컷이나 표정 변형으로 화면을 바꾼다.
1장을 먼저 써서 변환 → 브라우저 실행까지 확인한 뒤 나머지를 쓴다.

장별 줄거리를 확정하기 전에 아래 구조를 작가와 함께 점검한다. 이야기 판단은 작가 몫이고, 여기서는 빠진 것을 짚기만 한다.
'빛 없는 자' 완성판은 장마다 같은 공식(도착 → 설명 → 위기 → 지움 → 화해)으로 써서 다 만든 뒤 '밋밋하다'는 말을 들었다.

- 중간 반전: 앞 장면의 의미를 바꾸는 사실이 하나 있다. 이미 짐작되는 진실을 확인하는 것만으로는 반전이 아니다.
- 악역: 서장이나 1장에 얼굴을 보이고, 주인공과 개인적인 악연이 있다.
- 장 끝: 다음 장의 핵심 질문이나 위기로 끝난다. 일정 안내로 끝나지 않는다.
- 대가: 잃은 것(기억·사람)이 나중 장면에서 대사나 선택으로 돌아와 아프게 한다. 설명 대사로만 끝나지 않는다.
- 손으로 하는 연출: 몇몇 장에 몰리지 않고 고르게 나온다. 장별로 세어 본다.
- 일상: 잃게 될 사람·물건을 미리 보여 주는 짧은 장면이 있다. 웃음이 한 번은 있다.

### 3. 엔진과 빌드

- 엔진은 `index.html` 한 파일이다. 넣을 기능, 연출, 그림 불러오기, 테스트용 전역은 `references/engine.md`.
- `python3 tools/build.py`가 대본 문법, 설정과의 일치(없는 장면·엔딩·효과음·라벨), 번역 빈칸과 형식, 빠진 그림·소리를 검사하고 `index.html`과 `i18n/<언어>.js`를 만든다. 출시 전에는 `--strict`로 경고 0을 확인한다. 자세한 것은 `references/build-i18n.md`.
- 빌드 뒤 `git status`로 의도한 파일만 바뀌었는지 본다. 같은 입력이면 결과가 한 글자도 바뀌지 않는다.
- 엔진 자체를 고칠 때는 `tools/engine.html`을 고친다. 원본 작품의 엔진(작품 전용 기능 포함)은 kosj/novel-farther의 `tools/build/tpl2.html`이다.
- 휴대폰에서 백그라운드 소리, 유리 흐림 깜박임, 저장 오류는 `web-frontend/web-game-mobile-polish`를 따른다.
- 공개 빌드에는 제작 노트·프롬프트 화면과 그 데이터를 넣지 않는다.

### 4. 그림

`art-animation/ai-character-consistency`를 따른다. 비주얼 노벨에서 더 할 일:

- 장소마다 기준 장면 한 장, 대사에 맞춘 컷(`bg_장면_컷.jpg`)은 기준 장면을 원본으로 만든다.
- 표정 얼굴은 인물 × 나이대마다 16종, 배경을 지운 투명 WebP(예: 300×336)로 만든다. 장면 속 모습을 바꾸면 그 나이대 얼굴 세트도 같은 시트로 다시 만든다.
- 엔딩 사진(앨범)은 `images/photo/`.
- 전신 스탠딩을 쓰는 작품은 배경 지우기를 `art-animation/anime-sprite-matting`으로 하고 그 스킬의 gap_check를 통과시킨다. 팔과 몸통 사이·머리끝에 남은 배경은 큰 화면에서 사용자 눈에 먼저 띈다.
- 움직이는 스탠딩(숨·고개·머리카락·눈 깜박임)은 시작 키트에 들어 있다: `game.json`의 `characters.<이름>.sprite`와 `stage_meta`만 적으면 된다(`assets/starter/README.md`). 표정은 바탕 스탠딩에서 얼굴만 편집해 합성하고(알파는 바탕 것을 그대로), 눈 감은 그림 한 장을 더 만든다. 얼굴 창은 쓰지 않는다.
- 무게 지도로 머리카락을 따로 흔들기, 배경에 깊이, 손으로 하는 연출은 `references/living-stage.md`(무게 지도, 표정별 눈 감은·입 벌린 그림, 깊이 지도, 연출 문법).
- 붓글씨 제목(`%title`), 3D 전투(`%battle`) 같은 멈추는 연출은 `tools/ext/acts.js`의 `ACT`에 더하고 `tools/build.py`의 `ACTS`에 이름을 넣는다. 3D 전투는 `game-dev/web-3d-fight-scene`.
- 나이 이어짐 확인: 빌드 뒤 장면 순서 대조표를 만들어 그 장의 캐릭터 시트와 나란히 본다. 얼굴 세트가 바뀌는 장(엔진 `FACE` 표의 경계)으로 범위를 나눈다.
  ```bash
  python3 scripts/scene_sheet.py --game 게임폴더 --script 게임폴더/build/S.gen.js --from 5 --to 9 --out /tmp/sheets
  ```
- 여러 장을 한 번에 돌리기 전에 `get_account_and_pricing`으로 비용과 남은 포인트를 비교한다. VARCO 포인트가 모자라면 ElevenLabs 커넥터로 이어 만든다: VARCO 결과 주소(`/api/objects/<hash>.png`)를 `creative_attach_reference_file`로 붙이고, 같은 모델(`gpt-image-2.5-flare`)로 `creative_edit_image`·`creative_generate_image`를 돌리면 그림체가 이어진다. 기본 4장 중 하나를 골라 1280×720으로 줄이고 깊이 지도를 다시 만든다.
- 그림 내용만 바꿨으면 빌드는 필요 없다. 형식을 바꿨으면(AVIF ↔ JPG) 옛 파일을 지우고 빌드한다.

### 5. 소리

`references/sound.md`. 생성한 효과음은 `scripts/sfx_cut.py`로 쓸 토막만 자른다. 대사 음성은 `scripts/voice_post.py`로 다듬어 대본 줄 끝에 `!v_이름`을 붙이고, 립싱크 입 그림은 `scripts/mouth_open.py`(`references/living-stage.md`). 배경음 8곡, 효과음 8종('우리 아빠' 기준 값이다. 작품의 분위기 수에 맞춰 정한다), 빗소리·천둥은 Web Audio 합성. 라이선스는 출시 직전 원문으로 다시 확인한다.

### 6. 번역

`i18n/strings.json`의 빈 칸을 채운다. 번역은 '종류 + 화자 + 원문'으로 찾으므로 대본 순서가 바뀌어도 이어진다. 말투표 → 이름 고정(`characters.names`) → 장 단위 번역 → `build.py`로 검사. 자세한 것은 `references/build-i18n.md`.

### 7. 테스트

```bash
python3 scripts/playtest.py --url file:///게임폴더/index.html                    # first second low high B C
python3 scripts/playtest.py --url file:///게임폴더/index.html first --pick 'D=c.findIndex(o=>(o.f||[]).some(x=>x[0]==="love"))' D
```

- 엔진이 `references/engine.md` '테스트용 전역'을 내놓아야 한다.
- 전략마다 의도한 엔딩에 도착하고 `errors`, `missing_files`, `broken_scene_images`가 비어야 한다. 엔딩 노림 전략 `B`, `C`는 예제 작품 기준이니 새 작품은 `--pick`으로 만든다.
- 화면은 390×844, 움직임 줄이기로 돈다. 빠르게 넘길 때 취소된 미리 받기(ERR_ABORTED)는 빠진 파일로 세지 않는다. 선택지는 찾기와 누르기를 한 번의 `evaluate`로 한다.
- 엔딩은 해시가 바뀌지 않는 겹친 화면이라, 캡처할 때 따로 열어 찍는다.
- 자동 테스트는 그림이 말이 되는지 모른다. 장면 대조표를 그림 검수 목록으로 훑는다.
- 화면 배치: `python3 scripts/layout_check.py --url file:///게임폴더/index.html --shots /tmp/layout`.
  휴대폰 세로(390×844·375×667), 가로(844×390·844×340·667×375·667×320), 데스크톱(1280×720)에서 제목 잘림, 선택지와 얼굴 창·이름표 겹침,
  대사 넘침, 엔딩의 올라가는 글 자리를 검사한다. 휴대폰 가로는 주소창 때문에 높이가 320~340px까지 줄어든다.
  '우리 아빠'는 세로 배치만 있어 가로에서 이 네 가지가 모두 깨졌다. 시작 키트 엔진에는 가로(높이 500px 이하)·노치 배치가 들어 있다.
  마지막으로 휴대폰 세로 → 가로 → 세로로 돌린 뒤 화면 배율이 1인지 본다. 무대를 px로 잡는 엔진은 회전 순간 화면을 넘쳐 0.5배로 줄어든 채 남는다
  (viewport 메타에 `minimum-scale=1`, 무대에 `max-width:100vw; max-height:100vh`). 시작 키트가 아닌 엔진은 `--start` 대신 `--rotate-js "start(...)"`로 게임을 진행시킨다.

### 8. 출시와 수정 배포

- 웹: 게임 저장소를 GitHub Pages로 그대로 올린다. 커밋 메시지에는 무엇을 왜 바꿨는지 적는다.
- itch.io: `game-dev/itch-io-html5-release`. 화면 크기가 고정이면 Embed in page 1280×720(그 스킬의 `assets/example-page-visual-novel.md`). 고친 빌드는 zip을 새로 묶고 `zip_check.py diff`로 폴더와 같은지 본 뒤 올린다.
- 스크린샷은 마지막 빌드에서 `scripts/store_shots.py --at "대본 글귀:파일 이름"`으로 찍는다. 여러 장을 연달아 찍어 장면 전환 중인 장은 버린다. 그림·연출을 고칠 때마다 다시 찍는다.
- 같은 게임 폴더를 두 곳(저장소, itch용 폴더)에 두고 있다면 바뀐 파일을 양쪽에 똑같이 넣고, zip이 폴더와 같은지 확인한다.

## 관문

앞 단계의 관문을 통과하기 전에는 다음 단계로 넘어가지 않는다. 통과하지 못했으면 무엇이 걸렸는지 사용자에게 알린다.

| 단계 | 통과 기준 | 확인 방법 |
| --- | --- | --- |
| 0 시작 | 시작 키트의 예제가 끝까지 빌드되고 브라우저에서 열린다 | `tools/build.py` 오류 0 |
| 1 결정 | 화풍 하나, 해상도, 인물 × 나이대 시트, 점수 축과 엔딩 조건, 언어가 정해졌다. 나이대 시트는 상대역과 함께 나오는 장면으로 시험했다 | 사용자 확인 |
| 2 대본 | 1장이 오류 없이 빌드되어 브라우저에서 실행된다 | `tools/build.py` 오류 0 |
| 3 빌드 | 의도한 파일만 바뀌었다 | 빌드 뒤 `git status` |
| 4 그림 | 전후 비교표와 장면 순서 대조표를 검수 목록으로 모두 훑었다 | `scripts/scene_sheet.py`, `art-animation/ai-character-consistency` 6번 |
| 6 번역 | 빈 번역과 형식(속마음 괄호, 문자 표식) 경고가 없다 | `tools/build.py --strict` 경고 0 |
| 7 테스트 | 전략마다 의도한 엔딩에 도착하고 `errors`, `missing_files`, `broken_scene_images`가 비어 있다. 휴대폰 세로·가로 배치와 회전 검사가 ok | `scripts/playtest.py`, `scripts/layout_check.py` |
| 8 출시 | 빠진 그림·소리가 없다. 숨겨지면 소리가 멈춘다. 공개 폴더에 내부 자료가 없다. zip이 폴더와 같다 | `tools/build.py --strict`, `web-frontend/web-game-mobile-polish`의 `check_background_audio.py`, `game-dev/itch-io-html5-release`의 `zip_check.py` |

## 확인 목록

- [ ] 모든 엔딩에 자동 플레이로 도착, 오류·빠진 파일 0
- [ ] 세 언어로 각각 한 장씩 직접 플레이, 언어를 바꿔도 보던 자리 유지
- [ ] 휴대폰 세로·가로 화면(돌려 가며), 전체 화면, itch.io iframe에서 실행
- [ ] 휴대폰에서 홈 버튼·화면 잠금 때 소리가 멈추고 돌아오면 이어짐
- [ ] 저장 후 새로고침해서 이어하기
- [ ] 장면 순서 대조표로 인물 나이·옷·소품이 이어짐
- [ ] 크레딧과 스토어 페이지에 AI 사용 표기. 도구 이름은 약관에 표기 의무가 있으면 넣는다(빼 달라는 요청이 오면 `itch-io-html5-release`의 라이선스 관문)
- [ ] 판이 둘(체험판·완성판)이면 판마다 타이틀 부제·정보 화면·엔딩 문구를 직접 열어 확인
- [ ] 공개 빌드에 제작 자료·프롬프트가 없음

## 참고 자료

- `references/script-grammar.md` — 대본 문법, 표정 키, 점수·플래그, 컷 나누기, 변환 오류
- `assets/starter/README.md` — 시작 키트 사용법, 대본 문법, `game.json` 키 전체
- `references/engine.md` — 폴더 구조, 기능, 연출, 그림 불러오기, 테스트용 전역
- `references/build-i18n.md` — 빌드 순서, 번역 다시 연결, 다국어 규칙
- `references/sound.md` — 소리 목록, 라이선스
- `game-dev/web-3d-fight-scene` — 대본의 `%battle`로 부르는 실시간 3D 전투 장면
- `references/living-stage.md` — WebGL로 움직이는 캐릭터, 2.5D 배경, 장면 빛, 말소리·오르골, 손으로 하는 연출과 대본 문법('빛 없는 자')
- `lessons.yaml` — 겪은 문제, 반영한 곳, 겪은 횟수. 새 작품을 시작할 때 먼저 훑고, 같은 문제를 다시 겪으면 횟수를 올린다
- `references/lessons.md` — 가장 큰 교훈과 다음 프로젝트 체크리스트
