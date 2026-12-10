# AI 에이전트용 안내

이 저장소는 여러 분야의 스킬(작업 지침 묶음)을 카테고리별로 모아 둔 곳입니다.
아래 순서를 지키면 필요한 스킬만 적은 토큰으로 찾을 수 있습니다.

## 1. 스킬 찾기

1. **`catalog.json`을 먼저 읽습니다.** 모든 카테고리와 스킬의 이름·설명·태그·경로가 한 파일에 있습니다.
   사람이 읽기 좋은 같은 내용은 `INDEX.md`에 있습니다.
2. **카테고리를 고릅니다.** 작업 내용을 각 카테고리의 `keywords`와 `description`에 맞춰 봅니다.
   한 작업이 여러 카테고리에 걸치면 여러 개를 골라도 됩니다.
3. **스킬을 고릅니다.** 고른 카테고리의 스킬 중 `description`(언제 쓰는지)과 `tags`가 맞는 것을 고릅니다.
   카테고리가 애매하면 `skills` 배열 전체에서 `tags`로 찾습니다.
4. **고른 스킬의 `SKILL.md`만 엽니다.** 그 안에서 링크한 `references/`, `scripts/`, `assets/`는 필요할 때만 엽니다.
5. 맞는 스킬이 없으면 없다고 말하고, `categories.yaml`의 `planned`에 예정된 스킬이 있는지도 알려 줍니다.

`status`가 `draft`인 스킬은 아직 다듬는 중이고, `deprecated`는 쓰지 않습니다.

## 2. 저장소 구조

```
categories.yaml              카테고리 정의 (유일한 기준. 사람이 고침)
catalog.json                 기계용 전체 목록 (자동 생성)
INDEX.md                     사람용 전체 목록 (자동 생성)
skills/<category>/README.md  카테고리별 목록 (자동 생성)
skills/<category>/<skill>/
  SKILL.md                   스킬 본문 (프런트매터 + 지침)
  references/                긴 참고 자료 (필요할 때만 읽기)
  scripts/                   실행 코드
  assets/                    템플릿·이미지 등
templates/SKILL.template.md  새 스킬 틀
scripts/build_index.py       검사 + 목록 재생성 (--check: CI용)
scripts/new_skill.py         새 스킬 폴더 만들기
scripts/package_skill.py     dist/<name>.skill 묶음 만들기 (Claude 업로드용)
```

## 3. 스킬을 추가하거나 고칠 때

자세한 절차는 `skills/meta/sklls-contributing/SKILL.md`에 있습니다. 핵심 규칙:

- 새 스킬은 `python3 scripts/new_skill.py <category> <name> "<언제 쓰는지>"`로 만듭니다.
- 스킬 하나는 카테고리 하나에만 둡니다. **주로 만들어 내는 결과물** 기준으로 카테고리를 고르고, 걸치는 분야는 `tags`로 표시합니다.
- 폴더 이름 = `name` = 영문 소문자·숫자·하이픈. `metadata.category`는 폴더의 카테고리와 같아야 합니다.
- `description`은 "언제 쓰는지"를 사용자가 말할 법한 한국어·영어 단어로 씁니다. 1024자 이하, 꺾쇠 금지.
- `SKILL.md` 본문은 500줄 이하로, 긴 자료는 `references/`로 나눕니다.
- 외부 사이트·문서를 흡수했다면 `metadata.source`에 원본 주소를 적고, 내용은 원문 복사가 아닌 작업 지침으로 다시 씁니다.
- 고친 뒤 `python3 scripts/build_index.py`를 실행하고, 생성 파일(`catalog.json`, `INDEX.md`, 카테고리 `README.md`)도 같은 커밋에 넣습니다.
- 생성 파일은 직접 고치지 않습니다.
- 새 카테고리는 기존 카테고리에 맞지 않는 스킬이 생겼을 때만 `categories.yaml`에 추가합니다.

## 4. 다른 세션·여러 세션에서 올릴 때

이 저장소의 규칙은 **이 파일과 `skills/meta/sklls-contributing/SKILL.md`가 유일한 기준**입니다.
다른 곳(개인 스킬, 대화 메모)에 적힌 규칙과 다르면 이 저장소의 규칙을 따릅니다.

- 작업 시작 전: 최신 main을 받고(`git pull --rebase`), 이 파일과 `sklls-contributing`을 읽습니다.
- 올리는 곳: `main`에 바로 커밋·푸시합니다.
- 푸시 전: `python3 scripts/build_index.py`가 OK인지 확인하고, 다시 `git pull --rebase` 합니다.
  여러 세션이 동시에 올리면 생성 파일(`catalog.json`, `INDEX.md`, 카테고리 `README.md`)에서 충돌이 날 수 있습니다.
  이때는 충돌을 손으로 풀지 말고 `python3 scripts/build_index.py` → `git add -A` → `git rebase --continue`로 다시 만듭니다.
  `categories.yaml`에서 충돌이 나면 양쪽 변경을 모두 살려 손으로 합칩니다.
- 푸시 후: `gh run list -R kosj/sklls -L 1`로 `validate-skills` 검사가 통과했는지 확인합니다. 실패하면 로그(`gh run view <id> --log-failed`)를 보고 고쳐 다시 올립니다.
- 스크립트를 돌릴 수 없는 환경(셸이 없는 곳, GitHub 웹 편집)에서도 스킬 폴더만 규칙대로 올리면 됩니다.
  main 푸시 때 GitHub Actions가 목록 파일을 자동으로 다시 만들어 커밋합니다. 그 뒤 로컬에서는 `git pull`을 먼저 하세요.
