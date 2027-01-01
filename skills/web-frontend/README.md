# 웹·디자인 (`web-frontend`)

> 이 파일은 `scripts/build_index.py`가 만듭니다. 카테고리 설명은 `categories.yaml`에서 고치세요.

웹사이트와 랜딩 페이지, UI/UX, 디자인 시스템, 프런트엔드 구현.

**찾는 단어:** 웹, web, 웹사이트, website, 랜딩, landing, ui, ux, 디자인, design, css, html, react, 프런트엔드

## 스킬

| 스킬 | 설명 | 태그 | 상태 |
|---|---|---|---|
| [claude-artifact-heavy-page](claude-artifact-heavy-page/SKILL.md) | 3D 게임·대용량 데이터가 든 웹페이지를 Claude 아티팩트로 만들고 여러 번 갱신할 때 사용. 수십 MB 파일을 나눠 올리기, 버전 충돌, 올린 뒤 내용 확인, 외부 주소가 막힌 환경에서 라이브러리 싣기, WebGL이 꺼진 미리보기, 사용자가 겪은 느림·멈춤·오류를 기록하고 제보받기까지. claude artifact, publish files, large assets, 64MB limit, version conflict, webgl preview, performance log, bug report, self-contained page. | claude, artifact, 아티팩트, 배포, 대용량, webgl, three.js, 버전, 성능기록, 제보, self-contained, csp | stable |
| [web-game-mobile-polish](web-game-mobile-polish/SKILL.md) | 브라우저 게임·비주얼 노벨·인터랙티브 페이지를 휴대폰에서 다듬을 때 사용. 앱 전환이나 화면 잠금 뒤에도 소리가 계속 남(background audio, visibilitychange, pagehide), 첫 터치 전에 소리가 안 남(autoplay unlock), backdrop-filter 유리 흐림이 애니메이션 중 깜박임(blur flicker), iframe·사생활 모드에서 저장 오류가 날 때. | mobile, audio, web-audio, visibilitychange, pagehide, autoplay, backdrop-filter, blur, flicker, playwright, game, visual-novel | stable |
| [webcam-hand-gesture](webcam-hand-gesture/SKILL.md) | 웹페이지·웹 게임에 웹캠 손동작 인식(가위바위보, 손가락 펴짐, 손 위치)을 넣거나, 손 인식이 안 되거나 느리거나 타이밍이 안 맞거나 카메라 화면 때문에 FPS가 떨어지거나 밝은 빛·역광에서 손을 못 찾을 때 사용. MediaPipe Hand Landmarker를 웹 워커로 돌리고 GPU 이상 시 CPU로 바꾸며, 빠른(lite 관절) 모델을 만들어 쓰고, 손을 못 찾을 때만 프레임 빛 보정을 넣어 보며, 21개 관절로 동작을 분류하고 바뀐 순간을 프레임 사이로 보간한다. webcam hand tracking, gesture recognition, mediapipe hands, rock paper scissors, motion input, bright light, backlight, glare, gesture.live style. | mediapipe, hand-tracking, 손인식, 제스처, webcam, 웹캠, gesture, web-worker, wasm, game-input, 카메라, lite-model, 성능, 역광, 밝은빛, clahe | stable |
