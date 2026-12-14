# 인식 흐름: MediaPipe·워커·자가진단·프레임

## 1. MediaPipe Hand Landmarker가 하는 일

1. **손바닥 검출**(1단계): 사진 전체를 작게 줄여 손바닥 상자와 기준점 몇 개를 찾는다. 손가락은 모양이 크게 변하지만 손바닥(주먹 포함)은 거의 일정해서 먼저 찾는다.
2. **잘라 세우기**: 손목 → 중지 뿌리 방향이 위를 향하도록 회전해 그 부분만 잘라 낸다.
3. **랜드마크 모델**(2단계): 잘라 낸 손에서 관절 21개(손목 0, 손가락마다 4개)의 x·y(화면 비율), z(손목 기준 상대 깊이), 월드 좌표(미터, 손 중심 기준), 왼손·오른손, 손이 있다는 점수.
4. **추적**: VIDEO 모드에서는 이번 관절로 다음 프레임의 손 위치를 예측해 2단계만 돈다. 점수가 기준 밑으로 떨어질 때만 1단계로 돌아간다 → 손이 없을 때가 오히려 더 느리다.

설정: `runningMode:'VIDEO'`, `numHands` 1~2, 세 가지 confidence 모두 0.4(기본 0.5보다 낮춰 폰 카메라·역광에서 덜 놓침). 라이브러리·모델 모두 Apache 2.0.

빛이 나쁜 프레임(강한 뿌연 빛, 깊은 역광)은 워커가 `light-fix.js`의 `LightRescue`로 손을 못 찾는 동안에만 보정본을 섞어 넣는다. 결과 메시지의 `light`에 쓴 보정 이름이 온다(troubleshooting '빛이 나쁠 때').

**두 손 모드에서 손이 하나만 보이면** 1단계가 매 프레임 돈다(나머지 손을 찾으려고). 진짜 MediaPipe CPU 측정(가위바위비트): 손 하나 추적만 약 31ms, 손 하나 + 1단계 약 60ms, 손 없음(1단계만) 약 34ms. 한 손으로 하는 상황이면 `numHands: 1`.

### 모델 고르기: 빠름(기본) / 정밀

- 공식 `hand_landmarker.task`(float16, 7.8MB)는 zip 안에 `hand_detector.tflite`(1단계)와 `hand_landmarks_detector.tflite`(2단계, full 크기)가 들어 있다.
- `scripts/build_lite_task.py`는 2단계만 MediaPipe의 lite 관절 모델(`hand_landmark_lite.tflite`, mediapipe 0.10.18 파이썬 패키지)로 바꿔 다시 묶는다(4.4MB). 입력(224×224)·출력 4개·메타데이터 형식이 같아 tasks-vision 0.10.14가 그대로 읽는다.
  - 1단계 lite(`palm_detection_lite.tflite`)는 이미지 정규화 메타데이터가 없어 tasks-vision이 거부한다. 1단계는 공식 것 그대로.
- 측정(진짜 MediaPipe 0.10.14, CPU 방식, 2코어 시험 기계): 손 하나 추적 31ms → 15~21ms, 두 손 57ms → 29~45ms. 게임 안 인식 결과 초당 13회 → 21회.
- 정확도 확인: 주먹·브이·편 손·검지·엄지 사진 8장 × 크기 3가지·회전 ±20° = 40장면에서 가위바위보 판정이 공식 모델과 모두 같았다. 손가락 펴짐 비율도 판정 경계(1.04~1.14)에서 멀었다(접힘 최대 0.82, 펴짐 최소 1.25). 시험 사진은 `storage.googleapis.com/mediapipe-assets/`의 fist.jpg, victory.jpg, left_hands.jpg 등.
- `hand-tracker.js`: `init(..., { model: 'fast' | 'full' })`, 실행 중 `switchModel(kind)`. `MP.model`(빠름, 기본 `assets/models/hand_landmarker_lite.task`)을 못 받으면 `MP.modelFull`(공식)로 시작한다(반대도). 실제로 쓰는 모델은 `tracker.modelKind`.

## 2. 웹 워커에서 돌리기 (`hand-worker.js`)

- 인식(특히 CPU 방식, 폰에서 30~80ms)이 그리기 스레드를 막지 않게 모듈 워커(`new Worker(url, { type: 'module' })`)에서 돌린다.
- **wasm 로더 우회**: tasks-vision은 wasm 로더 스크립트를 `importScripts`로 부르는데 모듈 워커에는 `importScripts`가 없다. 로더를 `fetch`해 본문을 보관하고 `delete fileset.wasmLoaderPath` 하면 라이브러리가 스스로 부르지 않는다.
- **인식기를 만들 때마다 로더를 다시 실행한다**: tasks-vision은 인식기를 하나 만들 때마다 로더가 만든 전역 `ModuleFactory`를 쓰고 `self.ModuleFactory = undefined`로 지운다. 로더를 한 번만 실행해 두면 두 번째 인식기(GPU 실패 뒤 CPU, 처리 방식·모델 바꾸기)가 `ModuleFactory not set.`으로 실패한다 → `make()`에서 `if (!self.ModuleFactory) (0, eval)(loaderText)`. 가위바위비트에서 이 때문에 자가진단의 GPU→CPU 전환이 한 번도 성공하지 못했다. 검사: `scripts/test/recreate_test.py`(가짜 인식기가 같은 동작을 흉내 낸다).
- **시각은 계속 커져야 한다**: `detectForVideo(frame, ts)`의 ts가 이전보다 작거나 같으면 오류. 워커 안에서 `max(performance.now(), last + 1)`로 만든다(촬영 시각은 따로 돌려준다).
- 워커가 안 되면(구형 브라우저, 생성 실패) 같은 코드를 메인 스레드에서 돌린다.
- GPU 방식은 워커 안 OffscreenCanvas WebGL을 쓴다. GPU 생성이 실패하면 CPU로 바로 바꾼다.

## 3. 자가진단과 GPU → CPU 전환

- 일부 폰은 GPU 방식이 오류 없이 돌지만 **손을 한 번도 못 찾는다**(실제 사례: 2,112 프레임 중 0번).
- 시작할 때 손이 분명히 찍힌 사진(`testImage`)을 3번 넣어 본다. GPU에서 실패하고 CPU에서 성공하면 CPU로 바꾸고 `gpuBroken`을 저장해 다음부터 바로 CPU.
- 사진 없이도: 준비 화면·플레이 중 6초 넘게 손을 0번 찾고 GPU 자가진단이 성공하지 않았으면 CPU로 한 번 바꿔 본다(안내 문구와 함께).
- 자가진단 사진은 직접 찍은 손 사진이나 저작권 걱정 없는 이미지를 쓴다(손 둘이 정면으로 보이게, 배경 단순하게).

## 4. 카메라 프레임 넘기기

- `video.requestVideoFrameCallback`(없으면 rAF + currentTime 변화 감지)으로 **새 프레임이 왔을 때만** 처리.
- 새 프레임이 오면 촬영 시각과 번호만 적는다. **인식기로 보낼 때만** 2D 캔버스(긴 변 640px)로 옮기고 `createImageBitmap(canvas)` → `postMessage({op:'frame', bitmap, capT}, [bitmap])`(전송, 복사 없음). 일부 기기는 인식기가 비디오를 직접 읽으면 빈 화면이 되는데, 캔버스를 거치면 보이는 그대로 전달된다.
  - 예전에는 새 프레임마다 옮겨 화면 표시에도 썼는데, 인식이 카메라보다 느리면 옮긴 프레임 대부분이 버려졌다.
  - `createImageBitmap(video, { resizeWidth, resizeHeight })`로 캔버스를 건너뛰어도 크롬에서 메인 스레드 시간이 줄지 않았다(측정). 검증된 캔버스 경로를 쓴다.
- **화면에는 `<video>`를 그대로 띄운다**(CSS `transform:scaleX(-1)`로 거울, 불투명도·어둡게 덮기도 CSS). 카메라 영상을 매 프레임 게임 캔버스에 그리면 화면 전체를 한 번 더 칠한다: 가위바위비트에서 그리기 항목 중 가장 비쌌다(프레임당 약 3.7ms, 소프트웨어 래스터 측정). 게임 캔버스는 투명하게 두고 `<video>` 위에 겹친다. 화면 흔들림을 줄 때는 영상 레이어에도 같은 transform을 준다.
- **쉬지 않게**: 워커가 처리 중이면 새 프레임은 보류만 하고, 결과가 오자마자 그때의 최신 프레임을 보낸다. (예전처럼 다음 카메라 프레임을 기다리면 인식 45ms 기기에서 초당 15장, 바로 보내면 21장)
- **메인 스레드가 바쁘면 인식이 늦어진다**: 워커 결과 메시지는 메인 스레드가 그리기를 끝낸 뒤에야 처리된다. 가위바위비트에서 그리기를 레이어로 옮기자(폰 흉내, CPU 4배 느리게) 인식 결과 초당 2~7회 → 9~13회, 촬영→결과 109~258ms → 72~86ms. 인식이 늦다는 신고에는 화면 FPS도 함께 본다.
- **프레임을 줄이지 않는다**: 640 → 480px로 줄이면 손에 든 폰 셀카에서 손이 너무 작아져 인식이 안 된다(실제로 겪은 문제).

## 5. 촬영 시각

- `metadata.captureTime`이 있으면 그 값(성능 시계 ms).
- 없으면 `metadata.presentationTime - 60`(프레임이 넘어온 시각에서 카메라 처리 지연 추정). 콜백이 불린 시각(`now`)을 쓰는 것보다 프레임마다 흔들림이 적다.
- 둘 다 없으면 `now - 70`.
- 남는 평균 오차는 앱의 카메라 보정값(기본 15ms 안팎)과 자동 보정으로 맞춘다.

## 6. 큰 파일 미리 받기

- 모델·wasm 합계 약 14MB(빠른 모델) / 17MB(공식 모델). 데스크톱에서는 카메라 권한 창이 떠 있는 동안(또는 첫 화면에서 잠시 뒤) `fetch`로 미리 받아 HTTP 캐시에 넣는다.
- 휴대폰에서는 하지 않는다: 브라우저에 따라 같은 파일을 두 번 받을 수 있다.
