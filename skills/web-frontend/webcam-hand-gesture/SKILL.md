---
name: webcam-hand-gesture
description: 웹페이지·웹 게임에 웹캠 손동작 인식(가위바위보, 손가락 펴짐, 손 위치)을 넣거나, 손 인식이 안 되거나 느리거나 타이밍이 안 맞을 때 사용. MediaPipe Hand Landmarker를 웹 워커로 돌리고 GPU 이상 시 CPU로 바꾸며, 21개 관절로 동작을 분류하고 바뀐 순간을 프레임 사이로 보간한다. webcam hand tracking, gesture recognition, mediapipe hands, rock paper scissors, motion input, gesture.live style.
metadata:
  category: web-frontend
  tags: [mediapipe, hand-tracking, 손인식, 제스처, webcam, 웹캠, gesture, web-worker, wasm, game-input, 카메라]
  version: 1.0.0
  status: stable
  source: https://github.com/kosj/gawibawi-beat
---

# 웹캠 손동작 인식 (MediaPipe)

가위바위보 리듬 게임 **가위바위비트**에서 폰·PC 모두 실제로 동작하게 다듬은 손 인식 코드와 판단 기준입니다.
게임 쪽(판정·채보·연출)은 `web-rhythm-game` 스킬을 함께 봅니다.

## 언제 쓰나

- "웹캠으로 손동작 인식", "가위바위보 인식", "MediaPipe 손", "모션으로 조작하는 웹 게임"
- "손을 못 찾아요", "카메라 권한을 안 물어요", "폰에서만 인식이 안 돼요", "인식이 늦어요/타이밍이 안 맞아요"

## 들어 있는 코드 (`scripts/`)

| 파일 | 하는 일 |
|---|---|
| `hand-tracker.js` | `HandTracker`(카메라 켜기·워커 시작·자가진단·GPU→CPU 전환·프레임 넘기기·결과 정리), `LaneInput`(동작 확정·바뀐 순간 이벤트), `fingerRatios`/`fingerStates`/`classify`(가위바위보), `cameraSupport()`(iframe 차단 감지), `prefetchTracking()` |
| `hand-worker.js` | 모듈 워커에서 MediaPipe 실행(wasm 로더 우회 포함). 메시지: init / selftest / delegate / hands / frame |
| `test/mock-hand-landmarker.mjs` | 실제 모델 없이 시험하는 가짜 MediaPipe(가짜 카메라 픽셀로 손가락 펴짐 정도를 읽는다) |
| `test/latency_test.py` | 가짜 카메라로 동작을 정해진 시각에 바꿔 가며 타이밍 오차·반응 지연·오인식을 잰다 |

기본은 공식 CDN(jsDelivr `@mediapipe/tasks-vision@0.10.14`, Google Storage 모델). 직접 호스팅은 `window.HAND_TRACKER_CONFIG = { bundle, wasm, model, testImage }`.

## 빠른 사용

```js
import { HandTracker, LaneInput, cameraSupport } from './hand-tracker.js';
const sup = cameraSupport();                       // { ok, reason: 'unsupported' | 'embedded' }
const tracker = new HandTracker(videoEl);          // videoEl: 화면에 안 보여도 되는 <video playsinline muted>
try {
  await tracker.init((stage) => showStep(stage),   // 'camera' → 'library' → 'model' → 'check'
    { delegate: savedGpuBroken ? 'CPU' : 'GPU', numHands: 1 });
} catch (e) { tracker.destroy(); showHelp(e.stage, e.name); } // NotAllowedError, NotFoundError, NotReadableError, embedded …
if (tracker.gpuBroken) saveGpuBroken(true);        // 다음부터 바로 CPU
const input = new LaneInput(); input.onOnset = (lane, g, t) => judge(lane, g, t);
tracker.onFrame = (hands, capT) => {               // hands: [{ lane, g:'R'|'S'|'P'|null, pts, cx, cy, sure, tOn }], capT: 촬영 시각(performance ms)
  for (const lane of [0, 1]) {
    const h = hands.find((x) => x.lane === lane);
    input.feed(lane, h ? h.g : null, capT / 1000, h && h.sure ? 1 : 2, h ? (h.tOn || capT) / 1000 : capT / 1000);
  }
};
```
(실제 게임에서는 시각을 곡 시간으로 바꾸고 카메라 보정값을 뺀다 — `references/classification.md`)

## 작업 순서

1. **환경 확인.** `cameraSupport()`가 `embedded`면(iframe이 카메라를 막음 — Claude 아티팩트 미리보기 등) "새 탭에서 열기" 버튼. HTTPS 또는 localhost여야 한다.
2. **카메라 켜기.** `facingMode:'user'`, 640×480 이상적, 실패하면 조건 없이 다시. 화면에는 거울 반전.
3. **인식기 시작.** 워커 먼저, 안 되면 메인 스레드. 시작 직후 **손이 찍힌 사진으로 자가진단** → GPU에서 손을 못 찾으면 CPU로 바꾸고 기억(`gpuBroken`). 실제 폰에서 GPU 모드가 손을 0번 찾는 일이 있었다.
4. **프레임 흐름.** `requestVideoFrameCallback`으로 새 카메라 프레임마다 캔버스에 한 번 옮기고(화면 표시와 공유), 워커가 쉬고 있으면 ImageBitmap으로 보낸다. 바쁘면 보류했다가 결과가 오자마자 최신 프레임을 보낸다.
5. **동작 분류.** 손가락별 펴짐 비율 + 히스테리시스 → 조합 표 → 2프레임 확정(확실한 바위·보는 1프레임) → 바뀐 순간 이벤트.
6. **타이밍.** 촬영 시각 추정 + 프레임 사이 보간으로 "바뀐 순간"을 계산하고, 남는 평균 지연은 보정값으로.
7. **진단 표시.** 인식 속도, 처리 방식(worker/main, GPU/CPU), 손 찾은 횟수/처리한 프레임, 카메라 크기, 마지막 오류를 FPS 표시에 넣는다.
8. **시험.** `scripts/test/latency_test.py`로 바꾸기 전후를 비교한다.

## 확인 목록

- [ ] iframe·HTTP에서 카메라가 막히면 이유와 해결(새 탭)을 보여 준다
- [ ] 단계별 진행 표시(카메라 → 라이브러리 → 모델 → 점검)와 실패 단계별 안내
- [ ] 자가진단으로 GPU 이상을 잡고 CPU로 바꾼다. 몇 초간 손을 못 찾으면 한 번 더 CPU 전환을 시도한다
- [ ] 인식에 넘기는 프레임을 640px 밑으로 줄이지 않는다(폰을 들고 찍으면 손이 작다)
- [ ] 손을 잠깐 놓쳐도(0.25초) 마지막 동작을 유지한다
- [ ] 진단 정보를 사용자가 켜서 스크린샷으로 보낼 수 있다

## 참고 자료

- [references/pipeline.md](references/pipeline.md) — MediaPipe 두 단계 구조, 워커·wasm 로더 우회, 자가진단, 프레임 넘기기, 촬영 시각
- [references/classification.md](references/classification.md) — 펴짐 비율·히스테리시스·조합 표·확정·보간·레인 배정·보정
- [references/troubleshooting.md](references/troubleshooting.md) — 증상별 원인과 해결, 측정 결과
