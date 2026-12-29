# 이동 애니메이션 교체와 고정 시간 간격 검수 (ProjectN, 2026-11-18)

캐릭터의 이동(대기·걷기·달리기·출발·정지·선회)을 바꾸거나 바꾼 결과를 비교할 때 읽는다. 시전·피격 몽타주는 이 문서 범위가 아니다.

## 교체는 프로필 데이터로 한다

- 런타임 이동 방식은 `UPNCharacterVisualProfile`의 필드로 정한다.
  - 필드: `Idle/Walk/Run`, `MotionMatchingSourceClass`, `bMotionMatchingByDefault`, `MotionMatchingUpperBodyAlpha`, `bMotionMatchingUpperBodyMeshSpace`, `MotionMatchingUpperBodyExcludedBranches`, `MotionMatchingUpperBodyRunWeight`
  - 리뷰 중 전환: `pn.Mage.Locomotion -1/0/1`(-1 = 프로필 기본값)
  - 상체 합성 비교: `pn.Mage.MMUpperBodySpace 0/1`, `pn.Mage.MMUpperBodyExclude clavicle_l`, `pn.Mage.MMUpperBodyRun 0..1`, `pn.Mage.MMUpperBody 0..1`
- 모션 매칭 경로는 소드우먼 후보(브랜치 `claude/sw-motion-matching-339d0c`, 커밋 `d4d6a6c6`)를 그대로 쓴다.
  - 숨긴 UEFN 마네킹이 GAS 모션 매칭 AnimBP를 실행하고, 보이는 MetaHuman이 다리를 리타깃한다.
  - 상체(spine_01 위)는 캐릭터의 기존 Idle/Walk/Run을 얹는다. 마도사는 지팡이를 든 자세를 유지한다.
  - 소스 생성은 캐릭터 공용 `PNMotionMatching::CreateHiddenSource`가 맡는다.
- 새 AnimBP를 만들지 않아도 된다. 다른 MetaHuman 체형(마도사 180cm)도 같은 리타기터로 동작했다.
  - 근거: `costume_v001_mm` 촬영, `[PNMotionMatching] Hidden source ...` 로그.

## 비교는 고정 시간 간격 촬영으로 한다

- 동일 시나리오 실행: `SkillPackages/pn-character-animation/scripts/PNCharacterMotionCaptureV001.ps1 -Plan SkillPackages/pn-character-animation/assets/capture/locomotion_side_v2.json`이 대기→걷기→정지→달리기→90° 선회→반전→정지를 측면 추적 카메라로 1/30초마다 찍는다(MP4 포함).
  - v2의 첫 걷기는 스폰 방향(+X)과 반대(−X)로 가므로 180° 회전 출발이다. 출발 중 몸이 도는 것은 결함이 아니다(액터 `yaw` 기록으로 확인).
  - 소품~천 근접은 접촉 수(`_core`)만 보지 않는다. 천 결과가 실행마다 조금씩 달라서 같은 설정도 0과 3이 섞인다. 프레임별 여유(`prop_<m>_min_cm`, 게이트 보고서의 여유 표)를 같은 설정으로 3회 이상 돌려 최솟값으로 비교한다(2026-11-21 지팡이).
  - 소품 자세를 바꿀 때는 반대쪽 부작용도 함께 잰다. 계획 `near`(예: 머리 뼈~지팡이 수정 중심)로, 손 기울기가 구슬을 얼굴 쪽으로 보내는 정도를 수치로 남긴다.
  - 상체 레이어 비중처럼 런타임 오버라이드가 있는 값은 NullRHI로 비중별 자세(p95 몸통·목·머리 앞)를 먼저 비교한다. 렌더 A/B는 후보 둘만 찍는다. 지팡이 코어 1프레임 같은 천 흔들림은 비중별로 여러 번 돌려 우연인지 가린다(2026-11-21 뛰기 앞숙임).
- 비교 대상 전환: `-ExecCmds 'r.MotionBlurQuality 0,pn.Mage.Locomotion 0'` 같은 전환만 바꿔 같은 시나리오를 다시 찍고, 같은 프레임 번호끼리 비교한다(`PNSheetV001.py`).
- 리뷰 촬영(`PNMageReviewV001`)의 시전 중 프레임은 실행마다 한 권한 스텝 안팎으로 흔들린다. 이동 비교에 쓰지 않는다.

## 관측한 차이와 남은 판단 (2026-11-18)

- 모션 매칭은 출발 때 몸을 낮춰 디디고, 정지·반전 때 발을 옮기며 돈다. 그 동작이 로브를 크게 휘날리게 한다.
- 기존 클립은 자세가 미끄러지듯 바뀐다(`Saved/PNMageCostume/P5/mm_vs_authored.jpg`).
- 모션 매칭 달리기의 골반 하강(약 3cm)이 고정된 천 의상 밑단을 함께 내린다. 의상 쪽 늘어짐 여유로 처리한다([garment-pipeline](../../../art-animation/pn-character-parts/references/garment-pipeline.md)).

## 모션 매칭 다리 + 기존 상체: 자세 규칙 (2026-11-18, 사용자 지적 "구부정하게 걷는다, 팔이 꺾였다")

- **상체는 메시 공간으로 얹는다.** 부모 기준 회전 블렌드는 모캡 골반의 기울기를 기존 상체에 더한다.
  - 측정(가슴 기울기 p95): 걷기 15°, 달리기 44°. 메시 공간으로 바꾸면 기존 클립과 같은 5–6°와 29–30°가 된다.
  - 리타깃한 GAS 전신은 이 몸에서 더 숙는다(걷기 18°, 달리기 60°). 상체 비중을 모캡 쪽으로 옮기는 것은 해결책이 아니다.
- **들지 않은 팔은 모캡 스윙을 쓴다.** 예: `clavicle_l` 브랜치 제외. 기존 클립의 자유팔은 모든 상태에서 고정 자세였다. 앞으로 뻗은 손이 몸을 숙이면 꺾인 갈고리처럼 보였다.
- **달리기 상체는 일부만 쓴다.** 기존 달리기 상체는 25–30° 숙이고 고개를 숙인다. 비중 0.3이면 약 15°다(자연스러운 달리기 기울기 10–15°).
- **검사:** 촬영에 자세 수치(`posture`)가 남는다. 기존 클립으로 같은 계획을 찍어 기준으로 삼고, 게이트에 `--reference`와 캐릭터 게이트 설정(마도사: `Docs/Characters/CHR_002_ElementalMage/Pipeline/gate_locomotion_mage.json`)을 준다. 화면 판단은 렌더 촬영으로 따로 한다.
- **함정:** 촬영 경로가 막히면 "달리기" 구간이 벽 밀기가 된다. 게이트의 `moving` 검사와 `free_distance_cm`로 확인한다.
- **손과 치마:** 촬영 수치 `hand_<side>_cross`는 손의 점이 천 표면의 안과 밖에 동시에 있는 프레임이다(천 반경은 같은 높이·방위의 시뮬 정점 중앙값). 허리에 고정된 넓은 치마는 손을 피하지 못하므로, 의상 프로필의 팔 벌림(`arm_abduction_left/right/run_extra_deg`)으로 손을 바깥에 둔다. 마도사: 18/6°, 달리기 +10°, 0프레임.

## 발 디딤·튐·소품 관통 측정 (2026-11-19, AAA 검증)

- **촬영 수치:** `posture`에 발·발볼 월드 위치(`foot_*_w`, `ball_*_w`), `floor_z`, 주요 뼈의 액터 기준 회전(`rot`)이 남는다. 게이트(`PNCharacterQualityGateV001.motion_summary`)가 구간별로 세 가지를 계산한다.
  - **디딤(plant):** 발볼 수평 속도의 0.5초 창 최솟값. 딛는 발은 걸음마다 0 근처까지 내려가고, 미끄러지는 발은 내려가지 않는다. 중앙값과 최악 창을 본다. 게이트 설정 `max_foot_plant_cm_s`(구간 종류별).
  - **튐(pop):** 뼈별 프레임 간 각속도 변화(°/프레임)의 최댓값. 설정 `max_pop_deg_per_frame`.
  - **소품:** 촬영 계획 `props`. `prop_<m>_cross`(소품 축이 천 표면을 가로지름, 판정용), `_core`(축에서 `core_cm` 안의 천 정점), `_inside`(축소한 경계 상자, 장식과 근처 천까지 세므로 선별용). 설정 `prop_garments`, `prop_metrics`, `max_prop_frames`.
- **걷기에서 다리가 굳는 원인은 아날로그 입력이었다.** 스틱을 조금 기울여 100cm/s로 걸어도 걷기 토글이 꺼져 있으면 달리기 데이터베이스를 찾는다. 달리기 클립을 느리게 재생하니 다리가 거의 멈춰 미끄러졌다(디딤 85–90cm/s).
  - 해결: 프로필 `motion_matching_analog_walk_input`(마도사 0.6). 입력 비율이 이 값보다 작으면 걷기 데이터베이스를 쓴다.
  - 디딤 잠금: 프로필 `foot_lock_while_moving`(이동 중에도 접지 가중치 0.99 이상이면 발을 고정, 250cm/s 이하만). 항상 켜면 달리기 미끄럼이 더 나빠졌다(23/43).
  - 재생 속도: `motion_matching_play_rate`는 (0,0)이면 생성기 값을 그대로 둔다. (1,1)로 덮으면 달리기 디딤이 나빠졌다.
  - 결과(창 최솟값 중앙값): 걷기 9–16cm/s, 달리기 4–9cm/s. 기존 클립은 35–48cm/s였다.
- **선회·반전 미끄러짐은 발볼 고정으로 해결했다**(2026-11-20, 아래 절).
- **시전 튐은 클립 자체에 있다.** 방출 박자에 손·아래팔이 120–150°/프레임 돈다. `source_contact_seconds`가 게임 방출 시각과 같아 시간 압축은 없다. AAAB002 시전 클립(시전 제작 세션 담당)의 문제로 보고한다.

## 디딤 중 미끄러짐: 측정과 발볼 고정 (2026-11-20)

- **0.5초 창 최솟값만 보면 속는다.** 디딤 끝에서 잠깐 서면 점수가 좋게 나온다. 게이트 `stance` 지표는 발볼이 바닥에 있는 프레임(구간 10번째 백분위 높이 + 2cm 안, 앞뒤 프레임 모두)이면서 발볼이 max(100, 몸 속도 × 0.75)cm/s보다 느린 프레임의 수평 속도 p50/p75를 본다. 속도 조건은 선회 때 바닥 근처를 쓸고 지나가는 발(디딤이 아니라 휘두름)을 빼기 위해서다. 설정은 `max_stance_slide_p75_cm_s`(구간 종류별)다.
- 선회 구간(45프레임)은 실행마다 경로가 달라진다. 설정을 비교할 때는 같은 설정을 2회 이상 찍는다.
- **원인을 먼저 가른다.** 촬영 계획 `track: [{component, bones}]`으로 숨긴 모션 매칭 소스의 발볼도 같이 기록할 수 있다.
  - 마도사는 소스 발 자체가 미끄러졌다(달리기 디딤 p50 24, p75 103cm/s).
  - 리타깃이나 Offset Root Bone이 아니라 모션 매칭 출력(포즈 전환·재생 속도 적응)에서 생긴다. 그래서 보이는 몸의 발 고정이 맡는다.
- **발목이 아니라 발볼을 고정한다**(프로필 `foot_lock_pin_ball`). 발목을 고정하면:
  - 발이 발볼을 축으로 구를 때 발볼이 끌린다.
  - 접지 판정이 발목 높이 기준이라 뒤꿈치가 들리면 바로 풀린다.
  - 발볼 고정은 발볼이 3cm 들리거나 `foot_lock_max_drift_cm`(마도사 20)를 벗어날 때까지 유지한다. 12cm는 빠른 선회 중간에 풀려 미끄러진 실행이 있었다.
- **달리기 속도까지 고정한다**(`foot_lock_max_speed` 600). 발목 고정에서 "항상 켜면 달리기 미끄럼이 나빠졌다"던 결과(2026-11-19)는 발목 고정의 문제였다. 발볼 고정에서는 달리기 p75가 105 → 9cm/s로 줄었다.
- 결과(마도사, `m_fl_a` → `m_fl_c`): 디딤 중 p75가 걷기 92 → 6, 선회 272 → 0, 반전 68 → 1cm/s였다. 다리 급회전 수치는 그대로였다.
- 검수: `-PNMageFootLock=<1|0>/<최대 속도>/<ball|ankle>/<이탈 cm>`. 같은 계획을 설정만 바꿔 NullRHI로 찍고 비교한다.


## 구간 콘솔 명령과 성능 측정 (2026-11-21)

- 촬영 계획의 구간에 `"exec": ["명령", ...]`을 넣으면, 그 구간이 시작할 때 한 번 실행된다(`PNMotionCaptureSubsystem`). 실행 기록은 `capture.json`의 notes에 남는다.
- GPU 비용 측정: `assets/capture/perf_idle_world.json`(실제 맵, 대기 10초).
  - 대기 구간에서 `r.GPUCsvStatsEnabled 1`, `csvprofile START`를 실행하고, 다음 구간에서 `csvprofile STOP`을 실행한다.
  - 결과는 `Saved/Profiling/CSV/Profile(*).csv`이고, `GPU/HairStrands*`, `GPU/NiagaraGPUSimulation` 열을 비교한다.
  - 명령줄 `-csvCaptureFrames`는 촬영이 먼저 끝나면 파일이 쓰이지 않는다.
- 고정 시간 오프스크린 실행이라 프레임 시간은 실시간 값이 아니다. 같은 조건에서 구성끼리 비교하는 용도로만 쓴다.
- 소리 확인: `-Audio`를 주면 게임 마스터 믹스를 `frames/audio.wav`로 녹음한다(스피커 무음). exec 기록의 `@audio <초>`로 녹음 시각을 맞춘다. 자세한 검수는 `pn-game-audio/references/unreal-validation.md`.

## 비교 레버(-DPCVars)와 무효 촬영 (2026-12-05)

- A/B 비교용 콘솔 변수는 `ECVF_Default`로 만든다. 실행 인자 `-DPCVars=`는 `ECVF_Cheat` 변수의 값을 바꾸지 않는다. UE 5.9 `ConfigUtilities.cpp` `OnSetCVarFromIniEntry`의 `bAllowCheating`이 false라서, 값은 기본값에 남고 로그에 ensure("marked with ECVF_Cheat") 한 줄만 남는다. 마법사 비행 4차(2026-12-01)는 이 때문에 8개 촬영 중 7개가 레버 없이 찍혀 무효였다.
- 레버를 쓰는 기능은 실제로 적용된 값을 로그 한 줄로 남기고, 검사 도구는 요청한 값과 그 줄을 대조한다(예: `[PNFlight] levers ...`, `scripts/PNFlightCaptureCheckV001.py`의 `levers` 행).
- 실제 맵 촬영은 타이틀 화면을 닫아야 한다(`PNPage hud`). 화면이 비어도 "섬광 0%" 같은 검사는 통과하므로, 기능이 실제로 돌았다는 로그 줄이 없으면 나머지를 판정하지 않는다.
- 촬영 배치가 도는 동안 `Source/`를 고치지 않는다. 남은 촬영이 종료 코드 7로 시작하지 않는다(모듈이 소스보다 오래됨).
