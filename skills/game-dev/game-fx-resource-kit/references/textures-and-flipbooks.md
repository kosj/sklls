# 절차적 FX 텍스처·플립북 키트 — 사용법과 판단 기준

엔진·프로젝트에 묶이지 않은 생성기다. 모든 출력은 시드로 재현되며 `*.meta.json` → `fxkit_check.py` → `manifest.json` → 엔진 임포트 순서로 흐른다. 이 문서는 **리소스의 용도와 제약**을 설명하며, 실제 게임 화면의 아트 합격은 별도로 판단한다.

## 1. 실행 순서

```bash
python scripts/fxkit_textures.py --out <kit>/Textures --size 1024 --seed 7
python scripts/fxkit_flipbook.py --out <kit>/Flipbooks --grid 8x8 --tile 256 --sim 128 --effects fire_burst,smoke_puff
python scripts/fxkit_flipbook.py --out <kit>/Flipbooks --grid 8x8 --tile 256 --sim 192 --effects fire_loop,magic_wisp
python scripts/fxkit_check.py <kit> --sheet <kit>/preview_contact_sheet.png   # 실패 시 exit 1
# Unreal 에디터 Python (기본 dry-run, --apply 시 임포트·저장)
py scripts/unreal_import_fxkit.py --manifest <kit>/manifest.json --dest /Game/FXKit
```

필요 패키지: Python 3, numpy, scipy, Pillow. 텍스처 21종은 약 13초, 플립북 4종은 약 35초가 걸린다(2코어 클라우드 기준).

- **변형:** 같은 레시피에서 `--seed`만 바꾸면 다른 개체가 나온다. 반복 사용 시 시드 2~3개를 만들어 무작위로 선택하면 카드 반복이 덜 보인다.
- **부분 재생성:** `--only T_FX_IceCracks,T_FX_Caustic`, `--effects fire_loop`
- **해상도:** 텍스처는 `--size`(2의 거듭제곱)로 정한다. 플립북 아틀라스 크기는 grid×tile이다(8x8×256=2048, 6x6×256은 1536이라 POT가 아님 → 8x8 또는 4x4 권장). `--sim`은 시뮬레이션 해상도이며, 낮추면 형태가 커지고 거칠어지고 높이면 섬세하지만 느리다.

## 2. 텍스처의 역할 (Core / Secondary / Accent / Dissipation)

| 파일 | 역할 | 대표 용도 |
|---|---|---|
| `T_FX_Mask_SoftRadial` | Core·Accent | 스프라이트 기본 형상, 글로우 |
| `T_FX_SparkDot` | Accent | 속도 방향으로 늘린 불티·스파크 |
| `T_FX_Lightning_Strips` (4줄 아틀라스) | Core·Accent | 리본/빔 번개. U=길이(타일), V=행 선택. 행 교체로 깜빡임 표현 |
| `T_FX_ShockwaveRing` | Accent | 명중 0.15~0.3초 충격파 확장 |
| `T_FX_Noise_PerlinFBM` / `Ridged` / `SoftClouds` | Secondary | 패닝 분해, UV 왜곡, 에너지 필라멘트(Ridged), 연기 밀도 |
| `T_FX_Noise_StreakU` | Secondary | U 방향 흐름(바람, 꼬리, 속도선) |
| `T_FX_Voronoi_F1` / `Voronoi_Edges` / `Caustic` | Secondary·Accent | 결정면, 깨진 유리, 비전 그물, 서리 반짝임 |
| `T_FX_IceCracks` | Secondary·Accent | 지면 서리 데칼, 결정 표면 균열 |
| `T_FX_Erosion_RadialBurst` / `RaggedEdge` | Dissipation | 디졸브 임계값(`mask > erode(t)`), 폭발 성장, 리본 끝 소멸 |
| `T_FX_Mask_GradientU` | Dissipation | 리본 나이 페이드, 와이프 |
| `T_FX_PackedMasks` | Secondary·Dissipation | R 노이즈 / G 침식 / B 스트릭 / A 덩어리 마스크. 우버 재질 1회 샘플 |
| `T_FX_Ramp_{Fire,Frost,Lightning,Arcane,Storm}` | Core·Secondary | 그라디언트 맵 LUT(256×8). U = 온도·밀도·나이 스칼라 |

원칙: **형태는 마스크·메시로, 색은 LUT로, 움직임은 패닝·플립북으로** 분리한다. 같은 노이즈에 색만 바꿔 원소를 구분하지 않는다. 원소는 형태·속도·배치로 구분한다.

## 3. 임포트 설정의 근거 (manifest의 `import` 필드)

| 종류 | 압축 | sRGB | 이유 |
|---|---|---|---|
| 스칼라 마스크·노이즈·균열·번개 | Grayscale | 끔 | 데이터 값이다. 감마를 걸면 임계값과 침식 곡선이 틀어진다 |
| 침식 마스크(16비트 원본) | Grayscale | 끔 | 디졸브 임계값은 8비트에서 계단이 보인다 |
| 채널 패킹 | Masks | 끔 | 독립 4채널. Default(sRGB)로 넣으면 채널이 왜곡된다 |
| 그라디언트 LUT | 비압축 RGBA8(VectorDisplacementmap), 밉 없음, Clamp | 켬 | BC 압축과 밉은 색 띠와 끝단 번짐을 만든다 |
| 플립북 Color | Default(BC3/BC7) | 켬 | 색 + 직선(non-premultiplied) 알파 |
| 플립북 Emissive | Grayscale | 끔 | 선형 강도. 재질에서 LUT나 HDR 게인을 적용한다 |
| 플립북 MotionVec | Normalmap(BC5) | 끔 | 부호 있는 2채널. Normal 샘플러가 RG를 [-1,1]로 돌려준다 |

LOD 그룹은 Effects, 주소 모드는 타일 텍스처 Wrap, 단일 형상 Clamp, 번개는 U Wrap/V Clamp다. 엔진 버전마다 enum 이름이 다를 수 있다. 임포트 스크립트는 해석하지 못한 이름을 추측하지 않고 `problems`에 보고한다.

## 4. 플립북과 모션벡터 프레임 보간

메타데이터: `flipbook_rows/cols`, `frame_count`, `recommended_fps`(기본 30), `loop`, `motion_vector_strength` S.

인코딩은 `R,G = 0.5 + disp/(2S)`다. disp는 **현재 프레임에서 다음 프레임까지의 이동량**이며 단위는 타일 UV, +V는 아래 방향이다. Normal 샘플러로 읽으면 `mv = sample.rg * S`가 된다.

재질에서의 보간(Unreal의 `Flipbook` 함수 대신 직접 구성하거나 엔진 제공 MV 플립북 함수에 같은 규약을 맞춘다):

```
f      = time * fps                    // 연속 프레임 번호
i0     = floor(f); i1 = i0 + 1 (loop면 mod N); t = frac(f)
uv0    = tileUV(i0, localUV); uv1 = tileUV(i1, localUV)
mv0    = SampleMV(uv0) * S             // 타일 UV 단위
c0     = SampleColor(tileUV(i0, localUV - mv0 * t))
c1     = SampleColor(tileUV(i1, localUV + SampleMV(uv1) * S * (1 - t)))
result = lerp(c0, c1, t)
```

- 오프셋은 **타일 내부 localUV**에 적용한 뒤 아틀라스 좌표로 변환한다. 아틀라스 UV에 직접 더하면 인접 타일을 샘플한다.
- 이 보간으로 30fps 원본을 슬로모션이나 높은 재생 속도에서도 부드럽게 쓸 수 있다. 대신 텍스처 샘플이 2→4회로 늘어나므로 작은 스프라이트·원거리·낮은 품질에서는 끈다.
- S가 크면 정밀도가 떨어진다(BC5 8비트 상당). 키트는 실측 99.5백분위 이동량으로 S를 정한다.

**알파 규약:** Color는 직선 알파다. Translucent 블렌드에 그대로 쓰고, Additive로 쓸 때는 `color*alpha`를 발광에 넣는다. 모든 타일 테두리는 알파 0으로 감쇠하므로(검사 항목 `max_tile_border_alpha`) 사각 경계가 보이지 않는다.

## 5. 플립북 효과별 내용

| 이름 | 루프 | 내용 | 사용 |
|---|---|---|---|
| `FB_FireBurst` | 아니오 | 백열 코어 섬광 → 덩어리진 팽창 화염(연소 팽창 + 와도) → 주황·검붉음으로 냉각 → 상승 연기. 마지막 프레임에서 완전히 사라짐 | 화염구 명중의 주 팽창. 섬광은 별도 Accent 스프라이트, 불티는 SparkDot 파티클 |
| `FB_SmokePuff` | 아니오 | 체적을 제한한 팽창 → 부드러운 구름 → 페이드. 중성 회색 | 잔연, 먼지, 착지 퍼프. 색은 재질에서 틴트 |
| `FB_FireLoop` | 예(크로스페이드) | 바닥 기준 불꽃 기둥 | 지속 화염, 횃불, 투사체 외피(속도 방향 정렬) |
| `FB_MagicWisp` | 예 | 회전하는 세 방출원이 남기는 나선 에너지 꼬리 | 시전 응축, 비전 코어 주변. Emissive + LUT로 원소 재색 |

## 6. 언제 무엇을 쓰는가 (판단표)

| 방식 | 선택할 때 | 피할 때 | 비용 특성 |
|---|---|---|---|
| 정적 카드 + 노이즈 패닝/침식 | 작은 입자, 불티, 가벼운 연무, 원거리, 연타 공격 | 화면을 크게 차지하는 화염·폭발 주형상(평평한 "솜 덩어리"가 됨) | 샘플 1~3회, 가장 저렴 |
| 플립북(시뮬레이션 베이크) | 화염·연기·폭발처럼 **시간에 따른 형태 변화**가 주정보이고 시점 변화가 작을 때 | 카메라를 크게 돌아보는 근접 히어로 샷, 상호작용이 필요한 유체 | 텍스처 메모리(2K RGBA + MV), 보간 시 샘플 2배 |
| 메시(+재질 UV 흐름) | 결정, 충격파, 소용돌이 셸, 파열 크라운, 지면 균열처럼 **선명한 실루엣**과 방향이 필요할 때 | 부드러운 체적 | 정점 수 + 투명 면적(오버드로) |
| 라이브 시뮬레이션(Niagara Fluids 등) | 실제로 장애물·바람에 반응해야 하는 시그니처 연출 | 다수 동시 발생, 모바일·저사양, MMO 대규모 전투 | GPU 시뮬레이션 + 렌더, 가장 비쌈 |

## 6-1. numpy만 있는 환경의 주문형 텍스처 (`fxkit_spell_textures.py`)

`fxkit_textures.py`는 numpy·scipy·Pillow를 모두 요구한다. 셋을 다 가진 Python이 없을 때(2026-11-14 ProjectN PC: Blender 내장 Python = numpy만, 시스템 Python = Pillow만) `scripts/fxkit_spell_textures.py`를 Blender 내장 Python으로 돌린다. PNG는 zlib으로 직접 쓰고, 같은 폴더에 `manifest.json`을 써서 `unreal_import_fxkit.py --manifest`로 그대로 가져온다.

| 이름 | 모양 | 용도 |
|---|---|---|
| `T_FX_StarFlare4` | 뜨거운 핵 + 가는 십자 광선 + 약한 대각선 | 방출·접점 "별" 섬광. 둥근 점(SparkDot)이 과노출 덩어리로 읽힐 때 |
| `T_FX_CelestialRing` | 이중 원 + 눈금 24개 + 네 방향 마름모 | 방출 링·작은 주문 문양(천구의 느낌). 평범한 충격파 링 대신 |

새 모양이 필요하면 이 파일에 `gen_<이름>(size, rng)`를 추가하고 `GENERATORS`에 등록한다(단일 채널 마스크, clamp).

## 7. 한계 (정직한 범위)

- **2D 시뮬레이션이다.** 3D 체적·자기 그림자·시점 의존 조명이 없다. 조명은 밀도 기울기에서 만든 가짜 람베르트와 위에서 내려오는 투과율이다. 근접 히어로 샷이나 카메라가 돌아보는 연출에는 Niagara Fluids(3D Gas)나 EmberGen/Houdini 베이크가 더 적합하다. 외부 도구는 비용·라이선스를 먼저 확인한다.
- **카드 반복:** 한 효과에 같은 플립북을 여러 장 쓰면 동일 패턴이 보인다. 시드 변형, 시작 프레임 랜덤, 회전·미러로 분산한다.
- **해상도:** FireBurst·SmokePuff는 128 시뮬레이션을 256 타일로 업스케일했으므로 근접에서 부드럽다. 근접용은 `--sim 256 --tile 256`(느림) 또는 4x4@1024 타일로 재생성한다.
- **현재 품질 평가(생성자 자체 판정):**
  - 화염 루프: 가장 쓸 만하다.
  - 폭발: 코어→주황→검붉음→연기 순서는 읽히지만 팽창 중반의 외곽 실루엣이 원형에 가깝다.
  - 연기 퍼프: 형태가 둥글고, 팽창 후 말림(billow) 움직임이 약하다.
  - 위습: 나선 꼬리가 보이지만 가장자리가 다소 각지다.
  - 엔진 화면에서 실제 카메라·크기·노출로 확인하기 전까지 아트 채택이 아니다.
- **검사기 범위:** `fxkit_check.py`는 POT, 타일 이음매, 알파 경계, 빈 프레임, 루프 연속성 같은 객관 항목만 검사한다. 아름다움이나 게임 가독성은 판정하지 않는다.

## 3D 연기와 6방향 조명 플립북 — 다음 단계 후보 (2026-12-25, `pending-validation`)

지금 키트의 가장 큰 한계는 **2D 시뮬 + 가짜 조명**이라 연기·폭발의 윤곽이 둥글고 빛 방향에 반응하지 않는 점이다. 설치된 Blender 5.2.1만으로 원본 데이터를 만들 수 있음을 소규모로 확인했다.

- **확인함**(헤드리스 CPU, Mantaflow 해상도 48, 16프레임, 128px, 1프레임 렌더): 태양광 6개를 라이트 그룹 6개로 나누면 한 번의 렌더에서 방향별 연기 조명 6장이 나온다. Vector 패스는 연기에서 0이므로, `velocity` 격자를 밀도 가중 발광으로 렌더해 속도를 얻는다.
- **아직 안 함:** 아틀라스 묶기, 속도를 위 §4의 타일 UV 인코딩으로 변환, Unreal 표시. 화면 품질이 좋아졌다는 근거는 없다.
- **Unreal 쪽:** 재질 함수 `FlipBook_MotionVectors`는 엔진에 있다. 6방향 조명 재질은 UE 5.9에서 찾지 못했으므로 빛 방향을 넘겨받는 전용 재질이 필요하다([구성 사례](https://realtimevfx.com/t/solved-6-way-lightmap-smoke-in-unreal/13844)). Niagara Baker에도 6방향·모션벡터 전용 출력은 보이지 않았다.
- **첫 실험:** 화염구 명중 연기 한 장을 새 플립북으로 바꿔 같은 카메라에서 낮·밤, 빛 앞·뒤를 비교한다. 텍스처 메모리와 GPU ms도 잰다. 같은 장면에서 Niagara Fluids 3D 가스(beta) → Baker 결과와 비교한다.
- **메시 플립북:** 베기 초승달, 얼음 파열, 물 왕관, 불 혀처럼 형태가 매 프레임 바뀌는 것은 Blender 시뮬레이션 존·SDF로 12~24개 메시를 만들어 Niagara에서 교체한다. 미실험이다. 정점 수가 바뀌는 시뮬을 VAT 하나로 묶는 일은 무료 [OpenVAT](https://github.com/sharpen3d/openvat)로는 안 되고 Houdini Labs VAT의 Dynamic Remeshing 방식이 필요하다.

전문 도구의 가격·조건과 도입 순서는 [전문가 툴 판단표](professional-tools.md)에 있다.
