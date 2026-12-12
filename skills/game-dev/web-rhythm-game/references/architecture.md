# 구조: 시계·루프·노트·입력

## 1. 시계는 하나: 오디오 시계

- 곡 시간 `t = audio.now()` (`audio-engine.js`): `ctx.currentTime - t0 - 출력지연`(outputLatency 또는 baseLatency, 최대 0.4초 — 블루투스 이어폰 지연을 뺀다). rAF의 `ts`나 `Date.now()`로 곡 시간을 세면 오디오와 점점 어긋난다.
- 시작 전 여유(preroll 2.5초): `audio.start(buffer, 2.5)` → 처음 2.5초 동안 `t`가 음수. 이 동안 카운트다운(3·2·1·GO)과 첫 노트가 내려오는 모습을 보여 준다.
- 입력 시각 변환: 키·터치 이벤트의 `e.timeStamp`(performance 시계 ms)를 `audio.songTimeAt(e.timeStamp)`로 곡 시간으로 바꾼다. rAF에서 늦게 처리해도 누른 순간으로 판정된다.
- 일시정지는 `AudioContext.suspend()` — 오디오 시계가 같이 멈춘다.

## 2. 매 프레임

```
frame(ts):
  dt = min(0.05, (ts - last)/1000)
  if playing: updatePlay(dt)   // 노트 지나감(미스) 처리, 홀드 진행, 자동 연주
  draw: 배경(캐시) → 레인 → 노트 → 판정선 → fx.draw → HUD(점수·콤보·게이지)
```
- 미스 처리: 아직 판정 안 된 노트가 `t > note.t + win.good`이면 miss.
- 노트 y 위치: `judgeY - (note.t - t) / approach * travel`. 접근 시간(approach)은 난이도·속도 설정으로 바꾼다.

## 3. 노트 수명

`{ t, lane, g, dur, state: 0 대기 | 3 홀드 중 | 4 끝 }`
- 탭: 입력 시각과 `note.t` 차이로 판정 → 끝.
- 홀드: 시작을 판정하고 상태 3 → 끝 시각까지 같은 입력을 유지하면 꼬리 판정(PERFECT). 중간에 놓치면 꼬리 miss. 카메라 입력은 인식이 잠깐 끊겨도(0.25초) 유지한 것으로 본다.
- 판정 대상 찾기: 같은 레인·같은 종류 중 아직 대기인 노트 가운데 `|err| ≤ win.good`이고 가장 가까운 것. 못 찾으면 입력을 버린다(빈 타격은 벌하지 않음 — 카메라는 오인식이 있으므로).

## 4. 입력 방식

| 방식 | 처리 | 판정 범위 |
|---|---|---|
| 키보드 | `keydown`(repeat 무시) → 레인·종류 매핑(예: A·S·D / J·K·L) | ×0.7 |
| 터치 | `pointerdown`을 화면 패드 버튼에 직접. `touch-action:none`, 길게 누름 메뉴 막기 | ×0.7 |
| 카메라 | 손 인식 → 동작이 바뀐 순간(onset) 이벤트(`webcam-hand-gesture` 스킬의 `LaneInput`) | ×1, 미리 들고 있던 동작은 GREAT로 인정 |

- 미리 들고 있기(catch): 카메라는 "바꾸는 순간"만 입력이므로, 노트가 도착할 때 이미 같은 동작을 들고 있으면 GREAT로 인정해 억울함을 없앤다.
- 메뉴도 키보드로: ←→ 곡, ↑↓ 난이도, Enter 시작, Esc 뒤로(포커스가 버튼·입력란일 때는 기본 동작에 맡긴다).

## 5. 보정(입력 지연)

- 설정 두 개: 카메라 보정(ms), 키·터치 보정(ms). 판정 시각 = 입력 곡 시간 - 보정/1000.
- 자동 보정: 보정 전용 짧은 판(BPM 100, 메트로놈 `audio.clickAt(songT)`, 4박 뒤부터 12개 노트)을 평소 플레이 화면으로 진행하고, 판정 오차의 평균을 보정값으로 저장한다. 판정 범위는 넉넉하게(60/140/450ms). 일반 곡 결과 화면에서도 평균 EARLY/LATE가 크면 "보정값 적용" 버튼을 띄운다.

## 6. 화면 전환과 상태

- 화면: title → (camsetup) → select → ready → play ↔ pause → result. `show(name)` 하나로 전환하고, 미리듣기 정지 같은 정리를 여기서 한다.
- 설정·최고 기록은 localStorage(`try/catch` 필수 — 사생활 모드·iframe에서 throw). 버전 키(`v2`)로 기본값 변경을 옮긴다.
- 시험용 훅: `window.__game = S`(상태), `?auto=1`(자동 연주), 필요하면 입력·오디오 객체도 노출.

## 7. 카메라·iframe 주의

- iframe(Claude 아티팩트, 일부 임베드)에서는 카메라 권한이 막힐 수 있다 → `permissionsPolicy.allowsFeature('camera')`로 확인하고 "새 탭에서 열기" 버튼을 보여 준다. itch.io 같은 임베드도 사이트의 권한 정책에 따라 다르므로 같은 확인을 한다.
- 카메라 화면은 거울 반전(셀카처럼)해서 그리고, 손 좌표도 같은 반전을 적용한다.
