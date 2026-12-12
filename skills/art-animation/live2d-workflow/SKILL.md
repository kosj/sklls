---
name: live2d-workflow
description: 일러스트 한 장을 움직이는 Live2D 스타일 캐릭터로 만들 때 사용. Live2D Forge(live2d-forge CLI)로 파츠 분리, 레이어 PSD, 가려진 부분 채우기, 자동 리깅과 머리카락·팔 물리, 립싱크, 품질 검사, .k2d 출력, WebGPU 웹 플레이어 임베드까지. live2d, auto rig, psd layer split, vtuber avatar, single image to live2d.
metadata:
  category: art-animation
  tags: [live2d, live2d-forge, rigging, auto-rig, psd, layer-decomposition, k2d, webgpu, lip-sync, face-tracking, vtuber, nano-banana, see-through, gemini]
  version: 1.0.0
  status: stable
  source: "https://live2d-workflow.pages.dev/ (→ https://live2d-forge.pages.dev/), https://github.com/pengx17/live2d-forge (MIT, 2026-12-12 기준 5557c63)"
---

# 일러스트 한 장 → Live2D 스타일 캐릭터 (Live2D Forge)

Live2D Forge는 애니풍 초상화 한 장을 받아 **레이어 PSD(2K)**, 한 파일짜리 캐릭터 묶음 **`.k2d`(약 1.2–2.0MB)**,
브라우저에서 60fps로 움직이는 **WebGPU 아바타**까지 만드는 오픈소스(MIT) 도구다.
CLI 하나(`live2d-forge`, Pion 언어로 만든 단일 바이너리)가 로컬 작업을 모두 하고, 파츠 분리만 외부 모델(API 또는 GPU)을 쓴다.

> 공식 Live2D Cubism 제품이 아니다. Cubism SDK를 쓰지 않고, 결과물은 `.moc3`가 아니라 `.k2d`다.
> Cubism Editor에서 직접 리깅하려면 이 도구의 **레이어 PSD만** 가져다 쓴다.

## 언제 쓰나

- 캐릭터 그림 한 장으로 눈 깜박임·고개 돌리기·머리카락 흔들림·말하는 입이 있는 아바타를 만들고 싶다.
- Live2D용으로 그림을 파츠별 레이어 PSD로 나누는 작업을 자동화하고 싶다.
- 웹페이지·게임에 움직이는 캐릭터를 넣고 싶다(WebGPU, 필요하면 WebGL2 대체 플레이어).
- 버튜버식 웹캠 얼굴 추적, 음성 립싱크를 붙이고 싶다.

맞지 않는 경우: 실사풍·반실사 캐릭터, 팔을 크게 흔드는 동작, 극단적인 고개 각도가 필요한 경우(아래 한계 참고).

## 전체 흐름

```
그림 → prep(배경 제거·정규화·입구 검사) → decompose(파츠 분리 → 2K PSD)
     → build(자동 리깅·물리·입 모양 → .k2d) → verify(32개 픽셀 검사 + VLM 시각 검토)
     → 실패하면 decompose로 돌아감 / 통과하면 .k2d + .psd 전달 → 웹 스테이지에 올림
```

## 준비물

1. **CLI 바이너리**: [Releases](https://github.com/pengx17/live2d-forge/releases)에서 플랫폼별 파일(darwin-arm64, linux-x86_64, linux-arm64, windows-x86_64)을 받는다.
   소스 빌드는 Pion 툴체인이 필요하다 → `references/cli.md`.
2. **파츠 분리 백엔드 하나** (아래 표에서 고름)
   - `nb3`: `GEMINI_API_KEY` 필요, GPU 불필요
   - `seethrough`: Colab 무료 GPU(T4/L4) 또는 24GB 로컬 GPU, API 비용 없음
3. **시각 검토(VLM)용 키** (선택): `GEMINI_API_KEY` 또는 `OPENAI_API_KEY`. 없으면 로그인된 로컬 CLI(`codex`, `claude`, `agy`)를 자동으로 찾는다. 다 없으면 `--vlm off`.
4. **원본 그림**: 애니풍, 정면에 가까운 상반신, 머리카락·손이 얼굴을 크게 가리지 않는 것. 투명 배경이면 그대로 통과하고, 아니면 prep이 배경을 지운다.
5. (선택) Node.js 22+ — 로컬 스테이지·헤드리스 QA·보조 도구용. `cwebp`가 있으면 `.k2d` 텍스처가 더 작아진다.

## 백엔드 고르기

| | `--backend nb3` | `--backend seethrough` |
|---|---|---|
| 필요한 것 | GPU 없음, `GEMINI_API_KEY` | Colab 무료 GPU 또는 24GB GPU, API 비용 0 |
| 레이어 수 | 약 35–60 | 약 31–37 |
| 잘하는 것 | 눈·머리 가닥·액세서리를 잘게 분리 | 비용 없음, 여러 캐릭터 일괄 처리, 뒷머리를 한 장으로 자연스럽게 |
| 방식 | 지각 맵 5종(clay, depth, normal, metallic, part_seg) 생성 → 원본에서 직접 잘라 한 번에 6장 이하씩 분리(single-hop) → 앞뒤 순서 자동 결정 | 몸 전체 + 얼굴 2배 확대 분리, Real-ESRGAN 업스케일, Marigold 깊이 → 6단계 PSD 조립 |

`build`는 PSD가 어느 백엔드에서 왔는지 스스로 알아낸다. 뒤 단계에서 따로 지정할 필요 없다.

## 작업 순서

### A. nb3 (GPU 없이)

```bash
export GEMINI_API_KEY="..."
# 한 번에
./live2d-forge run portrait.png -o avatar.k2d --backend nb3

# 단계별 (중간에 끊겨도 같은 --work-dir로 이어서 실행 가능)
./live2d-forge prep portrait.png -o clean.png --vlm auto
./live2d-forge decompose clean.png -o avatar.psd --backend nb3 --work-dir ./nb3_work
./live2d-forge build avatar.psd -o avatar.k2d --orig clean.png
./live2d-forge verify avatar.psd --orig clean.png --vlm auto
./live2d-forge probe avatar.k2d
```

- 그림을 바꿨으면 `--work-dir`도 새 폴더로. 같은 폴더를 쓰면 `stage0/orig_2k.png`와 비교해 이전 결과를 재사용한다.
- `decompose --stage all|stage0|plan|split|assemble`로 특정 단계만 다시 돌릴 수 있다.
- `nb3_pack.json`의 `source_underlay_px`가 전경의 1% 이상이면 `review_attachment`가 켜진다. 정적 검사가 통과해도 움직였을 때 그 영역(소품 등)을 눈으로 확인한다. 복원된 소품에는 별도 관절이 없다.

### B. See-through (무료 GPU)

```bash
./live2d-forge prep portrait.png -o clean.png --vlm auto
# Colab/로컬 GPU에서: ./seethrough_out, ./seethrough_head 생성
bash colab/run_seethrough_colab.sh my_char clean.png        # [steps=18] [depth=marigold_fast|marigold|none] [head_steps] [anime]
./live2d-forge run clean.png -o avatar.k2d --backend seethrough --skip-prep \
  --seethrough-dir ./seethrough_out --seethrough-head-dir ./seethrough_head --vlm auto
```

- 배경이 불투명한 그림은 먼저 `colab/run_birefnet_colab.sh`로 고해상도 알파 매팅을 해도 된다.
- 6번째 인자 `anime`를 주면 얼굴을 Real-ESRGAN anime 4배로 키워 분리해서 눈·속눈썹·입이 선명해진다.

### C. 결과 확인과 수정

1. `verify`가 0이 아닌 종료 코드를 내면 실패다. PSD와 `.k2d`는 남아 있으니 `audit/integrity.json`에서 어느 검사가 실패했는지 본다.
2. 분리 문제(앞뒤 순서 뒤집힘, 목·가슴 이음매, 머리카락 조각)면 decompose부터 다시. 원본 그림 문제(가림, 반투명 옷, 테두리 번짐)면 prep 단계에서 그림을 바꾼다.
3. 입 벌린 모양·뒷머리가 부자연스러우면 보조 도구로 가이드 그림을 만든다:
   `node tools/gen_guides.mjs --mode open-mouth|back-hair|art ...` → `references/cli.md`.
4. 자세한 검사 목록과 VLM 검토 옵션 → `references/quality-gates.md`.

### D. 웹에 올리기

```js
import { K2DStagePlayer } from "./stage/k2d/k2d_stage_player.js";
const bytes = new Uint8Array(await (await fetch("./avatar.k2d")).arrayBuffer());
const player = await K2DStagePlayer.fromBytes(document.querySelector("canvas"), bytes);
player.setParameter("ParamAngleX", 12);   // 매 프레임: update(dt) → draw()
```

- Chrome·Edge·Safari 26+ 의 WebGPU가 필요하다. WebGL2 대체는 기본 제공되지 않으니, 필요하면 LivLiv Player(Apache-2.0)로 `.k2d`/PSD를 재생한다.
- 파라미터 이름, 스테이지 URL 옵션, 얼굴 추적·립싱크 → `references/stage-player.md`.

## 확인 목록

- [ ] 원본 그림 사용 권리가 있다(타사 캐릭터는 비상업 기술 시연 외에는 쓰지 않는다)
- [ ] prep 입구 검사(구도·가림·리깅 가능성) 통과
- [ ] `verify` 32개 검사 통과, `--vlm auto` 검토에서 막히는 문제 없음
- [ ] `nb3`라면 `review_attachment` 경고를 움직여 보며 확인
- [ ] 스테이지에서 고개 좌우·눈 깜박임·입 모양(아·이·우·에·오)·머리카락 흔들림을 직접 확인
- [ ] 휴대폰 크기(390×844)에서도 확인
- [ ] 배포 페이지에 도구·모델 출처 표기(MIT 등 라이선스, `references/pipeline-internals.md`의 출처 표)

## 한계 (알고 시작할 것)

- 가려진 부분(눈꺼풀 안, 입 속, 뒷머리, 반대쪽 소매)은 모델이 추측해 채운다. 크게 움직일수록 추측한 부분이 더 드러난다.
- 팔은 대기 동작만 된다(손 흔들기 없음). 미세 표정은 기본 빌드에 들어가 있지 않다.
- 극단적인 각도에서는 2.5D 조명이 약해지고, 고개를 크게 돌리면 이마가 늘어난다.
- 애니풍 전용. 반실사 캐릭터는 지원 대상에서 뺐다.
- 시도했다가 버린 방식(여러 번 이어 분리하기, LivePortrait/THA4 직접 구동, 격자 변형, 파츠별 다시 그리기 등) → `references/pipeline-internals.md`.

## 참고 파일

- `references/cli.md` — 6개 명령의 옵션, 환경 변수, 설치·소스 빌드(Windows 포함), 여러 캐릭터 일괄 처리, 보조 도구
- `references/quality-gates.md` — 32개 픽셀 검사, VLM 시각 검토, 자가 테스트, 공개 전 검사(release gate)
- `references/stage-player.md` — WebGPU 플레이어 API, 파라미터 이름, URL 옵션, 얼굴 추적·음성·립싱크, 로컬 스테이지 띄우기
- `references/pipeline-internals.md` — 단계별 내부 동작(레이어 구성, 리그 구조), 버린 방식, 출처·라이선스
