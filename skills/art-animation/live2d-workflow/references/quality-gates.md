# 품질 검사

생성 모델로 나눈 레이어는 픽셀 규칙만으로는 못 잡는 방식으로 틀린다(앞뒤 순서 뒤집힘, 가슴·목 이음매, 어색한 입 벌림).
그래서 검사를 **두 번** 한다: 분리 전(입구), 분리·리깅 후.

## 1. 입구 검사 (분리 전에 시간·비용 아끼기)

`prep --vlm auto` 또는 `verify --vlm-art IMG`

다음을 채점한다:

- 구도(상반신, 정면성, 잘림)
- 머리카락·손이 얼굴이나 몸을 가리는 정도
- 반투명 옷감(분리 결과가 깨지기 쉬움)
- 배경 제거 후 테두리 번짐(halo)
- 리깅 가능성

거절되면 그림을 바꾸는 편이 빠르다.

## 2. 분리·리깅 후 검사 (`verify`)

### 32개 결정론적 픽셀·기하 검사

```bash
live2d-forge verify avatar.psd --orig clean.png
```

잡는 문제 예:

- 경계가 칼로 자른 듯 잘림(flush cut)
- 액세서리가 다른 레이어로 새어 나감
- 뒷머리 조각(sliver)
- 속눈썹 부풀음
- 목이 벌어지거나 파임(neck flare/bite)
- 턱선 아래 이중 윤곽(jawline skirt)
- 가슴 위치 어긋남(bust-cup drift)
- 정지 자세가 원본과 다름(rest fidelity)

결과는 `audit/integrity.json`. 실패하면 종료 코드가 0이 아니다.

### PSD 합성 VLM 검토 (`--vlm auto`)

`원본 | PSD 정지 합성 | 5배 차이 히트맵` 3칸 시트를 만들어 앞뒤 순서, 이음매, 질감 손상을 채점한다.

### 움직임·확대 검토

```bash
live2d-forge verify --vlm-rig ORIG_VS_REST.png --dynamic STRESS.png --mouth PROGRESSION.png
live2d-forge verify --vlm-overlay CROP_DIR --char-id ID
```

- `--vlm-rig`: 원본과 정지 자세 비교, 크게 움직인 자세, 입 모양 변화 단계를 본다.
- `--vlm-overlay`: 뼈대·가슴 표시를 켠 1:1 확대 크롭을 부위별로 본다.

### 검사기 자가 테스트

```bash
live2d-forge verify --self-test
```

결함을 일부러 넣은 변형 최대 15개와 깨끗한 기준본을 돌려, 검사기가 결함을 놓치지 않는지와 기준본을 잘못 실패시키지 않는지 확인한다.
등록된 캐릭터의 `psd/ID.psd`, `bust_cups`가 든 빌드/리그 매니페스트, 원본 RGBA, See-through `handwear.png`가 있어야 제대로 작동한다.
이것들이 없으면 기준본은 통과해도 변형을 못 잡을 수 있다.

## 3. 검사 기준표가 자라는 방식 (`qa_bank/`)

- `qa_rubric.json`: 부위별 1:1 크롭(얼굴·턱·목·머리장식, 어깨·가슴 등)마다 "이렇게 보여야 한다"는 규칙이 있다.
- 사람이나 VLM이 같은 문제를 반복해서 찾으면(`hits`), 그 규칙을 숫자로 잴 수 있게 만들어 결정론적 검사(`graduated_gate`)로 **승격**한다.
- `misses.jsonl`: 놓친 사례 기록.

자기 프로젝트에도 같은 방식을 쓸 수 있다. 눈으로 찾은 문제를 기록하고, 반복되면 자동 검사로 바꾼다.

## 4. 공개 전 검사 (데모 사이트 기준)

`node scripts/site.mjs` 계열(Node 22, 의존성 없음, CDP로 헤드리스 Chromium WebGPU 구동)로 한 번에:

1. 결함 주입 자가 테스트 15개
2. 픽셀 검사 32개
3. 물리 법칙 검사 15개(`scripts/capture_qa.mjs`, 390×844 터치 테스트 포함)
4. VLM 블라인드 검토 시트 5장 — **blocker 0, major 0**이어야 통과
5. 영어 모드에 번역 안 된 중국어가 남았는지 확인

```bash
node scripts/site.mjs qa --chars CHAR_ID ...
```
