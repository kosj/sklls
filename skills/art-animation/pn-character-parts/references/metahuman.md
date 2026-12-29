# 메타휴먼·완전 바디·피부

## 범위와 근거 수준

이 스킬은 MetaHuman Character 선택·생성·체형 확정부터 시작할 수 있다. **기존 Swordswoman에서 원본 피부 읽기·완전 바디·장비 제작·저장 후 실행은 실측했다. 신규 MetaHuman 생성부터 새 체형을 완성하는 전 과정은 이 사례에서 실행 검증하지 않았다.** 신규 단계는 설치된 엔진 예제와 공식 절차를 확인하면서 진행한다. 새 캐릭터를 생성했다는 이유로 파츠 호환을 통과 처리하지 않는다.

## 캐릭터 원본과 기준 고정

- 기존 MetaHuman이 있으면 먼저 원본 Character, 조립된 Blueprint, 현재 Body/Face mesh, Skeleton, 체형을 찾는다. 커스텀 완전 바디가 이미 적용됐다면 제작용 기본 Body보다 런타임 완전 바디를 우선한다.
- 신규 제작은 현재 엔진의 MetaHuman Creator에서 프리셋·체형·얼굴·피부를 정한 뒤 리그와 Assembly로 진행한다. 사용자에게 중요한 외형 정보가 없을 때만 필요한 선호를 확인한다. 계정 인증·서비스 호출·내려받기는 실제 지원과 현재 권한을 확인한다.
- UE 5.8 설치 예제 `MetaHumanCharacter/Content/Python/metahuman_character_test_utils.py`에는 `MetaHumanCharacterFactoryNew`, `MetaHumanCharacterEditorSubsystem.try_add_object_to_edit/remove_object_to_edit`가 있다. 해당 버전의 예제를 읽고 사용한다. 편집 등록으로 무거운 리그와 텍스처 데이터가 로드될 수 있으므로 같은 에셋에 반복 등록하지 않는다.
- 게임용 Assembly의 품질·LOD·텍스처 해상도는 현재 목표와 측정값으로 고른다. 기존 캐릭터를 임의로 UE Cine 최고 설정으로 재조립하지 않는다. MetaHuman Collections/Instances의 기본 모듈 구조가 요구를 충족하는지 먼저 확인하고, 이미 작동하는 장비 시스템을 이유 없이 교체하지 않는다.
- 체형을 바꾸면 기존 피팅 기준이 바뀐다. 작업 JSON의 기준 계약을 갱신하고 영향을 받는 파츠만 다시 피팅한다. 특정 사례의 342개 뼈나 치수를 모든 메타휴먼의 규격으로 고정하지 않는다.

## 완전 바디

옷을 벗을 수 있는 캐릭터라면 먼저 **장비 없는 상태**를 확인한다. 구멍이 기하 삭제, 숨김 마스크, LOD 섹션, 재질 투명도 중 어디서 생기는지 실제 입력에서 분리한다. 피부를 단색 패치로 덮어 구멍을 감추지 않는다.

완전 바디를 만들 때는 같은 캐릭터 원본의 UV·가중치·기준 뼈·LOD를 유지하고 얼굴과 겹치는 영역만 실제 일치 관계로 제외한다. 얼굴과 몸의 연결 경계는 의도된 열린 경계이므로 모든 경계 0개를 요구하지 않는다. 원본·런타임 바디·Blender/FBX 기준과 단위 변환을 함께 저장한다.

장비 아래 바디 숨김이 필요하면 기존 시스템의 섹션/마스크 기능으로 장착 시에만 적용하고 탈착 때 복원되는지 확인한다. 바디를 영구 삭제해 장비 간섭을 해결하지 않는다.

## 회색 속옷·피부 경계

1. 원본 제작용 피부와 런타임 baked maps를 구분한다. `Show Top Underwear`를 끄는 것은 **제작용 상의** 설정이며, 이미 베이크된 런닝·팬티와 normal/SRMF/scatter를 자동으로 지우는 스위치가 아니다.
2. 회색·봉제선·천 질감이 남으면 실제 MetaHuman source skin과 underwear overlay를 찾는다. 설치 5.8의 `MetaHumanCharacterBodyTextureUtils.cpp`는 상의 표시와 Body Micro MaskB/Face Micro MaskC를 조정하고 속옷 마스크를 양쪽 재질에 전달한다.
3. 원본 피부에서 의복 레이어를 제외한 BC/Normal/SRMF/Scatter를 다시 베이크한다. 기본 Texture Graph/Assembly가 작업 범위를 충족하면 먼저 사용한다. 얼굴·화장·베이크된 머리카락을 유지해야 하면 영향을 받는 영역만 합성한다. 몸통만 수정하면 얼굴 메시의 목·어깨에 회색이 남을 수 있다.
4. ProjectN의 몸통은 UDIM 1002였다. Blender V와 Unreal V, head/body tile, mask channel은 실제 UV·맵으로 확인한다. 파란 채널과 2텍셀 확장은 해당 1024 마스크/얼굴 아틀라스에서 검증한 값이며 다른 UV에 고정 적용하지 않는다.
5. 원본 해상도·압축·sRGB·VT·채널 규약을 유지한다. SRMF는 설치 `MF_skin_bake`에서 Specular/Roughness/Metallic/Fuzz로 확인했다. 새 bake 전 원본 밉을 상주시킨다. 기본값으로 빠르게 뽑힌 흐릿한 맵을 채택하지 않는다.
6. 직접 RT bake가 필요한 경우 Slate 틱에서 렌더·내보내기가 재진입하지 않게 한다. `MaterialExpressionSetMaterialAttributes.attribute_set_types` 배열을 직접 바꾸지 않고 기본 Make/Break 노드나 엔진 함수를 사용한다. 텍스처 설정은 가져오기 전에 확정하고 묶어서 변경한다. 작업용 shader를 런타임에 남기지 않고 구운 맵만 적용한다.
7. 탈의 앞뒤에서 어깨·목·가슴 아래·허리·사타구니의 옷 경계를 확인하고 갑옷 틈도 확인한다. 저장 후 새 실행의 실제 재질에서 같은 결과가 나와야 완료다. Character 원본을 재조립하면 baked runtime 수정이 덮일 수 있으므로 원본 의복 설정과 bake recipe를 작업 JSON에 남긴다.

## Creator 원본 없이 체형 일부 바꾸기 (2026-11-20, 마도사 가슴 볼륨)

- 마도사는 조립된 MetaHuman을 구운 완전 바디(`PNSK_ElementalMage_CompleteBody_V002`)만 있고 MetaHuman Character(Creator) 원본이 없다. 그래서 파라메트릭 체형 조정 대신 바디 메시의 새 버전을 만든다.
- 도구: `scripts/PNBodyShapeVariantV001.py`. 엔진 기능 Geometry Script `CopyMeshFromSkeletalMesh` / `CopyMeshToSkeletalMesh`(`use_original_vertex_order`)를 쓴다. 같은 모양을 모든 LOD에 적용하고, 꼭짓점은 LOD0에서 찾는다.
- 지킬 것:
  - 얼굴과 맞닿는 목 이음매(보호 높이 위)는 영역 변형에서 0 이동으로 둔다. 얼굴을 바꿀 때만 `seam`으로 맞춘다(아래 "프리셋 얼굴로 바꾸기").
  - 법선을 전체 재계산하지 않는다. 변형 전후 재계산 법선의 차이만 더한다.
  - 좌우 영역은 자기 쪽에만 적용하고 중앙선에서 0으로 줄인다. 그래야 가운데 골이 메워지지 않는다.
- 재생성 순서: 바디 V+1 → 작업 JSON `export_body`·`cloth.body`, 프로필 `body` → 전체 파이프라인(기준 추출 → 옷 형상 → 천 → 프로필 → 촬영). 옷은 새 기준 형상에서 다시 맞춰진다.
- 원본 프로필(`ElementalMage.json`, 이전 외형 V001)은 바꾸지 않는다.

## 프리셋 얼굴로 바꾸기 (2026-11-21, 마도사 Celeste, UE 5.8.3)

1. **새 얼굴 만들기:** `scripts/PNMetaHumanFromPresetV001.py`로 프리셋을 복제하고 자동 리깅·텍스처를 받은 뒤 빌드한다.
   - 자동 리깅과 텍스처는 Epic 클라우드를 쓰므로 사용자 승인이 필요하다.
   - 빌드는 전체 에디터(`-ExecutePythonScript`)에서만 된다. 커맨드릿에서는 Texture Graph를 굽지 못한다.
   - `--common`으로 기존 공용 폴더를 지정해 스켈레톤 에셋을 같게 한다.
2. **얼굴 바꿔 끼우기:** `scripts/PNMetaHumanAdoptFaceV001.py` + 레시피로 한다.
   - 그룸 바인딩을 새 얼굴로 옮긴다. `source`에 이전 얼굴을 지정하면 뿌리가 새 얼굴 표면으로 전이된다.
   - 머리색 재질 인스턴스를 만든다. MetaHuman 머리 모델은 `hairMelanin`·`hairRedness`·`WhiteAmount`·`hairDye`로 색을 정한다. `hairDye`는 알파와 관계없이 RGB를 곱한다(염색 없음 = (1,1,1,1)). 이름만 보고 값을 고르지 말고 `scripts/PNMaterialInstanceParamsV001.py`로 실제 값과 부모 기본값을 읽는다. 색 맞추기 절차는 아래 런타임 9번.
   - 몸 피부 재질은 새 얼굴의 `Body/Baked/T_Body_*_VT`로 바꾼다. MetaHuman 몸은 UV가 같다.
   - 빌드된 눈썹 재질은 그 자리에서 고친다. 재빌드하면 초기화되므로 레시피를 다시 실행한다.
3. **목 이음매는 몸 쪽에서 맞춘다.** 프리셋 얼굴은 그 프리셋의 몸에 맞춰져 있다. Celeste는 원래 몸보다 머리가 3.2 cm, 골반이 6.3 cm 낮아서, 목 경계가 몸 개구부와 최대 2.4 cm 어긋나 배경이 비쳤다(처음에는 회색 옷으로 오인).
   - 엔진의 몸 맞춤(`conform_body_to_target`, `set_body_mesh`)은 DNA LOD0 정점을 요구한다. OPTIMIZED 빌드의 몸·얼굴 메시 LOD0은 그보다 낮은 LOD여서(몸 23780 vs DNA 30455) 대응을 만들 수 없다.
   - `get_mesh_for_body_conforming_from_template`은 이때 INVALID_INPUT_DATA를 반환하면서 일부만 채운 배열을 돌려준다. 그 배열로 맞추면 안 된다(백업에서 복원함). UV 매칭도 실패한다.
   - 대신 `PNBodyShapeVariantV001.py` 레시피의 `seam`을 쓴다. 이전 얼굴과 겹치는 몸 정점을, 새 얼굴이 실행 중 놓일 위치로 옮긴다. 얼굴 뼈는 몸 뼈를 복사하므로 스킨 가중치 × 몸 뼈/얼굴 뼈 기준 변환으로 계산한다. 주변은 10 cm 안에서 부드럽게 따라간다.
   - 얼굴과 RigLogic은 건드리지 않는다.
   - 위치만 맞추면 부족하다. 이음매 정점의 법선이 새 얼굴과 8–19° 달라 낮 조명에서 목 둘레 선이 보였다. `seam.normal_falloff_cm`(4)으로 법선을 얼굴에 맞춘다.
   - `seam.copy_weights`로 스킨 가중치도 얼굴과 같게 한다. 이렇게 해도 약 1 m 클로즈업에서 희미한 선이 남았다. 남은 원인은 재질·텍스처 경계로 보이며 미해결이다(2026-11-21).
   - 검사 방법: 이음매 정점별 위치 차, 법선 각도, 가중치 차를 이전 얼굴·몸 쌍과 비교한다. 이전 쌍은 0 / 0.2° / 0.01이었다.
   - 남은 1픽셀 선은 베이스컬러 버퍼로 진단한다(`r.BufferVisualizationTarget BaseColor`, `ShowFlag.VisualizeBuffer 1`). 선 자리에 배경 픽셀이 보이면 자세를 잡을 때 생기는 틈이다. 얼굴 목 관절은 RigLogic을 거쳐 몸과 정확히 같지 않다.
   - `seam.overlap_cm`(0.15)·`tuck_cm`(0.05)으로 몸 경계를 얼굴 아래에 넣으면 사라진다(마도사 V007).
4. **표정:** 얼굴 ABP는 몸의 포즈와 커브를 복사한다(`CopyPoseFromMesh`, `bCopyCurves`). 그래서 몸 애님 그래프가 `CTRL_expressions_*` 커브를 내보내면 얼굴 RigLogic이 그 표정을 짓는다.
   - 프로필 `face_expression_curves`(L/R 축약 `...LR`)와 `face_blink_interval_seconds`로 설정한다.
   - 검수용 CVar는 `pn.Mage.Face` / `-PNMageFace=<간격>/<커브>=<값>+...`이다.
   - 짧은 표정 동작(웃기·윙크)은 프로필 `face_gestures`로 정한다: 커브, 길이, 블렌드, 대기 자동 재생, 사운드.
   - 대기 간격은 `face_gesture_idle_interval`이다. 콘솔 `pn.Mage.FaceGesture <이름>`으로 재생하고, 촬영 계획 구간 `exec`로 렌더 검수한다.
5. **LODSync를 확인한다.** 조립 MetaHuman의 LODSync는 몸 화면 크기로 몸·얼굴 LOD를 정하고, 그룸 `Hair`·`Eyebrows` 등을 매핑(1,3,5,7)으로 따라 바꾼다. 우리 `SetForcedLOD`는 이 값에 덮인다.
   - 그룸을 바꿨다면 그 그룸의 모든 LOD가 같은 모양인지 확인한다. 원래 카드·메시가 남아 있으면 줌아웃할 때 원래 머리가 나온다.
   - 몸을 다시 만들었다면 낮은 LOD 렌더(`r.SkeletalMeshLODBias 1/2`)로 옷 밖으로 나오는지 확인한다.
   - 플레이어 캐릭터는 프로필 `forced_lod` 0(LODSync `ForcedLOD`)으로 고정할 수 있다.

## 그룸(머리카락) 런타임 설정 (2026-11-19, UE 5.8.3 엔진 소스로 확인)

1. **시뮬레이션하는 그룸에 시뮬레이션 덮어쓰기를 적용하면 안 된다.** `SimulationSettings.bOverrideSettings`가 켜져 있고 `SolverSettings.bEnableSimulation`이 꺼져 있으면, 엔진이 그 그룹의 시뮬레이션을 끈다(`UGroomComponent::IsSimulationEnable`). 마도사 허리 길이 그룸은 이 상태에서 렌더에 보이지 않았다. 덮어쓰기는 정적 그룸에만 쓴다.
2. **시뮬레이션 기준(`SimulationSetup`)은 덮어쓰기 여부와 상관없이 항상 컴포넌트 값이다**(`NiagaraDataInterfaceHairStrands.cpp`).
   - 기본값은 루트 뼈, 선속도·각속도 100% 전달이다. 회전이 큰 시전에서 긴 머리가 옆으로 튀었다.
   - 기준 뼈(긴 머리는 상체 `spine_05`)와 전달 비율을 프로필로 정한다(`simulation_local_bone`, `simulation_linear_velocity_scale`, `simulation_angular_velocity_scale`).
3. **가닥 굵기는 컴포넌트 `GroomGroupsDesc`(`FHairGroupDesc.HairWidth` + `HairWidth_Override`)로 바꾼다.** 에셋을 새 버전으로 만들고 바인딩을 다시 만들 필요가 없다. 프로필 `hair_width_scale`은 에셋 굵기에 곱하는 값이다.
4. **LOD를 확인한다.** 마도사 두피 그룸은 LOD 8개(가닥 → 카드 → 헬멧), 허리 길이 그룸은 가닥 LOD 1개다. 검수 거리에서는 두피 쪽이 카드·헬멧으로 바뀔 수 있다. 비교할 때는 `-PNMageHairReview=lod=0`으로 고정해 본다.
5. 판정은 렌더 회전 촬영(`turntable_hair.json`)과 회전이 큰 시전(`casts_hair.json`)으로 한다. NullRHI는 그룸 시뮬레이션(GPU)을 재지 못한다.
10. **바람은 머리 시뮬레이션의 공기 속도(`AirVelocity`, cm/s)로 준다**(2026-11-26, 프로필 그룸 `wind` {`velocity_cm_s`, `gust`, `period_s`, `turn_deg`}, 검수 토큰 `wind=<x>/<y>/<z>[/<돌풍>/<주기>/<방향 흔들림>]`, `wind=0` = 끔).
   - 엔진은 매 프레임 컴포넌트의 공기 속도를 읽지만, 덮어쓰기(`bOverrideSettings`)를 켜야 한다. 덮어쓰기는 중력·공기 저항·굽힘/늘어남 강성과 감쇠·마찰·점성·충돌 반경도 함께 바꾼다(`NiagaraDataInterfaceHairStrands.cpp`). 그래서 C++이 에셋 0번 그룹 값을 복사해 넣고 공기 속도만 바꾼다. 굽힘·늘어남·반경 곡선은 항상 에셋 값이다. 덮어쓰기와 함께 `SolverSettings.bEnableSimulation = true`(1번).
   - 공기 저항은 가닥 굵기 기준의 작은 면적으로 계산된다(`NiagaraStrandsExternalForce.ush`, 속도의 제곱에 비례). 마도사 V005–V006(저항 0.5, 굽힘 1.0, 허리 길이): 3 m/s는 렌더에서 거의 차이가 없었고, 4.5 m/s는 웨이브를 유지하며 옆으로 흩날렸고(채택), 6 m/s는 얼굴 옆 머리가 들렸고, 15·25 m/s는 머리가 수평으로 날려 웨이브가 사라졌다. 뒷모습을 5초 찍는 계획으로 세기를 비교한다(한 장면으로는 돌풍이 안 보인다).
   - 공기 속도는 월드 기준이다(2026-12-01 확인: `hair_wind_frame.json`, 같은 바람에서 yaw 0과 90이 같은 월드 방향으로 날림. 2026-11-26에 처음 적었을 때는 yaw 0만 찍어 확인된 것이 아니었다). 맵의 바람과 연결되어 있지 않으므로 실내에서도 분다. 켜는 장소·세기는 아트 판단이다.
   - 캐릭터가 바람을 등지면 머리가 얼굴 앞으로 온다(12 m/s에서 확인). 세기를 정할 때는 네 방향(`hair_wind_headings.json`)의 얼굴을 모두 본다. 4.5 m/s는 네 방향에서 얼굴을 덮지 않았다(`r_fl3_head`).
   - 돌풍은 속도 크기와 방향을 Perlin 잡음으로 천천히 바꾼다(`UpdateHairWind`). 고정된 공기 속도는 한쪽으로 기운 채 멈춘다.
6. **시뮬레이션을 끈 기준 렌더는 컴포넌트 덮어쓰기로 끈다**(2026-11-23). `SetEnableSimulation(false)`만 하거나 켜지 않는 것으로는 에셋의 `EnableSimulation`이 그대로 돈다(1번과 같은 함수: 덮어쓰기 플래그가 있을 때만 컴포넌트 값을 본다). 검수 토큰 `nosim`은 `bOverrideSettings = true` + `SolverSettings.bEnableSimulation = false`로 끈다. 이전 `nosim` 렌더는 시뮬레이션된 상태였다.
7. **강성을 올릴수록 머리가 더 크게 터지면 물리값이 아니라 가닥 데이터를 의심한다**(2026-11-24). 마도사 저작 그룸 V002는 굽힘 0.3·1.0(뿌리 강성 커브)·3.0, 굵은 가이드, 충돌 끔 모두 대걸레처럼 부풀었다. `ExportStrands` 결과를 재 보니 가닥의 45%(생성 가이드도 같음)에 0.03 cm 안에 겹친 점 10개가 있었다(세그먼트 10%가 0.01 cm 미만, Epic 기반 그룸은 0.006%). 저작 단계에서 막는다(9번). 물리값을 바꾸기 전에 `scripts/PNGroomStrandHealthV001.py <그룸>.bin --max-tiny 0.001`로 가닥과 실제로 시뮬레이션되는 가이드를 함께 잰다(V002 실패, V004 통과로 확인).
9. **레퍼런스 머리 모양은 기존 그룸 편집이 아니라 두피 뿌리부터 새로 저작한다**(2026-11-23, `scripts/PNGroomAuthorV001.py` → `PNGroomImportAuthoredV001.py`, 레시피 `CHR_002_ElementalMage/AAA/PNMageHairAuthoredV001.json`).
   - Epic 직모 그룸을 늘리고 웨이브를 넣는 방식(V002–V008)은 원본 가이드를 그대로 써서 정수리 볼륨, 뒤로 넘김, 머리를 따라 넘어가는 땋기, 큰 다발 웨이브를 만들 수 없었다(사용자: "샘플하고 너무 다르다").
   - 다발은 뿌리 위치가 아니라 **머리를 떠나는 지점**으로 묶는다. 뿌리로 묶으면 이마 가운데 가닥이 관자놀이 다발을 따라 어깨 위를 2 m 가까이 미끄러졌다. 낙하 경로에는 길이 상한을 둔다.
   - 옆머리를 어깨 뒤로 보내는 기울기는 어깨 뒤 평면(y −12)을 지날 때까지만 준다. 계속 주면 머리가 등 뒤 30 cm로 떠서 바람에 날리는 판처럼 보였다.
   - 컬은 납작한 나선(옆 1 : 앞뒤 0.35, 파장 18–24 cm)으로 넣는다. 원형 나선은 용수철 같은 곱슬로 보였다.
   - 모양 확인은 CPU 미리보기(메시는 광선 투사, 가닥은 점 찍기)로 한다. Cycles CPU 머리 미리보기는 1.25만 가닥에서 7시간 안에 끝나지 않았다.
   - Blender Alembic 내보내기: 곡선 종류는 `curves.set_types(type='POLY')`로 바꾼다. 내장 속성 `curve_type`을 손으로 만들면 내보내기가 충돌하거나 멈췄다. 곡선별 `groom_group_id`는 내보내지 못한다(사용자 정의 속성도 곡선 속성으로 안 나간다). 그래서 땋기 뿌리를 따로 적어 두고 언리얼에서 그룹을 나눈다.
   - 언리얼 가져오기 축: `GroomConversionSettings` 회전 (−90, 0, 0), 배율 1. 회전 0이면 (x, z, −y), +90이면 (x, −y, −z)로 들어왔다.
   - 두피를 따라가는 경로를 최근접점 투영으로 만들면 귀 위 같은 메시 능선에 걸려 점이 제자리에 쌓인다(V002: 가닥 45%). 투영이 앞으로 나아가지 못하면 충돌 메시 위로 자유 이동하고, 낙하 중 충돌에 밀리면 그 면으로 들어가는 속도를 버려 미끄러지게 한다(튕기면 깃·등 위에서 지그재그). 내보내기 전 가닥을 1.5 cm 균일 간격으로 다시 샘플하고, 영수증의 `tiny_segment_share`(0이어야 함)·`fold_share`(90° 넘게 꺾인 마디, Epic 기반 그룸 약 2.9%)를 본다.
   - 깃·등 위에 눌린 컬은 몸 밖으로 밀어내는 과정에서 지그재그가 된다(정체 수정 후 꺾임 5.8%). 꺾인 마디를 이웃 중점으로 옮기고 다시 밀어내기를 3번 하면 1.6%가 됐다(`relax_folds`, 영수증 `relaxed_joints`).
   - 어깨 높이까지는 머리를 커튼처럼 떨어뜨린다(레시피 `fall.curtain_share`·`curtain_until_z`). 낙하가 두피를 따라 안으로 꺾인 방향을 이어받으면 머리가 목 표면을 따라 내려가, 뒤와 귀 뒤에서 목에 붙은 얇고 어두운 띠가 됐다(V003: 목 높이에서 축 거리 중앙값 6.8 cm, 머리 8.7 cm). 반경 기준은 낙하 시작점이 아니라 그 가닥이 지나간 경로의 가장 넓은 점이다. 시작점은 이미 뒤통수 아래로 들어가 있다. V004: 8.4–9.0 cm.
   - 머리색은 레퍼런스와 렌더의 머리 영역만 Lab으로 재서 맞춘다(밝기 백분위별 a·b·채도·색상각). 마도사 레퍼런스는 채도 13–15의 옅은 금발이었는데, "진한 꿀빛 금색"으로 눈대중해 만든 Gold는 실제 맵에서 채도 27–31이었다. 밝기·채도는 주로 멜라닌이 정한다(0.34 → 0.22에서 채도 27–31 → 18–20). `hairDye`는 RGB 곱셈이고 알파는 양이 아니다(알파 0.2와 0.35가 같았다. MetaHuman 기본값 (1,1,1,1) = 염색 없음). 색감은 RGB로 옮긴다. 장밋빛 (1, 0.62, 0.52)이 a를 +1.5–2.7 올렸다. `hairRedness`는 멜라닌이 낮으면(0.22) 거의 효과가 없다. 그림 레퍼런스는 전체 색보정이 있으니 피부 색상각도 함께 재서 목표를 보정한다(마도사: 레퍼런스가 17° 더 붉음). 2026-11-24.
     - 도구: 후보 재질은 색 레시피(`PNMetaHumanAdoptFaceV001.py --recipe`, 예 `AAA/PNMageHairLightV001.json`)로 만든다. `scripts/PNHairColourSweepV001.ps1 -Job <작업> -Candidates A,B -MeasureSpec <측정 명세> -SkinCapture <얼굴 촬영 태그>`를 GPU 잠금 안에서 돌린다. 후보마다 프로필을 바꿔 실제 맵을 촬영하고, 원래 프로필로 되돌린 뒤 Lab으로 잰다. 측정만 할 때는 `scripts/PNHairColourLabV001.py spec <명세> --hair <촬영 태그> --skin <얼굴 촬영 태그>`. 측정 명세(레퍼런스·촬영 계획별 머리·피부 상자)의 예: `CHR_002_ElementalMage/AAA/PNMageHairColourMeasureV001.json`.
   - 얼굴 옆머리가 어깨까지 곧게 떨어지면 컬과 다발 당김이 늦게 시작하는 것이다(귀 아래 18–20 cm에 걸쳐 들어옴). 레시피 `face_waves`로 앞·옆 방위(뿌리 방위각 100° 미만)만 시작 0.5 cm, 램프 7 cm, 다발 당김 9 cm로 당긴다. 얼굴 둘레 짧은 가닥의 웨이브는 `wisp.curl_amplitude_cm`·`curl_wavelength_cm`. 2026-11-26 V005.
   - 한쪽 어깨 앞으로 넘어오는 다발은 레시피 `drape`로 만든다. 귀 앞 뿌리(+X = 캐릭터 왼쪽; 에셋 공간 +Y 앞)가 목 옆으로 떨어진 뒤 `start_z`부터 앞으로 오고, `front_y`를 지나면 앞당김을 멈추고 옷 앞면을 따라 내려온다. 앞당김을 끝까지 주면 다발 끝이 가슴 앞 허공에 떴다. 앞으로 오는 보조 가이드는 앞으로 오는 다발에만 끌리게 한다(다발 트리를 나눔). 그렇지 않으면 어깨 뒤로 가는 다발에 끌려 갈라진다.
   - 새 레시피 항목은 별도 난수 생성기를 쓴다. 항목이 없는 이전 레시피는 같은 가닥을 만든다(V004 dump와 점 단위로 같음 확인). 저작 스크립트를 고친 뒤에는 이전 레시피를 다시 돌려 dump를 비교한다.
   - 확인 순서: 저작 영수증(겹친 점·꺾임), 가져온 그룸의 `PNGroomStrandHealthV001.py`(목덜미 거리는 `--nape <Body.obj>`) → `nosim` 렌더(저작 모양 그대로인지) → 시뮬레이션 렌더(같은지) → 동작.
8. **땋은 머리는 전용 그룹으로 떼어 시뮬레이션을 끈다**(2026-11-22, 레시피의 `braid` + `own_group`, C++ `BraidGroom`).
   - 뿌리 방위 구간의 가닥을 그 평균 곡선 둘레로 세 갈래(옆 a·sin(t), 바깥 b·sin(2t), 위상 120°)로 엮는다. 중심선을 가닥에서 얻으므로 좌표를 손으로 잡지 않는다.
   - 같은 그룹에 두면 엮인 가닥들이 서로 다른 재생성 가이드를 따라 시뮬레이션되어 지그재그 곱슬과 떨어진 가닥으로 갈라진다(V006 기각). 새 그룹 `Braid`로 옮기고 그 그룹의 시뮬레이션을 끈다.
   - 그룹의 재질 슬롯 이름은 Python에 노출되지 않아 C++에서 0번 그룹 값을 복사한다.
7. **긴 머리를 자연스럽게 만들 때는 가닥마다 자기 흐름선으로 늘린다**(2026-11-22, `scripts/PNGroomLayeredLengthV001.py`, C++ `ExtendStrandsLayered`·`WaveStrands`).
   - 가까운 밑층 가닥을 그대로 복사해 잇는 방식(6번)은 여러 가닥이 한 경로를 공유해 말꼬리 같은 다발이 된다. 밑층은 평균 흐름장으로만 쓴다.
   - 끝 높이는 방위별 표로 정한다. 앞·옆은 짧게, 뒤는 길게 해서 층이 지게 한다.
   - 웨이브의 위상은 웨이브가 시작하는 지점의 위치로 정한다. 뿌리로 정하면 등에서 서로 엇갈린다.
   - 연장과 웨이브는 한 번의 편집에서 한다(`ConvertFromGroomAsset`은 Source를 읽는다).
6. **짧은 그룸 + 긴 밑층이 두 층으로 보이면 짧은 그룸을 이어 붙인다**(2026-11-21, `scripts/PNGroomGraftV001.py`, C++ `UPNGroomEditLibrary`).
   - 엔진 그룸 편집 API(`ConvertFromGroomAsset` / `ConvertToGroomAsset`)로 각 가닥 끝을 긴 그룸의 가장 가까운 가닥 흐름에 잇는다. Alembic 원본이 없어도 된다.
   - 결과는 Edit 설명으로 저장된다. `ConvertFromGroomAsset`은 항상 Source를 읽으므로, 확인은 `DescribeGroom`(활성 설명)으로 한다.
   - 연장한 뒤에는 가이드를 다시 생성한다(`guide_type` GENERATED). 가져온 가이드가 짧게 남으면 시전 중 연장 가닥이 활처럼 튀어나온다.
   - 이음 결과 그룸은 시뮬레이션을 켠다. 가닥 수가 적으면 밑층을 남겨 숱을 채운다.

## 공식 근거

- [MetaHuman 생성](https://dev.epicgames.com/documentation/en-us/metahuman/creating-a-character)
- [Assembly](https://dev.epicgames.com/documentation/metahuman/assembly)
- [재질과 텍스처](https://dev.epicgames.com/documentation/metahuman/metahuman-materials-and-textures)
- [MetaHuman Collections](https://dev.epicgames.com/documentation/metahuman/metahuman-collections-in-unreal-engine)
- [Unbaked Assembly](https://dev.epicgames.com/documentation/metahuman/metahuman-creator-unbaked-assembly-in-unreal-engine)

버전이 달라지면 설치 헤더·예제와 문서를 다시 확인한다. 공식 지원 기능을 확인한 것과 현재 프로젝트에서 실행해 통과한 것을 구분한다.
