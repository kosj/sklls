---
name: game-fx-resource-kit
description: "게임 VFX에 쓰는 공용 리소스 키트(타일링 노이즈·침식 마스크·그라디언트 LUT·번개·균열·충격파 텍스처, 2D 유체 시뮬 플립북+모션벡터, FX 메시, 마스터 파티클/메시/데칼 재질)를 결정적으로 생성하고 Unreal로 임포트한다. 이펙트가 정적 카드·솜 덩어리처럼 보이거나 공용 텍스처·마스터 재질이 없을 때, 새 프로젝트의 FX 기반을 만들 때 사용한다. 개별 스킬 효과의 연출·검수는 ai-native-game-vfx 범위다."
metadata:
  category: game-dev
  tags: [vfx, texture, noise, flipbook, 플립북, fx-mesh, master-material, unreal, 노이즈]
  version: 1.0.0
  status: stable
  source: ""
---

# 게임 FX 리소스 키트

> **공개 사본 안내:** 언리얼 게임 ProjectN(UE 5.8~5.9)을 만들며 정리한 스킬입니다. `Docs/…`, `Source/…`, `Saved/…`, `ContentSource/…`, `/Game/…` 경로와 "프로젝트 내부 파일" 표시는 그 프로젝트 안을 가리키며 이 저장소에는 없습니다. 수치는 그 게임의 값이므로 시작점으로만 씁니다.

효과마다 전용 텍스처·재질을 새로 만들지 않고, **공용 키트 + 마스터 재질 인스턴스**로 효과를 조립하게 한다. 생성기는 엔진·프로젝트와 무관하다(경로는 CLI 인자). 결과는 시드로 재현할 수 있다. 화면 품질 합격은 실제 엔진 카메라에서 [ai-native-game-vfx](../../game-dev/ai-native-game-vfx/SKILL.md)의 루브릭으로 따로 판정한다.

## 언제 쓰나

- 이펙트가 정적 카드 반복·솜 덩어리·평평한 발광으로 읽히고, 원인이 시간 리소스나 노이즈 부재일 때
- 리비전마다 재질 사본이 늘어 개선이 전파되지 않을 때
- 새 프로젝트에서 VFX 기반 리소스가 없을 때

이미 쓸 만한 키트(엔진 예제 팩, 사내 라이브러리)가 있으면 먼저 재사용하고, 부족한 항목만 생성한다.

## 구성

| 스크립트 | 산출물 |
|---|---|
| `scripts/fxkit_textures.py` | 21종: fBm/ridged/soft 노이즈, Voronoi F1·엣지, 코스틱, 스트릭, 침식(방사·찢김), 소프트 마스크, 그라디언트 LUT(화염·서리·번개·비전·폭풍), 번개 스트립, 얼음 균열, 충격파 링, 스파크, 채널 패킹 마스크. 타일링 이음새 자체 검사, `.meta.json` 사이드카 |
| `scripts/fxkit_flipbook.py` | 2D 안정 유체 시뮬: `fire_burst`, `smoke_puff`, `fire_loop`(루프), `magic_wisp`(루프). Color(직선 알파) / Emissive / MotionVec 아틀라스 |
| `scripts/fxkit_check.py` | POT·이음새·알파·그리드 무결성 검사, 엔진 임포트 권장값이 들어간 `manifest.json`, 컨택트 시트 |
| `scripts/fxkit_meshes.py` | 18종 FX 메시(cm, Z-up): 충격파 링, 빔 셸, 소용돌이 셸, 슬래시·바람 리본, 지면 균열, 결정 클러스터 4종, 파열 크라운, 돔, 코어 구, 시길 평면. UV U = 흐름 방향, V = 안→밖, 버텍스 컬러 R = 길이 그라디언트. `.glb` + `.obj` |
| `scripts/unreal_import_fxkit.py` | 텍스처·플립북 임포트(압축·sRGB·TextureGroup은 manifest를 따름). 기본 dry-run |
| `scripts/unreal_import_fxkit_meshes.py` | 메시 임포트(충돌·라이트맵 UV·Nanite 끔, 하드 노멀 유지). 기본 dry-run |
| `scripts/unreal_build_fx_master_materials.py` | `M_FXKit_ParticleMaster`, `M_FXKit_MeshFXMaster`, `M_FXKit_DecalMaster` 생성. 없는 것만 만들고 기본 dry-run |

상세: [텍스처·플립북](references/textures-and-flipbooks.md), [메시·재질 계약](references/meshes-and-materials.md). 외부 전문 툴(Houdini·EmberGen·Cascadeur 등)이 필요한지 판단할 때는 [전문가 툴 판단표](references/professional-tools.md).

## 절차

1. **필요 목록**: 대상 효과의 Core/Secondary/Accent/Dissipation 역할별로 필요한 리소스를 고른다([아트 제작 기법](../../game-dev/ai-native-game-vfx/references/art-craft.md) §6 판단표).
2. **생성**(엔진 밖, 수십 초):
   ```
   python scripts/fxkit_textures.py --out <Source>/FXKit/Textures --size 1024 --seed 7
   python scripts/fxkit_flipbook.py --out <Source>/FXKit/Flipbooks --grid 8x8 --tile 256
   python scripts/fxkit_meshes.py --out <Source>/FXKit/Meshes --preview
   python scripts/fxkit_check.py <Source>/FXKit
   ```
   컨택트 시트를 직접 열어 본다. 변형은 시드를 바꿔 만든다.
3. **임포트**(에디터 Python, 쓰기 담당 1명): dry-run → receipt 확인 → `--apply`. 같은 패키지를 다른 에디터가 쓰고 있지 않은지 먼저 확인한다.
4. **마스터 재질**: 빌더를 dry-run → `--apply`. 스크립트 일부가 실패하면 receipt의 실패 핀과 참고 문서 §5 노드 사양으로 수작업 보완한다.
5. **조립**: 효과마다 머티리얼 인스턴스를 만들고 Niagara의 DynamicParameter·파티클 색으로 침식·발광을 구동한다. 리비전마다 재질 사본을 만들지 않는다.
6. **판정**: 실제 게임 카메라와 배경에서 루브릭으로 비교한다. 생성 성공·임포트 성공은 화면 합격이 아니다.

## 한계와 다음 단계

- 플립북은 2D 시뮬이라 한 시점만 있고 조명은 가짜다. 근접 히어로 샷은 Niagara Fluids(엔진 내) → Flipbook Baker, 또는 승인된 외부 도구(EmberGen, Houdini)로 교체한다. 외부 도구 도입은 비용 승인 대상이다.
- 현재 플립북은 셀 안의 형태가 작아 해상도 손실이 있다. 히어로 용도에서는 `--tile`·시뮬 해상도를 올리거나 형태 크롭을 개선한다.
- Unreal 스크립트의 핀 이름과 enum 이름은 엔진 버전마다 다를 수 있다. 첫 실행에서는 receipt의 경고를 확인한다.

## 검증 상태 기록

키트를 프로젝트에 도입하면 생성 시드·manifest 해시·임포트 receipt·마스터 재질 컴파일 결과를 해당 프로젝트의 작업 기록에 연결한다. ProjectN 최초 도입 기록은 `Docs/Skills/learning/ai-native-game-vfx/20261109-aaa-gap-diagnosis.md`에 있다.

## 관문

앞 단계의 관문을 통과하기 전에는 다음 단계로 넘어가지 않는다.

| 단계 | 통과 기준 | 확인 방법 |
|---|---|---|
| 1 생성 | 이음새·알파·격자 검사에 실패가 없고, **기대한 파일 수만큼** 만들어졌다 | `scripts/fxkit_check.py`(빈 폴더도 통과하므로 파일 수를 함께 본다) |
| 2 눈으로 확인 | 컨택트 시트에서 반복 무늬와 잘린 칸이 보이지 않는다 | `scripts/fxkit_check.py`가 만든 컨택트 시트 |
| 3 임포트 | 먼저 돌려 본 결과(dry-run)에 실패가 없고 기존 애셋을 덮어쓰지 않는다 | `scripts/unreal_import_fxkit.py` 기본 실행의 영수증 |
| 4 화면 | 실제 게임 카메라와 배경에서 정적인 카드로 보이지 않는다 | 게임 화면 전후 비교 |
