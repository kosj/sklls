# sklls

여러 분야의 AI 스킬을 카테고리별로 모아 두는 저장소입니다.
사람과 AI가 모두 필요한 스킬을 빨리 찾을 수 있도록, 스킬 정보를 한곳에 모은 목록을 자동으로 만들어 둡니다.

- **전체 목록:** [INDEX.md](INDEX.md) (사람용) · [catalog.json](catalog.json) (AI용)
- **AI 사용 규칙:** [AGENTS.md](AGENTS.md)
- **스킬 추가 절차:** [skills/meta/sklls-contributing/SKILL.md](skills/meta/sklls-contributing/SKILL.md)

## 카테고리

| id | 이름 | 다루는 것 |
|---|---|---|
| `art-animation` | 아트·애니메이션 | 일러스트, Live2D, 2D/3D 애니메이션 |
| `game-dev` | 게임 개발 | 게임 기획, 엔진, 비주얼 노벨, 출시 |
| `media-audio-video` | 영상·오디오 | 영상 편집, 음성, 음악, 자막 |
| `writing-content` | 글쓰기·콘텐츠 | 블로그, 대본, 카피, 번역 |
| `documents-office` | 문서·오피스 | 보고서, 엑셀, 슬라이드, PDF |
| `data-analysis` | 데이터·분석 | 데이터 정리, 통계, 시각화 |
| `dev-coding` | 개발·코딩 | 코드, 리뷰, 테스트, 배포 |
| `web-frontend` | 웹·디자인 | 웹사이트, UI/UX, 프런트엔드 |
| `automation-workflow` | 자동화·워크플로 | 반복 업무 자동화, 연동, 예약 작업 |
| `research-learning` | 리서치·학습 | 조사, 요약, 학습 자료 |
| `business-ops` | 비즈니스·운영 | 기획, 마케팅, 고객 응대 |
| `meta` | 저장소 관리 | 이 저장소에 스킬을 추가·정리하는 방법 |

카테고리 정의는 [categories.yaml](categories.yaml) 한 파일에서만 고칩니다.

## 구조

```
categories.yaml              카테고리 정의 (직접 고침)
catalog.json · INDEX.md      전체 목록 (자동 생성)
LESSONS.md                   모든 스킬의 교훈 장부 모음 (자동 생성)
skills/<category>/README.md  카테고리별 목록 (자동 생성)
skills/<category>/<skill>/
  SKILL.md                   스킬 본문 (관문 표 포함)
  lessons.yaml               교훈 장부 (겪은 문제, 반영한 곳, 겪은 횟수)
  references/ scripts/ assets/
templates/SKILL.template.md  새 스킬 틀
scripts/                     검사·생성·묶음 도구
```

## 스킬 추가하기

```bash
pip install pyyaml
python3 scripts/new_skill.py art-animation live2d-workflow "Live2D 모델을 만들 때 사용"
# skills/art-animation/live2d-workflow/SKILL.md 작성
python3 scripts/build_index.py      # 검사 + 목록 갱신
git add -A && git commit -m "feat(art-animation): add live2d-workflow"
```

GitHub Actions가 푸시할 때마다 형식을 검사하고, main에서 목록 파일이 최신이 아니면 자동으로 다시 만들어 커밋합니다.
그래서 어느 세션·도구(GitHub 웹 편집 포함)에서 올려도 같은 규칙과 같은 목록이 유지됩니다.
여러 세션이 함께 올릴 때의 규칙은 [AGENTS.md](AGENTS.md)의 5장에 있습니다.

## 교훈이 다음 작품에 쓰이게 하는 장치

지침 문장만으로는 같은 실수가 반복되므로, 교훈을 도구와 검사로 옮기도록 저장소가 강제합니다.

- **교훈 장부 `lessons.yaml`:** 겪은 문제마다 반영한 단계(지침 → 확인 목록 → 자동 검사 → 구조)와 파일, 겪은 횟수를 적습니다.
  두 번 겪은 교훈이 아직 지침·확인 목록이면 검사가 실패합니다.
- **관문 표:** 스킬 본문의 `## 관문`에 단계별 통과 기준과 확인 방법을 적습니다.
- **동봉 검사:** 본문에서 가리킨 스크립트·템플릿이 실제로 올라와 있는지 검사합니다.
- **시작 전 점검표:** `python3 scripts/lessons.py premortem game-dev`
- **전체 현황:** [LESSONS.md](LESSONS.md)

게임 개발(`game-dev`) 카테고리는 관문 표와 교훈 장부가 필수입니다. 자세한 설명은
[lessons-ledger.md](skills/meta/sklls-contributing/references/lessons-ledger.md)에 있습니다.

## Claude에서 쓰기

- **Claude Code:** 이 저장소를 열면 `CLAUDE.md` → `AGENTS.md` 규칙에 따라 `catalog.json`에서 스킬을 찾습니다.
- **Claude 앱에 스킬로 올리기:** `python3 scripts/package_skill.py <name>`(또는 `--all`)으로 `dist/<name>.skill`을 만들어 업로드합니다.

## SKILL.md 형식

```yaml
---
name: live2d-workflow            # 폴더 이름과 같게
description: 언제 쓰는지 한 문장  # AI가 이것만 보고 고름
metadata:
  category: art-animation        # 폴더의 카테고리와 같게
  tags: [live2d, rigging]
  version: 0.1.0
  status: draft                  # draft | stable | deprecated
  source: https://...            # 흡수한 원본이 있으면
---
```
