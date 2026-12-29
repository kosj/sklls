# 날개·비행 제작 지침 (ProjectN Swordswoman, 2026-11-21 기준)

여검사 황금 날개(V004 형상), 날개·몸 비행 애니메이션, 날개 소환·해제 연출, 비행 기능·비행 전투를 같은 결과로 다시 만들고 고치는 방법이다. 모든 단계가 코드다. 측정값과 근거는 작업 기록(프로젝트 내부 파일)에 있다. 망토는 [패턴 망토 제작 지침](cape-pattern-pipeline.md)을 따른다. 날개는 망토 결과물을 교차 검사 장애물로 쓰므로, 망토를 바꾸면 날개 작업도 다시 돌린다.

> **2026-12-25부터 여검사 날개는 V005다.** 도구·순서·되돌리기는 V005 기록(프로젝트 내부 파일)과 `Docs/Tools/PNWingsV005/`를 따른다. 이 문서의 V001 공정은 마법사 날개와 되돌리기용 날개에 계속 유효하고, 연출·촬영·함정 항목은 두 날개 모두에 해당한다.

## 1. 구성과 파일

| 역할 | 파일 | 하는 일 |
|---|---|---|
| 날개 제작(Blender) | `Docs/Tools/PNWingsV001Build.py` | 전용 스켈레톤, 깃털 카드 약 128장/쪽(오목한 날개깃·뾰족한 덮깃), 겹침 AO(정점 색 RGB)·날개 폭 위치(정점 색 A), 황금 텍스처, 키 자세 → 루프 4종 + 단발 `Unfold`·`Fold`, 리뷰 렌더·주기 띠, FBX |
| 몸 비행 자세(Blender) | `Docs/Tools/PNSwordswomanFlightAnimV001Build.py` | `PNA_SW_FlyHover`·`FlyForward`(키 포즈), `FlyRest`(왕복 검사용) |
| 가져오기(Unreal 커맨드릿) | `Docs/Tools/PNWingsV001Import.py` | 텍스처·재질 `PNM_SW_WingsV001`(빛 띠 `PNSweep`/`PNSweepGain`, 소멸 `PNDissolve`, 커스텀 HLSL), 날개 스켈레탈 메시(새 스켈레톤)·애니메이션 6종, 몸 비행 클립(이동은 스켈레톤 기준값으로 교체), 왕복 검사 |
| 작업 명세 | `Docs/Tools/PNPartsPipeline/jobs/PNSwordswomanWingsV001.json` | 단계 4개(날개·몸·가져오기·촬영), 합격 기준 10개, `depends_on` 흉갑·망토 |
| 날개 애니메이션 그래프 | `Source/ProjectN/.../M01/PNM01WingAnimInstance.*` | 네이티브 그래프: Folded ↔ (Hover ↔ Forward, 싱크 그룹) ↔ Glide를 `Root`에서 단발 평가기(`Transition`: Unfold/Fold, `TransitionTime` 0–1)와 섞는다. `Deploy`·`ForwardAmount`·`GlideAmount`·`FlapRate`·`TransitionAlpha`, 날갯짓 위상 `FlapPhase` |
| 날개 부착·연출 | `PNM01SwordswomanVisualComponent.cpp` `EnsureFlightWings`/`UpdateFlight` | 몸 드라이버 `spine_05`에 완전체 기준 역변환으로 부착. 소환·해제 상태(0 유지, 1 펼침 단발, 2 접힘 단발, 3 소멸 0.45 s): 빛 띠 뿌리→끝, 금빛 `PNGlow`, 점광원 섬광(`FlightWingLight`, 날개 뿌리 뒤 `FlashLocation` (0, −30, 138), 최대 `FlashLumens` 250 lm), 접은 뒤 뿌리→끝 소멸. 단발 클립이 없으면 V002 펼침 블렌드로 돌아간다. 앞 기울기 8–64°, 선회 기울기, 날갯짓 골반 상하 |
| 몸 비행 블렌드 | `PNM01SwordswomanAnimInstance.*` | `Flight` 블렌드(쇄골부터 팔은 기존 대기 자세), 골반 `FlightBody` 회전·이동. 비행 전투: `FlightLegs`(허벅지 아래 레이어)가 공격 몽타주(`SwordSlot`) 위에 비행 다리 자세를 다시 얹는다. 비행하지 않으면 알파 0 |
| 비행 이동·입력 | `PNM01Character.cpp` `SetFlying`·`TickFlight`, `PNM01DemoPlayerController.cpp` | `MOVE_Flying`. G·패드 X 전환, Space·패드 A(비행 중) 상승, Left Ctrl·LT 하강·착지. 공격·스킬 1–4는 비행 중에도 나간다(자동 전투·이동 대시는 지상 전용, `IsMovingOnGround`) |
| 촬영 | `PNVTCaptureRunV001.py` 프리셋 `flight`·`padflight`, `Docs/Tools/PNFlight/PNFlightProbe.py` | 실제 키 입력 비행, 컷마다 이동 상태·날개·몸 비행 값·루트 모션·몽타주 기록. 비행 전투 정지 컷은 `flycombat` 프리셋 |
| 판정·시트 | `Docs/Tools/PNFlight/PNFlightGateV001.py --presentation <run>`, `Docs/Tools/PNSwordswomanMM/PNSWMMPhaseSheetV001.py` | 이륙·착지 섬광 포화 ≤ 1.5 %, 로그, 텍스처 빌드 경고, 이륙 연속 프레임 시트(첫 프레임 번짐은 사람이 본다) |
| 착지 동작 자동화 | `Source/ProjectN/Private/M01/Tests/PNFlightLandingPIETests.cpp` (`ProjectN.M01.Movement.FlightLandingPIE`·`FlightLandingMagePIE`) | 실제 키(G·Space·Left Ctrl 유지)로 착지: 상한 0 대조군은 구르기를 재현해야 하고, 기본값은 15/30/60 Hz와 착지 위상 10단계에서 구르기·웅크림·미끄러짐(≥ 5 cm)이 없어야 한다. 프레임별 CSV는 `-UserDir` 아래 `Saved/PNFlightLanding/`에 남는다 |
| 연속 프레임 | `Docs/Tools/PNSwordswomanMM/PNSWMMCaptureRunV001.py --flight` / `--flycombat` | 짧은 동작(펼침·접힘·공격)은 정지 컷(HighResShot 중 약 4 fps)으로 놓치므로 연속 프레임으로 본다 |
| 룩뎁 | `Docs/Tools/PNWingsLookdevV002.py` | EEVEE로 언리얼 재질과 같은 계산(텍스처 × 면별 AO × 톤) 렌더, 앞·뒤·근접, 키 자세 지정 |

산출물 위치:
- 원본: `ContentSource/Swordswoman/WingsV001/`, `ContentSource/Swordswoman/FlightV001/`
- 언리얼 애셋: `/Game/Characters/Swordswoman/Equipment/WingsV001/`, `/Game/Characters/Swordswoman/Animations/Flight/`
- 보고서·리뷰: `Saved/PNWingsV001/`

## 2. 실행 순서

PowerShell에서 실행한다. 이 작업 공간을 연 에디터는 닫는다.

```powershell
# 제작(날개·몸) + 가져오기, 마지막에 --repeat-check
python Docs/Tools/PNPartsPipeline/PNPartsPipeline.py Docs/Tools/PNPartsPipeline/jobs/PNSwordswomanWingsV001.json --stages wings,body,import --force --repeat-check
# 게임 비행 촬영(공용 GPU 잠금을 기다림): F<날짜-시각> 폴더
python Docs/Tools/PNPartsPipeline/PNPartsPipeline.py Docs/Tools/PNPartsPipeline/jobs/PNSwordswomanWingsV001.json --stages capture --capture
# 패드 조작 확인
python Docs/Tools/PNVisualTarget/PNVTCaptureRunV001.py F_PADxxx --preset padflight --timeout 1200
# 룩뎁(재질·면별 AO 확인, 선택: 키 자세 down_end / down_start)
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --factory-startup --python Docs/Tools/PNWingsLookdevV002.py -- <worktree> <tag> [down_end]
```

C++를 바꿨으면 먼저 `Build.bat ProjectNEditor Win64 Development -Project=<uproject> -WaitMutex`를 돌린다.

## 3. 매개변수 지도

**날개 형태·외형** (`PNWingsV001Build.py` `PARAMS`)

| 바꾸고 싶은 것 | 매개변수 | 현재 | 근거·주의 |
|---|---|---|---|
| 뿌리 위치 | `root_height_m`, `root_half_spacing_m`, `root_standoff_m` | 1.385 / 0.06 / **0.016** | 뿌리 y는 망토·흉갑 뒷면 최대값(광선 3개) + 1.6 cm다. 망토가 바뀌면 같이 바뀐다. 흉갑 V001 금 어깨판(2026-11-21)이 망토 봉제선을 x ±0.08 m에서 들어 올려, 뿌리 아래 덮깃 하나가 망토와 7쌍 교차했다. 1.2 → 1.6 cm로 해결했다. 뿌리 폭 전체를 기준으로 잡으면 날개가 등에서 3.7 cm 떠 버렸다. 교차 위치는 `bind_clearance.pairs_at`에 남는다. |
| 날개 크기·뼈 | `upper_vec_m`, `fore_vec_m`, `hand_vec_m`, `primary_lengths_m` | 펼친 폭 약 3.6 m | 뼈 이름·계층을 바꾸면 C++ 그래프와 애니메이션도 같이 바꾼다. |
| 날개 끝 벌림 | `primary_angle_deg`, `primary_emarg_from`, `primary_emarg` | [22,90] / **4 / 0.55** (V004, 손가락 6) | 첫째 날개깃 폭이 같으면 날개 끝이 부채 하나로 보였다(V001). |
| 깃털 구분 | `feather_twist_deg`, `jitter`, `layer_gap_m`, `greater_covert_length_m` | 9° / ±2.5°·5%·4° / 3.5 mm / 0.20 m | 같은 방향 카드가 mm 간격이면 판 한 장으로 보였다. |
| 겹침 그림자 | `ao_rays`, `ao_distance_m`, `ao_strength` | 14 / 0.12 / 0.85 | 정점 색 R 등쪽, G 배쪽, B 깃털별 톤. 앞면은 배쪽이다. |
| 색 | `palette_srgb` | 짙은 금 → 밝은 금 | 사용자 지정 황금색. |
| 금속감 | `metallic`, `roughness` | **0.45** / 0.50→0.30 | 0.95·0.75에서는 해가 뒤에 있을 때 그늘 쪽이 회갈색이었다. 평평한 금속 카드는 주변을 거울처럼 비춘다. |
| 아랫면 덮깃·떨림(V004) | `underwing_coverts`, `flutter_amp` | True / 첫째 1·둘째 0.8·덮깃 0.45·작은 0.25 | 앞모습에서 날개깃 뒷면만 보이던 것을 아랫면 덮깃 3줄로 채웠다(위팔 제외). 떨림 진폭은 두 번째 UV `UVFlutter`(x = 깃털 길이 위치 × 종류 진폭, y = 위상)에 들어간다. 재질 WPO와 `PNFlutter`(C++), `pn.Swordswoman.WingFlutter` 배율로 조절한다. |
| 깃털 입체감(V003) | `feather_cup`, `flight_feather_samples` | 0.10 / 7 | 날개깃 가장자리를 아래로 오목하게(덮깃은 0.6배) 굽혀 빛이 가장자리에서 떨어진다. 대신 바인드 최소 간격이 19 → 5.5 mm로 줄었다(교차 0 유지). |
| 소환·해제 길이 | `unfold_seconds`, `fold_seconds` | 0.9 / 0.7 s | C++ 연출은 클립 길이를 그대로 쓴다. 바꾸면 가져오기만 다시 돌린다. |

**날갯짓** (`POSES`, `ANIMS`, `LAG`)
- `POSES`: 왼쪽 날개 기준 월드 축 회전(도). 오른쪽은 (x, −y, −z)로 대칭이다. +y는 날개를 아래로 접는다.
- `ANIMS`: Hover 1.2 s(내려치기 55%), Forward 0.9 s, Glide 2.4 s, Folded 정지.
- 단발(`ONESHOT`): `Unfold` 접힘 → 들어 올림 → 넘겨 펼침(V자) → 첫 내려치기 → Hover 첫 키, `Fold` Hover 내려치기 중간 → 위·뒤로 쓸기 → 접힘. 단발은 순환하지 않는 Catmull-Rom이고, 시차는 끝에서 0이 되도록 `LAG*2*(1-t)`로 준다.
- 매 프레임을 키 자세 사이 순환 Catmull-Rom에서 뽑는다. `LAG`(주기의 3–13%)만큼 손·첫째 날개깃이 늦게 따라온다.
- 관절 근처 깃털은 `blend_into`로 이웃 뼈 가중치를 섞는다.
- 한 관절에 큰 꺾임(예: 팔뚝 −62°·손 +58°)을 몰지 않는다. 계단처럼 꺾여 보였다.

**몸 비행 자세** (`PNSwordswomanFlightAnimV001Build.py`)
- 키 포즈 2종이다. 앞 기울기·선회 기울기·골반 상하는 C++(`UpdateFlight`)가 골반에 준다.
- Blender 리그는 완전체 비율(골반 97.2 cm)이라, 가져오기에서 이동 키를 스켈레톤 기준(87.1 cm)으로 바꾼다.

**비행 조작감** (C++)
- `PNM01Character.cpp` `namespace PNM01Flight`: 최고 속도 900, 제동 1400, 이륙 520 cm/s, 회전 320°/s, 착지 판정 30 cm, 착지 하강 속도 상한 300 cm/s(`pn.Flight.TouchDownSpeed`, 0 이하 = 상한 없음, A/B 비교용).
  - 상한은 ALS 착지 구르기 기준(`Rolling.RollingOnLandSpeedThreshold` 700 cm/s)보다 낮아야 한다. 900 cm/s로 내려앉으면 ALS 구르기가 시작돼 캡슐이 웅크림 높이(반높이 56)로 줄고 루트 모션으로 약 3.5 m 미끄러졌다(2026-12-05, 두 캐릭터 모두).
  - ALS는 액터 틱 앞부분에서 저장한 `LocomotionState.Velocity`로 구르기를 판정하고, 이동 컴포넌트는 액터보다 먼저 틱한다. 그래서 실제 속도와 이 저장값을 함께 제한한다. 실제 속도만 제한한 빌드에서는 착지 판정 바로 다음 틱에 내려앉는 경우(30 Hz 위상 10단계 중 4회)가 여전히 굴렀다.
- `UpdateFlight`: 펼침·접힘 속도, 앞 기울기 범위, 선회 기울기 비율, 활공 판정(평면 속도 > 350, 하강 > 60 cm/s).

**소환·해제 연출** (C++ `UpdateFlight`, 재질)
- 정점 색 A = 날개 폭 위치(뿌리 0 → 끝 1). 재질 빛 띠는 `exp(-((A-PNSweep)/0.10)^2)`, 소멸은 `(1-A)*0.8 + 톤*0.2` 키가 `PNDissolve*1.05`보다 작은 부분을 마스크로 지우고 경계에 빛 테두리를 준다.
- 펼침: 빛 띠가 클립 70% 동안 −0.1 → 1.2로 지나간다. 섬광은 클립 55%까지 사인 곡선. 끝 15%에서 루프로 넘어간다.
- 접힘: 클립 시작 18% 동안 단발로 넘어가고, 끝나면 0.45 s 소멸 후 숨긴다.

## 4. 합격 기준 (작업 명세 `checks`)

- **날개 빌드**
  - 바인드 교차 0: 몸·흉갑 2종·망토·견갑·브로치. 장애물별 값은 `bind_clearance.per_obstacle`에 있다.
  - 삼각형 ≤ 30,000.
  - `ao.dorsal_mean` 0.3–0.9: AO가 구워졌고 전체가 검게 뭉개지지 않았다.
- **가져오기**
  - `FlyRest` 왕복 이동 ≤ 0.01 cm, 회전 ≤ 1°.
  - 공용 몸 스켈레톤 미변경.
  - 재질 슬롯 1, `used_with_skeletal_mesh`.
- **촬영**: 게임 로그 `[PNFlight] start ground=1`, `wings ... hover=1 forward=1`, `stop`. 이미지 14장 이상.
- **V003/V004 항목** (2026-11-21): 아랫면 덮깃 64, 손가락 6/날개, UV 2세트(제작·가져오기), 떨림 진폭 1.0, 애니메이션 6, 단발 길이 ≥ 0.5 s, 재질 매개변수 6개, WPO 노드.
- **게임 판정**: `PNFlightGateV001.py --presentation`(V004 불합격, V007·V008 합격으로 기준 확인).

## 5. 고칠 때의 순서

1. 지적된 장면을 같은 카메라로 재현한다.
   - 비행은 `flight` 프리셋으로 찍는다. 뒤·앞 모두 나온다.
   - 날갯짓 움직임은 Blender 주기 띠(`PNWingsV001_Cycle_Hover/Forward.png`)로 본다. 게임 캡처는 정지 컷이라 움직임이 잘 보이지 않는다.
2. 원인을 나눈다.
   - **색·재질**: 룩뎁과 게임을 비교한다. 룩뎁이 맞고 게임만 다르면 조명·금속성 문제다.
   - **형태**: 리뷰 렌더로 본다.
   - **움직임**: 주기 띠로 본다.
3. 바꾸기 전에 합격 기준을 정한다. 같은 증상에 두 번 실패하면 되돌리고 다시 조사한다.
4. 망토·브로치를 바꾸면 날개 작업을 다시 돌려 교차 0을 확인한다(`extra_obstacle_fbx`).

## 6. 다시 겪지 않아도 되는 함정

- 들여온 FBX의 뼈대가 'root' 이름을 차지하면 날개 뼈대가 'root.001'이 된다. 빌더가 이름을 바꾸고 확인한다.
- 실패한 가져오기가 스켈레톤을 먼저 지우면 애니메이션이 고아가 된다. 애니메이션 → 메시 → 스켈레톤 순으로 지운다. `delete_asset` 예외 뒤에는 파일이 남았을 때만 지운다.
- 활성 액션이 남아 있으면 리뷰 렌더가 바인드 자세가 아니다. 저장된 .blend에는 사용자가 없는 액션이 남지 않으므로, 룩뎁은 키 자세를 직접 적용한다.
- 정점 색 FBX 내보내기는 `colors_type='LINEAR'`로 하고, 가져오기는 `vertex_color_import_option=REPLACE`로 한다.
- 비행 중 ALS는 회전하지 않는다. 평면 속도 방향 회전은 `TickFlight`가 한다.
- Python에서 `unreal.CustomInput(input_name=...)`은 인자를 받지 않는다. 만든 뒤 `set_editor_property('input_name', ...)`로 넣는다.
- 비행 중 공격 몽타주는 전신이라 다리가 서 있는 자세로 돌아갔다. 비행 다리 레이어(`FlightLegs`)를 몽타주 뒤에 얹는다. 같은 노드를 두 부모에 연결하지 말고 같은 싱크 그룹의 복제 플레이어를 둔다.
- 스킬 3은 MP 100이다. 다른 스킬 뒤에 쏘면 MP가 모자라 나가지 않는다. 촬영 순서는 스킬 3을 먼저 둔다.
- 촬영 태그는 매번 새로 쓴다. 이미 있는 태그는 조용히 실패한다.
- 숨겨 둔 스켈레탈 메시(`OnlyTickPoseWhenRendered`)를 보이게 하는 프레임에는 `TickAnimation(0)` → `RefreshBoneTransforms()` → `ClearMotionVector()`로 그 프레임 자세를 먼저 만든다. 하지 않으면 첫 프레임에 바인드 자세가 모션 블러로 번진다.
- 날개 텍스처를 다시 가져온 뒤 첫 에디터 `-game` 실행에서는 첫 비행 때 텍스처를 빌드한다(`LogTexture: Building texture`, DDC 미스). 약 2.5 s 동안 회색으로 보이는 것은 재질 오류가 아니다. 판정은 두 번째 실행으로 한다.
- 날개 컴포넌트 공간은 몸 메시 공간이다(원점 발밑, 등 = −Y, 날개 뿌리 z 약 138 cm). 날개에 붙이는 부속(조명 등)의 위치는 이 공간 기준으로 잡는다. 섬광을 (0, 25, 10), 즉 발 앞에 두었다가 바닥이 하얗게 날아갔다.
- 연출 조명 밝기는 장면 기준으로 정한다. 이 프로젝트 캐릭터 보조광은 0.5–5 lm이다. 등 뒤 섬광은 250 lm이 적당했다(V007). 마법사는 같은 값에서 하얗게 날아간 화소가 22%였고 25 lm·`PNGlowGain` 2에서 통과했다(2026-12-01).
- 한 실행에서 날개를 **처음** 그리는 프레임은 깃털 없는 회색 팔로 나온다. 같은 실행의 두 번째 소환은 첫 프레임부터 정상이다(마법사 r_fs9_twice, 2026-12-02). 숨긴 채 미리 만들어 두는 것만으로는 고쳐지지 않았다. LOD는 1개이고 Unfold 클립의 뼈 크기는 모두 1임을 측정해서 둘 다 원인에서 뺐다. 대책은 날개를 만든 직후 `PNDissolve` 1(불투명 마스크 0)로 **화면에 보이는 3프레임** 그린 뒤 숨기는 것이다. 마법사의 `pn.Mage.WingWarmupFrames`가 이 프레임 수이고, 0으로 끄면 회색 프레임이 다시 나온다(r_fs9e_nowarm). 준비를 화면에 계속 걸어 두어도 날개·그림자·빛은 보이지 않았다(r_fw9e_hold). 판정은 `PNFlightCaptureCheckV001.py`가 만드는 `takeoff_frames.jpg`를 보고 한다. 검사(Swordswoman)도 같은 증상이 재현되어(f16, 2026-12-05) 같은 워밍업을 넣었다: `pn.Swordswoman.WingWarmupFrames`(기본 3). 검사는 원래 날개를 이륙 순간에 만들어서, 미리 만들도록 바꾼 뒤 워밍업을 붙였다. 검사 검수 맵은 `L_PN_CombatLab`이고 계획은 `flight_*_lab.json`이다(실험실 HUD가 판정 영역을 가려 `ShowHUD`로 끈다). 기록: `Docs/VisualTarget/PNSwordswomanFlightV001.md` 2026-12-05.
- 텍스처를 다시 가져온 뒤의 "첫 비행 약 2.5 s 회색"(`LogTexture: Building texture`)과 위의 "첫 프레임 1장 회색"은 다른 증상이다. 로그에 텍스처 빌드 줄이 있는지로 가른다.
- 밤 노출에서는 낮과 같은 발광이 날개를 하얗게 태운다. 마법사의 경우 ProjectN_Main 23:00에서 섬광 조명을 꺼도 14%였다. 섬광·발광에 밤 배율을 두고 맵의 낮밤 시계로 섞는다(마법사 `flash_night_scale` 0.04, `glow_night_scale` 0.06). 시계가 없는 검수 맵은 낮 값을 쓴다. 빛 연출은 검수 맵, 실제 맵 낮, 실제 맵 밤을 모두 잰다.
- 비행 기류로 머리를 뒤로 넘길 때 수직 성분까지 그대로 주면 하강 때 머리가 위로 부푼다. 수직은 줄인다(마법사 `hair_air_vertical` 0.25에서 수평 비행 모습은 그대로였다).
- 촬영 배치가 도는 동안 `Source/`를 고치면 남은 촬영이 종료 코드 7로 시작조차 하지 않는다(모듈이 소스보다 오래됨). 고칠 것은 배치가 끝난 뒤에 고친다.
- 비행에서 Ctrl로 내려와 착지한 뒤 캐릭터가 3.5 m 밀린 원인은 누르고 있던 키가 아니라 ALS 착지 구르기였다. 최고 속도 900 cm/s로 닿으면 `Rolling.RollingOnLandSpeedThreshold` 700을 넘어 구르고, 캡슐이 웅크린 높이(z 58)로 352 cm 이동한다. 착지 속도를 `pn.Flight.TouchDownSpeed` 300으로 줄인다. ALS는 속도를 `TickFlight` 전에 캐시하므로 현재 속도만 줄이면 다음 틱 착지 10번 중 4번은 여전히 굴렀다. 캐시된 `LocomotionState.Velocity`도 같이 줄인다. 회귀 검사는 `ProjectN.M01.Movement.FlightLanding*PIE`(실제 키 입력, 15/30/60 Hz, 레버 0이면 구르기 재현)이다. 커밋 00d5dd41(2026-12-05).

### V005에서 추가된 함정 (2026-12-25)

- 시퀀스 플레이어의 동기화를 끌 때는 `SetGroupMethod(DoNotSync)`와 함께 `SetGroupName(NAME_None)`을 부른다. 그룹 이름이 남으면 재생되는 첫 프레임(이륙 순간)에 엔진 검사(`AnimSyncScope.cpp`)로 게임이 죽는다.
- UE 5.9는 렌더러 없이 재질을 컴파일하지 않는다. 재질을 만드는 커맨드릿은 `-nullrhi` 대신 `-AllowCommandletRendering`으로 돌리고 GPU 잠금을 잡는다.
- 게임이 죽어도 첫 프레임이 남으면 공용 촬영 스크립트는 0으로 끝난다. 계획한 프레임 수와 로그의 `Assertion failed`를 비교해 판정한다(`PNWingsCapture.ps1`).
- 다른 작업 폴더가 C++ 빌드 중이면 게임·커맨드릿이 시작 단계(`Launching UnrealBuildTool`)에서 빌드가 끝날 때까지 멈춘다. 고장이 아니다.
- 깃털 색은 눈대중 전에 텍스처의 선형 평균값을 계산한다. 파란 성분이 0에 가까우면 강한 햇빛에서 금색이 아니라 형광 주황이 된다. 채도를 너무 낮추면 베이지가 된다.
- 날개가 하얗게 탈 때는 날갯짓 박자별로 탄 비율을 잰다. 특정 순간에만 몰리면 색이 아니라 금속 반사다. 넓은 깃 면이 거울처럼 해를 되비추므로 밝기(0.52~0.9)를 바꿔도 줄지 않는다. 금속성 0.6 → 0.45, 거칠기 1.0 → 1.6배로 최대 12%가 0.3% 이하가 됐다.
- 색은 시험 맵과 실제 맵에서 함께 고른다. 같은 재질이 `L_PN_CombatLab`에서는 크림색에 가깝고 `ProjectN_Main` 낮에는 짙은 금색이다. 한쪽만 보고 맞추면 다른 쪽이 틀어진다.
- 긴 순항은 따로 찍는다. 날갯짓 사이의 짧은 활공은 전진을 4초 넘게 해야 나온다. 박자를 건너뛰면 날개는 활공에 가려져도 같은 박자를 따르는 몸이 튄다.
- 소리 PIE 시험은 `-nosound`로 돌리면 "Native audio device" 없음으로 실패한다. `PNSwordSfxRunPIEV001.ps1`로 돌린다.
- 재질 후보는 한 번 비행에서 `pn.Swordswoman.WingMaterial 이름=값`으로 바꿔 가며 비교한다. 후보 하나를 날갯짓 한 주기(1.1 s)로 잡으면 모든 후보가 같은 위상에서 찍힌다.
- 등의 어깨 깃을 등 뼈에만 묶으면 날개가 움직일 때 따로 붙은 조각으로 보인다. 등에서 위팔로 가중치를 부채처럼 넘긴다. 그래도 날개를 다 내릴 때 망토가 비치면 가중치가 아니라 동작이 원인이다. 위팔이 등 표면보다 앞으로 가지 않게 견갑골을 뒤로 민다(`shoulder_contact`). 게임 망토는 천 시뮬레이션이라 정지 형태보다 3 cm쯤 더 여유를 둔다.

## 7. 다른 캐릭터로 옮길 때

- 몸·장애물 경로, 뿌리 높이·간격, 부착 뼈(`spine_05`)와 완전체 기준 메시 경로(`PNSwordswomanFlight` 네임스페이스)를 바꾼다.
- 날개 메시가 공용 몸 스켈레톤을 쓰지 않으므로 새 캐릭터에도 전용 스켈레톤을 쓴다.
- 몸 비행 클립은 캐릭터 스켈레톤 기준으로 다시 만든다. 리그 비율 차이를 확인하고, 왕복 검사(`FlyRest`)를 남긴다.
- 마법사(CHR_002, 2026-11-27~12-02)는 C++에 값을 박지 않고 프로필 `flight` 블록(`PNBuildCharacterProfileV001.py`)으로 옮겼다. 검사의 황금 날개·몸 비행 클립을 그대로 쓰고, 망토·긴 머리 때문에 날개를 7 cm 뒤로 뺐다. 명세와 증거는 `Docs/Characters/CHR_002_ElementalMage/AAA/PNMageFlightV001.brief.json`이다. 촬영 계획은 `pn-character-animation/assets/capture/flight_*.json`이다. 실제 맵 계획은 `PNPage hud`로 타이틀을 닫고, 밤 계획은 `pa.SetTimeOfDay 2300`을 쓴다.

### V005 날개를 옮기는 순서 (2026-12-25)

공용 프로필 `flight` 블록(`FPNCharacterFlight`)에는 아직 V001 클립 자리만 있다. V005를 쓰려면 아래를 더한다. 비어 있으면 지금처럼 V001로 도는 선택 항목으로 넣어 마법사가 바뀌지 않게 한다.

1. **애셋**: 메시·클립은 `/Game/Characters/Swordswoman/Equipment/WingsV005/`를 그대로 참조할 수 있다. 전용 스켈레톤이라 몸 스켈레톤과 무관하다.
2. **재생 클래스**: `UPNWingFlightAnimInstance`를 쓰고 `Climb`·`Brake` 클립 두 칸을 추가한다. 이 클래스는 스스로 위상을 돌리지 않는다. 매 프레임 `AdvanceStroke(Dt, 순항 여부)`를 부르지 않으면 날개가 멈춰 있다.
3. **입력**: 상승·제동·회전·상하 가속은 `UPNM01SwordswomanVisualComponent::UpdateFlight`의 `BirdWings` 구간을 옮긴다. 몸 흔들림(`FlightBobCm`)과 가슴 기울기도 같은 위상에서 나온다.
4. **몸 동작**: 날갯짓 한 번이 몸 루프 한 바퀴다. 그 캐릭터의 몸으로 `PNWingObstacleDump.py`와 `PNSwordswomanFlightAnimV005Build.py`를 다시 돌려 호버·전진 루프를 만들고, 비행 재생기의 위치를 날개 위상으로 준다(`FlightStrokePhase`와 같은 방식).
5. **부착**: 어깨 깃과 `shoulder_contact`는 여검사의 등과 망토 표면(`Saved/PNWingsV005/Fit/`)에 맞춰져 있다. 등 폭이 다르면 먼저 `WingOffsetCm`과 크기로 맞춰 보고, 어깨 깃이 뜨거나 파묻히면 그 캐릭터의 표면으로 메시와 클립을 다시 굽는다(`PNWingsV005Build.py` → `PNWingsV005Anim.py`). 등에 큰 무기를 메는 캐릭터는 무기도 장애물로 넣고, 비행 중 무기 자리를 먼저 정한다.
6. **색**: 재질 `PNM_SW_WingsV005`의 인스턴스로 바꾼다. 원본 재질의 기본값은 여검사 것이라 고치지 않는다.
7. **확인**: `PNWingsBatch.ps1`은 여러 촬영·시험을 그래픽카드 차례 한 번에 묶는다. 단계마다 따로 잠금을 잡으면 매번 다시 기다린다.

제작 원본(.blend·FBX)은 `ContentSource/`에 있어 Git에 올라가지 않는다. 다른 작업 폴더에서는 위 도구로 다시 만들거나 원본이 있는 작업 폴더에서 복사한다.

## 8. 레퍼런스

- 해부·날갯짓·제작 기법·망토 비행 조사 원문(URL, 확인 수준 표시): [wings-cape-flight-references.md](wings-cape-flight-references.md).
- 다음 개선 후보(미적용): 올림 동작 때 첫째날개깃 회전·벌어짐(슬롯), 착지 때 작은날개깃·덮깃 들림, 순항 날갯짓 1–2 Hz 확인.
