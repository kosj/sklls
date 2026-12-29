---
name: pn-character-parts
description: "언리얼 캐릭터의 메타휴먼 준비, 완전 바디·피부 정리, 모듈형 장비와 로브·망토 등 천 의상 제작·재질·피팅·뼈대 연결·게임 적용을 진행한다. 캐릭터 파츠 제작·교체·수리나 해당 제작 파이프라인을 재사용할 때 사용한다. 모든 체형의 자동 피팅이나 천 시뮬레이션 성공을 보증하지 않는다."
metadata:
  category: art-animation
  tags: [unreal, character, 캐릭터, mesh, 메시, metahuman, cloth, 망토, groom, blender, varco, wings]
  version: 1.0.0
  status: stable
  source: ""
---

# 메타휴먼부터 게임 파츠까지

> **공개 사본 안내:** 언리얼 게임 ProjectN(UE 5.8~5.9)을 만들며 정리한 스킬입니다. `Docs/…`, `Source/…`, `Saved/…`, `ContentSource/…`, `/Game/…` 경로와 "프로젝트 내부 파일" 표시는 그 프로젝트 안을 가리키며 이 저장소에는 없습니다. 수치는 그 게임의 값이므로 시작점으로만 씁니다.

현재 요청에 필요한 단계부터 이어간다. 이미 확인한 기준을 다시 만드는 대신 작업 기록과 실제 에셋을 읽는다. 사용자 요청은 이 스킬의 기본값보다 우선한다.

## 시작

1. 프로젝트 `AGENTS.md`, 현재 캐릭터와 장착 경로, 기존 제작 기록을 확인한다. Unreal MCP의 지원 기능과 연결 상태를 먼저 확인한다. 연결 실패를 기능 부재로 표현하지 않는다. MCP가 지원하지 않는 작업만 엔진 Python·커맨드릿·Blender로 처리한다.
2. 기존 캐릭터는 현재 **게임이 사용하는 바디**를 기준으로 한다. 신규 MetaHuman 또는 체형 변경은 [메타휴먼 기준 준비](references/metahuman.md)부터 한다. 메타휴먼 전용 기능이 필요 없는 일반 스켈레탈 캐릭터는 기준 바디 단계로 진입한다.
3. 새 작업에는 `scripts/PNNewPartsJob.py`로 입력·산출물·증거 경로를 만든다. 기존 작업이면 그 JSON을 이어 쓴다. 메타휴먼 원본, 조립된 캐릭터, 완전 바디, 얼굴, Skeleton을 서로 다른 입력으로 기록한다.
4. ProjectN에서는 검증된 프로젝트 프로필(프로젝트 내부 파일)을 읽고 `references/project-n-swordswoman.json`을 사용할 수 있다. 다른 프로젝트·체형에는 해당 값을 복사하지 않는다.

## 작업 선택

- 신규 캐릭터·체형·탈의 구멍·피부·회색 속옷: [메타휴먼·완전 바디·피부](references/metahuman.md).
- 생성 메시(VARCO 등)로 새 주인공·보스급 캐릭터를 만들거나 채점 결과로 고칠 때: [생성 메시로 주인공급 캐릭터 만들기](references/generated-hero-pipeline.md). 무엇을 따로 생성해야 하는지, 단계별 관문, 별도 채점 방법이 있다. **생성을 주문하기 전에** 읽는다.
- 갑옷·장식·장비 파츠 제작 또는 수리: [제작·피팅·게임 적용](references/parts.md).
- 메타휴먼 얼굴 교체(엔진 프리셋 → 클라우드 리깅·텍스처 → 전체 에디터 빌드 → 바인딩·머리색·피부·목 이음매·표정): [메타휴먼](references/metahuman.md)의 "프리셋 얼굴로 바꾸기".
- 로브·망토·소매 등 천 의상의 주름·직조·자수·보풀 재질이나 움직임/관통 문제: [천 의상 제작과 검수](references/cloth-garments.md). 외형·재질·스키닝·물리 문제를 나누고 필요한 단계만 적용한다. 재질 개선 때문에 천 시뮬레이션이나 프로젝트 렌더 설정을 자동 변경하지 않는다.
- 몸통 천 의상(로브·치마·속치마)을 새로 만들거나 구조부터 다시 만들 때, 또는 외형·클립 묶음을 C++ 수정 없이 교체할 때: [레시피 기반 천 의상과 캐릭터 프로필](references/garment-pipeline.md). 한 레시피가 블록아웃·생성·천 빌드·검사의 공통 원본이며 도구가 같은 입력에서 같은 결과를 낸다. 기존 생성 메시의 시뮬레이션 수리를 반복하기 전에 먼저 읽는다.
- 패턴(패널) 망토를 같은 결과로 다시 만들거나 폭·주름·윗부분·브로치·달리기 관통을 고칠 때: [패턴 망토 제작 지침](references/cape-pattern-pipeline.md).
- 망토가 뻣뻣하거나, 자유를 늘리면 엉키거나, 순간 이동에서 천이 튈 때: [망토의 자유와 엉킴 방지](references/cloth-free-motion.md)(미검증 후보).
- 깃털 날개 파츠·날갯짓·몸 비행 자세·비행 기능을 다시 만들거나 형태·색·움직임을 고칠 때: [날개·비행 제작 지침](references/wings-flight-pipeline.md).
- 채택 신발의 갑피는 두고 바닥(맨발처럼 보이는 밑면)을 닫힌 밑창으로 바꾸거나 밑창 두께·윤곽을 고칠 때: [신발 밑창 제작 지침](references/shoes-sole-pipeline.md).

## 레시피 → 게이트 실행 (코드로 고정한 공정)

의상·장비 변형·프로필·검수는 `scripts/`의 도구로 한다. 도구 목록, 인자, 실측 시간, 확인된 엔진 함정은 [파이프라인 도구](references/character-pipeline-tools.md)에 있다.

1. **작업 파일:** 캐릭터 폴더에 작업 JSON을 둔다. 형식은 `Docs/Characters/CHR_002_ElementalMage/Pipeline/CostumeV001.job.json`과 같다.
   - 레시피, 산출 폴더, 천 빌드 대상, 장비 변형, 프로필, 촬영과 게이트를 적는다.
   - 캐릭터 값은 작업 JSON·레시피·프로필에만 두고 도구에 넣지 않는다.
2. **실행:** `scripts/PNCharacterPipelineRunV001.ps1 -Job <작업 JSON> [-Steps garments,cloth,profile,capture] [-DryRun]`
   - 기준 메시 → 의상 형상 → 텍스처 → 천 에셋 → 장비 변형 → 프로필 → 촬영·게이트 순으로 돌린다.
   - 단계마다 명령, 종료 코드, 시간, 산출물을 영수증(`Saved/PNCharacterPipeline/<job>/<시각>/receipt.json`)에 남긴다.
   - 렌더 촬영은 GPU 잠금 안에서 한다. 게이트 실패는 숨기지 않고 종료 코드 3으로 끝난다.
3. **디자인 관문:** 블록아웃(`scripts/blender/pn_costume_blockout.py`)과 치수표로 사용자 확인을 받은 뒤에 빌드한다. 외형 채택은 게이트 통과와 별개다.
4. **검수:** 촬영·게이트는 [캐릭터 애니메이션](../../art-animation/pn-character-animation/SKILL.md)의 `scripts/`를 쓴다. 이동 시나리오, 기존 클립 기준 자세 비교, 바닥 관통, 실제 이동 여부를 판정한다.
- 기존 사례의 근거와 바로 재사용할 도구: ProjectN 사례(프로젝트 내부 파일). 여기의 도구는 현재 Swordswoman 전용이므로 입력을 읽고 필요한 것만 적용한다.
- 다른 세션을 유지한 검증이나 탈락 후보 정리: [Unreal 공통 작업](references/unreal-operations.md). 해당 상황에 필요한 절차만 적용한다.
- 파츠 피팅보다 동작 자체의 리타게팅·기상 전환이 목적이면 [캐릭터 애니메이션](../../art-animation/pn-character-animation/SKILL.md)을 사용한다.

## 완료 판정

현재 문제와 관련된 앞뒤·연결부, 대표 동작 또는 탈착, 저장 후 새 실행을 확인한다. 단순 재질 수정에 전체 애니메이션 전수 검사나 공용 뼈 수정 검사를 붙이지 않는다. 정적 검사 통과와 외형 통과를 구분하고 재현된 실패 부위만 추가 검사한다.

원본과 후보, 저장한 에셋과 런타임 임시 교체를 구분한다. `Modify()` 후 필요한 패키지만 저장하고 실제 참조를 다시 읽는다. Unreal setter의 bool만으로 성공을 단정하지 않는다. 패키징 범위는 현재 사용자 지시를 따른다.

완료 시 실제 적용 경로·제작 원본·화면·확인한 범위·남은 제한을 짧게 전달한다. 다른 체형, 천 시뮬레이션, 모든 장비 조합까지 검증했다고 확대하지 않는다. 새 사례로 확인된 내용만 프로젝트 프로필에 추가한다.

## 메시 다듬기 도구

버서커를 다듬을 때 실제로 쓴 Blender 스크립트다. 개체·재질 이름(`PNBK_Body` 등)이 박혀 있으므로 파일 앞의 설명을 읽고 이름을 바꿔 쓴다. 원본 파일은 먼저 복사해 둔다.

| 도구 | 하는 일 |
|---|---|
| `scripts/berserker/pnbk_char_facing.py` | 뒤집힌 삼각형을 찾아 돌린다(게임에서만 보이는 검은 구멍) |
| `scripts/berserker/pnbk_char_one_skin.py` | 겹친 피부를 한 겹으로 만들고 겹친 점의 뼈 가중치를 맞춘다 |
| `scripts/berserker/pnbk_char_head_wrap.py` | 따로 만든 머리를 게임 머리 위에 감싼다(폴리곤·UV·표정 유지) |
| `scripts/berserker/pnbk_char_face_fit.py` | 외침 표정에서 새어 나오는 잇몸·입술 가시·눈꺼풀을 고친다 |
| `scripts/berserker/pnbk_char_strap_ride.py` | 끈이 몸을 따라가되 접히지 않게 가중치를 다시 준다 |
| `scripts/berserker/pnbk_char_game_pose.py` | 게임 동작의 한 프레임을 엔진 없이 가까이서 그린다(읽기 전용) |
| `scripts/berserker/pnbk_char_view.py` | 정해 둔 각도에서 작업 파일을 찍는다(읽기 전용) |

표에 없는 `pnbk_*` 도구는 프로젝트에만 있다.
