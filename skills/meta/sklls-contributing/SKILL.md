---
name: sklls-contributing
description: kosj/sklls 저장소에 새 스킬을 추가·업로드하거나, 웹사이트·문서 내용을 스킬로 흡수하거나, 기존 스킬을 고치고 카테고리를 정리할 때 사용. add a skill, absorb a site into a skill, reorganize categories.
metadata:
  category: meta
  tags: [skill-authoring, 스킬추가, 흡수, catalog, repository]
  version: 1.0.0
  status: stable
  source: ""
---

# sklls 저장소에 스킬 추가하기

## 언제 쓰나

- "이 사이트/문서를 스킬로 흡수해줘", "새 스킬 올려줘", "스킬 고쳐줘", "카테고리 정리해줘"라는 요청을 받았을 때.

## 작업 순서

0. **최신 상태 받기.** `git pull --rebase`로 main을 최신으로 맞추고 `AGENTS.md`를 읽습니다.
   다른 세션이 그사이에 스킬이나 카테고리를 추가했을 수 있습니다.
1. **자료 확보.** 흡수할 원본(사이트, 문서, 대화 내용)을 끝까지 읽습니다.
   원본을 읽지 못했으면 내용을 지어내지 말고 사용자에게 자료를 요청합니다.
2. **카테고리 결정.** `categories.yaml`을 읽고, 스킬이 **주로 만들어 내는 결과물** 기준으로 하나를 고릅니다.
   - 예: Live2D 모델 제작 → `art-animation` (게임에 쓰더라도 결과물은 모델이므로)
   - 예: 비주얼 노벨 엔진·출시 → `game-dev`
   - 걸치는 분야는 `tags`에 적습니다.
   - 어디에도 맞지 않을 때만 `categories.yaml`에 새 카테고리를 추가합니다 (id, name, description, keywords).
3. **이름 결정.** 영문 소문자·숫자·하이픈, 64자 이내. 도구 이름 + 작업 형태가 좋습니다 (`live2d-workflow`, `ffmpeg-subtitles`).
   `catalog.json`에서 겹치는 이름·비슷한 스킬이 없는지 확인합니다. 비슷한 스킬이 있으면 새로 만들지 말고 그 스킬을 보강합니다.
4. **뼈대 만들기.**
   ```bash
   python3 scripts/new_skill.py <category> <name> "<언제 쓰는지 한 문장>"
   ```
5. **본문 쓰기.** `SKILL.md`를 채웁니다.
   - `description`: AI가 이 한 문장만 보고 스킬을 고릅니다. 사용자가 실제로 쓸 단어를 한국어·영어로 넣습니다.
   - 본문: 언제 쓰나 → 준비물 → 작업 순서 → 확인 목록. 500줄 이하.
   - 긴 표·파라미터 목록·예시는 `references/<주제>.md`로 나누고 본문에서 링크합니다.
   - 실행 코드는 `scripts/`, 템플릿·이미지는 `assets/`.
   - 외부 자료를 흡수했다면 `metadata.source`에 원본 주소를 적고, 원문을 그대로 옮기지 말고 작업 지침으로 다시 씁니다.
   - 다 쓰면 `metadata.status`를 `draft`에서 `stable`로 바꿉니다.
6. **예정 목록 정리.** 이 스킬이 `categories.yaml`의 `planned`에 있었다면 그 줄을 지웁니다.
7. **검사·목록 갱신.**
   ```bash
   python3 scripts/build_index.py
   ```
   오류가 나면 메시지대로 고친 뒤 다시 실행합니다.
8. **커밋.** 스킬 폴더와 생성 파일(`catalog.json`, `INDEX.md`, `skills/<category>/README.md`)을 한 커밋에 넣습니다.
   메시지 형식: `feat(<category>): add <name>` / `fix(<category>): update <name>` / `chore: ...`
   예: `feat(art-animation): add live2d-workflow`
9. **푸시.** `main`에 올립니다.
   ```bash
   git pull --rebase            # 생성 파일 충돌 시: python3 scripts/build_index.py && git add -A && git rebase --continue
   python3 scripts/build_index.py --check
   git push origin main
   ```
10. **검사 확인.** `gh run list -R kosj/sklls -L 1`로 `validate-skills`가 success인지 봅니다.
    실패하면 `gh run view <id> --log-failed`로 원인을 보고 고쳐 다시 올립니다.
11. (선택) Claude에 올릴 파일이 필요하면 `python3 scripts/package_skill.py <name>` → `dist/<name>.skill`.

## 확인 목록

- [ ] 폴더 이름 = `name`, `metadata.category` = 폴더의 카테고리
- [ ] `description`이 "언제 쓰는지"를 말하고 1024자 이하, 꺾쇠 없음
- [ ] `build_index.py`가 OK로 끝남
- [ ] 생성 파일을 직접 고치지 않음
- [ ] main에 푸시했고 `validate-skills` 검사가 success
