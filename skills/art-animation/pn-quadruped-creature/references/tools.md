# 도구: 무엇을 어떤 순서로 돌리나

> 늑대 도구는 이 스킬의 `assets/wolf-tools/`에 함께 있다. 직접 돌리지 말고 `scripts/PNQuadrupedToolsCopyV001.py`로 복사해 쓴다.

원본은 늑대의 도구 폴더(프로젝트 내부 파일) 하나다. 이 스킬에는 사본을 두지 않는다. 새 동물은 `scripts/PNQuadrupedToolsCopyV001.py`로 복사하고(명령은 [SKILL.md](../SKILL.md)), 함께 생기는 `PN<이름>ToolsTodo.md`의 값을 위에서부터 다시 잰다. 이미 복사한 폴더에는 다시 쓰지 않는다(`--force`를 줘야 덮어쓴다).

복사가 "The wolf's tools changed"로 멈추면 늑대 도구가 바뀐 것이다. 스크립트 안의 `TODO`와 `SLICES`를 실제 내용에 맞춘다.

## 준비물

- Blender 5.2(`C:/Program Files/Blender Foundation/Blender 5.2/blender.exe`), Python 3.12에 numpy와 Pillow. ffmpeg는 없어 영상은 Blender로 묶는다.
- 공용 도구: `Docs/Tools/PNMageAAA/PNMageEngineLockV001.ps1`, `PNRunUnrealPythonV001.ps1`, `Docs/Characters/CHR_003_Berserker/Pipeline/unreal/PNBerserkerGpuGuardV001.ps1`.
- 털에는 프로젝트의 C++ 함수 `UPNGroomEditLibrary`가 필요하다. 없으면 털 들여오기가 멈춘다. 이 워크트리의 에디터를 빌드해야 하며, 빌드는 사용자에게 먼저 묻는다. 엔진 폴더의 `Engine/Build/BatchFiles/Build.bat ProjectNEditor Win64 Development -Project=<이 워크트리의 ProjectN.uproject>`로 한다.
- 셸 명령은 저장소(워크트리) 맨 위에서 돌린다. 경로는 `/`로 쓴다.

## 순서

아래 이름은 **멧돼지로 복사한 도구**의 예다. 늑대의 이름(`PNWolf...`)으로 돌리면 늑대의 파일을 덮어쓴다. 저장소 맨 위의 Git Bash에서 먼저 정한다.

```bash
T=Docs/Characters/MON_004_Boar/Tools; W=ContentSource/Characters/MON_004_Boar/Boar3DV001; B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
```

"B"라고 적은 도구는 `"$B" --factory-startup -b -P $T/<도구> -- <인자>`로, "Py"는 `python $T/<도구> <인자>`로, "sh"는 `bash $T/<도구> <인자>`로 부른다. 도구마다 첫 주석에 정확한 인자가 있다.

| 차례 | 도구 | 인자 |
|---|---|---|
| 원본 검사 | B `PNMonsterMeshReviewV001.py` | `$W/PNBoar_BodyRaw.glb $W/Review numbers` → 그 뒤 `$W/Review/PNMeshReview.blend $W/Review Clay:Side,Front,HeadQ` |
| 머리 대칭면 | B `PNBoarHeadPlaneV001.py` | `$W/Review/PNMeshReview.blend $W/RepairV001/PNBoar_HeadPlane.npz` |
| 머리·목 | B `PNBoarHeadRepairV001.py` | `$W/Review/PNMeshReview.blend $W/RepairV001/PNBoar_HeadPlane.npz $W/RepairV001/PNBoar_HighV001.blend` |
| 닫힌 형태 | B `PNBoarSculptV001.py` | `$W/RepairV001/PNBoar_HighV001.blend $W/RepairV001/PNBoar_SculptV001.blend` |
| 입·눈 재기 | B `PNBoarHeadRulerV001.py` | `$W/RepairV001/PNBoar_SculptV001.blend $W/Review/Ruler [y0,y1,z0,z1,x] [눈 x,z]` |
| 게임용 메시 | sh `PNBoarBuildV001.sh` | `openings reduce unwrap parts bake textures assemble` (하나씩도 된다) |
| 확인 | B `PNBoarCheckV001.py` | `$W/GameV001/PNBoar_GameV001.blend $W/GameV001/PNBoar_GameV001_Check.json` |
| 움직임 시험 | B `PNBoarPoseTestV001.py` | `$W/GameV001/PNBoar_GameV001.blend $W/GameV001/Review` |
| **크기 정하기** | 복사 스크립트의 `--resize` | 보고서의 `height`. 여기부터의 도구가 cm를 쓴다 |
| VARCO 뼈대 읽기 | B `PNBoarRigInspectV001.py` | `$W/RigV001/PNBoar_VarcoRig.glb $W/RigV001/PNBoar_VarcoRig.npz` |
| 우리 좌표로 | B `PNBoarRigFrameV001.py` | `$W/PNBoar_BodyRaw.glb $W/RepairV001/PNBoar_HighV001.blend $W/RepairV001/PNBoar_HeadPlane.npz $W/RigV001/PNBoar_VarcoRig.npz $W/RigV001/PNBoar_RigFrame.npz` |
| 뼈대·가중치 | B `PNBoarSkeletonV001.py` | `$W/GameV001/PNBoar_GameV001.blend $W/RigV001/PNBoar_RigFrame.npz $W/RigV001/PNBoar_RiggedV001.blend` |
| 동작 전부 | sh `PNBoarClips.sh` | 없음. 받지 않은 동작은 건너뛴다. 기록은 `$W/RigV001/Logs` |
| 동작 검사 | Py `PNBoarFootCheckV001.py`, `HockCheck`, `TouchCheck` | `$W/RigV001/PNBoar_RiggedV001.npz $W/RigV001/PNBoar_Clip_Walk.npz ...` |
| 이어짐 검사 | Py `PNBoarBlendCheckV001.py` | `$W/RigV001` |
| 피부에 적용 | B `PNBoarClipApplyV001.py` | `$W/RigV001/PNBoar_RiggedV001.blend $W/RigV001 $W/RigV001/PNBoar_AnimV001.blend Walk Run StrafeL ...` (동작 전부. 내보내기도 이 파일을 쓴다) |
| 화면 | B `PNBoarClipRenderV001.py` | `$W/RigV001/PNBoar_AnimV001.blend <그림 폴더> Walk Side 1:30:1 1280`. 구간을 나눠 동시에 돌린다 |
| 영상 | Py `PNBoarClipVideoV001.py` → B `PNEncodeFrames.py` | `<그림 폴더> <나온 폴더> first` → `<나온 폴더> <out.mp4> 30`. `SETS`의 화면 이름과 장수를 맞춘다 |
| 내보내기 | B `PNBoarExportV001.py` | `$W/RigV001 $W/FBXV001` |
| 들여오기 | 엔진 `PNBoarImportV001.py` | 아래 |
| 털 | B `PNBoarFurV001.py` | `$W $W/FurV001 --preview Side,Q` |
| 털 들여오기 | 엔진 `PNBoarFurImportV001.py` | 아래. `$W/FurV001/PNBoar_Fur.usda` |
| 털의 모습 촬영 | `PNBoarStageV001.ps1` | `-Groom PNGA_BoarFur -Shots 'size,face,idle,walk,run'` |
| 게임용 털 | Py `PNBoarFurGameV001.py` | `$W` |
| 게임용 털 들여오기 | 엔진 `PNBoarFurGameImportV001.py` | 아래. `$W/FurV001` |
| 털 그늘 넣기 | 엔진 `PNBoarImportV001.py` | `--only skin`. 앞 단계에서 만든 그늘 그림을 피부 재질에 넣는다 |
| 촬영과 측정 | `PNBoarStageV001.ps1` | [시험 무대](unreal-import-and-stage.md) |
| GPU 정리 | Py `PNBoarPerfSummaryV001.py` | `Saved/PNBoar/stage-<Tag>` |

`PNWolfBoss*`는 늑대의 색만 바꾼 우두머리용이라 복사하지 않는다. 같은 방법으로 털빛 변형을 만들 수 있다.

## 화면 없는 들여오기

메시와 동작은 실행 도우미로 한다. 이 체크아웃의 에디터나 게임이 떠 있으면 거절한다. 차례 잠금은 필요 없다.

```powershell
& Docs/Tools/PNMageAAA/PNRunUnrealPythonV001.ps1 -Script Docs/Characters/MON_004_Boar/Tools/PNBoarImportV001.py
```

일부만 할 때는 `-ScriptArgs '--only','clips'`(`mesh`, `lods`, `materials`, `skin`, `clips`)를 준다. 재질은 털 그늘 그림이 없으면 하얀 그림으로 시작한다.

털은 도우미에 플러그인을 켜는 인자가 없어 직접 부른다. **도우미가 하던 확인을 먼저 손으로 한다:** 이 체크아웃의 에디터나 촬영이 돌고 있지 않은지, 여유 메모리(커밋)가 14 GB 이상인지 본다.

```bash
R="$(pwd -W)"; MSYS2_ARG_CONV_EXCL='*' "/c/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$R/ProjectN.uproject" -run=pythonscript -script="$R/$T/PNBoarFurImportV001.py $R/$W/FurV001/PNBoar_Fur.usda" -EnablePlugins=USDImporter -unattended -nop4 -nosplash -stdout -FullStdOutLogOutput
```

끝난 코드가 아니라 `Saved/PNBoar/`의 영수증 JSON에서 `status`가 `done`인지 본다. 털의 영수증은 `connected`가 모두 `true`인지도 본다.
