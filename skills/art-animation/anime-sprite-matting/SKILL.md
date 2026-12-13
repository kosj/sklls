---
name: anime-sprite-matting
description: 회색·단색 배경 위에 그린 애니풍 캐릭터 스탠딩(AI 생성 등)을 게임용 투명 스프라이트로 만들거나, 스프라이트 가장자리에 흰 테·회색 띠가 보이거나, 팔과 몸통 사이·머리카락 끝 사이·턱과 머리카락 사이에 원래 배경이 남았을 때 사용. 배경 지우기, 누끼, 투명 처리, background removal, alpha matting, halo, fringe, character sprite cutout, anime segmentation, isnetis.
metadata:
  category: art-animation
  tags: [matting, 누끼, 배경제거, 투명, sprite, 스프라이트, halo, anime-seg, onnx, visual-novel, character]
  version: 1.0.0
  status: stable
  source: "https://huggingface.co/skytnt/anime-seg (분할 모델, Apache-2.0)"
---

# 애니풍 캐릭터 스프라이트 배경 지우기

비주얼 노벨 '빛 없는 자(The Lightless)'의 6인 스탠딩(1152×1536, 회색 배경 RGB 약 210)을 투명 스프라이트로 만들며 두 번 고친 절차다.
처음에는 가장자리 흰 테·회색 띠가, 두 번째에는 팔과 몸통 사이·머리카락 끝 사이의 회색 바탕이 남아 사용자가 화면에서 찾아냈다.
색만 보는 방법은 은발·흰 옷·은색 장갑(바탕색과 비슷한 전경)과 갇힌 바탕을 구별하지 못한다. 그래서 색으로 알파를 계산하고,
애니 캐릭터 분할 모델로 '어디가 바탕인가'를 판단한다.

## 언제 쓰나

- AI로 만든 캐릭터 스탠딩·표정 그림을 게임용 투명 PNG/WebP로 바꿀 때
- "캐릭터 테두리가 지저분해", "팔 사이에 배경이 남았어", "머리카락 사이 하얀 점"을 들었을 때
- 스프라이트를 다시 만든 뒤 배경 찌꺼기가 없는지 검사할 때

맞지 않는 경우: 실사 사진(분할 모델이 애니풍 전용), 바탕이 복잡한 그림(단색·완만한 그라데이션 바탕을 가정).
Live2D용 파츠 분리는 `art-animation/live2d-workflow`.

## 준비물

```bash
pip install numpy opencv-python-headless pillow onnxruntime
curl -L -o isnetis.onnx https://huggingface.co/skytnt/anime-seg/resolve/main/isnetis.onnx   # 약 176MB, Apache-2.0
```

- 원본: 단색(또는 완만한 그라데이션) 바탕 위의 전신·상반신 그림. 테두리 6px이 모두 바탕이어야 한다(바탕색을 테두리에서 잰다).
- 이 스킬의 `scripts/`: `animeseg.py`(캐릭터 마스크), `matte.py`(배경 지우기), `gap_check.py`(남은 배경 검사), `edge_sheet.py`(전후 비교)

## 작업 순서

1. **마스크 만들기.** `python3 scripts/animeseg.py raw/ren.png seg/ren.png --model isnetis.onnx`
   전체 한 번 + 겹친 조각으로 한 번 더 돌려 가는 틈까지 잡는다(1152×1536 한 장 약 20초, CPU 2코어).
2. **얼굴 상자 정하기.** 눈 두 점(xL, yL, xR, yR)과 입(mx, my)으로 `De = xR - xL`, 상자 = 눈 가운데 ±0.95·De, 눈높이 −0.6·De ~ 입 +0.6·De.
   얼굴 상자 안에서는 색만 보는 작은 틈 규칙을 쓰지 않는다(눈썹·흰머리·눈 흰자 보호). 모델이 확실히 바탕이라 한 덩어리(턱과 머리카락 사이)는 지운다.
3. **배경 지우기.** `python3 scripts/matte.py raw/ren.png matte/ren.png --seg seg/ren.png --face 480,185,661,379`
   - 경계 띠에서만 알파를 '픽셀 = 알파·전경색 + (1−알파)·바탕색'으로 계산하고, 가장자리 색을 안쪽 전경색으로 채워 어떤 배경 위에서도 흰 테가 없다.
   - 바탕색과 같은 색인데 모델이 바탕(평균 < 0.35)이라 한 덩어리는 위치와 상관없이 지운다: 팔과 몸통 사이, 겨드랑이, 다리 사이.
   - 바탕색과 거의 같은(거리 < 8) 작은 점은 모델 값이 0.8 미만일 때만 지운다: 머리끝 가닥 사이. 흰 옷·은발 속의 같은 색 점은 모델이 0.85 이상으로 봐서 남는다.
4. **검사.** `python3 scripts/gap_check.py --dir art` (art/raw, art/matte, art/seg 같은 이름끼리)
   하나라도 남은 배경이 기준(전체 300px, 덩어리 60px, 1152×1536 기준)을 넘으면 실패한다. `--overlay`로 남은 곳을 빨갛게 표시해 본다.
5. **눈으로 확인.** `python3 scripts/edge_sheet.py --before 옛.png --after 새.png --out 비교.jpg --label 렌`
   어두운 배경 위 전체 + 가장 많이 달라진 4곳 확대. 밝은 장면에도 쓰면 `--bg 230,220,200`으로 한 번 더. 사용자에게 꼭 보여 준다.
6. **게임 화면으로 확인.** 실제 장면 배경 위, 큰 화면(1600×900 이상)에서 대사창을 숨기고(H) 팔·머리끝을 확대해 본다.
   스프라이트는 화면에서 1.3배까지 커질 수 있어 원본에서 안 보이던 점이 보인다('빛 없는 자', 1543×933 화면).
7. 표정·눈 깜박임·입 그림을 바탕 스프라이트에 덧붙이는 구조라면, 바탕 스프라이트만 다시 만들고 덧붙임 그림은 가장자리를 건드리지 않게 둔다.

## 관문

| 단계 | 통과 기준 | 확인 방법 |
|---|---|---|
| 마스크 | 모든 캐릭터에 같은 크기의 마스크가 있다 | `scripts/animeseg.py` 출력 수 = 원본 수 |
| 배경 지우기 | 남은 배경 검사가 모두 ok | `scripts/gap_check.py --dir` (종료 코드 0) |
| 눈 확인 | 은발·흰 옷·금속·눈 흰자가 뚫리지 않았다 | `scripts/edge_sheet.py` 비교 그림을 사람이 봄 |
| 화면 확인 | 실제 장면, 큰 화면에서 팔 사이·머리끝에 바탕색이 없다 | 게임 화면 확대 캡처 |

## 확인 목록

- [ ] 원본 테두리가 모두 바탕(캐릭터가 테두리에 닿으면 바탕색 추정이 틀린다; 아래 끝은 잘려도 된다)
- [ ] 모든 캐릭터를 같은 명령으로 일괄 처리(한 명만 고치면 다른 인물에 같은 문제가 남는다)
- [ ] `gap_check.py` ok, 비교 그림 확인, 수정 전후 그림을 사용자에게 보여 줌
- [ ] 출처 표기 파일의 제작 도구 칸에 anime-seg(Apache-2.0)를 적음(게임에는 넣지 않음)

## 참고

- `lessons.yaml` — 겪은 문제와 반영한 곳
- 바탕을 지운 뒤의 쓰임(가중치 지도, 표정 덧붙임, WebGL로 숨쉬기·고개 돌리기)은 `game-dev/web-visual-novel`의 '살아 있는 무대' 참고 자료
