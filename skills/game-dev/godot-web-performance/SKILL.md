---
name: godot-web-performance
description: Godot 4 게임을 웹(HTML5, WebGL2)으로 내보낼 때 첫 로딩을 줄이거나(청크로 나눈 PCK, 경량 엔진 템플릿, 서비스 워커), 전투·플레이 중 끊김(셰이더 컴파일, 첫 불러오기)을 없애거나, 드로우 콜·삼각형·VRAM을 측정하고 화질을 지키며 최적화할 때 사용. godot web export slow loading, pck split, chunked download, shader stutter, shader warmup, PSO cache web, custom export template, wasm size, draw calls, triangles, MultiMesh culling, texture A/B, 로딩 느림, 끊김, 최적화.
metadata:
  category: game-dev
  tags: [godot, godot4, web, html5, webgl2, wasm, pck, loading, 로딩, performance, 성능, shader, 셰이더, warmup, export-template, optimization, 최적화, 측정]
  version: 1.1.0
  status: stable
  source: "https://github.com/kosj/rune-bastion-defence (docs/PERFORMANCE.md)"
---

# Godot 웹 내보내기 성능 (로딩·끊김·측정)

Godot 4.7.2 Compatibility 렌더러 3D 타워 디펜스 'Rune Bastion'(kosj/rune-bastion-defence)을 웹으로 내며 측정하고 고친 것을 정리했습니다.
수치는 그 게임 기준이고(본문에 표시), 방법과 함정은 다른 Godot 웹 게임에도 그대로 씁니다.

## 언제 쓰나

- "웹 빌드 첫 로딩이 너무 길어", "타이틀까지 40초", "pck가 너무 커"
- "처음 타워 지을 때/적 처음 나올 때 멈칫해", "셰이더 끊김", "PSO 캐시 같은 거 없어?"
- "wasm 줄일 수 있어?", "엔진 빌드 직접 해야 해?"
- "드로우 콜·삼각형 재 줘", "폰에서 느려", "텍스처 줄여도 돼?"

## 준비물

- Godot 프로젝트와 같은 버전의 에디터(헤드리스로 돌림), Python 3, gcc(셰이더 심), Xvfb(삼각형·드로우·컴파일 측정에 화면 필요)
- 브라우저 측정: Playwright + 헤드리스 크롬
- 엔진 템플릿을 직접 빌드하려면: 같은 버전 Godot 소스, Emscripten(공식 템플릿과 같은 버전), SCons. CI에서 약 40분
- 이 스킬의 도구
  - `scripts/shader_compiles.sh`, `scripts/glshim.c`, `scripts/glc_sum.py`: GL 셰이더 프로그램이 언제 몇 개 컴파일되는지 센다
  - `scripts/check_classes.py`: 경량 템플릿에서 뺀 기능의 클래스를 게임이 쓰면 실패
  - `scripts/texab_cmp.py`: 텍스처를 줄인 전후 화면의 PSNR과 바뀐 픽셀 비율
  - `scripts/itch_package.py`, `scripts/itch_frame_test.py`: 아래 청크 로더 빌드를 itch.io ZIP으로 바꾸고, 다른 출처 iframe + CDN gzip으로 시험
  - `assets/engine/`: 경량 템플릿 빌드(`build_template.sh`, `template_key.sh`, `web_template.env`)와 엔진 패치(`patches/gles3-lazy-shader-variants.patch`)
  - `assets/chunked-loader/`: 청크 로더 참고 구현(청크 정의 `pack_chunks.gd`, 게임 쪽 `content.gd`, 빌드 `split_pck.py`, 페이지 `package_web.py`·`shell.html`·`sw.js`, 워밍업 `shader_warmup.gd`, 청크 흉내 검사 `check_chunks.sh`, 브라우저 측정·스모크 테스트 `browser_test.py`). 'Rune Bastion'의 것 그대로라 화면 이름, 클릭 좌표, 표시 이름은 새 게임에 맞게 고쳐 쓴다

## 작업 순서

1. **먼저 잰다.** 감으로 고치지 않는다. 무엇을 어떻게 재는지와 함정은 [references/measurement.md](references/measurement.md).
   - 로딩: 헤드리스 크롬 타임라인(게임이 `console.log`로 표시를 찍게 하고 시각을 모은다). **회선 제한을 걸 때는 서비스 워커를 끈다**(워커 요청은 제한을 안 받는다).
   - 실행: 네이티브 `perf` 한 줄(프레임 시간·드로우·삼각형·VRAM), 브라우저 메인 스레드 시간, WebGL 드로우 콜 수.
   - 끊김: 소프트웨어 GL(llvmpipe, SwiftShader)로는 시간이 아니라 **개수**로 잰다(`scripts/shader_compiles.sh`).
2. **첫 로딩: 큰 덩어리를 쪼갠다.** [references/chunked-loading.md](references/chunked-loading.md)
   - core(타이틀에 필요한 것) / 메뉴 / 첫 판 / 나머지로 나누고, **청크 정의는 한 파일**에서 한다(빌드·페이지·게임이 모두 읽음).
   - 화면마다 필요한 청크를 기다린 뒤 에셋을 부른다. 에셋 로더는 '없음'을 캐시하지 않는다(청크가 나중에 온다).
   - 빌드가 예산 초과와 '이른 청크가 늦은 청크를 경로로 참조'를 발견하면 멈춘다. 헤드리스로 청크 일부만 온 상태를 흉내 내 '없는 청크 에셋 호출'을 잡는다(`assets/chunked-loader/check_chunks.sh`, 하나라도 있으면 실패).
   - 3D 타이틀은 청크가 오기 전까지 미리 렌더링한 그림을 보여 준다(`godot-title-diorama` 스킬).
3. **엔진을 줄인다.** [references/engine-template.md](references/engine-template.md)
   - 쓰지 않는 모듈(물리, 내비, XR, 네트워크, mp3, 정규식 …)을 뺀 템플릿: 'Rune Bastion' 기준 gzip 10.1 → 7.3MB.
   - 같은 엔진 버전·같은 Emscripten·같은 최적화로 빌드한다(템플릿과 에디터 버전이 다르면 동작하지 않는다).
   - `scripts/check_classes.py <godot 소스>`를 빌드 전에 돌린다. 뺀 기능의 클래스를 이름으로만 써도 웹에서 스크립트가 컴파일되지 않는다.
4. **끊김: 셰이더를 미리 컴파일한다.** [references/shader-warmup.md](references/shader-warmup.md)
   - WebGL2에는 프로그램 바이너리가 없어 PSO 캐시를 못 쓴다. 로딩 화면 뒤에서 판에 나올 수 있는 것을 **모두 한 번씩 그린다**.
   - 프로그램 = 재질 셰이더 x 패스 x 특수화(전방향 조명이 닿는지, 그림자 …). 조명을 켠 프레임과 끈 프레임을 둘 다 그린다.
   - `scripts/shader_compiles.sh`로 플레이 중 컴파일이 0인지 확인한다(워밍업 뒤에 하나라도 컴파일하면 종료 코드 1). 새 이펙트·투사체·재질을 넣을 때마다 다시 잰다.
   - (선택) 엔진 패치로 쓰이지 않는 기본 특수화 선컴파일을 건너뛴다. 이때 웹의 셰이더 캐시 설정도 함께 끈다(둘 중 하나만이면 효과 없음).
5. **그리는 양을 줄이되 화질은 지킨다.** [references/quality.md](references/quality.md)
   - 삼각형이 많으면 무엇이 쓰는지 먼저 본다(그룹별로 숨겨 차이를 잰다, 그림자 패스 몫 따로).
   - 큰 MultiMesh는 칸으로 나눈다: 경계 상자 하나로 컬링·LOD를 정하므로 맵 전체 상자면 화면 밖·캐스케이드마다 다 그린다.
   - 텍스처·메시를 줄이면 가장 가까운 줌·고해상도에서 전후를 비교한다(`scripts/texab_cmp.py`, 기준 50dB 이상, 8단계 넘게 바뀐 픽셀 0.1% 미만).
   - 폰 웹: 깊이 프리패스를 끈다(WebGL은 GPU 이름을 가려 Godot가 모바일 GPU를 못 알아본다).
6. **의도 기반 미리 불러오기.** 플레이어가 판을 고르는 순간(브리핑 카드 열기) 그 판의 모델을 프레임마다 조금씩 불러 둔다. 화면이 바뀌면 취소한다.
7. **게시 전 스모크 테스트.** 헤드리스 크롬으로 타이틀 → 청크 도착 → 판 시작 → 조작 → 일시정지까지 돌리고 오류가 하나라도 있으면 게시하지 않는다(`assets/chunked-loader/browser_test.py <빌드 폴더> <출력 앞머리> 1280 720 --play --nosw --smoke`).
   itch.io에 낼 때는 `scripts/itch_package.py`로 ZIP을 만들고 `scripts/itch_frame_test.py`로 다른 출처 iframe에서 시험한다(itch CDN이 gzip을 다시 씌운다: `game-dev/itch-io-html5-release`).

## 관문

앞 단계의 관문을 통과하기 전에는 다음 단계로 넘어가지 않는다.

| 단계 | 통과 기준 | 확인 방법 |
|---|---|---|
| 1 측정 | 로딩 타임라인과 실행 중 수치(프레임·드로우·삼각형·VRAM)를 고치기 전에 기록했다. 회선 제한 측정은 서비스 워커 없이 했다 | 측정 표(references/measurement.md 형식) |
| 2 청크 | 청크 예산을 넘지 않고, 이른 청크가 늦은 청크를 참조하지 않으며, 청크 일부만 온 상태에서 없는 에셋 호출이 0 | 빌드(`assets/chunked-loader/split_pck.py` 예산 검사), `assets/chunked-loader/check_chunks.sh`, 임포트 설정대로 압축됐는지 `scripts/check_imports.py --fix` |
| 3 엔진 | 뺀 기능의 클래스를 쓰는 곳이 0이고, 템플릿이 에디터와 같은 버전 | `scripts/check_classes.py` |
| 4 셰이더 | 워밍업 뒤 플레이 중 GL 프로그램 컴파일 0 | `scripts/shader_compiles.sh` |
| 5 화질 | 줄인 텍스처·메시가 50dB 이상, 8단계 넘게 바뀐 픽셀 0.1% 미만 | `scripts/texab_cmp.py` |
| 6 게시 | 브라우저 스모크 테스트 오류 0, itch ZIP은 iframe 시험 통과 | `assets/chunked-loader/browser_test.py --smoke`, `scripts/itch_frame_test.py` |

## 확인 목록

- [ ] 고치기 전·후 수치를 같은 방법으로 쟀다(같은 해상도, 같은 장면, 서비스 워커 끔)
- [ ] 청크 정의가 한 파일에 있고 빌드·페이지·게임이 그 파일을 읽는다
- [ ] 빌드 폴더에 `.gdignore`가 있다(없으면 다음 빌드가 이전 결과물의 그림을 게임에 넣음)
- [ ] main에 푸시한 뒤 CI가 성공했는지 봤다(`gh run list -L 1`)
- [ ] 에셋 로더가 '없음'을 캐시하지 않는다
- [ ] `await` 뒤에 씬이 아직 트리에 있는지 확인한다(비동기 짓기 중 씬 전환)
- [ ] 새 이펙트·투사체·재질을 워밍업에 넣었고 플레이 중 컴파일이 0이다
- [ ] 웹 셰이더 캐시 설정과 엔진 패치를 함께 바꿨다(패치를 쓸 때)
- [ ] 폰 웹에서 깊이 프리패스를 껐다
- [ ] 화질 기준 미달인 축소(노멀·ORM·건물 albedo 절반 등)는 하지 않았다

## 참고 자료

- [references/measurement.md](references/measurement.md): 측정 방법, 도구별 함정, 'Rune Bastion' 측정값
- [references/chunked-loading.md](references/chunked-loading.md): 청크 로더 구조와 참고 구현 읽는 법, PCK 형식 메모
- [references/shader-warmup.md](references/shader-warmup.md): 워밍업 순서, 컴파일 세기, 엔진 패치
- [references/engine-template.md](references/engine-template.md): 경량 템플릿 옵션과 안전장치
- [references/quality.md](references/quality.md): 화질 기준, 메시 예산, MultiMesh 칸 나누기, 해 보고 버린 것
