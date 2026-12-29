# FX 메시 키트와 마스터 재질 계약

엔진·프로젝트와 무관하게 재사용하는 절차형 FX 메시 18종과 마스터 재질 3종의 규격이다. 경로와 이름은 CLI 기본값일 뿐이다. 다른 프로젝트에서는 `--out`, `--dest`로 바꿔 쓴다.

**상태(2026-11-09):** 메시는 생성·자체 검증까지 끝냈다. Unreal 스크립트 두 개는 **오프라인 작성 상태다. 실제 에디터에서 한 번도 실행하지 않았다.** mock 모듈로 Python 흐름만 확인했다(메시 18개 dry-run, 재질 3개의 노드·링크 생성 시도 경로). 실제 임포트 결과, 재질 컴파일, 화면 품질, 비용은 **미검증**이다. 처음 실행할 때는 receipt의 `ok:false` 항목을 반드시 읽는다.

## 1. 생성·임포트 순서

```text
python SkillPackages/game-fx-resource-kit/scripts/fxkit_meshes.py --out ContentSource/FXKit/Meshes --preview
# 에디터 Python (dry-run 먼저 실행 → receipt 확인 → --apply)
py "SkillPackages/game-fx-resource-kit/scripts/unreal_import_fxkit_meshes.py"
py "SkillPackages/game-fx-resource-kit/scripts/unreal_import_fxkit_meshes.py" --apply
py "SkillPackages/game-fx-resource-kit/scripts/unreal_build_fx_master_materials.py" --apply --noise /Game/FXKit/Textures/<노이즈>
```

- 생성기는 seed가 고정돼 있어 결정적이다(기본 7). seed를 바꾸면 파편·크라운·소용돌이 배치가 달라진다.
- receipt 위치: `<Project>/Saved/FXKit/import_meshes_receipt.json`, `build_master_materials_receipt.json`.
- 노이즈 텍스처는 같은 패키지의 텍스처 생성 공정(별도 담당)이 만든다. 아직 없으면 엔진 기본 흰 텍스처로 생성된다. 그래도 재질은 컴파일되지만 노이즈 효과는 0이다. 노이즈를 임포트한 뒤 MI에서 교체한다.

## 2. 좌표·UV·버텍스 컬러 규약

| 항목 | 규약 |
|---|---|
| 작성 공간 | 오른손 좌표계, Z-up, cm(Blender 장면 공간과 같음) |
| 내보내기 | `.glb`(주 경로): Y-up m, `(x, z, -y)/100`, UV v 반전(glTF 좌상단 원점). `.obj`: 같은 축 매핑, vt는 좌하단 원점. 회전 행렬식 +1이라 감김 방향이 유지된다. |
| U | **흐름/둘레 방향.** 노이즈를 U로 패닝하면 리본·소용돌이가 움직임 방향으로 흐른다. |
| V | **0 = 안쪽/아래/뿌리 → 1 = 바깥/위/끝** |
| Vertex Color R | 길이·성장 축 0→1. 침식·노출(Reveal) 그라디언트 |
| Vertex Color G | 조각 id 0..1(가닥별 시간차·밝기 변주) |
| 법선 | 결정만 하드 노멀(면별 정점 분리), 나머지는 부드러운 노멀. 재질이 양면이라 앞뒤 구분 없이 보인다. |

**미검증 위험:** UE Interchange가 glTF 정점 컬러를 sRGB로 저장할 수 있다. 그러면 R 그라디언트가 감마 곡선으로 휜다. 첫 임포트 뒤 R=0.5 지점의 실제 값을 확인하고, 필요하면 재질에서 보정한다.

## 3. 메시 목록과 스킬 역할

삼각형 수는 생성기의 실제 출력이다(합계 5,204).

| 메시 | tris | 피벗 | 역할 / 쓰임 |
|---|---:|---|---|
| ShockwaveRing_Flat | 96 | 링 중심, 지면 | Accent: 명중 충격파. XY 스케일을 수명에 따라 키우고 V/R로 침식 |
| ShockwaveRing_Cupped | 384 | 〃 | 바깥이 18cm 들린 오목 링. 지면 관통 없이 측면에서도 읽힌다 |
| BeamShell_Cylinder | 512 | 바닥 중심, +Z, 양끝 개방 | Core/Secondary: 기둥, 충전 기둥, 빔 외피 |
| BeamShell_Cone | 512 | 〃 | 위로 좁아지는 수렴 외피(충전, 소환) |
| SwirlShell_2Ribbon / 3Ribbon | 480 / 720 | 바닥 중심, 위에서 보면 반시계로 상승 | Secondary: 토네이도·폭풍 바람 몸체. Z축 회전 + U 패닝 |
| RibbonArc_SlashThin / SlashWide / WindRibbon | 160 각 | 호 중심, 호가 +X를 감쌈 | Accent/Secondary: 베기·휩쓸기·돌풍. R(=U)로 진행형 노출 |
| GroundCrackStar | 140 | 충돌 중심, 지면 +0.5cm | Dissipation: 지면 균열. 넓은 영역은 데칼, 근접 컷은 메시 |
| CrystalCluster_A–D | 51–99 | 지면 접점, 밑동 6cm 매립 | Core/Accent: 서리 가시·결정 분출. 스케일 성장 또는 R로 아래→위 침식 |
| IceChunk_A–D | 24–28 | 무게중심(긴 축 +Z, 뾰족한 끝 +Z, 깨진 끝 −Z) | Accent/Dissipation: 파열 잔해·튀는 얼음 조각(메시 파티클, 회전·낙하). 2026-11-14 추가, 서리 파동 끝 파열에 사용 |
| RuptureCrown | 324 | 폭발 중심, 지면 | 영역 타격의 방사형 파열. 9개 쐐기의 폭은 cm 단위(34–52cm), 끝으로 좁아짐 |
| Dome | 736 | 밑면 원 중심, 반경 100, 아래 개방 | Secondary: 보호막·결계·영역 부피. 프레넬 테두리 |
| CoreSphere | 528 | 구 중심, 반경 50 | Core: 화염구·에너지 핵. Niagara에서 속도 방향으로 늘린다 |
| SigilPlane | 4 | 평면 중심, 100×100, 앞면 +Z, 뒷면 복제 | 시전 문양·룬 원. 데칼이 부적합할 때 |

**쓰임 판단:** 이 메시들은 형상의 출발점이다. 원소 구분은 형상, 속도, 공간 배치로 만든다. 색만 바꿔 다른 원소에 그대로 재사용하지 않는다(ai-native-game-vfx 원칙). 큰 판형 쐐기가 얼음 날개처럼 읽히는 문제는 지지 형상(중심선·폭) 문제다. 재질 세부로 감추지 않는다.

## 4. 재질 파라미터 계약

### M_FXKit_ParticleMaster (Translucent, Unlit, Two-Sided, Niagara Sprite/Ribbon/Mesh 사용)

| 파라미터 | 기본값 | 범위 | 공급자 |
|---|---|---|---|
| BaseTex (T2D) | 흰색 | RGBA, A = 밀도 | MI |
| NoiseTexA / NoiseTexB | 노이즈 | R 채널 사용 | MI |
| NoiseA_Tiling / NoiseB_Tiling | 1 / 2 | 0.25–8 | MI |
| NoiseA_PanSpeed / NoiseB_PanSpeed (vec.rg) | (0,-0.35) / (0.12,-0.6) | UV/초 | MI |
| DistortStrength | 0.04 | 0–0.15 | MI. NoiseA로 BaseTex UV를 흔든다 |
| **DynamicParameter.Erosion** (index 0, x) | 0 | 0 = 온전 → 1 = 완전 침식 | **Niagara Dynamic Material Parameters 모듈**(수명 커브) |
| **DynamicParameter.EmissiveScale** (index 0, y) | 1 | 0–N | Niagara(타격 강도·피크 펄스) |
| ErosionSoftness | 0.15 | 0.02–0.5 | MI |
| NoiseErosionWeight | 0.6 | 0–1 | MI. 침식 경계를 노이즈로 깨는 정도 |
| Particle Color RGB / A | — | — | Niagara Color(색 그라디언트, 전체 불투명도) |
| DepthFadeDistance | 24 | 8–64 cm | MI. 지면·몸과 닿는 경계 완화 |
| UseGradientMap (switch) + GradientLUT + GradientRow | off / 흰색 / 0.5 | LUT 행 0–1 | MI. 밀도→색 램프(흰 중심, 채도 높은 테두리) |
| EmissiveIntensity | 4 | HDR 1–20 | MI |
| UseFresnel (switch) + FresnelExponent / FresnelBoost | off / 3 / 1.5 | — | MI(메시 파티클용) |
| UseFlipbook (switch) + FlipbookTex / FlipbookMotionVectors / MotionVectorStrength / FlipbookCellSize | off | CellSize = (1/cols, 1/rows) | MI + Niagara **SubUV Animation** 모듈과 렌더러 Sub Image Size |

### M_FXKit_MeshFXMaster (껍질·링·크라운·결정)

| 파라미터 | 기본값 | 공급자 |
|---|---|---|
| NoiseTex, Noise_Tiling, Noise_PanSpeed (vec.rg) | 노이즈, 1, (-0.6, 0) | MI. 기본은 U 방향 흐름 |
| **DynamicParameter.Reveal** (x) | 1 | Niagara. 0→1 성장(R이 Reveal보다 작은 곳만 보임) |
| **DynamicParameter.Dissolve** (y) | 0 | Niagara. 0→1 노이즈 소멸 |
| **DynamicParameter.EmissiveScale** (z) | 1 | Niagara |
| RevealNoiseEdge, Softness | 0.25, 0.12 | MI |
| EdgeFadeV | 1 | MI. V 양끝 페이드(4·V·(1−V)). 0이면 끔 |
| Tint, EmissiveIntensity | 청백, 3 | MI × Particle Color |
| FresnelExponent, FresnelBoost | 2.5, 2 | MI |
| ErosionEdgeGlow | 2 | MI. 침식 경계 띠 발광 |
| DepthFadeDistance | 32 | MI |

### M_FXKit_DecalMaster (Deferred Decal, Translucent)

| 파라미터 | 기본값 | 공급자 |
|---|---|---|
| DecalMask (A = 형태) | 흰색 | MI(그을음·서리·룬) |
| Reveal | 1 | 코드/Blueprint의 MID, 또는 지원되는 Niagara 데칼 경로. 0→1 반경 확장 |
| Softness, RevealNoiseEdge, NoiseTex, Noise_Tiling | 0.1, 0.3, 노이즈, 3 | MI |
| Fade | 1 | MID. 1→0 소멸 |
| BaseTint / EmissiveTint / EmissiveIntensity | 짙은 갈색 / 주황 / 2 | MI. 확장 경계 띠만 발광(불씨·서리 테두리) |

## 5. 노드 그래프 사양 (스크립트 실패 시 수작업 재구성용)

### ParticleMaster
1. `TexCoord0` → `UV*NoiseA_Tiling + Time*NoiseA_PanSpeed.rg` → `NoiseTexA`. 같은 식으로 NoiseB. Panner 노드 대신 명시적 수식이다.
2. `uvB = TexCoord0 + (NoiseTexA.R − 0.5)·DistortStrength` → `BaseTex`
3. 플립북: `ParticleSubUVProperties`(UV0, UV1, Blend) → Custom HLSL `FXKit_FlipbookMVBlend`(입력 FlipTex, MVTex, UV0, UV1, Blend, MVStrength, CellSize)
   - `mv = (MV.rg·2−1)·MVStrength·CellSize`
   - `lerp(Flip(UV0 − mv0·Blend), Flip(UV1 + mv1·(1−Blend)), Blend)`
4. `src = UseFlipbook ? Custom : BaseTex.RGBA`, `density = src.a`
5. `erodeSrc = density · lerp(1, NoiseTexB.R, NoiseErosionWeight)`
6. `mask = SmoothStep(Min = Dyn.Erosion, Max = Dyn.Erosion + ErosionSoftness, Value = erodeSrc)`
7. `Opacity = DepthFade(mask · ParticleColor.A, DepthFadeDistance)`
8. `col = UseGradientMap ? GradientLUT(float2(erodeSrc, GradientRow)).rgb : src.rgb`
9. `emissive = col · ParticleColor.rgb · EmissiveIntensity · Dyn.EmissiveScale`. UseFresnel이면 `× (1 + Fresnel(FresnelExponent)·FresnelBoost)`

### MeshFXMaster
1. `noise = NoiseTex(UV*Tiling + Time*PanSpeed)`
2. `r = VertexColor.R + (noise.R − 0.5)·RevealNoiseEdge`, `reveal = 1 − SmoothStep(Reveal − Softness, Reveal, r)`
3. `dissolve = SmoothStep(Dissolve, Dissolve + Softness, noise.R)`, `mask = reveal·dissolve`
4. `Opacity = DepthFade(mask · lerp(1, 4V(1−V), EdgeFadeV) · ParticleColor.A, DepthFadeDistance)`
5. `emissive = Tint·ParticleColor.rgb·EmissiveIntensity·Dyn.EmissiveScale·(1 + Fresnel·FresnelBoost)·(1 + 4·mask(1−mask)·ErosionEdgeGlow)`

### DecalMaster
1. `r = length(UV − 0.5)·2 + (noise.R − 0.5)·RevealNoiseEdge`
2. `m = 1 − SmoothStep(Reveal − Softness, Reveal, r)`
3. `Opacity = m · DecalMask.A · Fade`, `BaseColor = BaseTint · DecalMask.rgb`
4. `Emissive = EmissiveTint · EmissiveIntensity · m(1 − m)`

## 6. 인스턴스 전략

- **마스터 3개 → 스킬·원소별 MI 다수.** 개정마다 재질 자체를 복제하던 방식(예: 버전별 전용 재질 30개)을 멈춘다. 형상·색·속도 차이는 MI 파라미터와 Niagara 입력으로 만든다.
- 시전마다 다른 값(침식 진행, 타격 강도, 노출)은 **DynamicParameter/Particle Color로 인스턴스별 공급**한다. Material Parameter Collection이나 공유 MI를 런타임에 바꾸면 모든 시전이 함께 바뀐다(Niagara 계약 원칙).
- Static Switch 조합마다 셰이더 순열이 생긴다. 실제로 쓰는 조합(스프라이트 기본 / 플립북 / 메시+프레넬)만 MI에서 켜고 PSO 캐시에 포함한다.
- 텍스처 압축이 바뀌면 샘플러 타입도 바뀌어야 한다. 빌더는 기본 텍스처의 압축으로 샘플러를 고른다(Masks → Masks, sRGB off → Linear Color). MI에서는 같은 계열(예: 노이즈는 모두 Masks)로만 교체한다.

## 7. 비용 메모

- 반투명 오버드로가 주 비용이다. 껍질 메시(돔·소용돌이)는 화면 점유가 크므로 Shader Complexity / Quad Overdraw 뷰와 실제 GPU 시간을 함께 본다. 노이즈 샘플 2–3회 + DepthFade + (선택) 프레넬은 가벼운 편이지만, 겹치는 장수에 비례해 늘어난다.
- 플립북 MV 블렌드는 샘플이 4회(플립북 2 + MV 2)다. 근접 대형 연기·화염에만 쓰고, 작은 불티는 BaseTex 경로를 쓴다.
- 삼각형 수(최대 736)는 반투명 FX에서 병목이 아닌 경우가 많다. 그래도 동시 인스턴스 × tris를 기록한다.
- 낮은 품질 단계에서는 NoiseB·Fresnel·플립북을 끄는 MI를 둔다. 범위·방향·명중 정보는 끄지 않는다.

## 8. 미검증·주의 항목

- 실제 UE에서 실행하지 않았다. 확인이 필요한 pin 이름: `ParticleSubUVProperties` 출력명, `DynamicParameter` 출력명(param_names 반영 여부), 텍스처 샘플 첫 출력(""/"RGB"), DepthFade 입력명. 스크립트는 대안 이름을 순서대로 시도하고 실패를 receipt에 남긴다.
- `MaterialExpressionCustom`의 `inputs`(CustomInput 배열) 설정과, Custom 노드 안의 `Texture2DSample(<입력>, <입력>Sampler, uv)` 규약이 해당 엔진 버전에서 컴파일되는지 확인한다.
- 메시 임포트: Interchange glTF의 축·단위 변환 결과(피벗·Z-up 유지), 정점 컬러 감마, 하드 노멀 보존을 첫 임포트에서 확인한다. Nanite·콜리전·라이트맵 설정 API 이름은 버전 차이가 있어 단계별 성공 여부를 receipt로 읽는다.
- Khronos glTF Validator는 이 작업 환경에서 네트워크 문제로 실행하지 못했다. GLB는 생성기 자체의 헤더·청크·버퍼 길이 재파싱으로만 확인했다.
- 화면 품질과 실제 비용은 리뷰 하네스에서 목표 프레임과 비교해 판단한다. 메시 생성이나 재질 컴파일 성공을 아트 채택으로 기록하지 않는다.
