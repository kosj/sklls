# 캐릭터 의상·이동 파이프라인 도구 (pn-character-parts + pn-character-animation)

레시피(데이터) → 결정적 빌더(코드) → 자동 검사 → 영수증(기록).
- 코드는 스킬 패키지에 둔다: 의상·장비·프로필은 `SkillPackages/pn-character-parts/scripts/`, 촬영·게이트는 `SkillPackages/pn-character-animation/scripts/`.
- 캐릭터별 값(프로필·레시피·게이트 설정·작업 JSON)은 캐릭터 문서 폴더에 둔다. 마도사는 `Docs/Characters/CHR_002_ElementalMage/Pipeline/`.
- 도구에는 캐릭터 이름이나 버전 경로를 넣지 않는다.
- 2026-11-18까지는 `Docs/Tools/PNCharacterPipeline/`에 있었다(git 기록으로 추적 가능).

한 번에 실행: `SkillPackages/pn-character-parts/scripts/PNCharacterPipelineRunV001.ps1 -Job <캐릭터 작업 JSON>`. 아래 도구를 순서대로 부르고 영수증을 남긴다.

실행 래퍼는 `Docs/Tools/PNMageAAA/`의 것을 쓴다.
- Unreal 헤드리스: `PNRunUnrealPythonV001.ps1`
- Blender 헤드리스: `PNRunBlenderV001.ps1`
- GPU 잠금: `PNMageEngineLockV001.ps1`

## 도구

| 파일 | 하는 일 | 실측(2026-11-18) |
|---|---|---|
| `SkillPackages/pn-character-parts/scripts/PNExportCharacterReferenceV001.py --profile <json>` (Unreal) | 게임이 그리는 바디·얼굴·장착 파츠를 기준 포즈 메시(`*.mesh.json`, Blender m 좌표)와 `manifest.json`(뼈 위치, 해시)으로 내보낸다. 장착 파츠는 `UPAEquipmentComponent::ApplyLoadout`과 같은 규칙으로 카탈로그에서 찾는다 | 마도사 메시 14개, 약 40초 |
| `SkillPackages/pn-character-parts/scripts/blender/pn_costume_blockout.py --reference <dir> --recipe <json> --out <dir>` (Blender) | 의상 레시피로 레이어 블록아웃을 만든다. 현재/제안 직교 렌더 4방향 + 치수표 + `.blend`. 주의: 형상 코드가 `garment/pn_garment_core.py`와 별도 사본이다 | 약 15초 |
| `SkillPackages/pn-character-parts/scripts/PNSheetV001.py --row "라벨:a.png,b.png" ...` (시스템 Python + Pillow) | 비율을 유지하는 검수 시트(한글 라벨). 셀은 파일 또는 `cap:<촬영 태그>@<구간|f프레임>`(가장 최근 촬영), 뒤에 `#x0,y0,x1,y1`로 잘라낸다. 촬영 비교는 `--capture-row "V005=r_h5_turn" --capture-row "V006=r_h6_turn" --picks turn000,turn315 --crop ...`. 레퍼런스 그림과 촬영을 한 줄에 놓을 수 있다 | 1초 |
| `SkillPackages/pn-character-parts/scripts/PNDataflowProbeV001.py`, `PNClothTemplateProbeV001.py` (Unreal) | Unreal MCP `DataflowAgent` 도구로 천·의상 Dataflow 템플릿·노드·스키마를 조사한다 | 약 1분 |
| `Docs/Characters/CHR_002_ElementalMage/Pipeline/profiles/*.json` | 캐릭터 런타임 외형의 단일 원본(바디·그룸·로드아웃·클립·회전 장식·천 의상·이동 방식) | |
| `SkillPackages/pn-character-parts/scripts/PNBuildCharacterProfileV001.py --profile <json> [--asset <path>] [--dry]` (Unreal) | 프로필 JSON → `UPNCharacterVisualProfile` 에셋. 모든 경로가 로드돼야 저장하고, 다시 읽어 JSON과 필드별로 대조한 뒤 `Validate()`를 실행한다 | 약 20초 |
| `SkillPackages/pn-character-parts/scripts/garment/pn_garment_core.py` | 의상 형상 코어(순수 numpy): 기준 메시, 점유 경계, 치마·띠·밀착(fitted: 몸판·코르셋)·소매(sleeve: 팔 뼈 사슬 둘레), 메시화 | |
| `SkillPackages/pn-character-parts/scripts/garment/PNGarmentGenerateV001.py --reference --recipe --out` (Blender 내장 Python: numpy 포함) | 의상 레시피 → `<Garment>.garment.json`(UE cm, 바깥 방향 면, UV m, 정점별 고정 가중치) | 1초 |
| `SkillPackages/pn-character-parts/scripts/garment/pn_fabric_textures.py --out <dir>` (Blender 내장 Python) | 결정적 텍스처: 능직 노멀, 다마스크 마스크, 금사 자수 테두리 노멀·마스크 | 3초 |
| `SkillPackages/pn-character-parts/scripts/PNBuildGarmentClothV001.py --garments --folder --body --collision [--textures] [--only]` (Unreal) | Geometry Script로 Sim/Render 스태틱 메시(렌더는 안쪽 셸 두께와 안감) → 재질 → 엔진 템플릿 `DF_StaticMeshClothTemplate`로 Chaos Cloth Asset. 평가 → 시뮬 정점 읽기 → MaxDistance 가중치 → 재평가 → 저장 → 재확인 | 의상 2벌 약 25초 |
| `SkillPackages/pn-character-parts/scripts/pn_garment_materials.py` (빌더의 `--textures <dir>`) | 텍스처 임포트(가상 텍스처 끔) → `M_PNGarmentCloth_V2`(UV0 m: 직조·다마스크·광택), `M_PNGarmentTrim_V2`(UV1: 테두리 V 0..1·구슬) → 영역별 MI | 빌드에 포함 |
| `SkillPackages/pn-character-parts/scripts/PNEquipmentVariantV001.py --recipe <json>` (Unreal) | 정적 조각 장비의 비율 변형. 손잡이 기준 균일 축소 → 머리 조각을 자루 끝 기준으로 축소. 새 아이템과 새 카탈로그를 쓰고 원본은 그대로 둔다 | 약 15초 |
| `SkillPackages/pn-character-animation/scripts/PNCharacterMotionCaptureV001.ps1 -Plan <plan> [-ExecCmds ...] [-GameArgs ...] [-NullRHI] [-Audio]` | `UPNMotionCaptureSubsystem`이 고정 시간 간격(1/30초)으로 매 프레임 PNG와 `capture.json`을 남긴다. 기록: 위치·속도·방향, 의상 최저 높이·바닥 아래 정점·최대 반경, 자세(몸통·목 기울기, 팔꿈치·손목), 출발점 8방향 빈 거리. `-NullRHI`는 이미지 없이 수치만 남기고 GPU 잠금이 필요 없다. `-Audio`는 게임 마스터 믹스를 `frames/audio.wav`로 녹음한다(스피커 무음, exec 기록에 `@audio` 시각). 소품 기록: `prop_<m>_min_cm`(축~가장 가까운 천 정점, 매 프레임), `_core_t/_core_z`(접촉 위치), 계획 `near`(뼈~소품 중심 거리). 렌더 촬영은 엔진/GPU 잠금 안에서 호출한다 | 렌더 405장 약 2분, NullRHI 약 1분 |
| `SkillPackages/pn-character-animation/assets/capture/locomotion_side_v2.json` | 대기→걷기→정지→달리기→90° 선회→반전→정지(측면 추적, -X 방향) | |
| `SkillPackages/pn-character-animation/assets/capture/locomotion_side.json`, `turntable.json` | V1 이동 경로(검수 맵에서 막힌다, 함정 22) / 정지 자세 8방향 | |
| `SkillPackages/pn-character-animation/scripts/PNCharacterQualityGateV001.py --capture <run> [--gate <json>] [--reference <run>]` | 촬영의 수치 게이트 → `gate.json/.md`. 판정: 시뮬 데이터 누락, 바닥 관통 0, 최저 높이, 천 폭주 반경, 입력 구간의 실제 이동, 자세(몸통·목 기울기 p95를 기준 촬영 + 허용치와 절대 한계로, 손목 꺾임) | 1초 |
| `Docs/Characters/CHR_002_ElementalMage/Pipeline/gate_locomotion_mage.json` | 마도사 이동 게이트 설정. 기준 촬영은 기존 클립(`pn.Mage.Locomotion 0`)으로 같은 계획을 찍은 것 | |
| `Docs/Tools/PNMageAAA/PNMageReviewV001.ps1 -GameArgs '-PNMageProfile=...'` | 기존 시전 리뷰를 다른 프로필(의상·클립)로 실행 | 약 4분 |
| `SkillPackages/pn-character-parts/scripts/PNBodyShapeVariantV001.py --recipe <json> [--dry-run]` (Unreal) | 완전 바디의 새 버전을 만든다. 영역 부풀림(가슴)과 `seam`(목 개구부를 새 MetaHuman 얼굴의 실행 중 경계에 맞춤)을 모든 LOD에 적용하고, 법선은 변형 차이만 더한다 | 약 40초 |
| `SkillPackages/pn-character-parts/scripts/PNMetaHumanFromPresetV001.py --preset --name --folder --steps duplicate,rig,textures,skin,build [--common] [--show-top-underwear 0]` (Unreal) | 엔진 프리셋으로 새 MetaHuman을 만든다. rig·textures는 Epic 클라우드(사용자 승인), build는 전체 에디터 | 리깅 40초, 텍스처 30초 |
| `SkillPackages/pn-character-parts/scripts/PNMetaHumanEditorBuildV001.ps1 -Name -Folder [-Steps skin,build] [-Common] [-ExtraArgs]` | 위 스크립트를 전체 에디터(`-ExecutePythonScript`)에서 GPU 잠금 안에 실행한다. Texture Graph 베이크 때문에 필요하다 | 빌드 7–14분 |
| `SkillPackages/pn-character-parts/scripts/PNMetaHumanAdoptFaceV001.py --recipe <json>` (Unreal) | 새 얼굴에 맞춰 그룸 바인딩을 이전 얼굴에서 전이해 만들고(있으면 유지), 재질 인스턴스(머리색·피부 텍스처·눈썹)를 만들거나 그 자리에서 고친다 | 약 30초 |
| `SkillPackages/pn-character-parts/scripts/PNGroomGraftV001.py --source --flow --dest [--max-distance 4 --min-dot 0.3 --min-extra 5 --blend 6]` (Unreal) | 짧은 그룸을 새 애셋으로 복제하고, 각 가닥·가져온 가이드의 끝을 긴 그룸의 가장 가까운 가닥 흐름에 잇는다(C++ `UPNGroomEditLibrary.GraftStrandsOntoGroom`, 엔진 그룸 편집 API). 영수증 `Saved/PNGroom/`. `DescribeGroom`·`ExportStrands`로 결과를 잰다 | 7.5만 가닥 약 90초 |
| `SkillPackages/pn-character-parts/scripts/PNGroomLayeredLengthV001.py --recipe <json>` (Unreal) | 짧은 Epic 그룸을 복제해 가닥마다 흐름장을 따라 방위별 높이까지 늘리고, 다발 단위로 같은 결의 웨이브를 넣는다. 가이드 재생성, 가닥 LOD, 얼굴 바인딩을 만들고 영수증과 가닥 내보내기를 `Saved/PNGroom/`에 남긴다 | 7.5만 가닥 약 6–8분 |
| `SkillPackages/pn-character-parts/scripts/PNExportMeshesForGroomV001.py --out <dir> --meshes Name=/Game/...;...` (Unreal) | 스켈레탈·스태틱 메시를 에셋 공간 OBJ(cm, +Y 앞, +Z 위)로 내보낸다. Blender 머리 저작의 두피·충돌 메시용 | 약 1분 |
| `blender -b --python SkillPackages/pn-character-parts/scripts/PNGroomAuthorV001.py -- --recipe <json> [--limit N] [--preview] [--dump] [--no-export] [--overlay <시험값.json>] [--out <stem>]` (Blender 5.2) | 모양 시험은 `--overlay`(레시피 위에 합칠 값, 미리보기 각도 포함)와 `--out`으로 레시피를 고치지 않고 돌린다. 시험 여러 개를 Blender 프로세스로 동시에 돌릴 수 있다. 고른 값만 레시피에 옮긴다. 기존 두피 뿌리에서 머리 모양 전체를 새로 만든다: 다발(lock) 경로 → 다발에 끌리는 보조 가이드 → 가닥, 정수리 볼륨, 이마에서 뒤로 넘김, 몸·의상 위로 미끄러지는 낙하, 납작한 S자 웨이브, 두피에 그린 줄을 따라가는 세 갈래 땋기. 선택 항목: 얼굴 둘레 웨이브를 일찍 시작하는 `face_waves`, 한쪽 어깨 앞으로 넘어오는 다발 `drape`. Alembic(`<out>.abc`), `.blend`, 땋기 뿌리 파일, CPU 미리보기 시트(`--preview`)를 남긴다. `--limit 20`으로 모양부터 본다 | 7.5만 가닥 약 3분, 1/20 약 1분 |
| `SkillPackages/pn-character-parts/scripts/PNGroomImportAuthoredV001.py --recipe <json>` (Unreal) | 위 Alembic을 그룸으로 가져온다(회전 −90, 0, 0). 땋기 가닥을 시뮬레이션 없는 그룹으로 옮기고(C++ `MoveStrandsToStaticGroup`), 템플릿 그룸의 물리·렌더·재질 설정, 생성 가이드, LOD, 얼굴 바인딩을 만든다. 가져온 머리가 바닥 아래면 저장하지 않고 멈춘다 | 약 2분 |
| `... PNGroomImportAuthoredV001.py --recipe <json> --physics-only [--physics-json <file.json>]` (Unreal) | 기존 그룸에 레시피 `unreal.physics`(+ 시험 덮어쓰기 파일)를 적용하고 다시 빌드한다. 가닥을 따라 변하는 커브(`bend_scale`·`stretch_scale`·`radius_scale`·`thickness_scale`: `[[0 뿌리..1 끝, 값], ...]`)는 Python이 키를 못 고쳐 C++ `UPNGroomEditLibrary.SetPhysicsCurve`로 넣는다. 고른 값은 레시피로 옮긴다 | 약 2분 |
| `<numpy python> SkillPackages/pn-character-parts/scripts/PNGroomStrandHealthV001.py <그룸.bin 또는 저작 dump.npz> [--nape <Body.obj>] [--max-tiny 0.001] [--max-fold 0.03] [--json <out>]` (Blender 동봉 python -I) | 가닥 데이터 검사: 겹친 점(0.01 cm 미만 세그먼트) 비율·위치, 90° 넘는 꺾임, 길이, 뿌리·끝 높이. `.bin`(`ExportStrands`)이면 실제로 시뮬레이션되는 가이드도 함께 잰다. `--nape`는 목 높이별 몸 폭과 목 뒤 머리의 축 거리. 한도를 넘으면 종료 코드 1. 물리값을 바꾸기 전에 돌린다(V002: 겹친 점 10.4% 실패, V004: 0% 통과). `--same <다른 파일>`: 가닥이 점 단위로 같은지(저작 스크립트를 고친 뒤 이전 레시피 재현 확인). `--select "root_x>4,tip_y>4" --heights 150,145,140`: 고른 가닥이 높이마다 지나는 x·y(어깨 앞 다발 V005 x 24–30 cm → V006 9–12 cm). 미리보기만으로는 위치가 틀린 것을 못 봤다 | 7.5만 가닥 2개 약 50초 |
| `SkillPackages/pn-character-parts/scripts/PNMaterialInstanceParamsV001.py --assets '/Game/..;/Game/..' [--out <json>]` (Unreal) | 재질 인스턴스의 부모 사슬과 스칼라·벡터·텍스처·스위치 파라미터의 실제 값(덮어쓴 값 또는 상속 값)을 로그와 `Saved/PNMaterialParams/<이름>.json`에 남긴다. 이름만 보고 값을 고르기 전에 읽는다(`hairDye`가 RGB 곱셈임을 이것으로 확인) | 약 1분 |
| `python SkillPackages/pn-character-parts/scripts/PNHairColourLabV001.py spec <측정 명세 json> --hair <촬영 태그 또는 폴더> [...] [--skin <얼굴 촬영 태그>] [--out <json>]` / `... box <이미지> x0 y0 x1 y1 이름 ...` (시스템 Python + PIL) | 레퍼런스와 촬영 프레임의 머리 영역만 Lab으로 잰다. 밝기 백분위(10·50·90·97)마다 L·a·b·채도·색상각을 내고, 촬영마다 레퍼런스와의 차이를 낸다. `--skin`이면 피부 색상각 차이만큼 머리 목표 색상각을 옮긴다(색보정된 그림 레퍼런스). 촬영 계획은 촬영 폴더의 `run.json`에서 읽는다. 명세 예: `Docs/Characters/CHR_002_ElementalMage/AAA/PNMageHairColourMeasureV001.json` | 수 초 |
| `SkillPackages/pn-character-parts/scripts/PNHairColourSweepV001.ps1 -Job <작업 json> -Candidates A,B [-Prefix MI_PNMageHair_] [-Plans hair_back_world] [-MeasureSpec <명세>] [-SkinCapture <태그>] [-Keep] [-DryRun]` (GPU 잠금 안에서 호출) | 머리색 후보 비교: 후보마다 프로필의 머리 재질 객체 경로(`<Prefix><후보>_..._V###`)만 바꿔 프로필을 다시 빌드하고 촬영한다. 끝나면(실패해도) 원래 프로필로 되돌려 다시 빌드한다(`-Keep`은 마지막 후보 유지). `-DryRun`은 현재 후보, 바꿀 경로 수, 후보 재질 애셋이 있는지 확인한다. 후보 재질은 먼저 색 레시피로 만든다 | 후보당 약 3분 |
| `SkillPackages/pn-character-parts/scripts/PNBodyDerivedWearV001.py --recipe <json> [--inspect]` (Unreal) | 몸 메시에서 높이·폭 띠를 떼어 법선 방향으로 띄운 몸에 붙는 옷(바지, 부츠 목, 테두리)을 만든다. 몸 가중치를 유지하고 재질 MI를 만들며, 장비 아이템의 복사본에 스켈레탈 조각으로 붙인다(공용 아이템은 그대로). 조각별 `source`(다른 스켈레탈 메시, 예: MetaHuman 얼굴 메시의 가슴판; 가중치는 몸에서 옮김), `bridge_cm`(아래쪽을 몸 면에 붙임), `y_cm`(앞뒤 범위로 잘라냄)을 쓸 수 있다. 떼어 낸 조각은 정점 번호에 빈 칸이 생겨 `TransferBoneWeightsFromMesh`가 실패하므로 도구가 먼저 `compact_mesh`로 번호를 채운다(실패해도 에셋은 저장되니 실패한 버전은 지운다) | 약 30초 |
| `SkillPackages/pn-character-parts/scripts/PNPropHelixOrnamentV001.py --recipe <json>` (Unreal) | 막대형 소품(지팡이 자루 등)에 나선 격자와 고리 장식을 재질로 그린다. 메시는 바꾸지 않고, 축·중심·길이를 메시 경계에서 읽어 재질 인스턴스에 넣는다 | 약 1분 |
| `SkillPackages/pn-character-parts/scripts/PNMetaHumanConformBodyV001.py` (Unreal) | MetaHuman Character 몸을 기존 몸 메시에 맞추는 엔진 API 순서(conform → joints → mesh). **미검증:** DNA LOD0 위상 템플릿이 필요하다. OPTIMIZED 빌드 메시로는 템플릿 호출이 실패해 쓰지 못했다(함정 41) | |
| `SkillPackages/pn-character-parts/scripts/PNCharacterPipelineRunV001.ps1 -Job <json> [-Steps ...] [-DryRun]` | 작업 JSON 하나로 export → garments → textures → collision → cloth → variants → profile → capture(+게이트)를 순서대로 돌리고 영수증을 남긴다. 단계 실패에서 멈추고, 게이트 실패는 종료 코드 3 | 전체 약 10분 |
| `SkillPackages/pn-character-parts/scripts/blender/pn_garment_preview.py --reference --recipe --out --label [--hide Staff]` (Blender) | 형상 코어만으로 레시피 미리보기(전신 4방향 + 상체 근접 3방향, 영역 색). 디자인 후보 비교용 | 약 15초 |
| `SkillPackages/pn-character-parts/scripts/PNBodyShapeVariantV001.py --recipe <json> [--dry-run]` (Unreal) | 바디 스켈레탈 메시를 새 버전으로 복제하고 부드러운 영역(가슴 볼륨 등)을 모든 LOD에서 같은 모양으로 바꾼다. UV·가중치·정점 순서를 유지하고, 법선은 변형으로 생긴 차이만 반영한다. 보호 높이 위(목 이음매)는 그대로 둔다. 작업 JSON의 `export_body`와 `cloth.body`, 프로필 `body`를 새 버전으로 바꾼 뒤 전체 파이프라인을 다시 돌린다 | 약 40초 |
| `SkillPackages/pn-character-parts/scripts/PNClothCollisionVariantV001.py --recipe <json> [--dry-run]` (Unreal) | 천 충돌 물리 에셋을 복제하고 레시피대로 캡슐을 고친다(엔진 PhysicsAssetToolset). 원본은 건드리지 않는다. `from_equipment` 항목은 손에 든 소품(지팡이 자루)을 따라 새 캡슐을 만든다. `--dry-run`은 캡슐 위치와 자루 굵기 분포(`radial_cm`)만 기록한다 | 약 15초 |

## 의상 레시피 규칙 (블록아웃 → P3 옷본이 같은 값을 쓴다)

- **높이:** 바닥 기준 m. `"pelvis+0.14"`처럼 뼈 기준으로도 쓸 수 있다.
- **방위:** 0 = 캐릭터 정면(발끝 방향), +90 = 캐릭터 왼쪽.
- **레이어 안쪽 경계:** `occupancy_parts`에 적은 메시와 이미 만든 안쪽 레이어다. 레이어는 위에서 아래로 내려가며 그 경계의 최대 반경 바깥에 놓인다. 그래서 엉덩이나 안쪽 레이어를 뚫지 않는다.
- **flare와 hem:** 방위별 키 `[[방위, 값], ...]`로 정한다. 앞은 작게, 뒤는 크게 준다.
- **색:** 표시용 sRGB 값이다. Blender에는 선형으로 바꿔 넣는다.

## 확인된 함정 (같은 실수를 반복하지 않도록)

1. **헤드리스 Unreal에서 스켈레탈 메시 FBX 내보내기는 assert로 죽는다.**
   - 원인: NullRHI. Swordswoman Cuirass 기록에서 확인했다.
   - 대응: Geometry Script `copy_mesh_from_skeletal_mesh`로 기준 포즈 메시를 덤프한다.
2. **DataflowAgent 도구는 `returnValue` 안에 JSON 문자열을 넣어 돌려준다.**
   - 공용 래퍼(`PNToolsetCallV001.call`)는 한 겹만 푼다. 결과를 한 번 더 `json.loads` 해야 한다(`PNDataflowProbeV001.decode`).
3. **기준 포즈(A 포즈)에서는 팔과 소매가 엉덩이 높이에 걸린다.**
   - 그대로 두면 로브 반경이 0.88 m까지 커졌다.
   - 대응 1: 레이어 경계에는 몸통 쪽 메시만 넣는다(`occupancy_parts`).
   - 대응 2: 높이별로 반경 분포의 첫 빈틈(> 4 cm) 바깥은 팔로 보고 뺀다.
4. **Workbench의 재질 색은 선형으로 해석된다.** sRGB 값을 그대로 넣으면 남청이 연보라로 보인다.
5. **`PNMageContactSheetV001.ps1`은 셀을 가로로 늘린다.** 세로 렌더 비교에는 `PNSheetV001.py`를 쓴다.
6. **Pillow 기본 폰트에는 한글이 없다.** `malgun.ttf`를 쓴다.
7. **Geometry Script로 만든 스태틱 메시를 천 템플릿에 넣으면 천 에셋의 재질 슬롯이 전부 None이다.**
   - 원인: 가져오기 노드가 렌더 재질을 "가져온 재질 슬롯 이름"으로 찾는다(`StaticMeshImportNode.cpp:127-136`). 이 메시에는 그 이름이 맞지 않는다.
   - 증상: 게임에서 기본 격자 재질로 보인다.
   - 대응: 빌더가 마지막 평가 뒤 렌더 패턴 순서(섹션 = 재질 ID)대로 재질을 지정하고 저장한다. 재질 목록은 `UChaosClothAsset::Build`(평가 시)에서만 다시 만들어진다.
8. **한 실행에서 같은 영역의 재질 인스턴스를 두 번 지우고 만들면, 먼저 지정한 객체가 무효가 된다.** `SetMaterial`의 nativize 오류로 나타난다. 영역별로 한 번만 만든다(`_ZONE_CACHE`).
9. **`StaticMaterial.imported_material_slot_name`은 Python에서 읽기 전용이다.**
10. **촬영 래퍼는 "소스가 모듈보다 새로우면" 실행을 거부한다(exit 7).**
    - 잠금 대기열에 넣은 촬영이 끝나기 전에 Source를 고치면, 다음 촬영이 거부된다.
    - 소스 수정은 촬영이 시작된 뒤가 아니라 끝난 뒤에 한다.
11. **리뷰 촬영(`PNMageReviewV001`)의 시전 중 프레임은 실행마다 한 권한 스텝 안팎으로 흔들린다.**
    - 회귀 비교에는 정지 프레임(`_end`)을 쓴다.
    - 이동 회귀에는 고정 시간 간격 촬영(`PNCharacterMotionCaptureV001`)을 쓴다.
12. **시스템 Python에는 numpy가 없다.** 내려받지 말고 Blender 내장 Python(`Blender 5.2/5.2/python/bin/python.exe`)을 쓴다.
13. **Chaos는 면 법선을 `(p2-p0)x(p1-p0)`로 계산한다(Geometry Script와 반대).**
    - Backstop 구 중심은 `anim - (R+d)*n`이다. 시뮬 메시 감김을 뒤집지 않으면 Backstop이 천을 안쪽으로 밀어 넣는다(A/B 반경 39.5 vs 59.9cm).
    - 빌더 기본값은 뒤집기다(`--keep-sim-winding`로 해제).
14. **서로 다른 천 컴포넌트는 서로 충돌하지 않는다.** 겉옷이 처지면 안쪽 옷이 뚫고 나온다. Backstop으로 막는다(레시피 `garments.*.backstop`).
15. **천 시뮬 데이터는 게임 틱 중간에는 비어 있다.**
    - 촬영 서브시스템은 `OnEndFrame`에서 읽는다.
    - 게이트는 데이터 누락을 불합격으로 처리한다. 빈 데이터로 PASS가 나온 적이 있다.
16. **`TC_Masks` 텍스처는 Masks 샘플러로 연결해야 컴파일된다.** 아니면 기본 격자 재질로 보인다.
17. **한 바퀴 링에서 ±180° 열이 겹치면 면적 0 삼각형이 생긴다**(`LogClothingMeshUtils: coincident vertices`). 코어가 끝 열을 뺀다.
18. **퍼진 천은 움직이며 수직으로 늘어질 수 있다.** 모션 매칭 달리기는 골반을 약 3cm 낮춘다. 레시피 `hang_clearance`(상한 `hang_max_raise`)로 밑단을 올린다.
19. **런타임(-game) 로그의 "Missing registered node type ... Dataflow" 오류는 무해하다.** 천 에셋의 그래프 노드가 에디터 전용 모듈이라 나는 오류이고, 이미 빌드된 천 데이터로 동작한다. 백스톱 효과로 확인했다.
20. **Unreal Python 구조체는 `set_editor_property` 뒤에 원본과 메모리를 공유할 수 있다.** 변경 전 값은 먼저 복사해 둔다(장비 변형 영수증).
21. **모션 매칭 다리 위에 기존 상체를 얹을 때 부모 기준(로컬) 회전 블렌드를 쓰면 구부정해진다**(2026-11-18 사용자 지적).
    - 원인: `FAnimNode_LayeredBoneBlend` 기본값은 로컬 회전이다. 모캡 골반이 앞으로 기운 만큼 기존 상체가 통째로 따라 기울고, 모캡 척추가 그 기울기를 상쇄하던 부분은 버려진다.
    - 측정(가슴 기울기 p95): 걷기 15°, 달리기 44°. 기존 클립만 쓸 때는 각각 5°와 29°였다.
    - 해결: 메시 공간 블렌드(`bMeshSpaceRotationBlend`, 프로필 `motion_matching_upper_body_mesh_space`). 걷기 6°, 달리기 30°로 기존 클립과 같아졌다.
    - 리타깃한 GAS 전신 자체도 이 몸에서는 앞으로 숙는다(걷기 18°, 달리기 60°). 상체를 모캡으로 대체해도 해결되지 않는다.
22. **촬영 경로가 막혀 있으면 게이트가 거짓 통과한다.**
    - 사례: 검수 맵의 +X 방향은 스폰 568cm 앞에 런타임 장애물이 있다. 예전 `locomotion_side.json`의 "달리기"는 대부분 벽을 미는 정지 상태였다.
    - 그 결과 천 밑단의 바닥 관통(-2.8cm)과 달리기 자세가 가려졌다.
    - 대책:
      - 촬영 결과(`capture.json`)에 출발점 기준 8방향 빈 거리를 남긴다(`free_distance_cm`).
      - 게이트는 입력이 있는 구간이 실제로 움직였는지 검사한다(`moving`).
      - 이동 촬영에는 `SkillPackages/pn-character-animation/assets/capture/locomotion_side_v2.json`(-X 방향)을 쓴다.
23. **자세는 렌더 없이도 측정된다.** `-NullRHI`로 찍으면 GPU 잠금이 필요 없어 다른 세션이 GPU를 쓰는 동안에도 반복할 수 있다.
    - v2 경로에서 자세 수치는 렌더 촬영과 같았다. 천 수치도 거의 같았다(-2.10 vs -1.99cm).
    - 화면 판단은 마지막에 렌더 촬영으로 한다.

24. **기준 메시의 뼈 위치는 메시 자신의 기준 포즈에서 읽는다.** USkeleton 기준 포즈(`metahuman_base_skel`)는 다른 체형이다(마도사: 골반 +15cm, 목 +19cm 차이).
    - 그 좌표로 만든 소매는 팔을 빗나갔고, 상의 높이도 가슴 아래로 잡혔다.
    - `PNExportCharacterReferenceV001.py`는 이제 Geometry Script `GeometryScript_BoneWeights.get_all_bones_info`로 메시 기준 포즈를 쓴다. 옛 값은 `landmarks_skeleton`에 진단용으로 남는다.
    - 뼈 기준 높이(`pelvis+0.14`)는 기준 메시가 바뀌면 함께 움직인다. 이미 확정된 레시피는 절대 높이로 고정한다(V004).
25. **점유 격자(1cm × 3°)에는 표본 구멍이 있다.** 치마 첫 줄이 구멍을 읽으면 그 정점이 축에서 1.5–4cm, 즉 허리 안쪽에 놓였다(속치마 상단, 벨트에 가려져 있었다). 코어가 높이 방향으로 구멍을 메운다.
26. **`-ExecCmds`는 쉼표로 명령을 나눈다.** 값에 쉼표가 들어가는 콘솔 변수는 다른 구분자를 쓴다(`pn.Mage.ArmAbduction 18/6/10`). `powershell -File`로 넘긴 `-Steps a,b`도 문자열 하나로 들어온다(실행기가 나눈다).
27. **허리에 고정된 넓은 치마는 손이 지나가도 피하지 못한다.** 고정 띠는 충돌로 움직일 수 없다.
    - 늘어뜨린 손이 겉로브를 관통했다: 405프레임 중 121프레임, 최대 11.6cm.
    - 해결은 의상별 팔 벌림(`arm_abduction_*`, 몽타주 중에는 꺼짐)이다. 판정은 촬영 수치 `hand_<side>_cross`로 한다.
    - 같은 의상이라도 축이 3mm 바뀌면 경계 프레임이 다시 생긴다. 여유를 두고 고른다(마도사 왼쪽 18°).
28. **가설로 만든 변경이 효과가 없으면 되돌린다.** 발바닥 충돌 캡슐을 줄여도 밑단 바닥 관통은 그대로였다. 레시피에 REJECTED로 남기고 기준(V037)으로 돌렸다.
29. **Unreal 5.8 Python에서 Geometry Script 정점 목록 읽기**
    - `GeometryScript_MeshQueries.get_all_vertex_positions(mesh, skip_gaps)`는 튜플을 돌려준다. 그 안의 `GeometryScriptVectorList`를 골라 `.convert_vector_list_to_array()`로 바꾼다.
    - `GeometryScript_ListUtilities` 모듈은 없고, 구조체의 `list` 속성도 노출되지 않는다.
30. **소품 관통을 경계 상자로 세면 과대 계산된다.**
    - 지팡이 자루 경계 상자 폭은 8.1cm로 장식까지 포함한다. 자루 몸통 반경은 정점 분포 중앙값 1.45cm다(`PNClothCollisionVariantV001.py --dry-run`의 `radial_cm`).
    - 자루 캡슐(2.5cm)을 넣어도 상자 수치는 대기 30/30 프레임 그대로였다.
    - 판정은 촬영 수치 `prop_<m>_cross`(축이 천 표면을 가로지름)와 `_core`(축 반경 안의 천 정점)로 한다. `_inside`(상자)는 선별용이다.
31. **도구 영수증은 저장소 기준 상대 경로를 쓴다.** 저장소 밖(스크래치) 프로필로 A/B를 돌리면 프로필 단계가 죽었다. 이제 절대 경로로 대신 기록한다.
    - A/B 변형도 같은 에셋(`PNCA_*`, `PNCVP_*`)을 덮어쓴다. 비교가 끝나면 원래 작업 JSON으로 다시 빌드한다.
    - 의상 하나만 다른 충돌 에셋을 쓰려면 작업 파일의 `cloth.collision_overrides`(빌더 `--collision-overrides Cloak=/Game/...;...`)에 적고, 프로필의 그 의상 `collision`도 같은 에셋으로 맞춘다. 소품(지팡이 자루) 캡슐은 트인 옷(망토)에만 넣는다. 닫힌 옷(허리 로브)에서는 천이 자루 위로 넘어와 걸렸다(2026-11-21 기각, 2026-11-22 망토에서 채택).
    - 천 에셋에 들어 있는 충돌 에셋과 프로필의 `collision`이 다르면, 런타임은 천을 연결하지 않고 스킨 파츠로 돌아간다. 이 경우 촬영의 천 수치가 비어 A/B가 무효가 된다.
32. **긴 치마 밑단의 바닥 관통은 바닥 충돌체로 막는다.** Chaos Cloth는 바닥을 모른다. 물리 에셋의 박스는 천 충돌로 읽힌다(`ChaosClothingSimulationCollider.cpp`의 "Add boxes").
    - 충돌 레시피 `floor_box`: `root` 뼈에 400×400×100cm 박스를 단다(윗면 = 바닥, 바디가 없으면 추가). 두께가 얇으면 깊이 빠진 입자가 아랫면으로 밀려난다.
    - 결과(`PNMageCostumeCollisionV003.json`): 달리기 정지·반전의 밑단 최저 -1.0 ~ -2.3cm(실행마다 1–4프레임)가 모든 구간 +0.80cm(천 두께)로 바뀌었다. 이동 게이트 205/205 통과.
    - 한계: 바닥판은 루트 높이의 수평면이다. 경사·계단에서는 실제 바닥과 다르다.
    - 도구 함정: Unreal Python `Quat`에는 `inverse()`가 없다. `MathLibrary.invert_transform(t).rotation`을 쓴다.
33. **손에 든 소품(지팡이)을 천 충돌에 넣으면 천이 소품에 걸린다.** 수치만 보고 채택하지 않는다.
    - 자루 캡슐(V002/V003)은 자루 축 안의 천 정점을 이동에서 0으로 만들었다.
    - 그러나 시전 렌더에서는 로브 앞판이 자루 끝을 넘어간 뒤 반대편에 걸려 시전 내내 지팡이를 덮었다(`cross` 18–36 → 130–164/180 프레임).
    - 캡슐에는 끝이 있다. 천이 끝을 돌아 넘어가면 다시 통과하지 못한다. 충돌 없이 순간적으로 통과하는 쪽이 화면에서 덜 보였다(V004 채택).
    - 판정은 같은 프레임 렌더 A/B로 한다(`casts_side.json`, 지팡이 쪽 시점).
    - 근본 해결은 자루가 치마 반경 밖에 오도록 쥔 자세를 바꾸는 것이다. 마도사는 오른팔 벌림 6° → 16°로 이동 중 코어 침범이 224 → 30프레임이 됐다(자세 각도 변화 없음, 렌더 `r_arm16_*`).
    - 시전 몽타주 중에는 이동용 팔 벌림이 꺼진다. 프로필 `arm_abduction_montage_*_deg`로 시전 중 값을 따로 준다. 이동 값과 같게 하면 시전 시작·끝에 팔이 튀지 않는다. 마도사 시전 중 오른쪽 16°: 코어 침범 138 → 19, 오른손 관통 5 → 0.
34. **다른 에셋이 참조하는 에셋은 `delete_asset` 후 `duplicate_asset`으로 다시 만들 수 없다.**
    - 커맨드릿에서 삭제가 조용히 실패하고 복제가 `None`을 돌려준다(2026-11-20 장비 변형: 프로필 → 카탈로그 → 항목 참조).
    - 대상이 있으면 불러와서 내용(조각·항목 목록)만 원본에서 다시 채운다(`PNEquipmentVariantV001.py`). 참조도 그대로 유지된다.
35. **치마 길이는 시뮬레이션 뒤 높이로 정한다.** 천은 생성된 밑단보다 처진다(마도사 겉로브는 약 9cm).
    - V005의 `hang_clearance`·`hang_max_raise`는 바닥 길이 밑단을 일부 끌어올리고 있었다. 레시피 밑단만 12cm 올린 V006은 대기 밑단이 2–3cm만 올라갔다.
    - 길이를 바꾸면 촬영 수치(천 최저 높이)로 확인하고 다시 조정한다(V007: +22cm → 대기 24cm).
36. **작업 JSON의 `reference`는 현재 몸의 기준 추출이어야 한다.** export 단계 없이 `garments`부터 돌리면 이 경로를 쓴다.
    - 바디를 바꿨는데 옛 기준 추출이 남아 있으면 옷이 옛 몸에 맞춰진다. 바디 버전을 바꾸면 `reference`도 새 추출로 바꾼다.
37. **손에 든 소품을 옷에서 떼려고 팔 전체를 벌리면 팔꿈치가 들린다**(2026-11-21 사용자 지적 "오른팔 각도가 인위적").
    - 위팔 축 회전(프로필 `arm_twist_*_deg`)을 쓴다. 팔꿈치는 몸 옆에 두고 굽힌 아래팔만 바깥으로 돈다. 마도사: 벌림 6° + 회전 -25°로 손 위치는 벌림 16° 때와 같다. 회전이 작으면(-20°) 지팡이 침범이 늘었다.
    - 회전을 키우면 지팡이가 같이 기운다(-30°는 과했다). 렌더 정면·측면으로 고른다.
38. **띠(band)는 `conform`으로 만든다.** 기본값은 구간 최대 둘레의 원통이라, 허리처럼 좁아지는 곳에서는 몸에서 뜬다.
39. **치마가 과하게 펄럭이면 의상별 `sim`으로 몸 움직임 전달을 낮춘다**(`velocity_scale`: linear·angular·fictitious_angular, `damping`: global·local_linear·local_angular).
    - 천 템플릿에는 VelocityScale 노드가 없어 빌더가 삽입한다. 전역 감쇠를 올리면 천이 물속처럼 느려지므로 국소 감쇠를 쓴다.
40. **얼굴을 바꾸면 목 이음매를 먼저 잰다.** 어깨 쪽 회색은 옷이 아니라 틈으로 비친 배경일 수 있다.
    - 이전 얼굴·새 얼굴의 같은 번호 정점 차이와 뼈 위치를 비교한다(얼굴끼리, 몸끼리 위상이 같다).
    - 맞춤은 `PNBodyShapeVariantV001` `seam`으로 한다(metahuman.md "프리셋 얼굴로 바꾸기").
41. **실패 코드를 반환한 엔진 함수의 출력 배열은 쓰지 않는다.** `GetSkeletalMeshVertices`는 범위 밖 정점에서 바로 false를 반환하고, 배열 나머지는 초기화되지 않은 값으로 남긴다.
    - 반환 코드가 SUCCESS가 아니면 중단한다. MetaHuman Character 애셋은 수정 전에 백업한다.
42. **`powershell -File`은 `-ScriptArgs 'a','b'` 배열을 한 문자열로 넘긴다.** 러너는 `& .\...ps1`(PowerShell 안)이나 `-Command`로 부른다.
43. **그룸 바인딩을 이미 있는 경로에 다시 만들면 이름이 바뀐 사본(`<이름>_V002`)이 생긴다.** 참조 중인 바인딩은 삭제도 되지 않는다. 바인딩이 바뀌면 레시피에서 새 버전 경로를 쓴다.
44. **MetaHuman을 다시 빌드하면 Built 폴더의 재질 인스턴스가 초기화된다.** 그 자리에서 고친 값(눈썹 색 등)은 적용 레시피를 다시 실행해 되돌린다.
    - 빌드된 피부에는 상의 속옷이 구워져 있다(`show_top_underwear` 기본 켜짐). 어깨가 드러나는 의상이면 skin 단계로 끄고 빌드한다.
45. **머리색·피부·그림자는 실제 맵 조명에서 판정한다.** 검수 맵(태양 2개, 하늘광 없음)에서는 금발이 회색으로, 왕관 그림자가 검은 띠로 보였다. 실제 월드(하늘광)에서는 둘 다 사라졌다.
    - 촬영: `-Map "/Game/World/ProjectN_Main?game=/Script/ProjectN.PNElementalMageReviewGameMode"`, `-GameArgs -PNMageReviewMapLighting`, 계획 `*_world.json`(예열 12초, World Partition 스트리밍).
46. **지팡이가 치마를 파고들면 팔 전체보다 손을 먼저 기울인다**(프로필 `hand_tilt_*_deg`, 몽타주 중 0). 마도사는 +12°에서 이동 코어 침범이 55 → 0프레임이 됐다. 음수는 오히려 늘었다(-8°: 109). 시전 중 고정 기울기(`hand_tilt_montage_*`)는 효과가 작아(38 → 29/34) 쓰지 않았다.
47. **목·옷 경계의 1픽셀 선은 베이스컬러 버퍼로 원인을 가른다.** 선 자리에 배경이 비치면 기하 틈이고(겹침으로 해결), 피부색이면 재질·법선 문제다. 위치·법선·가중치를 모두 맞춘 뒤에도 선이 남으면 이 진단부터 한다.
48. **두 그룸을 겹친 머리(짧은 두피 층 + 긴 밑층)의 경계는 컴포넌트 설정으로 지워지지 않는다**(가닥 끝 굵기·그림자 밀도를 시험함). 짧은 그룸을 `PNGroomGraftV001.py`로 긴 그룸에 이어 한 흐름으로 만든다.
49. **Python에서 애셋의 구조체 배열(`hair_groups_interpolation` 등)을 고칠 때는 원소를 고친 뒤 새 리스트로 통째로 다시 설정한다.** 순회한 원소는 복사본이라, 그대로 두면 저장해도 바뀌지 않는다. 다시 읽어서 확인한다.
50. **가닥을 늘린 그룸은 가이드를 다시 생성한다**(`guide_type` GENERATED). 가져온 가이드가 짧게 남으면, 시뮬레이션에서 연장 가닥이 짧은 가이드 끝의 회전을 지렛대처럼 키워 활처럼 튀어나온다(보간을 Distance로 바꿔도 남음).
51. **그룸 편집 API의 결과는 Edit 설명으로 저장되고, `ConvertFromGroomAsset`은 항상 Source를 읽는다.** 편집이 안 된 것처럼 보이면 활성 설명(`GetHairDescription`, `DescribeGroom`)으로 확인한다.
52. **얼굴·머리·몸을 바꾼 뒤에는 줌(LOD) 검수를 한다.** 정면 클로즈업만 보면 LODSync가 바꾸는 낮은 LOD 문제가 숨는다.
    - 두피 그룸이 원래 카드로 돌아가 짧아지거나, 낮은 몸 LOD가 각진 가슴으로 상의를 뚫는 일이 있었다.
    - 대응: `turntable_upper.json`을 `-ExecCmds "r.SkeletalMeshLODBias 1"`(2)로 찍는다. 그룸 LOD 설정을 읽는다(`hair_groups_lod`).

## P0 결론: 의상 엔진 경로 (2026-11-18 조사, `Saved/PNMageCostume/P0/dataflow_probe.json`)

- **플러그인:** `.uproject`에 `ChaosClothAssetEditor`, `ChaosClothAssetDataflowNodes`, `ChaosOutfitAsset`을 켰다. `MeshResizing`(실험)은 의존성으로 따라온다. 증분 빌드는 7초였다.
- **템플릿:**
  - 천: 스태틱 메시 천, 스켈레탈 메시 천, USD 천, 빈 그래프
  - 의상: 단순 의상, 빈 그래프
- **노드 131개.** 옷본 제작에 필요한 단계가 모두 있다.
  - 가져오기: `StaticMeshImport`, `SkeletalMeshImport`, `USDImport`
  - 웨이트·선택: `TransferSkinWeights`, `SelectionToWeightMap`, `WeightMap`
  - 시뮬 설정: `SimulationMaxDistanceConfig`, `SimulationLongRangeAttachmentConfig`, `SimulationAnimDriveConfig`, `SimulationBackstopConfig`, `SimulationSelfCollisionConfig`
  - 연결: `SetPhysicsAsset`, `AddStitch`, `ProxyDeformer`
  - 의상: `MakeSizedOutfit`, `ApplyResizing`(실험)
- **판단:** 의상 빌더는 이 Dataflow 경로를 MCP 도구(`CreateDataflowCompatibleAssetFromTemplate`, `AddNode`, `ConnectNodePins`, `UpdateNode`)로 코드에서 구성한다.
- **아직 확인 안 함:** 체형 리사이즈 품질, 실제 천의 이동 품질. 리사이즈 노드는 실험 단계라 P3 이후에 비교한다.
