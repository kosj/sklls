# 아트·애니메이션 (`art-animation`)

> 이 파일은 `scripts/build_index.py`가 만듭니다. 카테고리 설명은 `categories.yaml`에서 고치세요.

일러스트, 캐릭터 디자인, Live2D 리깅과 모션, 2D/3D 애니메이션 제작 흐름.

**찾는 단어:** live2d, 리깅, rigging, 일러스트, illustration, 캐릭터, character, 애니메이션, animation, 3d, 모델링, psd, vtuber

## 스킬

| 스킬 | 설명 | 태그 | 상태 |
|---|---|---|---|
| [ai-character-consistency](ai-character-consistency/SKILL.md) | AI 이미지 생성·편집(VARCO, gpt-image 등)으로 여러 장면에 같은 인물을 그릴 때 사용. 캐릭터 시트, 장면마다 얼굴이 달라짐, 시간이 흐르며 나이 들어 보이게(나이 이어짐, aging), 한 군데만 고치는 부분 수정과 원본 합성(inpaint, composite), 수십 장 일괄 편집, 손·소품·글자 오류 검수, 수정 전후 비교표. | ai-image, character-sheet, consistency, aging, partial-edit, composite, varco, gpt-image, review, visual-novel, opencv | stable |
| [ai-mesh-game-ready](ai-mesh-game-ready/SKILL.md) | AI로 만든 3D 메시(VARCO 3D, Meshy, Tripo 같은 GLB)를 게임에 넣기 좋게 다듬을 때 사용. 면이 각짐, 이음매가 갈라짐, 무기 손잡이가 찢어짐, 손가락이 쫙 펴진 채 무기를 듦, 쓰러진 몸이 땅에 묻힘, 옆을 보고 생성됨, 없던 막대가 자람, 삼각형 수 줄이기, 노멀맵 굽기. AI generated mesh cleanup, decimate, bake normal map, hand pose, grip, retarget, triangle budget, Blender headless, glTF. | 3d, mesh, 메시, glb, gltf, varco, blender, decimate, 삼각형, normal-map, 노멀맵, hand-pose, 손모양, retarget, godot, game-ready | stable |
| [anime-sprite-matting](anime-sprite-matting/SKILL.md) | 회색·단색 배경 위에 그린 애니풍 캐릭터 스탠딩이나 대사창 얼굴 그림(AI 생성 등)을 게임용 투명 스프라이트로 만들거나, 스프라이트 가장자리에 흰 테·회색 띠가 보이거나, 팔과 몸통 사이·머리카락 끝 사이·턱과 머리카락 사이에 원래 배경이 남았을 때, 이미 딴 얼굴 스프라이트를 한꺼번에 다시 딸 때 사용. 배경 지우기, 누끼, 투명 처리, 얼굴 창, 프로필 이미지, background removal, alpha matting, halo, fringe, portrait, character sprite cutout, anime segmentation, isnetis. | matting, 누끼, 배경제거, 투명, sprite, 스프라이트, halo, anime-seg, onnx, visual-novel, character | stable |
| [live2d-workflow](live2d-workflow/SKILL.md) | 일러스트 한 장을 움직이는 Live2D 스타일 캐릭터로 만들 때 사용. Live2D Forge(live2d-forge CLI)로 파츠 분리, 레이어 PSD, 가려진 부분 채우기, 자동 리깅과 머리카락·팔 물리, 립싱크, 품질 검사, .k2d 출력, WebGPU 웹 플레이어 임베드까지. live2d, auto rig, psd layer split, vtuber avatar, single image to live2d. | live2d, live2d-forge, rigging, auto-rig, psd, layer-decomposition, k2d, webgpu, lip-sync, face-tracking, vtuber, nano-banana, see-through, gemini | stable |
