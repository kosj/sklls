# 패턴 망토 제작 지침 (ProjectN Swordswoman, 2026-11-20 기준)

여검사 기본 망토(V001 패턴 망토, 어깨를 감싸는 윗부분, 해 브로치)를 같은 결과로 다시 만들고 고치는 방법이다. 모든 단계가 코드다. 이 문서는 무엇을 어디서 바꾸고 무엇으로 합격을 판단하는지 정리한다. 측정값과 근거는 작업 기록(프로젝트 내부 파일)에 있다.

## 1. 구성과 파일

| 역할 | 파일 | 하는 일 |
|---|---|---|
| 제작(Blender) | `Docs/Tools/PNCapePanelV001Build.py` | 패턴 2장, 3D 드레이프, 시뮬레이션·렌더 메시, 브로치 2개, 텍스처, 교차 검사, FBX·리뷰 렌더 |
| 가져오기(Unreal 커맨드릿) | `Docs/Tools/PNCapePanelV001Import.py` | 텍스처·재질 2종, 스켈레탈 메시 3개, Dataflow 그래프·Chaos Cloth 애셋 생성, 고정점·가중치 맵 |
| 작업 명세 | `Docs/Tools/PNPartsPipeline/jobs/PNSwordswomanCapePanelV001.json` | 단계, 합격 기준 28개, 재현성 비교 항목 |
| 런타임 | `Source/ProjectN/Private/M01/PNM01SwordswomanVisualComponent.cpp` | `pn.Swordswoman.CapePanelV001`(기본 1) → `PNCape03` 컴포넌트에 망토 지정, `UpdateCapeBrooches`로 브로치 표시 |
| 촬영 프리셋 | `Docs/Tools/PNVisualTarget/PNVTCaptureRunV001.py` | `cape`(기존/새 근접·전신), `caperun`(뒤 추적 카메라 달리기 + 입자 탐침), `capecombat`(평타·3연타·스킬 1–4·비행, 동작마다 연속 탐침 + 정점 정지 컷), `capedefault`(스위치 없이 기본 장착) |
| 다리 충돌체 | `Docs/Tools/PNCapePanelV001Collision.py` (가져오기에서 호출) | 공용 충돌체 복사본의 종아리·발·발가락 모양을 장착 갑옷에 맞춤, 쉬는 형상 접촉 검사, 갑옷 정점(뼈 공간) 기록 |
| 탐침·분석 | `Docs/Tools/PNCapePanelV001Probe.py`, `Docs/Tools/PNCapeSelfIntersectV001.py`, `Docs/Tools/PNCapeLegClearanceV001.py` | 실행 중 천 입자·애셋 삼각형·다리 뼈 기록, 자기 교차 쌍 수, 갑옷이 천을 뚫은 입자 수 |
| 비교 시트 | `Docs/Tools/PNVisualTarget/PNVTCompareSheetV001.py` | 같은 실행의 기존/새 쌍, 또는 여러 실행의 같은 컷을 나란히 |
| 움직임 비교 | `Docs/Tools/PNSwordswomanMM/PNSWMMCaptureRunV001.py --cape` / `--capecombat` | 달리기·전투 연속 프레임(기존/새). `--capecombat`은 뒤 카메라로 평타·3연타·스킬 1–4. 단계별 시트는 `PNSWMMContactSheetV001.py <run> --clip CapeCombat --labels CapeOld,CapeNew` |

산출물 위치:
- 원본: `ContentSource/Swordswoman/CapePanelV001/`
- 언리얼 애셋: `/Game/Characters/Swordswoman/Equipment/Cape/PanelV001/`(`/Game/Characters/Swordswoman`은 항상 쿡 대상)
- 보고서: `Saved/PNCapePanelV001/`

## 2. 실행 순서

PowerShell에서 실행한다. Git Bash는 `/Game` 경로를 바꿔 커맨드릿이 실패한다.

```powershell
# 1) 제작 + 가져오기 (GPU 불필요). 바꾼 뒤에는 --force, 마지막에는 --repeat-check
python Docs/Tools/PNPartsPipeline/PNPartsPipeline.py Docs/Tools/PNPartsPipeline/jobs/PNSwordswomanCapePanelV001.json --stages build,import --force
# 2) 게임 화면: 정지 비교 / 뒤에서 달리기 (공용 GPU 잠금을 기다린다)
python Docs/Tools/PNVisualTarget/PNVTCaptureRunV001.py P0xx --preset cape --timeout 1500
python Docs/Tools/PNVisualTarget/PNVTCaptureRunV001.py P0xx --preset caperun --timeout 1500
# 3) 달릴 때 자기 교차 수 (Blender) / 갑옷이 천을 뚫은 탐침 수 (numpy가 있는 Blender 내장 파이썬)
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --factory-startup --python Docs/Tools/PNCapeSelfIntersectV001.py -- <run dir>
& "C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe" Docs/Tools/PNCapeLegClearanceV001.py P0xx
# 4) 비교 시트
python Docs/Tools/PNVisualTarget/PNVTCompareSheetV001.py --run <run dir> --views Day_BackClose,Day_BackThreeQuarterClose --tags Old,New --out <run dir>/Compare.jpg
```

주의할 점:
- 언리얼 에디터가 이 작업 공간을 열고 있으면 가져오기·촬영 전에 닫는다. 열린 에디터가 애셋을 잡고 있고, GPU가 12 GB 하나뿐이다.
- C++를 바꿨으면 `Build.bat ProjectNEditor Win64 Development -Project=<uproject> -WaitMutex`를 먼저 돌린다.
- 같은 실행 이름(P0xx)은 다시 쓸 수 없다. 실패한 빈 폴더는 지운 뒤 다시 실행한다.

## 3. 매개변수 지도 (`PNCapePanelV001Build.py`의 `PARAMS`)

| 바꾸고 싶은 것 | 매개변수 | 현재 | 근거·주의 |
|---|---|---|---|
| 전체 폭 | `yoke_half_width_m`, `hem_half_width_m`, `drape_hem_half_span_m` | 0.26 / 0.52 / 0.44 | 게임에서 풀린 천은 고정된 윗부분 폭으로 모인다(P012). 폭은 윗부분이 정한다. |
| 길이·트임 | `seam_m`, `slit_top_m`, `hem_m` | 1.372 / 1.000 / 0.372 | 봉제선 높이는 임포터의 고정점 규칙(`SEAM_CM`)과 같아야 한다. |
| 주름 | `pleats`, `pleat_depth_m`, `pleat_top_ratio` | 7 / 0.07 / 0.45 | 주름 사이가 2.8 cm 격자보다 좁으면 시뮬레이션에서 평평해진다(P008). |
| 윗부분 감싸기 | `yoke_wrap_deg`, `yoke_wrap_x_m`, `yoke_pivot_y_m`, `yoke_gap_m` | [56,128,6] / [0.03,0.15,0.17,0.245] / 0.01 / 0.014 | 목 뒤·어깨·견갑 뒤 각도. 전환 구간이 좁으면 목 뒤가 네모나게 파인다(P015 → P015b). |
| 머리 회피 | `yoke_head_cut_m` | 1.56 | 위에서 쏜 광선이 턱에 맞아 열이 머리 위로 솟았다. 투영에서만 머리를 뺀다. |
| 브로치 | `brooch_x_m`, `brooch_wrap_deg`, `brooch_radius_m` | 0.165 / 68 / 0.036 | x 0.13은 투구 뒷목 가리개에 가렸다(P017). 금색 (0.80,0.55,0.20), 부조 2–3 mm(P019). |
| 시뮬레이션 밀도 | `sim_spacing_m` | **0.035** | 2 cm에서 주름이 달릴 때 자기 자신을 통과해 안감이 보였다(P021, 507쌍 → P024, 31쌍). 렌더 1.2 cm가 주름을 유지한다. |
| 트임 벌림 | `slit_rest_gap_m` | 0.0 | 1.6 cm + 두께 0.6 cm는 더 나빴다(P023). 쉬는 형상 자기 간격은 `sim_rest_self_gap`에 보고된다. |
| 무늬 | `noise_seed`, 텍스처 블록 | 7 | 패널 A라인 밖 아틀라스 오른쪽 위가 윗부분 영역이다. |
| 엉덩이 띄움 | `hip_gap_m`, `hip_gap_top_m`, `hip_gap_blend_m` | 0.02 / 1.05 / 0.12 | 허리띠 아래부터 망토를 2 cm 더 뒤에 건다(사용자 선택 "망토 엉덩이 띄우기", 2026-11-20). 허벅지 충돌체가 허리 술 끝까지 커질 공간을 만든다. 옆에서 본 차이는 작다(`Saved/PNCapePanelV001/PNCapeHipGap_BeforeAfter.jpg`). |

가져오기 쪽(`PNCapePanelV001Import.py`):
- 복사한 그래프에 엔진 설정 노드 4개를 넣는다: `PNStretch` 3D 길이, `PNBending` 3D 각도, `PNTethers` 측지, `PNSolver` 반복 3. 없으면 밑단이 16 cm 처지고 폭이 모인다(P013).
- 자기 충돌은 기존 망토 값(0.25 cm·0.5)을 그대로 쓴다. 두께만 올리는 수정은 두 번 실패했다(P022·P023).
- 다리 충돌체(2026-11-20, `Docs/Tools/PNCapePanelV001Collision.py`):
  - 공용 `PNPHYS_SacredCapeCollision`을 `PanelV001/PNPHYS_CapePanelV001Collision`으로 복사한다.
  - 종아리 캡슐·발 상자·발가락 상자를 장착 정강이 갑옷 + V001 신발에 맞춘다(갑옷 반지름 p97 + 0.5 cm − 천 충돌 두께 1.5 cm).
  - 허벅지 캡슐은 허리 갑옷 술(`PNWaist_Refined`의 허벅지 가중 정점)의 p99를 목표로 한다.
    - 반지름은 쉬는 망토와 충돌 두께 + 0.5 cm가 남도록 깎는다(`rest_positions`, 가져오기의 첫 평가 위치).
    - 결과 19.5 cm. p90 16.8 cm(P029)에서는 술 끝이 남았다.
    - 망토를 허리에 더 가깝게 바꾸면 허벅지 캡슐이 자동으로 작아진다. 검사 `rest_contacts.v001.thigh_*.min_distance_cm ≥ 1.95`.
  - 골반은 이미 갑옷 크기이고 쉬는 망토가 닿아 있으므로 키우지 않는다.
  - 맨다리 크기였을 때는 뒤로 찬 다리의 갑옷이 밑단 위로 보였다(P024·P027 → P028).
  - 정강이 갑옷이나 신발을 바꾸면 가져오기를 다시 돌린다. 신발 작업(`PNSwordswomanShoesV001`)이 `depends_on`에 있다.
  - 공용 애셋은 기존 망토가 쓰므로 바꾸지 않는다.
  - 천 충돌 두께·CCD는 `PNDefaults`의 `ChaosClothConfig_0`에 있다. 파이썬 래퍼가 없어 `unreal.ToolsetLibrary.get_object_properties`로 읽는다.
- 망토 천 비용(2026-12-20): 캐릭터 하나일 때 프레임 시간에 영향이 없어 반복 상한 10·CCD 켜짐을 유지한다. 근거와 측정 도구는 망토 기록(프로젝트 내부 파일)의 같은 날짜 절에 있다.

## 4. 합격 기준과 뜻 (작업 명세 `checks`)

- **빌드**
  - 면 방향: `winding_inconsistent_edges == 0`, `area_weighted_outward > 0.3`. 안쪽을 향한 패널은 뒤에서 사라진다.
  - 교차: 시뮬레이션·렌더 0쌍. 몸·얼굴·허리 갑옷·견갑·흉갑 2종과 겹치지 않아야 한다.
  - 윗부분: `yoke.front_reach_y_m < −0.03`(어깨를 넘음), `yoke.top_max_z_m < 1.56`(머리 아래).
  - 브로치: 장애물 0, 망토 0, 닫힌 입체.
  - `sim.vertices ≤ 1500`: 촘촘한 시뮬레이션의 안감 노출 재발을 막는다.
- **가져오기**
  - 패턴 2개, 고정점 > 0, 가중치 맵 수 = 정점 수.
  - 재질 사용 플래그. 빠지면 게임에서 체커 재질이 나온다.
  - 천 애셋 재질 슬롯 1. 빈 슬롯이면 텍스처가 사라진다.
  - 엔진 설정 노드 값.
  - 천 애셋 충돌체 = `PNPHYS_CapePanelV001Collision`, `leg_collision.rest_contacts_added ≤ 0`(커진 다리 모양이 쉬는 천을 밀지 않음).
- **촬영**: 게임 로그 `cape=V001-pattern ... swapped=1`, `brooches=... visible=1`.
  - `caperun`의 연속 탐침 16회로 `PNCapeLegClearanceV001.py` 집계: P028 0/24.
  - 자기 교차는 실행마다 편차가 크다(같은 망토가 31·151쌍). 비교는 표본 32개(스틸 6 + 연속 16 + 정지·대기)로 한다.
  - 전투 동작은 순간 교차가 더 크다(P031: 새 망토 최대 468, 기존 799). 숫자만으로 판정하지 않는다. 같은 동작의 연속 프레임(M001)에서 안감이 겉면을 뚫고 보이는지 눈으로 확인한다.
  - 양면 망토가 들리거나 가장자리가 뒤집혀 안쪽이 보이는 것은 정상이다.

## 5. 고칠 때의 순서

1. 사용자 지적을 **같은 카메라의 게임 화면**으로 재현한다.
   - 정지는 `cape`, 달리기는 `caperun`(사용자가 "뒤에서 찍어야 보인다"고 했다)로 찍는다.
   - 재현하지 못하면 "재현 안 됨"으로 보고한다.
2. 수치로 원인을 좁힌다(보고서·탐침·자기 교차 집계·쉬는 형상 간격). 추측으로 바꾸지 않는다.
3. 합격 기준을 **먼저** 정하고 변수 하나만 바꾼다. 예: P024는 "교차 ≤ 100쌍, 안감 노출 없음, 정지 폭·주름 유지".
4. 같은 증상에 두 번 실패하면 되돌린다. 빌드 `content_hashes`·임포트 `readback_topology_hash`가 기준본과 같은지 확인하고, 원인을 다시 조사한다.
5. 통과하면 작업 명세에 재발 방지 검사를 추가하고 `--repeat-check`로 재현을 확인한다. 기록 문서에 실행 번호와 비교 시트를 남긴다.

## 5-1. 비행 중 망토 (2026-11-21)

- **원리**
  - Chaos Cloth는 망토가 붙은 기준 뼈(여기서는 골반) 공간에서 시뮬레이션한다. 그래서 일정한 속도로 날면 공기 저항에 상대 바람이 들어오지 않는다.
  - 그 결과 몸이 수평이면 망토가 판처럼 등에 붙거나 땅 쪽으로 커튼처럼 처지고, 안감이 옆으로 드러난다.
- **런타임 조정**: 클로스 상호작용 API(`UChaosClothComponent::GetClothOutfitInteractor`)로 비행 중에만 값을 바꾼다. 애셋은 그대로 둔다.
  - `WindVelocity` = −속도 × `pn.Swordswoman.CapeFlightWind`(1.0) / 100. 단위는 m/s이고, Chaos가 100을 곱한다. 월드 공간이다.
  - `GravityScale`: `CapeFlightGravity` 0.5
  - `DampingCoefficient`: `CapeFlightDamping` 0.12
- **새 속성을 쓰기 전**: `Docs/Tools/PNFlight/PNCapeInteractorDump.py`로 애셋이 실제로 가진 속성 이름과 값을 덤프한다. 문서의 속성명은 버전마다 다르다.
- **확인 방법**
  - 촬영: `PNSWMMCaptureRunV001.py --flycape`(뒤·옆·정면·선회·정지)
  - 조합 비교: `--flycapevariants`(한 번 비행에서 콘솔 변수만 바꿔 같은 사각 경로)
  - 측정: `PNCapeFlightShape.py`(몸 축 대비 각도, 뒤집힌 면적, 길이)와 `PNCapeSelfIntersectV001.py`
  - 판정: `Docs/Tools/PNFlight/PNFlightGateV001.py --cape <run>`. 두 측정을 실행해 비행 중 각도 ≤ 6°, 뒤집힌 면적 ≤ 3 %, 자기 관통 ≤ 100쌍을 판정한다(C001 불합격, C003 합격)
- **수치 (C001 → C003)**
  - 몸 축 대비 각도 7–13° → 3–4°
  - 뒤집힌 면적 최대 10.8% → 1.3%
  - 정지 시 자기 관통 66–93쌍 → 4–9쌍
- **함정**: 탐침 1회는 순간값이다. 조합 비교는 구간마다 여러 장면과 연속 프레임을 함께 본다.

## 6. 다른 캐릭터·망토로 옮길 때

- 몸·장애물 경로(`body_sources`, `cuirass_fbx`, 빌더 상단의 장애물 목록)와 얼굴 참조(`face_reference`)를 바꾼다.
- 높이 매개변수(`yoke_top_m`, `seam_m`, `hem_m`, 감싸기 축 `yoke_pivot_y_m`)는 새 몸을 측정해 다시 정한다. 먼저 몸·갑옷의 뒤·위 표면을 조사한다(뒤쪽 최대 y, 어깨 능선 z, 견갑 범위).
- 런타임 스위치·애셋 경로·브로치 경로를 새 캐릭터 이름으로 바꾸고, 새 CVar는 기본 0(기존)으로 시작한다. 사용자가 채택하면 기본을 1로 바꾼다.
- 날개처럼 망토와 함께 쓰는 파츠의 교차 검사에 새 망토·브로치 FBX를 넣는다(`PNWingsV001Build.py`의 `extra_obstacle_fbx`).
