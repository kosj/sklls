# 교훈 장부와 관문

작품을 만들며 얻은 교훈이 다음 작품에서 실제로 쓰이게 하는 장치다.

## 왜 지침만으로는 같은 실수가 반복되나

- 지침·교육·경고문은 사람(또는 AI)의 기억과 주의력에 기댄다. 안전 분야의 조치 등급표는 이것을 가장 약한 조치로,
  강제 장치·절차 단순화·표준화를 강한 조치로, 체크리스트를 그 사이로 둔다.
  (NCPS 환자안전 조치 등급표, 미네소타 보건부 자료: https://www.health.mn.gov/facilities/patientsafety/adverseevents/toolkit/docs/hierarchy.pdf)
- 교훈을 모아 두기만 하면 쓰이지 않는다. NASA는 교훈 데이터베이스 사용을 의무로 했지만, 2002년 감사에서
  한 번이라도 입력해 본 관리자는 23%였다. (https://www.gao.gov/products/gao-02-195)
- 회고는 조치로 끝나야 한다. 구글 SRE는 조치 항목을 조사·완화·수리·탐지·예방으로 나눠 빠진 종류가 없게 한다.
  (https://sre.google/static/pdf/login_spring17_09_lunney.pdf)
- 스킬은 글 파일 하나가 아니라 스크립트와 자산을 담는 폴더다. 도구를 글로만 설명하면 다음 작품에서 다시 만들게 된다.
  (https://claude.com/blog/lessons-from-building-claude-code-how-we-use-skills)

## 단계

| 단계 | 뜻 | `where`에 적는 곳 |
|---|---|---|
| `guide` | 글을 읽고 기억해야 지켜진다 | SKILL.md, `references/` |
| `checklist` | 관문·확인 목록에 있어 사람이 봐야 잡힌다. 대조표처럼 사람이 보는 검수 도구도 여기 | SKILL.md, 검수 도구 |
| `check` | 스크립트가 실패(종료 코드, `ok: false`)로 알려 준다 | `scripts/`의 검사 스크립트 |
| `structure` | 템플릿·생성 도구가 그 실수를 못 하게 한다 | `scripts/`, `assets/` |

단계를 고르는 물음: "이 교훈을 아무도 읽지 않아도 실수가 잡히는가?" 그렇다면 `check` 이상이다.

`check`인지 확인하는 법: 일부러 틀린 입력으로 스크립트를 돌린다. 종료 코드가 0이 아니거나 `ok: false`가 나와야 `check`다.
숫자나 경고를 출력만 하고 정상 종료하면 사람이 읽어야 하므로 `checklist`다. 이때는 단계를 낮추지 말고
스크립트가 기준을 넘으면 실패하게 고친다(재기만 할 때를 위한 `--no-fail` 같은 옵션을 함께 둔다).

## lessons.yaml 형식

```yaml
validated_on:                 # 이 스킬을 실제로 써서 검증한 작품
  - "우리 아빠 (https://github.com/kosj/novel-farther)"

lessons:
  - id: background-audio      # 영문 소문자·숫자·하이픈, 파일 안에서 하나뿐
    problem: 휴대폰에서 백그라운드로 가도 소리가 계속 남      # 눈에 보인 현상
    cause: 숨겨진 페이지 처리 없음
    fix: 숨김·복귀 처리를 넣고 검사 스크립트로 확인           # 다음엔 이렇게
    scope: general            # general = 다른 작품에도 해당 | project = 그 작품에만 해당
    level: check
    where: skills/web-frontend/web-game-mobile-polish/scripts/check_background_audio.py
    count: 1                  # 겪은 횟수
    # manual_reason: ""       # 두 번 넘게 겪었는데 자동화할 수 없을 때만
```

`where`는 스킬 폴더 기준 경로다. 다른 스킬의 파일은 `skills/<category>/<skill>/…`로, 저장소 밖 도구는 주소(https://…)로 적는다.

## 검사가 강제하는 것 (`scripts/build_index.py`)

모든 스킬:

- SKILL.md에 적은 `scripts/…`, `references/…`, `assets/…` 경로와 마크다운 링크가 가리키는 파일이 실제로 있다.
- 파이썬 스크립트에 문법 오류가 없다.
- 파일이 들어온 폴더에 `.gitkeep`이 남아 있지 않다.
- `카테고리/스킬이름`으로 가리킨 다른 스킬이 있다.
- `lessons.yaml`이 있으면 형식이 맞고, `where` 파일이 있고, `check`·`structure`의 `where`는 `scripts/`나 `assets/` 안이다.
- **`count`가 2 이상인데 `guide`·`checklist`이면 실패한다.** `check`·`structure`로 올리거나 `manual_reason`을 적어야 한다.

`categories.yaml`에서 `requires`를 건 카테고리(지금은 `game-dev`)의 `stable` 스킬:

- `lessons`: `lessons.yaml`이 있고 `validated_on`과 교훈이 하나 이상 있다.
- `gates`: SKILL.md에 `## 관문` 표(단계 | 통과 기준 | 확인 방법)가 있다.

`draft` 스킬에는 필수 검사를 적용하지 않는다. 다듬는 중인 스킬을 올릴 수 있게 하기 위해서다.

## 관문 표 쓰는 법

- 한 줄에 한 단계. 통과 기준은 예·아니오로 답할 수 있게 쓴다 ("오류 0", "`same`", "모든 엔딩 도착").
- 확인 방법은 스크립트 이름을 먼저 적는다. 사람 눈이 필요한 것은 무엇을 보고 판단하는지 적는다.
- 앞 관문을 통과하기 전에는 다음 단계로 가지 않는다. 뒤로 갈수록 고치는 값이 비싸다.

## 볼 숫자

`LESSONS.md` 맨 위의 단계별 개수와 '다시 겪은 것' 표가 이 저장소의 재발 현황이다.
`guide`·`checklist`가 줄고 `check`·`structure`가 늘면 교훈이 도구로 옮겨 가고 있는 것이다.
