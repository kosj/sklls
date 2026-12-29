# 신발 밑창 제작 지침 (ProjectN Swordswoman, 2026-11-20 기준)

채택된 금색 샌들 신발의 갑피는 그대로 두고, 맨발처럼 보이던 바닥만 닫힌 밑창으로 바꾸는 방법이다. 모든 단계가 코드다. 측정값과 근거는 작업 기록(프로젝트 내부 파일)에 있다.

## 1. 왜 바닥만 바꾸는가
- 장착 신발 `PN_Swordswoman_DivineShoes_CleanAnkle`의 바닥은 발가락 굴곡이 있는 피부색 형상이었다. 앞으로 날 때 발바닥이 카메라를 향하면 맨발로 읽혔다(사용자 2026-11-20).
- 갑피의 그림·재질 3개·스킨 가중치는 사용자가 채택한 것이므로 바꾸지 않는다. 새 신발을 처음부터 만들면 채택본과 모양이 달라진다.

## 2. 구성과 파일

| 역할 | 파일 | 하는 일 |
|---|---|---|
| 제작(Blender) | `Docs/Tools/PNShoesV001Build.py` | 갑피를 월드 공간으로 복사, 아래를 향한 바닥 면 삭제, 발마다 밑창(윤곽 매끈하게 + 맨발 발자국 + 여유, 4단 모따기), 밑창 가중치(가장 가까운 갑피 아래 정점), 밑창 텍스처, 적합 검사, 리뷰 렌더, FBX |
| 가져오기(Unreal 커맨드릿) | `Docs/Tools/PNShoesV001Import.py` | 밑창 텍스처·재질 `PNM_SW_ShoeSoleV001`, 공용 스켈레톤에 스켈레탈 메시(기준 자세는 건드리지 않음), 슬롯 0–2는 채택 신발 재질, 슬롯 3은 밑창, 몸 뼈를 이름으로 복사 |
| 작업 명세 | `Docs/Tools/PNPartsPipeline/jobs/PNSwordswomanShoesV001.json` | 단계 3개(제작·가져오기·촬영), 합격 기준 |
| 런타임 전환 | `PNM01SwordswomanVisualComponent.cpp` `UpdateShoesCandidate` | `pn.Swordswoman.ShoesV001` 기본 1 = V001, 0 = 채택 신발. 장비 조각(`PA_Equipment`)의 메시만 바꾼다. 장비가 아직 없으면 최대 600틱 다시 찾는다 |
| 촬영 | `PNVTCaptureRunV001.py` 프리셋 `shoes` | 같은 순간 이전/새 신발 쌍: 땅 뒤·옆(디버그 카메라), 뒤 플레이어 카메라로 정지 비행·전진 비행·달리기 |

산출물 위치:
- 원본: `ContentSource/Swordswoman/ShoesV001/`
- 언리얼 애셋: `/Game/Characters/Swordswoman/Equipment/ShoesV001/` (채택 신발 애셋은 수정하지 않는다)
- 보고서·리뷰: `Saved/PNShoesV001/` (`PNShoesV001_Sheet.jpg` = 아래·뒤 아래·옆·비행 뒤 렌더)

## 3. 실행 순서

PowerShell에서 실행한다. 이 작업 공간을 연 에디터는 닫는다.

```powershell
python Docs/Tools/PNPartsPipeline/PNPartsPipeline.py Docs/Tools/PNPartsPipeline/jobs/PNSwordswomanShoesV001.json --stages build,import --force --repeat-check
python Docs/Tools/PNPartsPipeline/PNPartsPipeline.py Docs/Tools/PNPartsPipeline/jobs/PNSwordswomanShoesV001.json --stages capture --capture
```

C++를 바꿨으면 먼저 `Build.bat ProjectNEditor Win64 Development -Project=<uproject> -WaitMutex`를 돌린다. 같은 엔진 실행 파일을 쓰는 다른 프로젝트 에디터가 Live Coding을 켜 두면 "Unable to build while Live Coding is active"로 멈춘다. 뮤텍스 이름이 엔진 실행 파일 경로로 만들어져 프로젝트를 구분하지 못하기 때문이다. 이때는 `-NoHotReloadFromIDE`를 붙인다. 이 작업 공간의 ProjectN DLL만 다시 만든다.

## 4. 매개변수 지도 (`PNShoesV001Build.py` `PARAMS`)

| 바꾸고 싶은 것 | 매개변수 | 현재 | 근거·주의 |
|---|---|---|---|
| 지울 바닥 범위 | `cut_z_m`, `cut_normal_z` | 0.016 m / −0.25 | 이 높이 아래이면서 아래를 향한 면만 지운다. 너무 높이면 갑피 옆면 띠가 사라진다. |
| 발자국 윤곽을 잡는 높이 | `footprint_z_m` | 0.03 m | 이 높이 아래 갑피 정점의 극좌표 최대 반지름이 윤곽이다. |
| 밑창 두께 | `sole_bottom_m`, `sole_top_m` | −0.005 / 0.013 m | 바닥이 땅보다 5 mm 아래다. 서 있을 때 밑창이 땅에 묻힌 듯 보이면 `sole_bottom_m`을 올린다. |
| 윤곽 여유·매끈함 | `outline_offset_m`, `outline_sigma_bins`, `foot_margin_m` | 4 mm / 3 / 10 mm | 장식 정점 때문에 윤곽이 들쭉날쭉했다. 가우스로 매끈하게 한 뒤 맨발 발자국 + 1 cm보다 작아지지 않게 한다. |
| 모따기 | `bevel_m`, `angles` | 3 mm / 120 | 윤곽 점 수가 밑창 삼각형 수를 정한다(현재 1,912). |
| 색 | `leather_srgb`, `gold_srgb` | [40,29,23] / [196,146,62] | [70,44,28]은 햇빛에서 피부와 같은 황갈색이라 여전히 맨발로 읽혔다(S002). 피부와 명도·채도가 확실히 다르게 둔다. |
| 금 징 | `stud_spacing_cm`, `stud_radius_cm`, `stud_rim_cm` | 2.3 / 0.42 / 0.9 cm | 뒤에서 작게 보여도 금속 밑창으로 읽히게 한다. 가장자리에 걸린 징은 중심 기준으로 통째로 뺀다. |
| 금 테 | 아래 모따기 + 옆벽(띠 v < 0.65), 가운데 홈 | — | 3 mm 금선만으로는 게임 화면에서 보이지 않았다(S002). |

## 5. 합격 기준 (작업 명세 `checks`)
- `fit.body_vertices_below_sole == 0`: 몸(발) 정점이 밑창 아래로 나오지 않는다.
- `fit.body_foot_vertices_outside_sole == 0`: 밑창 윤곽이 맨발 발자국 전체를 덮는다. 아래나 뒤에서 피부가 보이지 않는다.
- `fit.sole_greaves_triangle_pairs == 0`: 밑창이 정강이 갑옷을 자르지 않는다.
- 가져오기: 재질 슬롯 4개, 밑창 슬롯, `used_with_skeletal_mesh`, 공용 스켈레톤이 더러워지지 않음.
- 촬영: `[PNShoesV001] shoes=V001-sole swapped=1`(기본 시작)과 비교 전환 로그.
- `fit.upper_low_vertices_outside_sole`(현재 83)은 발가락 장식이 밑창 가장자리 밖으로 조금 나온 수다. 합격 기준이 아니라 참고값이다.

## 6. 고치는 순서
1. 리뷰 시트 `Saved/PNShoesV001/PNShoesV001_Sheet.jpg`에서 아래·비행 뒤 모습을 먼저 본다(Blender, 게임 실행 불필요).
2. 게임에서는 `shoes` 프리셋으로 이전/새 신발을 같은 순간에 비교한다. 비행 중 발바닥은 뒤 플레이어 카메라 `Forward_*` 컷에서 보인다.
3. 신발 원본을 바꾸면 제작부터 다시 돌린다. 갑피는 원본에서 매번 다시 만들기 때문에 손으로 고친 FBX는 남지 않는다.
