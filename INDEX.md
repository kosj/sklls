# 스킬 목록 (INDEX)

> 이 파일은 `scripts/build_index.py`가 만듭니다. 직접 고치지 마세요.
> AI는 기계용 목록인 [`catalog.json`](catalog.json)을 먼저 읽는 편이 빠릅니다.

전체 스킬 33개 · 카테고리 12개

| 카테고리 | 설명 | 스킬 수 |
|---|---|---|
| [아트·애니메이션](#art-animation) `art-animation` | 일러스트, 캐릭터 디자인, Live2D 리깅과 모션, 2D/3D 애니메이션 제작 흐름. | 9 |
| [게임 개발](#game-dev) `game-dev` | 게임 기획, 엔진 작업, 비주얼 노벨, 레벨·밸런스 설계, 출시와 스토어 등록. | 15 |
| [영상·오디오](#media-audio-video) `media-audio-video` | 영상 편집과 제작, 음성 합성, 음악·효과음, 자막, 썸네일. | 4 |
| [글쓰기·콘텐츠](#writing-content) `writing-content` | 블로그와 SNS 글, 대본, 카피, 번역, 교정, 브랜드 말투. | 0 |
| [문서·오피스](#documents-office) `documents-office` | 보고서, 제안서, 스프레드시트, 슬라이드, PDF 같은 문서 산출물. | 0 |
| [데이터·분석](#data-analysis) `data-analysis` | 데이터 수집과 정리, 통계, 시각화, 대시보드, 분석 리포트. | 0 |
| [개발·코딩](#dev-coding) `dev-coding` | 코드 작성, 리뷰, 테스트, 디버깅, 배포, 저장소 관리. | 1 |
| [웹·디자인](#web-frontend) `web-frontend` | 웹사이트와 랜딩 페이지, UI/UX, 디자인 시스템, 프런트엔드 구현. | 3 |
| [자동화·워크플로](#automation-workflow) `automation-workflow` | 반복 업무 자동화, 앱 연동, 예약 작업, 에이전트 파이프라인. | 0 |
| [리서치·학습](#research-learning) `research-learning` | 자료 조사, 요약, 비교 분석, 학습 노트와 퀴즈. | 0 |
| [비즈니스·운영](#business-ops) `business-ops` | 사업 기획, 마케팅, 영업, 고객 응대, 일정·프로젝트 관리. | 0 |
| [저장소 관리](#meta) `meta` | 이 저장소에 스킬을 추가·정리·배포하는 방법 같은 저장소 자체를 위한 스킬. | 1 |

<a id="art-animation"></a>
## 아트·애니메이션 (`art-animation`)

일러스트, 캐릭터 디자인, Live2D 리깅과 모션, 2D/3D 애니메이션 제작 흐름.

| 스킬 | 설명 | 태그 | 상태 |
|---|---|---|---|
| [ai-character-consistency](skills/art-animation/ai-character-consistency/SKILL.md) | AI 이미지 생성·편집(VARCO, gpt-image 등)으로 여러 장면에 같은 인물을 그릴 때 사용. 캐릭터 시트, 장면마다 얼굴이 달라짐, 시간이 흐르며 나이 들어 보이게(나이 이어짐, aging), 한 군데만 고치는 부분 수정과 원본 합성(inpaint, composite), 수십 장 일괄 편집, 손·소품·글자 오류 검수, 수정 전후 비교표. | ai-image, character-sheet, consistency, aging, partial-edit, composite, varco, gpt-image, review, visual-novel, opencv | stable |
| [ai-mesh-game-ready](skills/art-animation/ai-mesh-game-ready/SKILL.md) | AI로 만든 3D 메시(VARCO 3D, Meshy, Tripo 같은 GLB)를 게임에 넣기 좋게 다듬을 때 사용. 면이 각짐, 이음매가 갈라짐, 무기 손잡이가 찢어짐, 손가락이 쫙 펴진 채 무기를 듦, 쓰러진 몸이 땅에 묻힘, 옆을 보고 생성됨, 없던 막대가 자람, 메시가 깨지거나 뒤집힘, 끝단이 톱니처럼 찢김, 갑옷 속이 비어 보임, 움직이면 몸이 갑옷을 뚫고 나옴, 삼각형 수 줄이기, 노멀맵 굽기. AI generated mesh cleanup, decimate, bake normal map, hand pose, grip, retarget, triangle budget, Blender headless, glTF. | 3d, mesh, 메시, glb, gltf, varco, blender, decimate, 삼각형, normal-map, 노멀맵, hand-pose, 손모양, retarget, godot, game-ready | stable |
| [anime-sprite-matting](skills/art-animation/anime-sprite-matting/SKILL.md) | 회색·단색 배경 위에 그린 애니풍 캐릭터 스탠딩이나 대사창 얼굴 그림(AI 생성 등)을 게임용 투명 스프라이트로 만들거나, 스프라이트 가장자리에 흰 테·회색 띠가 보이거나, 팔과 몸통 사이·머리카락 끝 사이·턱과 머리카락 사이에 원래 배경이 남았을 때, 이미 딴 얼굴 스프라이트를 한꺼번에 다시 딸 때 사용. 배경 지우기, 누끼, 투명 처리, 얼굴 창, 프로필 이미지, background removal, alpha matting, halo, fringe, portrait, character sprite cutout, anime segmentation, isnetis. | matting, 누끼, 배경제거, 투명, sprite, 스프라이트, halo, anime-seg, onnx, visual-novel, character | stable |
| [blender-code-sculpt](skills/art-animation/blender-code-sculpt/SKILL.md) | 석상·갑옷·가면·천 띠·머리카락·바위 같은 3D 조형을 Blender 파이썬(bpy) 코드로 깎고 다듬을 때 사용. 생성 메시 위에 두꺼운 흉갑이나 눈가리개를 덧씌우기, 겹판과 이 빠진 단, 금테, 팽팽한 천, 머리 가닥, 금이 가고 녹물이 밴 돌의 마모 지도, 그림 다시 굽기, 면이 뒤집혀 새까맣게 나오는 문제, 웹용으로 내보내기까지. procedural sculpt, bpy, bmesh, armor, cuirass, drapery, statue, weathering map, baked texture, flipped normals, headless blender. | blender, bpy, bmesh, 3d, 조형, 석상, 갑옷, 흉갑, 천, 마모, 텍스처, 베이크, procedural, weathering, headless, glb | stable |
| [live2d-workflow](skills/art-animation/live2d-workflow/SKILL.md) | 일러스트 한 장을 움직이는 Live2D 스타일 캐릭터로 만들 때 사용. Live2D Forge(live2d-forge CLI)로 파츠 분리, 레이어 PSD, 가려진 부분 채우기, 자동 리깅과 머리카락·팔 물리, 립싱크, 품질 검사, .k2d 출력, WebGPU 웹 플레이어 임베드까지. live2d, auto rig, psd layer split, vtuber avatar, single image to live2d. | live2d, live2d-forge, rigging, auto-rig, psd, layer-decomposition, k2d, webgpu, lip-sync, face-tracking, vtuber, nano-banana, see-through, gemini | stable |
| [pn-character-animation](skills/art-animation/pn-character-animation/SKILL.md) | Unreal 스켈레탈 캐릭터의 애니메이션을 리타게팅·보정하고 게임 상태 전환에 연결한다. 기상·피격·공격 모션의 자세 끊김, 무기 그립 이탈, 재생과 AI 이동 시점 불일치를 해결할 때 사용한다. 장비 형상 제작은 pn-character-parts 범위다. | unreal, animation, 애니메이션, retarget, 리타게팅, combat, 걷기, motion-matching, capture, blind-review | stable |
| [pn-character-parts](skills/art-animation/pn-character-parts/SKILL.md) | 언리얼 캐릭터의 메타휴먼 준비, 완전 바디·피부 정리, 모듈형 장비와 로브·망토 등 천 의상 제작·재질·피팅·뼈대 연결·게임 적용을 진행한다. 캐릭터 파츠 제작·교체·수리나 해당 제작 파이프라인을 재사용할 때 사용한다. 모든 체형의 자동 피팅이나 천 시뮬레이션 성공을 보증하지 않는다. | unreal, character, 캐릭터, mesh, 메시, metahuman, cloth, 망토, groom, blender, varco, wings | stable |
| [pn-quadruped-creature](skills/art-animation/pn-quadruped-creature/SKILL.md) | 네 발 동물과 짐승형 몬스터(늑대, 멧돼지, 여우, 곰, 말 등)를 그림, 3D 생성, 게임용 메시, 네 발 뼈대, 동작, Groom 털, Unreal 시험 무대 촬영까지 만든다. 네 발 뼈대 리타게팅, 발 미끄러짐, 뒷발목 꺾임, 털 색·좌우 뒤집힘·GPU 시간·털 사라짐을 고칠 때도 사용한다. 사람형은 pn-character-parts와 pn-character-animation 범위다. | unreal, quadruped, 네발동물, 늑대, monster, 몬스터, rig, groom, fur, 털, blender, varco | stable |
| [web-human-hair-cloth](skills/art-animation/web-human-hair-cloth/SKILL.md) | 브라우저에서 실시간으로 움직이는 사람 캐릭터의 얼굴 닮은꼴, 극실사 피부와 눈, 앞머리와 긴 머리, 망토와 코트 같은 천 물리를 다듬을 때 사용. "얼굴이 원본과 다르다", "눈이 몰려 보인다, 노려본다, 부어 보인다", "앞머리가 눈을 가린다", "보내 준 사진과 실제 화면이 다르다", "머리끝이 뭉텅 잘려 보인다", "망토가 몸을 뚫는다", "휴대폰에서 물리가 느리다"를 재서 고치기. realtime human character, face likeness, landmarks, hair cards, fringe, cloth simulation, WebAssembly solver, three.js skin shader, LOD. | three.js, blender, 얼굴, 닮은꼴, 특징점, mediapipe, 머리카락, 앞머리, 헤어카드, 망토, 천, 물리, wasm, 극실사, lod | stable |

<a id="game-dev"></a>
## 게임 개발 (`game-dev`)

게임 기획, 엔진 작업, 비주얼 노벨, 레벨·밸런스 설계, 출시와 스토어 등록.

| 스킬 | 설명 | 태그 | 상태 |
|---|---|---|---|
| [ai-native-game-vfx](skills/game-dev/ai-native-game-vfx/SKILL.md) | 게임 스킬·전투 VFX를 AI 리소스 제작, 엔진 네이티브 구성, 애니메이션 연결, 실제 플레이 영상·성능 검수와 반복 개선까지 진행한다. 신규 효과 제작·프로토타입 제품화·기존 효과의 품질 개선에 사용하며, 콘셉트 그림만 요청한 작업에는 적용하지 않는다. | unreal, vfx, niagara, 이펙트, spell, 스킬이펙트, flipbook, impact, 타격감 | stable |
| [game-fx-resource-kit](skills/game-dev/game-fx-resource-kit/SKILL.md) | 게임 VFX에 쓰는 공용 리소스 키트(타일링 노이즈·침식 마스크·그라디언트 LUT·번개·균열·충격파 텍스처, 2D 유체 시뮬 플립북+모션벡터, FX 메시, 마스터 파티클/메시/데칼 재질)를 결정적으로 생성하고 Unreal로 임포트한다. 이펙트가 정적 카드·솜 덩어리처럼 보이거나 공용 텍스처·마스터 재질이 없을 때, 새 프로젝트의 FX 기반을 만들 때 사용한다. 개별 스킬 효과의 연출·검수는 ai-native-game-vfx 범위다. | vfx, texture, noise, flipbook, 플립북, fx-mesh, master-material, unreal, 노이즈 | stable |
| [godot-character-motion](skills/game-dev/godot-character-motion/SKILL.md) | Godot 4에서 가져온 캐릭터 애니메이션(VARCO 3D, Mixamo 같은 휴머노이드 GLB)이 어색할 때 사용. 공격 전에 굳었다 휘두름, 쓰러진 적이 다시 일어섬, 동작 끝에 T자 자세로 튐, 달릴 때 발이 미끄러짐, 제자리에서 돌 때 발바닥째 회전, 대기 자세가 동상 같음, 발이 바닥에서 뜸, 공격·피격 반응이 끊김. character animation polish, foot sliding, turn in place, idle breathing, IK foot planting, hit reaction, knockback, death animation stands up, rest pose pop, attack hold, stride speed. | godot, godot4, animation, 애니메이션, character, 캐릭터, varco, mixamo, ik, foot-sliding, 발미끄러짐, turn-in-place, idle, hit-reaction, 피격, combat, 연출, skeleton-modifier | stable |
| [godot-movie-review](skills/game-dev/godot-movie-review/SKILL.md) | Godot 게임의 화면·애니메이션·연출을 녹화해 프레임 단위로 검토할 때 사용. 동작이 어색하다는 말을 들었을 때 원인 찾기(발 미끄러짐, 튀는 자세, 끊기는 전환), 고친 전후 비교, 사용자에게 보낼 짧은 영상 만들기, 화면 없는 서버(Xvfb)에서 Godot 렌더링 확인. godot movie maker, write-movie, fixed fps, frame by frame, contact sheet, before after, animation review, screenshot comparison, mp4 clip. | godot, godot4, movie-maker, 녹화, recording, frames, 프레임, review, 검토, before-after, 전후비교, xvfb, ffmpeg, contact-sheet, animation, 애니메이션 | stable |
| [godot-title-diorama](skills/game-dev/godot-title-diorama/SKILL.md) | Godot 게임의 타이틀 화면을 메뉴 뒤에서 움직이는 3D 디오라마(성, 영웅, 작은 전투, 하늘)로 만들거나 연출 품질을 올릴 때 사용. 영웅이 버튼에 가림, 타이틀이 밋밋함, 시작하자마자 연출이 안 나옴, 웹에서 3D가 늦게 떠 빈 화면, 미리 렌더링한 그림과 3D가 어긋남, 하늘이 단색, 이펙트가 흰 안개처럼 번짐, 파티클 크기가 안 바뀜. title screen, main menu background, diorama, camera composition, lens shift, off-axis, backdrop crossfade, entrance animation, clouds, particle scale, keep_scale. | godot, godot4, title-screen, 타이틀, main-menu, 연출, camera, 카메라, composition, 구도, lens-shift, backdrop, web, vfx, particles, 파티클, sky, 구름 | stable |
| [godot-web-performance](skills/game-dev/godot-web-performance/SKILL.md) | Godot 4 게임을 웹(HTML5, WebGL2)으로 내보낼 때 첫 로딩을 줄이거나(청크로 나눈 PCK, 경량 엔진 템플릿, 서비스 워커), 전투·플레이 중 끊김(셰이더 컴파일, 첫 불러오기)을 없애거나, 드로우 콜·삼각형·VRAM을 측정하고 화질을 지키며 최적화할 때 사용. godot web export slow loading, pck split, chunked download, shader stutter, shader warmup, PSO cache web, custom export template, wasm size, draw calls, triangles, MultiMesh culling, texture A/B, 로딩 느림, 끊김, 최적화. | godot, godot4, web, html5, webgl2, wasm, pck, loading, 로딩, performance, 성능, shader, 셰이더, warmup, export-template, optimization, 최적화, 측정 | stable |
| [itch-io-html5-release](skills/game-dev/itch-io-html5-release/SKILL.md) | HTML5 웹 게임(리듬 게임, 비주얼 노벨 등)을 itch.io나 GitHub Pages에 출시하거나 고친 빌드를 다시 올릴 때, itch.io 페이지 자료(표지·움직이는 GIF 표지·스크린샷·설명 움짤·배너·문구)를 한 묶음으로 준비할 때, itch.io처럼 다른 출처 iframe에서 게임을 시험할 때, itch.io로 수익화(후원·유료 다운로드판·정산·세금 정보)를 준비하거나, 출시 전에 라이선스를 점검할 때 사용. itch.io upload zip, upload kit, animated cover gif, description gif, screenshots, embed test, update build, zip diff, html5 embed settings, banner, Embed BG, theme, devlog, sell game on itch, payouts tax interview, license audit, THIRD_PARTY_NOTICES, GitHub Pages deploy. | itch.io, html5, release, 출시, 배포, github-pages, monetization, 수익화, license, 라이선스, zip, update, banner, devlog, visual-novel, gif, 움짤, cover, 표지, screenshots, iframe | stable |
| [threejs-realtime-boss](skills/game-dev/threejs-realtime-boss/SKILL.md) | 브라우저에서 플레이어가 직접 조작하는 실시간 3D 보스전·전투 장면을 three.js로 만들거나 화질·이펙트·속도를 끌어올릴 때 사용. 돌·금·천 셰이더(onBeforeCompile), 젖은 바닥 반사, 예고선과 판정선, 검 궤적·빛기둥·광선·연기·불티, 가장자리 계단과 반짝이는 점, 재생 중 깜박임과 끊김, 노트북 내장 그래픽 최적화, 헤드리스 화면 검사까지. three.js boss fight, webgl shader, realtime vfx, telegraph, flicker, aliasing, FXAA, shader warmup, integrated GPU, AAA look in browser. | three.js, webgl, shader, glsl, vfx, 이펙트, 보스전, 셰이더, 깜박임, 안티에일리어싱, 최적화, 내장그래픽, telegraph, playwright, qa | stable |
| [unreal-map-production](skills/game-dev/unreal-map-production/SKILL.md) | 언리얼 엔진에서 실사풍 게임 맵(마을, 전투 필드, 유적, 절벽, 숲)을 스크립트로 만들고 고치고 검수할 때 사용. 맵 완성도 점수가 오르지 않음, 이상한 면이나 검은 구멍이 어느 물체인지 모름, 물건이 뜨거나 묻힘, 몬스터나 보스가 제자리에 섬, 큰 맵에서 에디터 메모리가 터짐, 맵을 다시 열면 설정이 돌아옴, 다른 PC에서 맵이 깨짐, 게임 화면 촬영과 비교 검수가 필요할 때도 사용. Unreal Engine level design, environment art pipeline, headless editor jobs, PCG, Nanite, navmesh, visual review, capture. | unreal, 언리얼, level-design, 맵, 환경, environment, pcg, nanite, landscape, navmesh, review, 검수, 촬영, automation | stable |
| [unreal-niagara-vfx](skills/game-dev/unreal-niagara-vfx/SKILL.md) | Design, author, integrate, bake, cache, and profile Unreal Engine combat VFX with Niagara, Niagara Fluids, materials, ribbons, mesh/sprite renderers, Blueprint, and Sequencer. Use for gameplay-timed effects, Sim Cache versus flipbook decisions, Effect Types, scalability, and packaged-build visual QA. 언리얼 나이아가라 이펙트 제작: 검기, 바닥 균열, 회전 불, 폭발이 어색할 때(검기가 어떤 각도에서 안 보임, 불이 네모나게 잘림, 바위가 떠 보임), Sim Cache와 플립북 선택, 최적화에 사용. | unreal, niagara, vfx, 이펙트, 검기, slash, sim-cache, flipbook, melee | stable |
| [unreal-water-weather-contact](skills/game-dev/unreal-water-weather-contact/SKILL.md) | 언리얼 엔진에서 폭포·비·눈이 캐릭터 몸에 실제로 닿는 것처럼 만들 때 사용. 폭포가 투명한 물처럼 안 보임, 몸에 물이 갈라지지 않음, 젖은 피부와 마름, 날개·얼굴에서 떨어지는 물방울, 몸과 머리카락에 쌓이고 떨어지는 눈, 폭포 앞에서 머리카락(Groom)이 사라짐, 호수에 비친 폭포가 검음, 흐린 날·밤·노을의 물보라와 안개 색을 고칠 때도 사용. Unreal Engine waterfall, wet skin, rain, snow accumulation on characters, water interaction, hair strands behind translucency, weather system. | unreal, 언리얼, waterfall, 폭포, wetness, 젖음, rain, 비, snow, 눈, weather, 날씨, shader, 셰이더, groom, 머리카락 | stable |
| [web-3d-fight-scene](skills/game-dev/web-3d-fight-scene/SKILL.md) | 웹 게임·비주얼 노벨 안에 실시간 3D 검술·격투 장면(컷신, 전투 연출)을 넣을 때 사용. VARCO 3D로 캐릭터 그림 한 장을 3D 모델·자동 리깅·모션(검 휘두르기·막기·피하기·맞기)으로 만들고, three.js로 그린 배경 그림 위에서 재생한다. 모션 구간 고르기, 히트스톱·검기 궤적·먹 튀김·카메라 흔들림 같은 타격감, 숨 맞추기·초식 고르기(QTE), 세로 화면 구도, 헤드리스 검사까지. 3D battle cutscene in browser, three.js skinned character, image to 3D, auto rig, sword fight choreography, hit stop, sword trail, wuxia action, visual novel battle, GLB too heavy for web. | three.js, webgl, 3d, battle, 전투, 검술, 무협, action, cutscene, varco, rigging, animation, 모션, hitstop, visual-novel, playwright, qa | stable |
| [web-action-combat-feel](skills/game-dev/web-action-combat-feel/SKILL.md) | 플레이어가 직접 조작하는 브라우저 3D 액션·소울류 전투의 손맛, 즉 연속 공격의 이어짐, 입력 반응, 타격감(히트스톱, 밀림, 카메라), 회피, 필살기 연출을 만들거나 고칠 때 사용. "동작이 끊긴다", "발이 미끄러진다", "관절이 꺾인다", "타격감이 약하다", "필살기가 밋밋하다", "이펙트 검이 싸구려 같다"를 뼈 위치로 재서 고치기까지. three.js action game, souls-like combat feel, combo chaining, input buffer, hit stop, inertialization, foot sliding, dodge, ultimate skill, AnimationMixer. | three.js, 액션, 소울류, 콤보, 타격감, 히트스톱, 회피, 필살기, 관성전환, 발미끄러짐, 입력버퍼, 애니메이션, playwright | stable |
| [web-rhythm-game](skills/game-dev/web-rhythm-game/SKILL.md) | 브라우저(HTML5 캔버스)로 2D 리듬 게임을 만들거나 고칠 때 사용. 박자 분석·채보 자동 생성, 판정·점수·게이지·랭크 밸런스, 난이도 곡선, 타격감·콤보 연출(juice), 오디오 동기화, 모바일 성능·메모리 최적화, 자동 플레이 테스트. web rhythm game, beatmap/chart generation, BPM detection, judgement timing, hit feedback, combo effects, osu/taiko/DJMAX style. | rhythm-game, 리듬게임, html5, canvas, web-audio, beat-detection, 채보, 판정, juice, 타격감, playwright, mobile | stable |
| [web-visual-novel](skills/game-dev/web-visual-novel/SKILL.md) | 브라우저에서 하는 비주얼 노벨(웹 VN, 선택지·멀티 엔딩 스토리 게임)을 기획부터 출시까지 만들거나 고칠 때 사용. 대본 문법과 변환, 단일 HTML 엔진, 한·영·일 번역과 줄 번호 다시 연결, AI 장면·표정 그림, Live2D처럼 숨 쉬고 고개 돌리는 캐릭터(WebGL), 깊이 있는 2.5D 배경, 손으로 하는 연출(길게 누르기·문지르기·속마음 보기), 배경음·효과음, 자동 플레이 테스트, 장면 순서 대조표, 출시용 스크린샷, GitHub Pages·itch.io 출시. | visual-novel, web-game, html5, branching-story, i18n, playwright, varco, elevenlabs, itch.io, github-pages, webgl, live2d-style, parallax, depth, interactive | stable |

<a id="media-audio-video"></a>
## 영상·오디오 (`media-audio-video`)

영상 편집과 제작, 음성 합성, 음악·효과음, 자막, 썸네일.

| 스킬 | 설명 | 태그 | 상태 |
|---|---|---|---|
| [photo-song-motion-video](skills/media-audio-video/photo-song-motion-video/SKILL.md) | 모임·여행·가족 사진 여러 장으로 모션그래픽 영상을 만들고 AI 자작곡과 노래방 자막을 넣을 때 사용. 송년회·동창회·결혼·졸업·회고 영상, 사진 슬라이드쇼 영상, 뮤직비디오형 사진 영상, 박자에 맞춘 컷 편집, AI 노래 길이 줄이기, 잘못 부른 구절 지우기, 보컬 분리, 가사 싱크. photo slideshow video, motion graphics, year-end party or reunion video, AI song with vocals (VARCO Sound), karaoke captions, beat-synced editing, vocal separation, lyric alignment, HTML canvas to mp4. | photo-video, 사진영상, 송년회, 동창회, motion-graphics, 모션그래픽, karaoke, 노래방자막, ai-music, 자작곡, varco-sound, beat-sync, vocal-separation, 보컬분리, whisper, lyric-alignment, canvas, playwright, ffmpeg, pixel-art | stable |
| [pn-game-audio](skills/media-audio-video/pn-game-audio/SKILL.md) | 게임 효과음·기합·배경음을 생성 또는 편집하고 Unreal에 연결해 실제 재생과 음량을 검수한다. 후보 선정, 정확한 기합 발음과 부분 피치 편집, 명중 이벤트 연결, BGM 루프·전환, 무음 녹음과 저장 실패 진단에 사용한다. | unreal, audio, sfx, 효과음, 기합, bgm, elevenlabs, varco, loudness | stable |
| [web-fight-sound](skills/media-audio-video/web-fight-sound/SKILL.md) | 웹 브라우저 액션 게임의 타격음·검 부딪치는 소리·휘두르는 소리·기합·대사·배경음을 만들고 섞을 때 사용. "검 소리가 종소리 같다", "소리가 바뀌지 않았다", "휴대폰에서 안 들린다", "캐릭터 목소리가 없다" 같은 지적을 재서 고치기, 쇠울림 제거, 한 사람 목소리로 맞추기, WebAudio 믹서와 리미터, 소리 파일 캐시까지. web audio, sword clash, metal ringing, parry sound, hit sound, voice grunts, loudness, mobile speaker, OfflineAudioContext, VARCO Sound, ElevenLabs. | webaudio, 타격음, 효과음, 기합, 목소리, 종소리, 리미터, 믹서, 휴대폰, 캐시, sfx, varco, python, scipy | stable |
| [web-game-film](skills/media-audio-video/web-game-film/SKILL.md) | 브라우저에서 도는 3D 게임이나 웹 캐릭터를 유튜브·포트폴리오·스토어용 고해상도 영상으로 찍을 때 사용. 그래픽 카드가 없는 컴퓨터에서 1440p 60프레임 영상을 한 장씩 그려 만들기, 영상용 카메라와 콘티, 게임 소리를 시간에 맞춰 넣기, 장면 이어 붙이기, 전후 비교 사진 찍기까지. web game trailer, gameplay capture, offline rendering, headless Chromium, deterministic frame capture, SwiftShader, three.js video, youtube 1440p60, 게임 영상 촬영, 트레일러. | 영상, 트레일러, youtube, three.js, webgl, playwright, headless, swiftshader, ffmpeg, 60fps, 콘티, 카메라, 전후비교 | stable |

<a id="writing-content"></a>
## 글쓰기·콘텐츠 (`writing-content`)

블로그와 SNS 글, 대본, 카피, 번역, 교정, 브랜드 말투.

_아직 스킬이 없습니다._

<a id="documents-office"></a>
## 문서·오피스 (`documents-office`)

보고서, 제안서, 스프레드시트, 슬라이드, PDF 같은 문서 산출물.

_아직 스킬이 없습니다._

<a id="data-analysis"></a>
## 데이터·분석 (`data-analysis`)

데이터 수집과 정리, 통계, 시각화, 대시보드, 분석 리포트.

_아직 스킬이 없습니다._

<a id="dev-coding"></a>
## 개발·코딩 (`dev-coding`)

코드 작성, 리뷰, 테스트, 디버깅, 배포, 저장소 관리.

| 스킬 | 설명 | 태그 | 상태 |
|---|---|---|---|
| [blind-visual-review](skills/dev-coding/blind-visual-review/SKILL.md) | 게임 화면·3D 모델·이펙트·일러스트·UI의 품질을 점수로 받거나 두 판을 비교해야 할 때 사용. 혼자 보면 점수가 계속 오르는 문제를 막으려고, 이전 판과 지금 판을 이름 없이 섞어 처음 보는 검토자(사람이나 서브에이전트)에게 시안과 나란히 채점받는 절차와 도구. "항목별로 점수 매겨줘", "9점 넘을 때까지", "정말 나아졌는지 봐줘", 전후 비교, 독립 검수. blind A/B review, visual QA, score inflation, before after, independent reviewer, art direction rubric. | review, qa, 채점, 검수, 비교, blind, ab-test, rubric, 점수, 전후비교, subagent, visual | stable |

<a id="web-frontend"></a>
## 웹·디자인 (`web-frontend`)

웹사이트와 랜딩 페이지, UI/UX, 디자인 시스템, 프런트엔드 구현.

| 스킬 | 설명 | 태그 | 상태 |
|---|---|---|---|
| [claude-artifact-heavy-page](skills/web-frontend/claude-artifact-heavy-page/SKILL.md) | 3D 게임·대용량 데이터가 든 웹페이지를 Claude 아티팩트로 만들고 여러 번 갱신할 때 사용. 수십 MB 파일을 나눠 올리기, 버전 충돌, 올린 뒤 내용 확인, 외부 주소가 막힌 환경에서 라이브러리 싣기, WebGL이 꺼진 미리보기, 사용자가 겪은 느림·멈춤·오류를 기록하고 제보받기까지. claude artifact, publish files, large assets, 64MB limit, version conflict, webgl preview, performance log, bug report, self-contained page. | claude, artifact, 아티팩트, 배포, 대용량, webgl, three.js, 버전, 성능기록, 제보, self-contained, csp | stable |
| [web-game-mobile-polish](skills/web-frontend/web-game-mobile-polish/SKILL.md) | 브라우저 게임·비주얼 노벨·인터랙티브 페이지를 휴대폰에서 다듬을 때 사용. 앱 전환이나 화면 잠금 뒤에도 소리가 계속 남(background audio, visibilitychange, pagehide), 첫 터치 전에 소리가 안 남(autoplay unlock), backdrop-filter 유리 흐림이 애니메이션 중 깜박임(blur flicker), iframe·사생활 모드에서 저장 오류가 날 때. | mobile, audio, web-audio, visibilitychange, pagehide, autoplay, backdrop-filter, blur, flicker, playwright, game, visual-novel | stable |
| [webcam-hand-gesture](skills/web-frontend/webcam-hand-gesture/SKILL.md) | 웹페이지·웹 게임에 웹캠 손동작 인식(가위바위보, 손가락 펴짐, 손 위치)을 넣거나, 손 인식이 안 되거나 느리거나 타이밍이 안 맞거나 카메라 화면 때문에 FPS가 떨어지거나 밝은 빛·역광에서 손을 못 찾을 때 사용. MediaPipe Hand Landmarker를 웹 워커로 돌리고 GPU 이상 시 CPU로 바꾸며, 빠른(lite 관절) 모델을 만들어 쓰고, 손을 못 찾을 때만 프레임 빛 보정을 넣어 보며, 21개 관절로 동작을 분류하고 바뀐 순간을 프레임 사이로 보간한다. webcam hand tracking, gesture recognition, mediapipe hands, rock paper scissors, motion input, bright light, backlight, glare, gesture.live style. | mediapipe, hand-tracking, 손인식, 제스처, webcam, 웹캠, gesture, web-worker, wasm, game-input, 카메라, lite-model, 성능, 역광, 밝은빛, clahe | stable |

<a id="automation-workflow"></a>
## 자동화·워크플로 (`automation-workflow`)

반복 업무 자동화, 앱 연동, 예약 작업, 에이전트 파이프라인.

_아직 스킬이 없습니다._

<a id="research-learning"></a>
## 리서치·학습 (`research-learning`)

자료 조사, 요약, 비교 분석, 학습 노트와 퀴즈.

_아직 스킬이 없습니다._

<a id="business-ops"></a>
## 비즈니스·운영 (`business-ops`)

사업 기획, 마케팅, 영업, 고객 응대, 일정·프로젝트 관리.

_아직 스킬이 없습니다._

<a id="meta"></a>
## 저장소 관리 (`meta`)

이 저장소에 스킬을 추가·정리·배포하는 방법 같은 저장소 자체를 위한 스킬.

| 스킬 | 설명 | 태그 | 상태 |
|---|---|---|---|
| [sklls-contributing](skills/meta/sklls-contributing/SKILL.md) | kosj/sklls 저장소에 새 스킬을 추가·업로드하거나, 웹사이트·문서 내용을 스킬로 흡수하거나, 기존 스킬을 고치고 카테고리를 정리할 때 사용. 게임·작품을 만들며 얻은 교훈을 스킬에 반영(회고)하거나, 새 작품을 시작하기 전에 지난 교훈을 점검(사전 부검)할 때도 사용. add a skill, absorb a site into a skill, reorganize categories, lessons learned, retrospective, premortem, quality gates. | skill-authoring, 스킬추가, 흡수, catalog, repository, lessons, 교훈, 회고, 사전부검, 관문 | stable |
