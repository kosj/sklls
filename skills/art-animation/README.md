# 아트·애니메이션 (`art-animation`)

> 이 파일은 `scripts/build_index.py`가 만듭니다. 카테고리 설명은 `categories.yaml`에서 고치세요.

일러스트, 캐릭터 디자인, Live2D 리깅과 모션, 2D/3D 애니메이션 제작 흐름.

**찾는 단어:** live2d, 리깅, rigging, 일러스트, illustration, 캐릭터, character, 애니메이션, animation, 3d, 모델링, psd, vtuber

## 스킬

| 스킬 | 설명 | 태그 | 상태 |
|---|---|---|---|
| [ai-character-consistency](ai-character-consistency/SKILL.md) | AI 이미지 생성·편집(VARCO, gpt-image 등)으로 여러 장면에 같은 인물을 그릴 때 사용. 캐릭터 시트, 장면마다 얼굴이 달라짐, 시간이 흐르며 나이 들어 보이게(나이 이어짐, aging), 한 군데만 고치는 부분 수정과 원본 합성(inpaint, composite), 수십 장 일괄 편집, 손·소품·글자 오류 검수, 수정 전후 비교표. | ai-image, character-sheet, consistency, aging, partial-edit, composite, varco, gpt-image, review, visual-novel, opencv | stable |
| [ai-mesh-game-ready](ai-mesh-game-ready/SKILL.md) | AI로 만든 3D 메시(VARCO 3D, Meshy, Tripo 같은 GLB)를 게임에 넣기 좋게 다듬을 때 사용. 면이 각짐, 이음매가 갈라짐, 무기 손잡이가 찢어짐, 손가락이 쫙 펴진 채 무기를 듦, 쓰러진 몸이 땅에 묻힘, 옆을 보고 생성됨, 없던 막대가 자람, 메시가 깨지거나 뒤집힘, 끝단이 톱니처럼 찢김, 갑옷 속이 비어 보임, 움직이면 몸이 갑옷을 뚫고 나옴, 삼각형 수 줄이기, 노멀맵 굽기. AI generated mesh cleanup, decimate, bake normal map, hand pose, grip, retarget, triangle budget, Blender headless, glTF. | 3d, mesh, 메시, glb, gltf, varco, blender, decimate, 삼각형, normal-map, 노멀맵, hand-pose, 손모양, retarget, godot, game-ready | stable |
| [anime-sprite-matting](anime-sprite-matting/SKILL.md) | 회색·단색 배경 위에 그린 애니풍 캐릭터 스탠딩이나 대사창 얼굴 그림(AI 생성 등)을 게임용 투명 스프라이트로 만들거나, 스프라이트 가장자리에 흰 테·회색 띠가 보이거나, 팔과 몸통 사이·머리카락 끝 사이·턱과 머리카락 사이에 원래 배경이 남았을 때, 이미 딴 얼굴 스프라이트를 한꺼번에 다시 딸 때 사용. 배경 지우기, 누끼, 투명 처리, 얼굴 창, 프로필 이미지, background removal, alpha matting, halo, fringe, portrait, character sprite cutout, anime segmentation, isnetis. | matting, 누끼, 배경제거, 투명, sprite, 스프라이트, halo, anime-seg, onnx, visual-novel, character | stable |
| [blender-code-sculpt](blender-code-sculpt/SKILL.md) | 석상·갑옷·가면·천 띠·머리카락·바위 같은 3D 조형을 Blender 파이썬(bpy) 코드로 깎고 다듬을 때 사용. 생성 메시 위에 두꺼운 흉갑이나 눈가리개를 덧씌우기, 겹판과 이 빠진 단, 금테, 팽팽한 천, 머리 가닥, 금이 가고 녹물이 밴 돌의 마모 지도, 그림 다시 굽기, 면이 뒤집혀 새까맣게 나오는 문제, 웹용으로 내보내기까지. procedural sculpt, bpy, bmesh, armor, cuirass, drapery, statue, weathering map, baked texture, flipped normals, headless blender. | blender, bpy, bmesh, 3d, 조형, 석상, 갑옷, 흉갑, 천, 마모, 텍스처, 베이크, procedural, weathering, headless, glb | stable |
| [live2d-workflow](live2d-workflow/SKILL.md) | 일러스트 한 장을 움직이는 Live2D 스타일 캐릭터로 만들 때 사용. Live2D Forge(live2d-forge CLI)로 파츠 분리, 레이어 PSD, 가려진 부분 채우기, 자동 리깅과 머리카락·팔 물리, 립싱크, 품질 검사, .k2d 출력, WebGPU 웹 플레이어 임베드까지. live2d, auto rig, psd layer split, vtuber avatar, single image to live2d. | live2d, live2d-forge, rigging, auto-rig, psd, layer-decomposition, k2d, webgpu, lip-sync, face-tracking, vtuber, nano-banana, see-through, gemini | stable |
| [pn-character-animation](pn-character-animation/SKILL.md) | Unreal 스켈레탈 캐릭터의 애니메이션을 리타게팅·보정하고 게임 상태 전환에 연결한다. 기상·피격·공격 모션의 자세 끊김, 무기 그립 이탈, 재생과 AI 이동 시점 불일치를 해결할 때 사용한다. 장비 형상 제작은 pn-character-parts 범위다. | unreal, animation, 애니메이션, retarget, 리타게팅, combat, 걷기, motion-matching, capture, blind-review | stable |
| [pn-character-parts](pn-character-parts/SKILL.md) | 언리얼 캐릭터의 메타휴먼 준비, 완전 바디·피부 정리, 모듈형 장비와 로브·망토 등 천 의상 제작·재질·피팅·뼈대 연결·게임 적용을 진행한다. 캐릭터 파츠 제작·교체·수리나 해당 제작 파이프라인을 재사용할 때 사용한다. 모든 체형의 자동 피팅이나 천 시뮬레이션 성공을 보증하지 않는다. | unreal, character, 캐릭터, mesh, 메시, metahuman, cloth, 망토, groom, blender, varco, wings | stable |
| [pn-quadruped-creature](pn-quadruped-creature/SKILL.md) | 네 발 동물과 짐승형 몬스터(늑대, 멧돼지, 여우, 곰, 말 등)를 그림, 3D 생성, 게임용 메시, 네 발 뼈대, 동작, Groom 털, Unreal 시험 무대 촬영까지 만든다. 네 발 뼈대 리타게팅, 발 미끄러짐, 뒷발목 꺾임, 털 색·좌우 뒤집힘·GPU 시간·털 사라짐을 고칠 때도 사용한다. 사람형은 pn-character-parts와 pn-character-animation 범위다. | unreal, quadruped, 네발동물, 늑대, monster, 몬스터, rig, groom, fur, 털, blender, varco | stable |
| [web-human-hair-cloth](web-human-hair-cloth/SKILL.md) | 브라우저에서 실시간으로 움직이는 사람 캐릭터의 얼굴 닮은꼴, 극실사 피부와 눈, 앞머리와 긴 머리, 망토와 코트 같은 천 물리를 다듬을 때 사용. "얼굴이 원본과 다르다", "눈이 몰려 보인다, 노려본다, 부어 보인다", "앞머리가 눈을 가린다", "보내 준 사진과 실제 화면이 다르다", "머리끝이 뭉텅 잘려 보인다", "망토가 몸을 뚫는다", "휴대폰에서 물리가 느리다"를 재서 고치기. realtime human character, face likeness, landmarks, hair cards, fringe, cloth simulation, WebAssembly solver, three.js skin shader, LOD. | three.js, blender, 얼굴, 닮은꼴, 특징점, mediapipe, 머리카락, 앞머리, 헤어카드, 망토, 천, 물리, wasm, 극실사, lod | stable |
