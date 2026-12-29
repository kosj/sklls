# 레시피 기반 천 의상과 캐릭터 프로필 (ProjectN, 2026-11-18)

로브·치마처럼 몸통에 매달린 천 의상을 처음부터 만들거나 다시 만들 때 읽는다. 기존 생성 메시를 Chaos Cloth로 고치는 반복(마도사 V037–V066)을 다시 시작하기 전에 이 경로가 맞는지 먼저 판단한다. 도구와 실측 시간은 [파이프라인 도구](character-pipeline-tools.md)에 있다.

## 언제 새로 만드는가

- 의상의 쉬는 형상 자체가 시뮬레이션에 맞지 않으면 새로 만든다. 예: 밑단 원판, 바닥에 깔린 자락, 패널 겹침.
- 같은 증상을 두 번 고쳐도 합격하지 못했다면 새로 만든다.
- 디자인(색·모티프)은 유지하고 구조만 바꾸는 것이 기본이다. 구조는 레이어 순서, 밑단 높이, 트임, 고정 띠를 말한다.

## 순서 (한 레시피가 블록아웃·의상·검사의 공통 원본)

1. **레퍼런스:** 게임이 그리는 바디·얼굴·장착 파츠를 기준 포즈 메시로 내보낸다.
   - 도구: `PNExportCharacterReferenceV001.py`, 캐릭터 프로필 JSON 사용.
   - 헤드리스 스켈레탈 FBX 내보내기는 assert로 죽는다. Geometry Script 덤프를 쓴다.
2. **디자인:** 상체(몸판·코르셋·소매·케이플릿)도 같은 레시피로 만든다(`fitted`, `sleeve`, 목에서 시작하는 `skirt`). 후보 2–3개를 `blender/pn_garment_preview.py`로 그려 사용자가 고른다. 높이는 몸 메시에서 잰 값(가슴 꼭지·겨드랑이·어깨 위)으로 정한다. 레시피 JSON(레이어·높이·방위별 밑단과 퍼짐·트임·테두리·영역 색)으로 블록아웃과 치수표를 만든다(`blender/pn_costume_blockout.py`).
   - 사용자 확인 단계에서는 이 그림 위에 페인트오버를 받는다.
3. **형상:** `SkillPackages/pn-character-parts/scripts/garment/PNGarmentGenerateV001.py`로 레이어를 안쪽부터 쌓는다.
   - 각 레이어는 몸과 안쪽 레이어의 최대 반경 바깥에 놓인다.
   - 생성기가 정하는 것: 접힘(바깥쪽으로만), 트임(이음 정점 분리), 고정 가중치(허리 띠 0 → 밑단 1), 테두리용 UV1.
   - **늘어짐 여유(`hang_clearance`):** 퍼진 열이 수직으로 늘어져도 밑단이 바닥에 닿지 않도록 밑단을 올린다. 단, 발끝 때문에 늘어질 수 없는 앞쪽을 고려해 상향 폭에 상한(`hang_max_raise`)을 둔다.
4. **엔진 천:** `PNBuildGarmentClothV001.py`가 다음 순서로 처리한다.
   1. Geometry Script로 Sim 메시와 Render 메시를 만든다. Render 메시에는 안쪽 셸로 두께와 안감을 준다.
   2. 엔진 템플릿 `DF_StaticMeshClothTemplate`(Unreal MCP DataflowAgent 도구)를 쓴다. 템플릿에 없는 Backstop·AnimDrive 노드는 끼워 넣는다.
   3. 그래프를 평가하고, 시뮬 정점을 읽어 MaxDistance 가중치를 넣는다.
   4. 재평가하고, 재질을 지정한 뒤 저장한다.
5. **재질:** 텍스처는 `SkillPackages/pn-character-parts/scripts/garment/pn_fabric_textures.py`로 결정적으로 생성한다(직조 노멀, 다마스크, 자수 테두리). 마스터는 `pn_garment_materials.py`에서 V2로 버전을 매긴다.
6. **프로필:** 의상·장비 변형·클립·이동 방식을 `UPNCharacterVisualProfile`에 담는다.
   - 원본은 캐릭터 폴더의 `profiles/*.json`(마도사: `Docs/Characters/CHR_002_ElementalMage/Pipeline/profiles/`)이고, `PNBuildCharacterProfileV001.py`가 에셋을 만든다.
   - 런타임은 C++ 수정 없이 프로필만 바꿔 교체된다(`-PNMageProfile=`, `pn.Mage.Profile`).
7. **검사:** `PNCharacterMotionCaptureV001.ps1`이 고정 시간 간격으로 프레임과 의상 수치를 남긴다. `PNCharacterQualityGateV001.py`로 바닥 관통, 최저 높이, 데이터 누락, 폭주 반경을 판정한다.
   - 수치 통과는 사용자 외형 채택이 아니다.

## 다시 겪지 않아도 되는 실패 (근거: `Docs/Skills/learning/pn-character-parts/20261118-garment-pipeline-v001.md`)

- **천 사이 침투:** 서로 다른 천 컴포넌트는 서로 충돌하지 않는다. 겉옷이 처지면 안쪽 옷이 뚫고 나온다. Backstop으로 각 천이 자기 스킨 위치 안쪽으로 들어가지 못하게 한다.
- **법선 반대:** Chaos는 면 법선을 `(p2-p0)x(p1-p0)`로 계산해 Geometry Script와 반대다. Backstop 구 중심은 `애니 위치 - (반경+거리)*법선`이므로, 시뮬 메시 감김을 뒤집지 않으면 Backstop이 천을 안쪽으로 밀어 넣는다(A/B: 반경 39.5 vs 59.9cm).
- **재질 슬롯 None:** Geometry Script 스태틱 메시는 천 가져오기의 슬롯 이름 매칭에 실패해 재질이 None이 된다. 평가 후 패턴 순서로 지정한다.
- **마스크 샘플러:** `TC_Masks` 텍스처는 샘플러를 Masks로 해야 한다. 아니면 재질이 컴파일되지 않고 기본 격자 재질로 보인다.
- **링 이음:** 한 바퀴 링에서 ±180° 열이 겹치면 면적 0 삼각형이 생겨 스킨 데이터 경고가 난다.
- **시뮬 데이터 읽는 시점:** 시뮬 데이터는 프레임 중간에는 비어 있다. 프레임 끝(`OnEndFrame`)에서 읽고, 비어 있으면 게이트가 불합격을 낸다. 빈 데이터로 거짓 통과한 사례가 있었다.
- **달리기 밑단:** 모션 매칭 달리기는 골반을 약 3cm 낮춰, 고정된 로브 밑단도 함께 내려간다. 늘어짐 여유를 4cm로 두었다.

## 범위 밖 (이 사례에서 검증하지 않음)

- 다른 체형으로 의상 리사이즈(Chaos Outfit Asset 노드는 있으나 실험 단계)
- 쿡·Shipping에서의 천 동작
- 시전 중 의상 간섭의 전수 검사
- 소매·망토 같은 팔에 매달린 천
- 사용자 외형 채택
