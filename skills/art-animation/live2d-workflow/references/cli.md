# live2d-forge CLI 참고

원본: https://github.com/pengx17/live2d-forge README (2026-12-12, 5557c63). 버전이 바뀌면 `live2d-forge --help`가 기준이다.

## 설치

### 미리 빌드된 바이너리 (권장)

[Releases](https://github.com/pengx17/live2d-forge/releases)에서 `darwin-arm64`, `linux-x86_64`, `linux-arm64`, `windows-x86_64` 압축 파일을 받는다.

```bash
# 예: macOS Apple Silicon (버전·대상은 Releases에서 확인)
curl -fsSL https://github.com/pengx17/live2d-forge/releases/latest/download/live2d-forge-v0.1.0-darwin-arm64.tar.gz | tar -xz
./live2d-forge-v0.1.0-darwin-arm64/live2d-forge --help
```

### 소스 빌드

- Pion 툴체인(`pionc`, `qbe`, `libpionrt.a`). 고정 커밋은 저장소의 `toolchain.toml`.
- 선택: `cwebp`(작은 손실 WebP 텍스처; 없으면 무손실 WebP로 자동 대체), Node.js 22+.

```bash
pionc test
pionc build --release -o ./live2d-forge
```

### Windows 11 x64 (PowerShell)

- Git for Windows + 64비트 MinGW-w64(검증: LLVM-MinGW UCRT, Clang 20.1.5)를 `PATH`에. 컴파일러 부트스트랩에 Python 3 필요.

```powershell
& "$env:ProgramFiles\Git\bin\bash.exe" scripts/bootstrap-windows.sh
$env:Path = "$HOME\.cache\pion-toolchain\bin;$env:Path"
pionc doctor --json
pionc test
pionc build --release -o live2d-forge.exe
.\live2d-forge.exe prep .\portrait.png -o .\clean.png --vlm off
.\live2d-forge.exe build .\avatar.psd -o .\avatar.k2d --orig .\clean.png
```

- 부트스트랩만 Git Bash를 쓰고, 실행은 PowerShell·cmd에서 바로 된다. 온라인 백엔드는 `curl.exe`나 `codex.exe` 같은 제공자 CLI를 쓴다.
- 사내 프록시가 자체 CA를 쓰면 `CURL_CA_BUNDLE`에 PEM 경로를 지정한다.
  인증서 폐기 확인 정보를 못 받아 막히면 테스트하는 동안만 `$env:FORGE_SSL_REVOKE_BEST_EFFORT = "1"`(CA 번들을 지정했을 때만 작동, 폐기 확인이 약해짐), 끝나면 `Remove-Item Env:FORGE_SSL_REVOKE_BEST_EFFORT`.

## 명령 6개

어느 폴더에서든 `입력 → 출력`으로 동작한다(저장소에 묶여 있지 않음).

| 명령 | 형식 | 하는 일 |
|---|---|---|
| `prep` | `prep IMG -o RGBA.png [--matte PNG] [--vlm auto\|off]` | 배경 제거(밝은색 보호), 1024 RGBA 정규화, 입구 VLM 검사 |
| `decompose` | `decompose RGBA.png -o OUT.psd --backend nb3\|seethrough [옵션]` | nb3 분리(`--stage all\|stage0\|plan\|split\|assemble`, `--work-dir`) 또는 See-through 레이어를 2K PSD로 조립 |
| `build` | `build IN.psd -o OUT.k2d [--orig RGBA.png] [--no-pack] [--quality 94] [--lossless]` | 백엔드 자동 감지, 얼굴 윤곽, 머리카락 흐름 필드, 두 갈래 입 변형, 팔·가슴·액세서리 물리, `.k2d` 묶기 |
| `verify` | `verify IN.psd [--orig RGBA.png] [--vlm auto\|off] [--self-test]` | 32개 픽셀·기하 검사 + VLM 시각 검토(`--vlm-art`, `--vlm-rig`, `--vlm-overlay`) |
| `run` | `run IMG -o OUT.k2d [--backend nb3\|seethrough] [--work-dir DIR] [--skip-prep] [--skip-verify] [--vlm auto\|off]` | prep → decompose → build → verify 한 번에. 중간 파일은 기본 `.avatar_forge/` |
| `probe` | `probe FILE` (png, jpg, webp, psd, k2d) | 크기·알파, PSD 레이어 트리, `.k2d` 메타데이터·SHA 확인 |

See-through 전용: `--seethrough-dir`, `--seethrough-head-dir`.
그 밖에 소스에 있는 옵션(버전에 따라 다름, `--help`로 확인): `--open-mouth-png`, `--back-hair-clean`, `--back-cape-clean`, `--no-bust-physics`, `--single-headwear`, `--studio-parts-dir`, `--provider`, `--effort`.

- `--vlm off`는 시각 검토만 끈다. `--skip-verify`를 주지 않으면 두 백엔드 모두 `audit/integrity.json`을 쓴다.
- 무결성 검사 실패 시 종료 코드가 0이 아니고, PSD·K2D는 확인용으로 남는다.

## 환경 변수

| 변수 | 쓰는 곳 | 기본값 |
|---|---|---|
| `GEMINI_API_KEY` | `--backend nb3`, `--vlm auto\|gemini`, `tools/gen_guides.mjs` | 없음 |
| `NB3_MODEL` | `--backend nb3` | `gemini-nano-banana-3` |
| `GEMINI_CRITIC_MODEL` | `verify/prep --vlm gemini` | `gemini-3.5-flash` |
| `OPENAI_API_KEY` | `verify/prep --vlm auto\|openai` | 없음 |
| `OPENAI_CRITIC_MODEL` | `verify --vlm openai` | `gpt-4o` |

`--vlm auto`인데 키가 없으면 로그인된 로컬 멀티모달 CLI(`codex`, `claude`, `agy`)를 찾는다.

## 여러 캐릭터 일괄 처리

`characters.json`(캐릭터 등록부, 항목마다 `pipeline: "seethrough" | "nb3"`)으로:

```bash
./live2d-forge build --manifest characters.json --chars char_a char_b --force
./live2d-forge verify --manifest characters.json --chars char_a
```

## See-through Colab 스크립트

```bash
bash colab/run_seethrough_colab.sh CHAR_ID INPUT.png [steps=18] [depth_mode=marigold_fast] [head_steps=auto] [anime]
```

- `depth_mode`: `marigold_fast`(1스텝 512px, 빠름) / `marigold`(768px) / `none`.
- `head_steps=auto`: steps가 16 이상이면 steps−4.
- `anime`: 얼굴 크롭을 Real-ESRGAN x4plus_anime_6B로 키워 분리 → 눈·입 선명.

## 보조 도구 (Node 22, 핵심 CLI 밖)

```bash
node tools/gen_guides.mjs --mode open-mouth --input clean.png -o open_mouth.png      # 입 벌린 가이드 그림
node tools/gen_guides.mjs --mode back-hair --input clean.png --back-hair raw_backhair.png -o backhair_clean.png
node tools/gen_guides.mjs --mode art --desc "anime portrait..." -o portrait.png      # 원본 그림 생성
node tools/voice/gen_voice.mjs --char-id my_char --label "My Char" --out-dir stage   # 대사 음성
```

모두 `GEMINI_API_KEY`를 쓴다.
