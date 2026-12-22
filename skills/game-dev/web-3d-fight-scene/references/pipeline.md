# 모델·모션 만들기와 변환 ('무명검' 기준, 2026-12 확인)

## VARCO 노드 값

| 노드 | 넣은 값 | 걸린 시간 | 포인트 |
|---|---|---|---|
| `GenerateImage` 캐릭터 시트 | `aspectRatio` 3:4, 정면 전신 A자 자세, 빈손, 밝은 회색 단색 바탕 | 약 1분 | 50 |
| `Generate3D` | `image`=시트 주소, `tPose` 1, `polygonCount` 40000, `topology` tri, `textureSize` 2048, `usePbrTexture` 0, `generateTexture` 1 | 약 4분 | 200 |
| `Rig` | `riggingMode` humanoid, `Generate3D.out → mesh` 간선 | 약 2분 | 0 |
| `Animate` | `mesh`=[{type:"3d", taskId: 리깅 결과}], `animation`=카탈로그 키, `inPlace` 1(제자리) 또는 0(나아가는 동작) | 약 1분 | 10 |

- 그림 노드의 프롬프트·원본도 간선 없이 intrinsic(`prompt`, `sourceImage`, `reference`, `referenceText`)으로 넣을 수 있다.
- 플로가 크면 `get_flow_graph` 결과가 파일로 저장된다. `art-animation/ai-character-consistency`의 `varco_results.py`로 읽는다.
- 포인트가 떨어지면 노드가 `Insufficient points`로 실패한다. 잔액은 커넥터에 안 나온다. '무명검'은 그림 80장 + 모델 3 + 모션 14 = 약 4,700포인트에서 마지막 그림 5장이 실패했다.

## 리그

- 뼈 22개: Root, Hips, Spine, Spine1, Spine2, Neck, Head, Left/RightShoulder·Arm·ForeArm·Hand, Left/RightUpLeg·Leg·Foot·ToeBase.
- 쉬는 자세(T자)에서 모든 뼈의 회전이 0이고 축이 세계 축과 같다. 그래서 모션(뼈 회전 값)을 다른 인물에 이름만 맞춰 옮겨도 된다.
- 키는 1로 맞춰져 나온다(발 y=0, 머리 y≈1). 인물 키 차이는 `root.scale`로 준다('무명검': 1.0 / 1.05 / 1.12).
- 모델은 +Z를 본다. 손 뼈의 축은 팔 방향을 따른다(RightHand: +Y 손끝, +Z 손등, −X 엄지). 손가락 뼈는 없고 손은 펴져 있다.
- 검은 `makeFist`가 접은 주먹 안에 넣는다: 손끝 쪽 47%·73% 두 곳에서 손바닥 쪽으로 80°·100° 접고, 칼날은 엄지 쪽에서 손끝 쪽으로 57° 눕힌다. 축은 묶인 자세의 세계 방향(위·앞)에서 구하므로 다른 리그에도 맞는다.
- 모션 데이터는 Root의 위치 1개 + 뼈 회전 20개. `inPlace` 1이면 수평 이동이 빠져 있어 위치는 엔진이 정한다.
- 가져온 모션은 고개를 약 27° 숙인 채다. `fighter.js`가 목 −0.16, 머리 −0.12 라디안을 덧붙여 얼굴이 보이게 한다. three.js 믹서는 **값이 바뀐 프레임에만** 뼈에 쓰므로(멈춘 동작, 히트스톱에서는 안 씀) 뼈를 직접 `rotateX` 하면 회전이 쌓여 목이 돌아간다. 믹서가 쓴 값을 따로 기억해 두고 거기에 덧붙인다(`lift`).

## 모델 JSON (`export_model.mjs model`)

`{n, tris, min, max, names, parent, rest, ibm, pos, nor, uv, jo, we, idx}` — `pos` Uint16(바운딩 박스 안 0~65535), `nor` Int8, `uv` Uint16, `jo` Uint8 × 4, `we` Uint8 × 4(합 255), `idx` Uint16/32, 모두 base64.
`fighter.js`가 이것으로 `THREE.SkinnedMesh`를 만든다. 텍스처는 glTF와 같이 `flipY = false`.

| | GLB 원본 | 변환 뒤 |
|---|---|---|
| 모델 1개(4만 삼각형, 2048 텍스처 + 노멀맵) | 11MB | JSON 1.1MB + WebP 1024 0.2MB |
| 모션 1개(모델이 통째로 또 들어 있음) | 11MB | 쓸 구간만 평균 15KB |

## 모션 JSON

원본(`export_model.mjs clip`): `{fps, frames, dur, rot:{뼈: Int16 사원수 × frames}, tr:{Root: Float32 xyz × frames}}`.
묶음(`pack_clips.py`): 클립 이름마다 같은 형식 + `loop`, `hit`, `pos`(닿는 순간의 칼끝·손·골반 위치). Root 위치는 기준 인물의 쉬는 위치와의 차이로 바꿔 다른 인물에도 맞게 쓴다(`buildClips(pack, refRoot)`).
