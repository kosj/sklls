---
name: sklls-contributing
description: kosj/sklls 저장소에 새 스킬을 추가·업로드하거나, 웹사이트·문서 내용을 스킬로 흡수하거나, 기존 스킬을 고치고 카테고리를 정리할 때 사용. 게임·작품을 만들며 얻은 교훈을 스킬에 반영(회고)하거나, 새 작품을 시작하기 전에 지난 교훈을 점검(사전 부검)할 때도 사용. add a skill, absorb a site into a skill, reorganize categories, lessons learned, retrospective, premortem, quality gates.
metadata:
  category: meta
  tags: [skill-authoring, 스킬추가, 흡수, catalog, repository, lessons, 교훈, 회고, 사전부검, 관문]
  version: 1.2.0
  status: stable
  source: ""
---

# sklls 저장소에 스킬 추가하기

## 언제 쓰나

- "이 사이트/문서를 스킬로 흡수해줘", "새 스킬 올려줘", "스킬 고쳐줘", "카테고리 정리해줘"라는 요청을 받았을 때.
- 작품(게임 등)을 끝냈거나 문제를 겪고 "이번에 배운 걸 스킬에 반영해줘"라는 요청을 받았을 때.
- 새 작품을 시작하며 "지난번 실수를 반복하지 않게 해줘"라는 요청을 받았을 때.

## 원칙: 교훈은 문장이 아닌 도구로 남긴다

지침 문장은 읽고 기억해야만 지켜지므로 같은 실수가 다시 나온다. 이 저장소는 교훈을 네 단계로 나누고, 겪을수록 위로 올린다.

| 단계 | 뜻 | 반영하는 곳 |
|---|---|---|
| `guide` 지침 | 읽고 기억해야 지켜진다 | SKILL.md, `references/` |
| `checklist` 확인 목록 | 사람이 봐야 잡힌다 | 관문 표, 확인 목록, 사람이 보는 검수 도구 |
| `check` 자동 검사 | 스크립트가 실패로 알려 준다 | `scripts/`의 검사 스크립트 |
| `structure` 구조 | 그 실수를 할 수 없다 | 템플릿, 생성·빌드 도구 (`scripts/`, `assets/`) |

**같은 문제를 두 번 겪으면 문장을 더 쓰지 않는다.** `check`나 `structure`로 올린다. 검사가 이 규칙을 강제한다.
배경과 항목 형식은 [references/lessons-ledger.md](references/lessons-ledger.md).

## 작업 순서

0. **최신 상태 받기.** `git pull --rebase`로 main을 최신으로 맞추고 `AGENTS.md`를 읽습니다.
   다른 세션이 그사이에 스킬이나 카테고리를 추가했을 수 있습니다.
1. **자료 확보.** 흡수할 원본(사이트, 문서, 대화 내용, 작품 저장소)을 끝까지 읽습니다.
   원본을 읽지 못했으면 내용을 지어내지 말고 사용자에게 자료를 요청합니다.
   작품에서 쓴 스크립트·템플릿이 있으면 그 파일도 받습니다. 글로 옮겨 적지 않고 파일째 올립니다.
2. **카테고리 결정.** `categories.yaml`을 읽고, 스킬이 **주로 만들어 내는 결과물** 기준으로 하나를 고릅니다.
   - 예: Live2D 모델 제작 → `art-animation` (게임에 쓰더라도 결과물은 모델이므로)
   - 예: 비주얼 노벨 엔진·출시 → `game-dev`
   - 걸치는 분야는 `tags`에 적습니다.
   - 어디에도 맞지 않을 때만 `categories.yaml`에 새 카테고리를 추가합니다 (id, name, description, keywords).
   - 카테고리에 `requires`가 있으면(지금은 `game-dev`) 5~6번의 관문 표와 교훈 장부가 필수입니다.
3. **이름 결정.** 영문 소문자·숫자·하이픈, 64자 이내. 도구 이름 + 작업 형태가 좋습니다 (`live2d-workflow`, `ffmpeg-subtitles`).
   `catalog.json`에서 겹치는 이름·비슷한 스킬이 없는지 확인합니다. 비슷한 스킬이 있으면 새로 만들지 말고 그 스킬을 보강합니다.
4. **뼈대 만들기.**
   ```bash
   python3 scripts/new_skill.py <category> <name> "<언제 쓰는지 한 문장>"
   ```
5. **본문 쓰기.** `SKILL.md`를 채웁니다.
   - `description`: AI가 이 한 문장만 보고 스킬을 고릅니다. 사용자가 실제로 쓸 단어를 한국어·영어로 넣습니다.
   - 본문: 언제 쓰나 → 준비물 → 작업 순서 → 관문 → 확인 목록. 500줄 이하.
   - 긴 표·파라미터 목록·예시는 `references/<주제>.md`로 나누고 본문에서 링크합니다.
   - 실행 코드는 `scripts/`, 템플릿·이미지는 `assets/`. **본문에서 이름을 부른 도구는 함께 올립니다.**
     글로만 설명한 도구는 다음 작품에서 다시 만들게 되고, 그때 같은 실수가 다시 들어갑니다.
   - **원칙과 그 작품의 값을 나눕니다.** 개수·수치에는 어느 작품에서 나온 값인지 적습니다 (예: "'우리 아빠' 기준 시작점").
     규칙에는 이유를 한 줄 붙입니다.
   - **관문 표.** `## 관문` 아래에 `단계 | 통과 기준 | 확인 방법`을 적습니다. 통과 기준은 예·아니오로 답할 수 있게,
     확인 방법은 되도록 스크립트 이름으로 씁니다.
   - 외부 자료를 흡수했다면 `metadata.source`에 원본 주소를 적고, 원문을 그대로 옮기지 말고 작업 지침으로 다시 씁니다.
6. **교훈 장부 쓰기.** 겪은 문제를 `lessons.yaml`에 적습니다. 본문에 '주의' 문장으로 늘리지 않습니다.
   ```bash
   python3 scripts/lessons.py add <name> <id> --problem "겪은 문제" --cause "원인" --fix "다음엔" --level check --where scripts/zip_check.py
   ```
   - `validated_on`에 이 스킬을 검증한 작품을 적습니다.
   - `level`은 지금 실제로 반영된 단계를 정직하게 적습니다. 스크립트가 없는데 `check`로 적지 않습니다.
     `check`는 틀린 입력을 주면 스크립트가 실패(종료 코드 1, `ok: false`)해야 합니다. 출력만 하고 사람이 읽어야 하면 실패하게 고칩니다.
   - `where`는 반영한 파일입니다. 다른 스킬의 파일이면 `skills/<category>/<skill>/…` 경로로 적습니다.
   - 한 사건은 장부 한 곳에만 적습니다. 출시에서 겪은 문제는 출시 스킬의 장부에 둡니다.
   - 다 쓰면 `metadata.status`를 `draft`에서 `stable`로 바꿉니다. `stable`부터 필수 검사가 적용됩니다.
7. **예정 목록 정리.** 이 스킬이 `categories.yaml`의 `planned`에 있었다면 그 줄을 지웁니다.
8. **검사·목록 갱신.**
   ```bash
   python3 scripts/build_index.py
   ```
   오류가 나면 메시지대로 고친 뒤 다시 실행합니다. 검사하는 것: 형식, SKILL.md에서 가리킨 파일과 링크가 실제로 있는지,
   파이썬 스크립트 문법, 가리킨 다른 스킬이 있는지, (필수 카테고리) 관문 표와 교훈 장부, 두 번 겪은 교훈의 단계.
9. **커밋.** 스킬 폴더와 생성 파일(`catalog.json`, `INDEX.md`, `LESSONS.md`, `skills/<category>/README.md`)을 한 커밋에 넣습니다.
   메시지 형식: `feat(<category>): add <name>` / `fix(<category>): update <name>` / `chore: ...`
   예: `feat(art-animation): add live2d-workflow`
10. **푸시.** `main`에 올립니다.
    ```bash
    git pull --rebase            # 생성 파일 충돌 시: python3 scripts/build_index.py && git add -A && git rebase --continue
    python3 scripts/build_index.py --check
    git push origin main
    ```
11. **검사 확인.** `gh run list -R kosj/sklls -L 1`로 `validate-skills`가 success인지 봅니다.
    실패하면 `gh run view <id> --log-failed`로 원인을 보고 고쳐 다시 올립니다.
12. (선택) Claude에 올릴 파일이 필요하면 `python3 scripts/package_skill.py <name>` → `dist/<name>.skill`.
    저장소의 스킬을 고쳤으면 Claude 앱에 올려 둔 스킬도 이 파일로 다시 올립니다. 두 곳의 내용이 달라지면 옛 지침으로 작업하게 됩니다.

## 작품을 끝냈거나 문제를 겪었을 때 (회고)

1. 겪은 문제를 하나씩 적습니다: 눈에 보인 현상, 원인, 해결.
2. 문제마다 장부에서 같은 것을 찾습니다 (`LESSONS.md` 또는 그 스킬의 `lessons.yaml`).
   - **있으면** 문장을 더 쓰지 않고 횟수를 올립니다: `python3 scripts/lessons.py bump <skill> <id>`.
     2회가 되면 검사가 실패합니다. 검사 스크립트나 템플릿을 만들어 `level`과 `where`를 고칩니다.
     자동화할 수 없는 것(약관 확인, 사람 눈으로 봐야 하는 그림 등)만 `manual_reason`에 이유를 적고 관문 표에 넣습니다.
   - **없으면** `lessons.py add`로 새로 적습니다. 이미 스크립트로 막을 수 있으면 처음부터 `check`로 만듭니다.
3. 그 작품에만 해당하는 것은 `scope: project`로 적습니다. 다른 작품에서는 참고만 합니다.
4. 작품에서 새로 만든 도구는 스킬의 `scripts/`·`assets/`로 옮기고, 작품 고유 값은 인자나 설정으로 뺍니다.
5. 위 8~11번으로 검사하고 올립니다.

## 새 작품을 시작할 때 (사전 부검)

```bash
python3 scripts/lessons.py premortem game-dev                       # 카테고리 전체
python3 scripts/lessons.py premortem web-visual-novel itch-io-html5-release   # 쓸 스킬만
```

나온 점검표를 사용자와 함께 훑습니다. 해당하는 항목은 어느 관문에서 막을지 정하고, 목록에 없는 이번 작품만의 위험을 세 가지 적습니다.
많이 겪은 항목과 `지침`·`확인 목록` 단계 항목이 먼저 볼 것들입니다.

## 확인 목록

- [ ] 폴더 이름 = `name`, `metadata.category` = 폴더의 카테고리
- [ ] `description`이 "언제 쓰는지"를 말하고 1024자 이하, 꺾쇠 없음
- [ ] 본문에서 부른 스크립트·템플릿이 스킬 폴더에 들어 있음
- [ ] 수치·개수에 어느 작품 기준인지 적혀 있고, 규칙에 이유가 있음
- [ ] (필수 카테고리) `## 관문` 표와 `lessons.yaml`이 있고, 장부의 `level`이 실제 반영 단계와 같음
- [ ] `check`로 적은 스크립트를 틀린 입력으로 돌려 실패하는 것을 확인함
- [ ] 관문의 확인 방법에 적은 도구가 이름(파일 경로)으로 적혀 있고 스킬 폴더에 들어 있음
- [ ] 다시 겪은 문제는 문장을 늘리지 않고 횟수를 올린 뒤 검사·도구로 옮김
- [ ] `build_index.py`가 OK로 끝남
- [ ] 생성 파일을 직접 고치지 않음
- [ ] main에 푸시했고 `validate-skills` 검사가 success
