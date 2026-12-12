---
name: web-game-mobile-polish
description: 브라우저 게임·비주얼 노벨·인터랙티브 페이지를 휴대폰에서 다듬을 때 사용. 앱 전환이나 화면 잠금 뒤에도 소리가 계속 남(background audio, visibilitychange, pagehide), 첫 터치 전에 소리가 안 남(autoplay unlock), backdrop-filter 유리 흐림이 애니메이션 중 깜박임(blur flicker), iframe·사생활 모드에서 저장 오류가 날 때.
metadata:
  category: web-frontend
  tags: [mobile, audio, web-audio, visibilitychange, pagehide, autoplay, backdrop-filter, blur, flicker, playwright, game, visual-novel]
  version: 1.0.0
  status: stable
  source: "https://github.com/kosj/novel-farther (tools/build/tpl2.html의 goAway·comeBack, 얼굴 창 흐림 수정)"
---

# 웹 게임 모바일 다듬기

웹 비주얼 노벨 '우리 아빠'를 휴대폰에서 시험하며 실제로 고친 문제와 그 해법이다.
빌드 도구 없는 단일 HTML 게임 기준이지만, 소리와 유리 효과를 쓰는 웹 페이지라면 그대로 쓴다.

## 언제 쓰나

- 휴대폰에서 홈 버튼·화면 잠금·다른 탭으로 가도 배경음이 계속 난다.
- 숨겨 둔 사이 자동 진행이 이야기를 넘기고, 그 바람에 새 곡이 다시 울린다.
- 첫 화면에서 소리가 나지 않는다.
- `backdrop-filter`로 흐리게 비친 창(대사창 얼굴, 유리 카드)이 나타나거나 튀어 오를 때 잠깐 선명해졌다가 흐려진다.
- itch.io iframe이나 사생활 모드에서 저장 관련 오류로 게임이 멈춘다.

## 준비물

- `scripts/audio-lifecycle.js` — 숨김·복귀 때 소리를 멈추고 다시 트는 모듈 (의존성 없음)
- `scripts/check_background_audio.py` — 숨김 처리 자동 확인 (Playwright)
- `scripts/check_blur_flicker.py` — 흐림 깜박임 자동 확인 (Playwright, OpenCV)
- `assets/audio-demo.html`, `assets/blur-demo.html` — 동작 예제이자 검사 도구의 시험 대상

```bash
pip install playwright opencv-python-headless numpy && playwright install chromium
```

## 작업 순서

### 1. 숨겨지면 소리를 멈추고, 돌아오면 듣던 것만 다시 틀기

모바일 브라우저는 페이지가 숨겨져도 `<audio>`와 Web Audio를 스스로 멈추지 않는다.

1. `audio-lifecycle.js`를 넣고 `createAudioLifecycle({...})`를 만든다. 사용 예는 파일 머리말과 `assets/audio-demo.html`에 있다.
   - `tracks`: 관리할 모든 `<audio>`(배경음 두 개를 번갈아 쓰는 크로스페이드라면 둘 다).
   - `context`: Web Audio를 쓰면 그 AudioContext. 숨길 때 `suspend()`, 돌아올 때 `resume()`한다.
   - `shouldResume`: 돌아와서 다시 틀 트랙. 기본은 '숨기 직전 재생 중이던 것'이다. 엔진이 음량을 직접 관리하면 '들리던 곡(목표 음량 > 0)과 들어오던 중이던 곡(페이드 목표 > 0)'처럼 엔진 상태로 정한다. 꺼져 가던 곡은 다시 틀지 않는다.
   - `onAway`: 자동 넘김, 예약된 효과음, 페이드 타이머를 멈춘다. `onBack`: 자동 넘김을 다시 건다.
2. **소리를 새로 내는 모든 길**에 `if (life.away) return;`을 넣는다. 효과음 함수, 곡 전환(`fadeTo`의 `play()`), AudioContext를 깨우는 함수, 자동 넘김 타이머. 하나라도 빠지면 숨은 사이 타이머가 새 소리를 낸다.
3. 이벤트는 `visibilitychange`와 함께 `pagehide`·`pageshow`도 듣는다. iOS 사파리는 `visibilitychange`가 늦거나 빠질 때가 있다. 모듈이 이미 셋 다 듣는다.
4. 확인한다.
   ```bash
   python3 scripts/check_background_audio.py file:///경로/index.html --click '#start' --progress 'game.step'
   python3 scripts/check_background_audio.py file:///경로/index.html --click '#start' --via pagehide
   ```
   - `--click`: 소리를 켜는 버튼을 차례로 누른다. 화면을 가리는 카드가 있으면 그것도 누르게 한다.
   - `--eval`: 자동 넘김 켜기처럼 버튼으로 하기 번거로운 준비를 JS로 한다.
   - `--progress`: 숨긴 동안 바뀌면 안 되는 값(자동 넘김 단계 등)을 돌려주는 JS 식.
   - `ok: true`여야 한다. 숨긴 동안 재생 중인 트랙, running인 AudioContext, 새로 불린 `play()`, 바뀐 진행 값이 모두 없어야 하고, 돌아온 뒤에는 같은 곡이 다시 재생되어야 한다.
5. 실제 휴대폰에서도 한 번 본다. 홈 버튼, 화면 잠금, 다른 앱 전환, 같은 브라우저의 다른 탭을 각각 시험한다.

### 2. 첫 조작에서 소리 켜기

브라우저는 사용자 조작 전에는 소리를 막는다. 타이틀의 첫 버튼(또는 `unlockAudioOnFirstGesture(() => ctx)`)에서 AudioContext를 만들거나 `resume()`하고, 그때 배경음을 시작한다. 빗소리·천둥처럼 길게 깔리는 소리는 파일 대신 Web Audio로 합성하면 용량이 들지 않고 이음매 없이 반복된다. 합성음도 같은 AudioContext에 두어 1번의 `suspend()`에 함께 멈추게 한다.

### 3. 유리 흐림(backdrop-filter) 깜박임 없애기

브라우저는 `backdrop-filter` 요소의 **조상**에 opacity·filter·mask·clip-path 효과가 걸린 동안 그 조상 안쪽만 배경으로 본다. 그래서 조상을 opacity로 페이드하면 그동안 흐림이 꺼져 뒤 장면이 선명하게 비치고, 페이드가 끝나는 순간 흐려지며 깜박인다.

먼저 정할 것: 캔버스를 매 프레임 다시 그리는 게임(리듬·액션)은 `backdrop-filter` 자체가 휴대폰 GPU에 무겁다. 그런 게임은 흐림 대신 반투명 판을 쓴다(`game-dev/web-rhythm-game`의 성능 규칙). 화면이 대부분 멈춰 있는 비주얼 노벨·메뉴 화면에서는 써도 된다.

규칙:

- 흐림 요소의 조상은 `transform`으로만 움직인다(튀어 오르기는 `scale`·`translate`만).
- 페이드가 필요하면 흐림 요소 **자신**의 opacity로 한다.
- 흐림 요소를 품은 상자(대사창 등)를 통째로 숨겼다 보이게 해야 하면, 상자의 바탕·테두리·그림자를 `::before`에 그리고 상자 안 부품(글, 이름표, 바탕 의사 요소)을 하나씩 페이드한다. 상자 자체의 opacity는 1로 둔다.
- 처음 나타날 때만 페이드하고, 이미 보이는 창이 다시 튀어 오를 때(말하는 사람이 바뀔 때)는 크기만 바꾼다. 클래스를 붙였다 떼어 첫 등장만 구분한다.
  ```js
  if (!wasVisible) { win.classList.add('enter'); void win.offsetWidth; win.classList.remove('enter'); }
  ```
  ```css
  .face.enter .win { opacity: 0; transition: none }
  .face .win { transition: opacity .25s }
  ```
- 확인한다. 애니메이션을 후반 시각에 멈춰 세우고 흐림이 얼마나 새는지 잰다.
  ```bash
  python3 scripts/check_blur_flicker.py 'file:///경로/index.html' --target '.face .win' --setup '준비 JS' --trigger '애니메이션 시작 JS' --at 300,450,550
  ```
  불투명도 0.7 이상인 시각에 `leak`가 0.5를 넘으면 실패다. 예제로 동작을 먼저 확인할 수 있다: `assets/blur-demo.html?mode=bad`는 실패(leak 약 1.0), `?mode=good`은 통과(leak 0.01 이하)해야 한다.

### 4. 저장과 iframe

- `localStorage` 읽기·쓰기는 모두 `try/catch`로 감싼다. itch.io iframe, 사생활 모드, 저장 공간 가득 참에서 예외가 난다. 실패하면 메모리에만 두고 계속 진행한다.
- 전체 화면 버튼은 iframe 안에서 막힐 수 있으니 실패해도 오류를 내지 않게 한다.
- 화면 크기는 휴대폰 세로(390×844)와 데스크톱(1280×720) 둘 다에서 본다.

## 확인 목록

- [ ] 소리를 내는 모든 함수와 타이머에 `away` 검사가 있다
- [ ] `check_background_audio.py`가 `visibilitychange`와 `pagehide` 두 방식 모두 `ok: true`
- [ ] 실제 휴대폰에서 홈 버튼·잠금·탭 전환 뒤 소리가 멈추고, 돌아오면 같은 곡이 이어진다
- [ ] 흐림 요소의 조상에 opacity·filter·mask·clip-path 애니메이션이 없다
- [ ] `check_blur_flicker.py`가 등장과 다시 튀어 오르기 모두 `ok: true`
- [ ] `localStorage` 접근이 모두 `try/catch` 안에 있다
