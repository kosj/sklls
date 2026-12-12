# 성능·메모리·로딩, 모바일 화면

가위바위비트에서 잰 값: 폰 흉내(CPU 4배 느리게 + 손 인식 30ms) 카메라 모드 7.6fps → 25fps, 터치 모드 16 → 36fps.
곡 6개를 넘겨 본 뒤 디코딩된 음원 메모리 약 290MB → 한 곡(약 50MB). 첫 화면 내려받기 2.3MB → 0.87MB.

## 렌더링

- **픽셀 예산으로 DPR 정하기**: `DPR = max(0.75, min(devicePixelRatio, 2, sqrt(2.6e6 / (W·H))) × 자동배율)`. 고해상도 폰에서 캔버스가 수백만 픽셀이 되는 것을 막는다.
- **자동 품질**: 플레이 중 프레임 평균이 22ms를 2초 넘게 넘으면 자동배율을 ×0.8(최소 약 0.56, 3초 쿨다운). 입자 수도 품질 값(`juice.quality`)으로 줄인다.
- **정적 레이어는 한 번만**: 배경 이미지·레인 그러데이션·가장자리 비네트는 화면 크기가 바뀔 때만 오프스크린 캔버스에 그리고 매 프레임 `drawImage`.
- **금지**: `shadowBlur`, `ctx.filter`, CSS `backdrop-filter`(폰 GPU에서 매우 느림). 빛 효과는 'lighter' 합성 + 반투명 원 겹치기.
- **카메라 화면**: 비디오를 매 프레임 직접 그리면 기기에 따라 색 변환으로 수 ms씩 든다. 새 카메라 프레임이 왔을 때(requestVideoFrameCallback) 한 번만 캔버스로 옮기고, 화면 표시와 손 인식이 같이 쓴다.
- **손 인식은 웹 워커**에서(메인 스레드가 그리기에 집중) — `webcam-hand-gesture` 스킬.
- **FPS 표시 설정**을 두고, 카메라 모드면 인식 속도·손 찾은 횟수·카메라 크기·마지막 오류까지 보여 준다(사용자 신고 때 스크린샷 하나로 원인 파악).

## 메모리

- **디코딩은 한 곡만**: AudioBuffer는 압축을 푼 PCM이라 3분 스테레오 곡이 약 50MB. 곡 선택에서 넘겨 본 곡을 모두 디코딩해 두면 폰이 버벅이거나 탭이 새로 고쳐진다. 지금 고른 곡(과 플레이 중인 곡)만 남기고 나머지는 `buffer = null`.
- **미리듣기는 스트리밍**: `<audio>` 요소 → `createMediaElementSource` → 음악 볼륨 노드. `preload='metadata'`, 곡의 1/3 지점 마디 첫 박부터 12초, 페이드 인·아웃 반복. 서버가 Range 요청을 지원해야 중간부터 재생된다(GitHub Pages·itch 지원, `python -m http.server`는 미지원 → `scripts/range_server.py`).
- **미리 디코딩**: 한 곡에 2.5초 넘게 머물면 그 곡만 디코딩해 두어 시작 대기를 숨긴다.

## 로딩

- **한글 글꼴 줄이기**: `scripts/subset_fonts.py`로 화면 문구에 쓰인 글자만 남긴다. 원본은 `assets/fonts/full/`에 두고 `unicode-range`로 한 번 더 선언하면, 빠진 글자(사용자 곡 이름 등)가 나올 때만 원본을 받는다. 문구를 바꾸면 다시 돌린다. 예약 글꼴 이름(RFN)이 있는 OFL 글꼴(예: Russo One)은 고치지 말고 원본 그대로.
- **이미지 WebP**: 스프라이트(투명) q88, 배경·표지 q82. 표지는 화면 표시 크기의 2배(예: 384px)로 줄인다. 원본은 배포에 넣지 않는 폴더(`tools/art-src/`)에.
- **효과음**: WAV 대신 MP3/OGG(환호 756KB → 54KB).
- **큰 외부 파일 미리 받기**(예: 손 인식 모델 17MB): 데스크톱에서만. 휴대폰은 브라우저에 따라 미리 받기와 실제 받기가 겹쳐 두 번 받을 수 있다.
- 측정: Playwright에서 `performance.getEntriesByType('resource')`의 `encodedBodySize` 합 + 디코딩된 AudioBuffer 크기(`length × channels × 4`)를 센다.

## 하지 말았어야 했던 것(교훈)

- 인식이 느린 폰에서 카메라 프레임을 640 → 480px로 줄였더니, 폰을 손에 들고 찍는 상황에서 손이 너무 작아져 **인식이 아예 안 됐다**. 입력 품질을 떨어뜨리는 최적화는 실제 기기에서 확인하기 전에는 넣지 않는다.

## 모바일 화면

- **세로 우선**: 폰 세로 + 손에 들고 하는 경우 한 손 모드(레인 1개)를 자동 선택(`H > W·1.15`).
- **가로·낮은 높이**: `@media (max-height:520px)`에서 여백·글자를 줄이고, 곡 선택은 두 칸(목록 | 상세)으로. 360px 높이에서 시작 버튼이 잘리지 않는지 테스트로 확인.
- 버튼 최소 44px, `touch-action:none`, `user-select:none`, 길게 누름 메뉴 막기.
- iOS: 오디오는 첫 탭에서 `AudioContext.resume()`. `HTMLAudioElement.volume`은 무시되므로 볼륨은 Web Audio 노드로.
- `[hidden]{display:none!important}` — `display:flex` 같은 규칙이 hidden 속성을 이기는 일을 막는다.
