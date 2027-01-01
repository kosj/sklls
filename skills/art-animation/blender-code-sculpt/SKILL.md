---
name: blender-code-sculpt
description: 석상·갑옷·가면·천 띠·머리카락·바위 같은 3D 조형을 Blender 파이썬(bpy) 코드로 깎고 다듬을 때 사용. 생성 메시 위에 두꺼운 흉갑이나 눈가리개를 덧씌우기, 겹판과 이 빠진 단, 금테, 팽팽한 천, 머리 가닥, 금이 가고 녹물이 밴 돌의 마모 지도, 그림 다시 굽기, 면이 뒤집혀 새까맣게 나오는 문제, 웹용으로 내보내기까지. procedural sculpt, bpy, bmesh, armor, cuirass, drapery, statue, weathering map, baked texture, flipped normals, headless blender.
metadata:
  category: art-animation
  tags: [blender, bpy, bmesh, 3d, 조형, 석상, 갑옷, 흉갑, 천, 마모, 텍스처, 베이크, procedural, weathering, headless, glb]
  version: 1.0.0
  status: stable
  source: "'트리베리아' 보스 기획서 — 세 얼굴 석상 보스 모델 (Blender bpy, 2026-12~2027-01)"
---

# 코드로 깎는 3D 조형 (Blender bpy)

생성 메시(VARCO 3D)로 만든 석상 위에 흉갑·눈가리개·머리카락·뿌리를 코드로 새로 깎아 얹으며 쓴 절차와 부품이다.
메시를 줄이고 손을 쥐게 하는 일은 `art-animation/ai-mesh-game-ready`, 화면에서 보이게 하는 일은 `game-dev/threejs-realtime-boss`를 쓴다.

## 언제 쓰나

- "메시가 시안과 달리 밋밋하다, 부피감이 없다", "갑옷이 종이 같다", "눈가리개가 칠한 것 같다"
- "돌이 너무 매끈하다, 낡아 보이게 해줘", "금이 금처럼 보이지 않는다"
- "덧댄 갑옷만 까맣게 나온다"

## 준비물

- Blender 4.5 이상(`blender -b -P 파일 -- 인자`) 또는 `pip install bpy`, numpy, scipy, Pillow
- 시안 그림. 부위마다 확대해 **무엇으로 이루어졌는지**(판 몇 장, 단의 모양, 이음) 말로 적고 시작한다.

## 작업 순서

1. **시안과 지금 모델을 같은 부위로 나란히 확대한다.** "낡아 보이게"가 아니라 "세 단의 판, 가운데가 뾰족하게 내려오는 아랫단, 목까지 이어지는 등뼈"처럼 적는다.
   그림(텍스처)으로 덧칠해 해결하려는 부위가 실제로는 **형태**가 없는 것이 아닌지 먼저 본다. 눈가리개와 금 눈물이 그랬다.
2. **원래 몸의 치수를 잰다.** `scripts/sculpt_kit.py`의 `radial_profile`이 몸 둘레 반지름 지도를 만든다.
   덧대는 것은 늘 이 지도 **바깥으로만** 더한다. 그래야 몸이 작아지거나 뚫고 나오지 않는다.
3. **부품을 깎는다.** 부위별 조립법은 [references/recipes.md](references/recipes.md).
   ```bash
   blender -b -P scripts/sculpt_kit.py -- demo.blend      # 원통에 흉갑 한 단을 씌우는 예제
   ```
4. **면의 방향을 검사한다.** 미리보기는 양면을 그려서 뒤집혀도 멀쩡해 보인다.
   ```bash
   blender -b -P scripts/normals_check.py -- model.blend cuirass,band
   ```
5. **빠른 시험 조립을 따로 둔다.** 전체 조립(4분)을 기다리지 말고, 그 부품과 바탕 몸만 불러 점토 재질로 네 방향을 찍는다(10초).
6. **마모 지도를 만든다.** `python3 scripts/wear_map.py out/ --size 1024` → 금·녹물·구멍과 기울기 두 장. 모든 돌 부품이 함께 쓴다.
7. **움직여 본다.** 바깥으로 더한 만큼 망토와 무기가 지나던 자리를 빼앗는다. 서 있는 자세가 아니라 스킬마다 가장 크게 움직인 순간을 찍는다.
   '트리베리아'에서는 새 흉갑이 대기 자세에서는 멀쩡했지만, 몸을 비트는 스킬에서 망토를 뚫고 나왔다.
8. **전체 조립 → 게임 화면에서 같은 카메라로 전후 비교.** 조립이 끝났다는 표시를 확인한 뒤에 찍는다.

## 관문

앞 단계의 관문을 통과하기 전에는 다음 단계로 넘어가지 않는다.

| 단계 | 통과 기준 | 확인 방법 |
|---|---|---|
| 1 분석 | 시안의 부위마다 구조를 문장으로 적었다 | 나란히 확대한 그림 (사람이 봄) |
| 2 조형 | 점토 그림 네 방향에서 시안과 윤곽이 같고 원래 몸보다 작아진 곳이 없다 | 시험 조립 그림 (사람이 봄) |
| 3 방향 | 덧댄 껍데기의 바깥을 보는 비율이 0.6 이상 | `scripts/normals_check.py` |
| 4 마모 | 이음매가 보이지 않고 세 채널이 비어 있지 않다 | `scripts/wear_map.py` |
| 5 동작 | 가장 크게 움직이는 자세마다 덧댄 판이 천·무기·팔을 뚫지 않는다 | `skills/art-animation/ai-mesh-game-ready/scripts/plate_pose_check.py`, 스킬마다 찍은 그림 |
| 6 조립 | 조립 기록에 오류가 없고 완료 표시가 있다 | 조립 기록 |
| 7 화면 | 게임 화면에서 같은 시점으로 전후를 확대해 봤다 | `skills/game-dev/threejs-realtime-boss/scripts/scene_check.js` |

## 확인 목록

- [ ] 사용자가 정한 부피(가슴 크기 등)를 줄이지 않았다
- [ ] 움직이는 뼈에 맞게 묶었다: 덧댄 판은 바탕 몸과 같은 가중치를 쓴다
- [ ] 줄이는 비율(LOD)을 새 부품에도 정했다
- [ ] 그림을 다시 만들었으면 묶는 단계까지 다시 돌렸다

## 참고 자료

- [references/recipes.md](references/recipes.md): 흉갑, 눈가리개, 금물, 머리 가닥, 깨진 껍데기, 얼굴 돌결
- [references/pipeline.md](references/pipeline.md): 조립 순서, 굽기, 내보내기, 좌표 변환
