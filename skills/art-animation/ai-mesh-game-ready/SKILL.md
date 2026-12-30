---
name: ai-mesh-game-ready
description: AI로 만든 3D 메시(VARCO 3D, Meshy, Tripo 같은 GLB)를 게임에 넣기 좋게 다듬을 때 사용. 면이 각짐, 이음매가 갈라짐, 무기 손잡이가 찢어짐, 손가락이 쫙 펴진 채 무기를 듦, 쓰러진 몸이 땅에 묻힘, 옆을 보고 생성됨, 없던 막대가 자람, 메시가 깨지거나 뒤집힘, 끝단이 톱니처럼 찢김, 갑옷 속이 비어 보임, 움직이면 몸이 갑옷을 뚫고 나옴, 삼각형 수 줄이기, 노멀맵 굽기. AI generated mesh cleanup, decimate, bake normal map, hand pose, grip, retarget, triangle budget, Blender headless, glTF.
metadata:
  category: art-animation
  tags: [3d, mesh, 메시, glb, gltf, varco, blender, decimate, 삼각형, normal-map, 노멀맵, hand-pose, 손모양, retarget, godot, game-ready]
  version: 1.2.0
  status: stable
  source: "https://github.com/kosj/rune-bastion-defence"
---

# AI 3D 메시를 게임용으로 다듬기

'Rune Bastion'(Godot 4.7.2, VARCO 3D)의 캐릭터 19종, 건물·소품·무기 40여 개를 만들며 쓴 도구와 순서입니다.
생성기에는 고해상도로 주문하고, 줄이고 굽는 일은 직접 합니다. 스크립트는 모두 화면 없이 돕니다.

## 언제 쓰나

- "캐릭터 메시 품질이 떨어져", "얼굴이 각져 보여", "성벽이 녹아 보여"
- "칼 손잡이가 찢어졌어", "손을 펴고 칼을 들고 있어"
- "쓰러진 적이 땅에 묻혀", "늑대가 옆으로 걸어"

## 준비물

- Blender 4.5 이상(`blender -b`) 또는 pip `bpy`, Python 3와 numpy, scipy
- 생성기에서 받은 고해상도 원본 GLB. **원본은 지우지 않고 따로 보관합니다**(예산이나 도구가 바뀌면 다시 돌림)

## 작업 순서

1. **주문한다.**
   - 캐릭터: 원화에서 무기를 지우고 빈손 T자 자세로 만든 뒤 4만 삼각형으로 받는다. 무기를 든 원화는 손과 무기가 한 덩어리로 굳는다. 6~7천으로 바로 주문하면 얼굴과 장화의 면이 각진다.
   - 건물: 30만 삼각형, 4096 텍스처. 무기·소품: 3만~6만.
   - **애니메이션을 사기 전에** 정면·옆·뒤를 렌더링해 앞을 보고 있는지, 원화에 없던 것이 자라지 않았는지 본다.
2. **건물·소품·무기를 줄인다.** `scripts/process_hq.py`
   ```bash
   blender -b -P scripts/process_hq.py -- <원본 폴더> <출력 폴더> meta.json castle:foot:10.5:e1.0:2048:1024:hard:512
   ```
   - 예산 `e1.0`: 가장 가까운 줌에서 원본과 1px 안에 드는 가장 적은 삼각형을 찾는다. `PX_PER_M`은 카메라에서 계산한다(81.7 = 16m, 900px 화면).
   - 예산 `w2600`: 개수를 정하되 UV 이음매를 먼저 붙인다. 붙이지 않은 `2600`은 이음매가 벌어진다.
   - 건물은 `STRIP_HIDDEN=1`: 어디서도 안 보이는 면(성에서 30만 중 9만)을 먼저 지운다. 남겨 두면 예산을 먹고, 줄일 때 창틈에서 가시가 자란다.
   - 떨어져 나온 조각은 `scripts/drop_islands.py`로 상자 안의 조각만 지운다.
   - 다시 생성한 모델은 `ALBEDO_REF=<이전 GLB 폴더>`로 색을 맞춘다.
3. **캐릭터를 합치고 줄인다.** `scripts/merge_character.py`
   ```bash
   TRIS=9000 NORMAL_PX=256 blender -b -P scripts/merge_character.py -- goblin.glb 1024 run=run.glb attack=attack.glb death=death.glb
   ```
   - 클립별 GLB를 한 파일로 합친다. `TRIS`: 이음매를 붙이고 줄인 뒤 원본의 부드러운 노멀을 옮긴다.
   - `CUT=x0,x1,y0,y1,z0,z1`: 생성기가 지어낸 것을 잘라 막는다. `ALBEDO_SHIFT`: 한 색 계열만 옮긴다.
   - 옆을 보고 나온 4족은 다시 주문하지 말고 `scripts/retarget_clip.py`로 돌리고, 맞게 나온 옛 모델의 동작을 옮긴다.
4. **손을 쥐게 한다.** `python3 scripts/hand_pose.py in.glb out.glb --left relaxed --right grip`
   - 자동 리그에는 손가락 뼈가 없어서 바인드 포즈의 손 메시를 직접 굽힌다.
   - 무기를 쥔 손은 `--right wrap:<손잡이 반지름>:<기울기>`가 `grip`보다 낫다. 손가락을 손잡이에 감고 엄지를 반대쪽에서 닫는다. 반지름은 손 뼈 공간 기준(무기 배율을 곱한 값)이다. 이미 굽힌 손은 `--from <원본 GLB>`으로 되돌리고 다시 잡는다.
   - 쥐기 전에 무기를 본다: 기울어져 있으면 `scripts/straighten.py`로 자루를 +Y에 세우고, 자루가 주먹보다 굵으면 `scripts/slim_grip.py`로 줄인다.
   - `assets/hand_test.gd`(Godot)로 대기·달리기·공격의 손을 네 방향에서 확대해 한 장으로 본다.
   - 로그의 `grip centre`(손 뼈 공간)에 무기 손잡이 가운데를 놓고, `toward the thumb` 쪽으로 날을 세운다. 손잡이는 손바닥을 약 40도 비스듬히 지난다.
5. **땅에 맞춘다.** `blender -b -P scripts/ground_lift.py -- <GLB 폴더> <out.gd>` → 게임에서 `assets/lift_clip.gd`로 적용한다. 동작은 표준 체형으로 만들어져서 덩치 큰 몸은 눕는 순간 등이 묻힌다.
6. **깨진 곳을 찾아 고친다.** `scripts/mesh_closeups.py`
   ```bash
   blender -b -P scripts/mesh_closeups.py -- model.glb closeups/           # 빨강 = 뒷면이 보임, 노랑 = 노멀이 어긋남
   blender -b -P scripts/mesh_closeups.py -- model.glb closeups/ --clay    # 같은 자리를 회색으로
   ```
   - 턱 아래, 겨드랑이, 갑옷 밑면처럼 정면에서 안 보이는 곳에 문제가 남는다. 머리나 갑옷을 바꿔 끼웠으면 옛 부위의 끝이 뚫고 나오지 않는지 본다.
   - 자를 때는 `scripts/clip_mesh.py`의 `clip`으로 선을 따라 자른다. 삼각형을 통째로 버리면 끝단이 톱니가 된다.
   - 속이 비어 보이는 겹판은 조각마다 메우지 말고, 바로 안쪽에 매끈한 안감을 한 겹 넣는다. 멀쩡한 부분은 건드리지 않는다.
   - 노멀은 세 모서리가 모두 뒤집힌 넓은 면만 고친다. 바늘처럼 얇은 면까지 고치면 흰 자국이 생긴다.
   - 앞에서 투영한 문양은 옆을 향한 면에서 옅어지게 한다. 그대로 두면 빗살처럼 늘어난다.
   - **고칠 때마다 게임 화면에서 같은 카메라로 전후를 나란히 본다.** 블렌더에서 깨끗해도 노멀맵과 UV 때문에 게임에서만 파편이 보일 수 있다.
7. **움직이는 동안 갑옷이 뚫리지 않는지 잰다.** `scripts/plate_pose_check.py`
   ```bash
   blender -b -P scripts/plate_pose_check.py -- model.glb --body Body --plates Armor,Hip --max-out 10
   ```
   - 서 있는 자세가 아니라 다리를 가장 크게 벌리고 팔을 가장 높이 든 순간이 기준이다. 나온 시각을 그대로 확대해 눈으로도 본다.
   - 갑옷 가중치는 바로 아래 몸 표면의 가중치를 넓게(4~13cm) 평균 내어 만든다. 골반에는 팔 뼈를, 어깨에는 다리 뼈를 빼고 평균 낸다.
   - 겹판은 판마다 나눠 판 하나 안에서는 위아래로 같은 가중치를 쓴다. 판은 단단하고 겹치는 틈만 움직인다('무광 수은 화가' 골반 갑옷: 늘어남 1.6배 → 1.2배, 관통 32% → 1%).
   - 둥근 어깨 컵은 단단하게 할수록 관통이 늘어난다. 두 수치를 함께 재며 중간값을 고른다.
   - 게임 코드가 더하는 동작(IK, 내딛기)은 GLB에 없으니, 엔진에서 뼈 행렬을 뽑아 클립으로 구운 뒤 잰다.
8. **가까이서 본다.** 하늘을 반사하는 환경에서 렌더링한다(반사할 것이 없으면 쇠가 검게 나온다). 움직임은 `game-dev/godot-character-motion`, 녹화 검토는 `game-dev/godot-movie-review`.

## 관문

앞 단계의 관문을 통과하기 전에는 다음 단계로 넘어가지 않는다.

| 단계 | 통과 기준 | 확인 방법 |
|---|---|---|
| 1 주문 | 앞을 보고 있고, 원화에 없는 것이 없고, 두 손이 비어 있다 | 정면·옆·뒤 렌더 |
| 2 소품 | 갈라진 틈·가시가 없고, `e` 예산이면 오차가 목표 px 이하 | `scripts/process_hq.py`의 `DONE ... err_px` 줄, 가까운 렌더 |
| 3 캐릭터 | `REDUCED` 줄의 개수가 예산과 같고, 얼굴·장화의 면이 각지지 않는다 | `scripts/merge_character.py` 로그, 가까운 렌더 |
| 4 손 | 엄지를 찾았고(오류 없음), 손잡이가 주먹을 지난다 | `scripts/hand_pose.py`, 손 확대 렌더 |
| 5 땅 | 누운 자세에서 몸이 땅 위에 있다 | `scripts/ground_lift.py`의 `LIFT` 줄, 누운 자세 렌더 |
| 6 부위 | 부위별 확대에서 바깥으로 드러난 빨간 띠·점·톱니가 없고, 게임 화면 전후 비교에서 새 파편이 없다 | `scripts/mesh_closeups.py` (종료 코드 0, 그림은 사람이 봄) |
| 7 동작 | 모든 클립의 가장 나쁜 순간에도 갑옷에 덮인 면의 10% 넘게 뚫리지 않는다 | `scripts/plate_pose_check.py` |

## 확인 목록

- [ ] 고해상도 원본과 만든 명령을 다시 돌릴 수 있게 남겼다
- [ ] 원본과 옮긴 GLB의 캐시를 지우고 다시 임포트했다(Godot: 추출된 PNG와 `.godot/imported/<이름>.glb-*`)
- [ ] 초상화·아이콘·타이틀 그림을 새 모델로 다시 찍었다
- [ ] 이름난 작품의 캐릭터와 닮지 않았는지 봤다
