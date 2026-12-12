# 테스트: 자동 연주와 Playwright

사람이 직접 하지 않고도 채보·연출·화면·성능을 확인하는 방법들. 모두 Python Playwright(`pip install playwright && playwright install chromium`).

## 1. 게임에 넣어 둘 시험용 훅

- `?auto=1`: 노트 시각에 맞춰 스스로 입력(전부 PERFECT). `?auto=2`: 사람처럼 타이밍을 흔들고(표준편차 약 55ms) 6%는 일부러 놓친다. 자동 연주 중에는 기록 저장·미리듣기를 끈다.
- `window.__game = S`(화면 이름 `screen`, 플레이 상태 `play`: t·combo·counts·gauge·ended…), 필요하면 `window.__audio`, 입력 객체.
- 플레이 중 `S.play.endAt = S.play.t + 0.5`처럼 끝 시각을 당길 수 있게 → 결과 화면을 몇 초 만에 확인.
- 설정은 localStorage — 테스트 전에 `localStorage.setItem('…settings', JSON.stringify({ fps: true }))` 후 새로 고침.

## 2. 자주 쓴 테스트 패턴

| 테스트 | 하는 일 | 확인 |
|---|---|---|
| 연출 스크린샷 | `?auto=1`로 시작 → `wait_for_function("play.pstreak >= 10")` → 110ms·370ms 뒤 스크린샷 | 연속 고지·배너·점수 날리기 위치가 겹치지 않는지 |
| 곡 끝·결과 | 남은 노트를 지우고(`notes.filter(n => n.state === 4)`) `endAt` 당기기 → 결과 화면 600·1300·2700ms 스크린샷 | ALL PERFECT·도장·배지 순서, 신기록 |
| 화면 크기 | 390×844(폰 세로), 844×390·740×360(가로), 1280×720 | 모든 버튼이 화면 안에 있는지(`getBoundingClientRect`) |
| 다국어 | `?lang=ko` / 기본 영어 | 문구 누락(키 이름이 그대로 보이는지) |
| 성능 | CDP `Emulation.setCPUThrottlingRate({rate:4})` + 10초 플레이 중 프레임 시간 평균 | 30fps 이상 |
| 로딩·메모리 | `performance.getEntriesByType('resource')` 바이트 합, 곡 6개 넘긴 뒤 디코딩된 버퍼 크기 | 첫 화면 1MB 안팎, 한 곡 분량 |
| 미리듣기 | `scripts/range_server.py`로 띄우고 곡을 넘기며 `<audio>.currentTime` 확인 | 곡 중간부터 재생 |
| 키보드 메뉴 | ←→↑↓ Enter Esc를 눌러 화면 이름 확인 | 메뉴 이동 |
| 자동 보정·결과 | 보정 판을 자동 연주로 돌려 보정값이 저장되는지 | 설정에 반영 |

## 3. 비교하는 법

- 바꾸기 전 커밋을 `git worktree add ../baseline <commit>`로 꺼내 다른 포트에서 띄우고, 같은 테스트를 번갈아 두 번씩 돌려 비교한다(작업 환경의 성능 편차가 크다).
- 헤드리스 크롬은 GPU 없이 그리기 때문에 절대 FPS는 실제 기기와 다르다. 바뀐 정도만 본다.

## 4. 주의

- 실제 MediaPipe·카메라는 작업 환경에서 쓸 수 없는 경우가 많다 → 가짜 카메라(캔버스 captureStream) + 가짜 인식기(`webcam-hand-gesture` 스킬의 `scripts/test/`).
- 셸에서 테스트 파일을 heredoc으로 만들면 도구 검사에 걸릴 수 있다 → 파일 쓰기 도구로 만든다.
- 사용자에게 받은 파일·외부에서 내려받은 파일은 별도 폴더에 두고 그 안에서 스크립트를 실행하지 않는다.
