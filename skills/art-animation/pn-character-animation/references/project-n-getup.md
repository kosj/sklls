# ProjectN 기상 모션 제작 사례

UE 5.8에서 2026-10-26 제작, 2026-10-28 코드 통합·관련 검사 후 정리한 사례다. 아래 수치·뼈 이름·경로는 이 프로젝트의 측정값이며 다른 캐릭터의 기본값이 아니다.

아래 `Saved/...`와 `Source/...` 근거 경로는 현재 ProjectN 프로젝트 루트에서 해석한다. 설치된 스킬 폴더를 기준으로 찾지 않으며, 다른 프로젝트에는 해당 기록이 있다고 가정하지 않는다.

## 원본과 결과

- 원본: `/ALS/ALS/Animations/Actions/GetUp/A_Als_GetUp_Front`, `A_Als_GetUp_Back`.
- 대상: Minotaur, Wendigo, Barbarian, Satyr, Yeti의 서로 다른 실제 Skeleton.
- 새 모션: `/Game/Characters/Monsters/PNGetUp/{Species}/PN_{Species}_GetUp{Front,Back}` 10개.
- 원본 1.5초가 낮은 crouch로 끝나는 것을 네이티브 관절 변환에서 확인했다. 각 종의 실제 Idle t=0까지 0.3667초를 덧붙여 총 약 1.8667초로 저장했다. 기준 포즈로 강제 일치시킨 결과가 아니다.
- 제자리 회복이라 root 이동을 0으로 유지했다. 이 결정을 root motion 이동 공격에 그대로 적용하지 않는다.
- Wolf·Boar에는 사람 기상 모션을 넣지 않았다. 기존 호환 피격 끝부분과 대기 자세 보정을 사용하는 별도 fallback이다.

핵심 근거: 실제 뼈·부모 조사：`Saved/PNMonsterGetUpV001/PNActualBones.json`, 원본 기상 조사：`Saved/PNMonsterGetUpV001/PNMinotaurRepresentativeCreation.json`, 최종 클립 읽기 결과：`Saved/PNMonsterGetUpV001/PNGetUpFinalManifest.json`.

## 결과를 바꾼 보정

### 무기 뼈와 키 사이 그립

Minotaur의 `Bip001-Prop1`은 `Bip001-R-Hand`가 아니라 root 계열 `Bip001` 아래에 있어 도끼가 손과 따로 움직였다. 실제 Idle0에서 측정한 손 기준 그립을 새 클립에만 베이크했다. 조밀한 샘플과 키 사이 검사를 거친 이 사례의 최대 그립 오차는 약 0.1454cm였다. 저장률 120fps 자체가 품질 기준은 아니다.

단순 포즈 크로스페이드에서도 그립이 흐트러질 수 있어 게임의 짧은 진입 전환 동안 해당 독립 장비 뼈를 현재 손에 맞췄다. LOD compact bone 변환 후 유효하지 않은 인덱스는 건너뛴다. 다른 종에 같은 뼈 이름을 강제하지 않았다.

근거: 전방 기상 베이크：`Saved/PNMonsterGetUpV001/PNMinotaurFrontCompleteBake.json`, 무기 고정 작업：`Saved/PNMonsterGetUpV001/PNPinMinotaurWeapon.py`, 런타임 전환 코드：`Source/ProjectN/Private/M01/PNM01MonsterVisualComponent.cpp`.

### 넘어짐→기상→이동

기존 표현은 메시 컴포넌트를 회전시켜 넘어뜨렸다. 기상 진입 때 `FlushAnimationPose()` 후 `SnapshotPose`를 얻고, 현재 컴포넌트 변환을 snapshot root에 담은 다음 upright 컴포넌트로 돌려놓았다. 현재 누운 모습에서 새 전신 클립으로 짧게 전환하도록 한 것이다.

해당 권한 시간은 기상 1.85초와 upright settle 0.1초를 사용하고 클립의 전체 길이를 진행률에 맞춰 재생한다. 착지 후 ground hold를 포함한 회복 제한은 실제 착지에서 연장된다. 이 시간과 각도의 시각적 자연스러움은 전체 종의 실제 전투에서 아직 확인하지 않았다.

근거: 시각 컴포넌트：`Source/ProjectN/Private/M01/PNM01MonsterVisualComponent.cpp`, 회복 시간 정의：`Source/ProjectN/Public/M01/PNM01MonsterComponent.h`, 몬스터 상태·이동 권한：`Source/ProjectN/Private/M01/PNM01MonsterComponent.cpp`.

## UE 5.8에서 확인한 API·미리보기 주의점

- MCP의 UObject 인자는 `/Package.Asset` 전체 경로가 필요한 도구가 있었다. 유효한 package path가 거절됐다고 기능 부재로 결론 내리지 않는다. 도구 조사：`Saved/PNMonsterGetUpV001/PNMcpBoneAudit.py`
- Animation Data Controller의 track 이름은 `FName`처럼 대소문자를 구분하지 않는다. Python 문자열 비교만으로 track이 없다고 판단해 중복 생성하지 않는다. 실패 후 조사：`Saved/PNMonsterGetUpV001/PNBakeRetryInspection.json`
- 이 엔진의 Python 반영에는 예상한 `get_controller()` 대신 `controller`/`data_model_interface` 속성을 사용했다. 현재 엔진의 반영 API와 controller가 가리키는 모델을 확인한다. API 조사：`Saved/PNMonsterGetUpV001/PNAnimationControllerAPIs.json`
- 임시 SingleNode 미리보기는 애니메이션을 샘플링해도 화면이 기준 포즈에 머물렀다. 정확한 native AnimPose의 component-space 변환을 임시 PoseableMesh에 복사하고 렌더 컴포넌트의 socket 변환과 대조한 캡처만 사용했다. lazy bone getter의 값만으로 화면 갱신을 확정하지 않는다. 미리보기 구현：`Saved/PNMonsterGetUpV001/PNPreviewExactNativePose.py`

## 확인된 범위와 남은 검증

최종 10개는 종별 Skeleton·길이·디스크 파일·해시를 새로 읽었다. 끝 자세의 pelvis/발은 각 실제 Idle0와 최대 약 0.000134cm 차이였고 root 이동은 0이었다. Minotaur의 대표 support/stand 중간/끝 자세만 네이티브 렌더로 확인했다. 발 IK solver를 추가하거나 모든 발 접촉을 실전 검수한 결과가 아니다.

2026-10-28 격리 컴파일과 넉다운 이동·상태 제한·자세 곡선 등 관련 단독 검사 4개는 통과했다. 이 검사들은 전체 종의 전투 전환 화면, 경사면, 반복 피격의 시각 품질이나 신규 스킬 사용의 실제 플레이 검수를 증명하지 않는다. 해당 범위와 사용자 화면 채택은 `pending-validation`이다.

기록: 작업 경험：`Saved/PNMonsterGetUpV001/PNWorkflowExperience.json`, 코드 컴파일：`Saved/PNGetUpVoiceFinalV001/PNFinalCompile.json`, 관련 검사：`Saved/PNGetUpVoiceFinalV001/PNFocusedChecks.json`, 통합 상태：`Saved/PNGetUpVoiceFinalV001/PNCompletion.json`.

다음 적용에서는 다른 체형·클립의 처음과 끝, 장비 뼈 부모, 실제 착지와 이동 해제 화면을 새로 확인한다. 이 사례의 전체 스크립트는 ProjectN 경로와 체형에 묶여 있으므로 범용 도구처럼 그대로 실행하지 않는다.
