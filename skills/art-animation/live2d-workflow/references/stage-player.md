# WebGPU 스테이지와 `.k2d` 임베드

## 요구 사항

- WebGPU 브라우저: Chrome, Edge, Safari 26+. 휴대폰 지원.
- WebGL 대체 없음. WebGL2가 필요하면 [LivLiv Player](https://github.com/livliv-dev/player)(`@livliv-dev/player/import`, Apache-2.0)로 `.k2d`(두 갈래 입 메시 포함)나 2K PSD를 재생한다.
  LivLiv에서도 립싱크, MediaPipe 얼굴 추적, `.livliv` 내보내기가 된다.
- 플레이어 파일: 저장소의 `stage/k2d/` (순수 WebGPU/WGSL). JS CPU 1ms/프레임 미만, 기본 60fps 상한.

## 기본 사용

```js
import { K2DStagePlayer } from "./stage/k2d/k2d_stage_player.js";

const bytes = new Uint8Array(await (await fetch("./avatar.k2d")).arrayBuffer());
const player = await K2DStagePlayer.fromBytes(document.querySelector("canvas"), bytes);

function frame(t) {
  player.setParameter("ParamAngleX", 12);  // 입력(마우스·얼굴 추적·대사)에 따라 매 프레임 설정
  player.update(1 / 60);
  player.draw();
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
```

## 주요 파라미터 이름

Live2D 관례와 같은 이름을 쓴다. 범위는 플레이어 소스(`stage/k2d/`)에서 확인한다.

- **얼굴 방향**: `ParamAngleX`, `ParamAngleY`, `ParamAngleZ`
- **몸**: `ParamBodyAngleX`, `ParamBodyAngleY`, `ParamBodyAngleZ`, `ParamBodyLean`
- **눈**: `ParamEyeBallX`, `ParamEyeBallY`, `ParamEyeLSmile`, `ParamEyeRSmile`
- **눈썹**: `ParamBrowLY`, `ParamBrowRY`, `ParamBrowLAngle`, `ParamBrowRAngle`, `ParamBrowLForm`, `ParamBrowRForm`
- **입**: `ParamMouthOpenY`, `ParamMouthForm`, `ParamMouthX`, `ParamJawOpen`, `ParamMouthFunnel`, `ParamMouthPuckerWiden`, `ParamMouthPressLipOpen`
- **모음(립싱크)**: `ParamA`, `ParamI`, `ParamU`, `ParamE`, `ParamO`
- **볼**: `ParamCheek`

## 스테이지 URL 옵션 (`/stage/`)

| 옵션 | 뜻 |
|---|---|
| `?char=ID` | 캐릭터 고르기 |
| `?fps=60\|120\|0` | 프레임 상한(0 = 화면 주사율 그대로) |
| `?hairFlow=0\|1\|1.5` | 머리카락 흐름 탄성 끄기·배율 |
| `?acting=0` | 대기 중 미세 표정 연출 끄기 |
| `?dynOutline=0` | 화면 공간 턱선 윤곽 끄기 |
| `?debug=1` | 머리카락 사슬, 척추, 팔다리, 진자 표시 |

## 스테이지가 해 주는 것

- **조명**: 4채널 PBR 재조명(normal, depth, material, 원본)
- **머리 회전**: 진짜 3D 두개골 투영, 고개를 돌리면 구 모양으로 부피가 이동
- **머리카락**: 붓질 방향 흐름 필드, 노드 4개 연쇄 S자 파동(뿌리→끝 위상 지연, 끝 2배 오버슈트)
- **입**: 두 갈래 입 변형(윗입술·아랫입술·입 안)
- **윤곽**: 동적 턱선 잉크
- **시선**: 양안 시선(눈이 한곳으로 몰리지 않게)
- **물리**: 팔(2본 FK)·소매·치마 끝·가슴·귀걸이 진자
- **얼굴 추적**: 웹캠 MediaPipe Face Landmarker(로컬 WASM, blendshape 52개, `stage/face-track.js`)

## 음성·립싱크·대화

- 대사 음성: Gemini TTS로 생성(`tools/voice/gen_voice.mjs`, `GEMINI_API_KEY`).
- 파형에서 모음 A/I/U/E/O 입 모양 곡선과 문장별 감정 곡선을 뽑아 파라미터로 재생한다.
- 실시간 대화 데모는 Gemini Live WebSocket을 쓴다.
- 브라우저 자동 재생 제한 때문에 소리는 사용자가 재생을 눌러야 나온다.
- 타사 공식 캐릭터에는 음성 합성을 붙이지 않는 것이 원 프로젝트의 원칙이다.

## 로컬에서 스테이지 띄우기 (Node 22+)

```bash
node tools/fetch_stage_extras.mjs --models   # 빠진 데모 묶음 받기(stage/manifest.json으로 확인)
node scripts/site.mjs sync
node scripts/site.mjs qa                      # 헤드리스 WebGPU 물리·i18n 검사
node scripts/site.mjs serve 8798              # http://127.0.0.1:8798/stage/
```

- 브라우저 경로를 바꾸려면 `CHROME_PATH`를 지정한다.
- 배포는 Cloudflare Pages로 한다: `node scripts/site.mjs deploy --project 프로젝트 --branch main`(wrangler 4.x).
