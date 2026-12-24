---
name: godot-movie-review
description: Godot 게임의 화면·애니메이션·연출을 녹화해 프레임 단위로 검토할 때 사용. 동작이 어색하다는 말을 들었을 때 원인 찾기(발 미끄러짐, 튀는 자세, 끊기는 전환), 고친 전후 비교, 사용자에게 보낼 짧은 영상 만들기, 화면 없는 서버(Xvfb)에서 Godot 렌더링 확인. godot movie maker, write-movie, fixed fps, frame by frame, contact sheet, before after, animation review, screenshot comparison, mp4 clip.
metadata:
  category: game-dev
  tags: [godot, godot4, movie-maker, 녹화, recording, frames, 프레임, review, 검토, before-after, 전후비교, xvfb, ffmpeg, contact-sheet, animation, 애니메이션]
  version: 1.0.0
  status: stable
  source: "https://github.com/kosj/rune-bastion-defence"
---

# Godot 녹화와 프레임 검토

'Rune Bastion' 타이틀의 동작을 고치며 쓴 방법입니다. 사용자가 "어색해"라고 하면, 정지 화면 몇 장이 아니라 고정 프레임레이트 녹화를 한 프레임씩 넘겨 원인을 찾고, 고친 뒤 같은 방법으로 확인하고, 짧은 영상으로 보여 줍니다.

## 언제 쓰나

- "돌아설 때 어색해", "공격과 피격이 안 이어져", "발이 미끄러져" 같은 동작 지적을 받았을 때
- 연출을 고친 전후를 비교하거나 사용자에게 보여 줄 때
- 화면 없는 서버에서 Godot 화면을 확인해야 할 때

## 준비물

- Godot 에디터(같은 버전), Xvfb, Python 3 + Pillow, ffmpeg
- 게임에 테스트 진입점: 장면을 고르고(`mode=menu` 등) 정해진 시간 뒤 스스로 끝나는(`max_t=`) 테스트 러너 씬. 정지 화면을 정해진 시각에 찍는 옵션(`shots=`, `shot_times=`)이 있으면 더 빠르다.
- 이 스킬의 도구
  - `scripts/record.sh`: Xvfb를 띄우고 `--write-movie` + `--fixed-fps`로 녹화(배경 실행 가능)
  - `scripts/strip.py`: 프레임 범위의 같은 영역을 잘라 번호를 붙인 격자로(밝기 보정)
  - `scripts/sheet.py`: 정지 화면 여러 장을 설명과 함께 나란히(PC·폰 비율 섞여도 됨)
  - `scripts/clip.sh`: 프레임으로 보낼 mp4 만들기(잘라내기·축소)

## 작업 순서

1. **녹화한다.** 고정 프레임레이트라 느린 기계에서도 프레임 n = n/fps초다.
   ```bash
   scripts/record.sh /tmp/mv 20 --bg -- --path . --resolution 1280x720 res://scenes/test_runner.tscn -- mode=menu max_t=20
   ls /tmp/mv | wc -l      # 진행 확인
   ```
   소프트웨어 GL은 1280x720에서 분당 약 20프레임('Rune Bastion' 타이틀): 게임 20초 = 약 15분. 배경으로 돌리고 그동안 다른 일을 한다.
2. **훑어보기 격자로 장면 위치를 찾는다.** 10프레임(0.5초) 간격, 작게.
   ```bash
   python3 scripts/strip.py /tmp/mv 100 440 10 /tmp/over.png --box 560,250,1280,720 --scale 0.33
   ```
3. **문제 구간을 한 프레임씩 크게 본다.** 지적받은 부위만 잘라서(발이면 발, 돌기면 머리·어깨), 그늘이면 `--bright 1.6`.
   ```bash
   python3 scripts/strip.py /tmp/mv 248 284 1 /tmp/turn.png --box 800,240,1160,720 --scale 0.55
   ```
   무엇을 보나: [references/what-to-look-for.md](references/what-to-look-for.md).
4. **원인을 숫자로 확인한다.** 그림으로 짐작한 것을 디버그 출력(상태, 클립 이름·위치, 뼈 높이)으로 확인한다.
   **헤드리스로 돌리면 애니메이션이 멈춰 있을 수 있다**(화면 밖 비활성화 노드가 늘 '화면 밖'). 동작을 재는 출력은 화면이 있는 실행(Xvfb)에서 찍는다.
5. **고치고 같은 조건으로 다시 녹화해 같은 구간을 본다.** 무작위가 있으면 장면이 매번 달라지니 비슷한 사건(첫 공방, 첫 돌아서기)을 찾아 비교한다.
6. **전후·여러 화면을 나란히 놓는다.** `scripts/sheet.py`로 PC 가로·폰 세로를 함께.
7. **짧은 영상으로 보여 준다.** 사용자는 대개 폰에서 본다: 5~8초, 잘라서 540px.
   ```bash
   scripts/clip.sh /tmp/mv 244 110 /tmp/turn.mp4 20 720:600:520:120 540
   ```

## 관문

앞 단계의 관문을 통과하기 전에는 다음 단계로 넘어가지 않는다.

| 단계 | 통과 기준 | 확인 방법 |
|---|---|---|
| 1 녹화 | 지적받은 장면이 들어 있는 고정 fps 녹화가 있고 로그에 스크립트 오류가 없다 | `scripts/record.sh` 출력 |
| 2 원인 | 문제 프레임 번호와 원인(코드·클립·값)을 한 문장으로 말할 수 있다 | `scripts/strip.py` 격자, 화면 있는 디버그 출력 |
| 3 확인 | 고친 뒤 같은 조건 녹화에서 그 현상이 다시 안 보인다 | 같은 범위 `strip.py` |
| 4 보고 | 전후 또는 고친 장면 영상을 사용자에게 보냈다 | `scripts/clip.sh`, `scripts/sheet.py` |

## 확인 목록

- [ ] 고친 뒤의 그림은 새 폴더에 찍었다(이미 있는 파일을 건너뛰는 스크립트가 옛 그림을 보여 줌)
- [ ] 작업 브랜치에 단계마다 커밋·푸시했다(환경이 바뀌면 커밋하지 않은 것은 사라짐)
- [ ] 정지 화면이 아니라 고정 fps 녹화로 봤다
- [ ] 지적받은 부위를 잘라 한 프레임씩 봤다(발, 머리, 손목, 전환 프레임)
- [ ] 동작 관련 디버그 출력은 화면이 있는 실행에서 찍었다
- [ ] PC 가로와 폰 세로를 둘 다 봤다(구도가 바뀌면)
- [ ] 보낼 영상은 짧게 잘랐고, 보내기 전에 몇 프레임을 직접 봤다
- [ ] 다음 문제를 녹화 중에 발견하면 같이 고쳤다(쓰러진 적이 다시 서는 것 같은 다른 결함)

## 참고 자료

- [references/what-to-look-for.md](references/what-to-look-for.md): 현상별로 어느 부위·몇 프레임을 보나, 실제로 찾은 것들
- [references/environment.md](references/environment.md): Xvfb·헤드리스·Movie Maker의 함정
