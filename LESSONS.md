# 교훈 장부 (LESSONS)

> 이 파일은 `scripts/build_index.py`가 각 스킬의 `lessons.yaml`을 모아 만듭니다. 직접 고치지 마세요.
> 새 작품을 시작할 때는 `python3 scripts/lessons.py premortem <카테고리 또는 스킬>`로 필요한 부분만 뽑아 보세요.

교훈 24개 · 스킬 3개

| 단계 | 뜻 | 개수 |
|---|---|---|
| 구조 `structure` | 템플릿·도구가 그 실수를 못 하게 막음 | 3 |
| 자동 검사 `check` | 스크립트가 실패로 알려 줌 | 3 |
| 확인 목록 `checklist` | 관문·확인 목록에 있어 사람이 봐야 잡힘 | 10 |
| 지침 `guide` | 글을 읽고 기억해야 지켜짐 | 8 |

## 다시 겪은 것

_두 번 이상 겪은 교훈이 아직 없습니다._

## game-dev/itch-io-html5-release

검증한 작품: 가위바위비트 (https://github.com/kosj/gawibawi-beat), 우리 아빠 (https://github.com/kosj/novel-farther, https://cozyloop.itch.io/my-dad)

| 겪은 문제 | 원인 | 다음엔 | 단계 | 반영한 곳 | 범위 | 횟수 |
|---|---|---|---|---|---|---|
| 예약 글꼴 이름(RFN)이 있는 글꼴을 WOFF로 바꾸거나 글자를 줄이면 그 이름을 쓸 수 없음 | 형식 변환·글자 줄이기도 '수정'에 해당 | RFN 글꼴은 원본 파일을 그대로 쓰거나 이름을 바꿈 | 지침 | `references/license-audit.md` | 공통 | 1 |
| 표지·배너에만 쓴 글꼴이 크레딧에서 빠짐 | 이미지로만 들어간 글꼴은 파일 목록에 안 보임 | 표지·배너를 만들 때 쓴 글꼴도 크레딧에 적음 | 지침 | `references/license-audit.md` | 공통 | 1 |
| 자가진단용 손 사진 같은 숨은 에셋이 라이선스 목록에서 빠짐 | 화면에 잘 안 보이는 에셋은 목록을 만들 때 놓침 | 숨은 에셋도 목록에 넣음. 실존 인물 사진이면 초상권 확인 | 지침 | `references/license-audit.md` | 공통 | 1 |
| AI 음원 라이선스를 예전 약관 기억으로 판단하다 틀림 | 약관이 바뀌었는데 다시 읽지 않음 | 출시 직전에 약관 원문을 다시 읽음 | 지침 | `references/license-audit.md` | 공통 | 1 |
| Claude 브라우저 도구로 itch.io를 쓸 수 없음 | 사이트 정책 | 입력과 클릭은 사람이 하고, Claude는 클립보드·화면 확인·파일 넣기로 도움 | 지침 | `SKILL.md` | 공통 | 1 |
| 공개 폴더에 기획서·프롬프트·메모 같은 내부 자료가 들어감 | 개발용 파일을 가려내지 않고 올림 | zip_check.py folder로 내부 자료처럼 보이는 파일을 확인. index.html 안에 들어간 자료는 따로 봄 | 자동 검사 | `scripts/zip_check.py` | 공통 | 1 |
| 고친 빌드를 올렸는데 지운 파일이 zip에 남거나 새 파일이 빠짐 | 폴더와 zip이 같은지 확인하지 않음 (그림 형식을 바꾸면 옛 파일이 남음) | zip_check.py diff가 same인지 확인한 뒤 올림 | 자동 검사 | `scripts/zip_check.py` | 공통 | 1 |
| 원본 그림·녹음(WAV 등)이 배포 zip에 들어감 | 게임 폴더 전체를 그대로 묶음 | --include에 적은 파일·폴더만 담는 스크립트로 zip을 만들고, 원본은 개발 폴더에 둠 | 구조 | `scripts/build_itch_zip.py` | 공통 | 1 |

## game-dev/web-rhythm-game

검증한 작품: 가위바위비트 (https://github.com/kosj/gawibawi-beat)

| 겪은 문제 | 원인 | 다음엔 | 단계 | 반영한 곳 | 범위 | 횟수 |
|---|---|---|---|---|---|---|
| 인식이 느린 폰에서 카메라 프레임을 640 → 480px로 줄였더니 손 인식이 아예 안 됨 | 폰을 손에 들고 찍으면 손이 너무 작아지는데, 입력 품질을 낮추는 최적화를 실제 기기 확인 없이 넣음 | 입력 품질을 떨어뜨리는 최적화는 실제 기기에서 확인하기 전에는 넣지 않음 | 지침 | `references/performance-mobile.md` | 공통 | 1 |

## game-dev/web-visual-novel

검증한 작품: 우리 아빠 (https://github.com/kosj/novel-farther)

| 겪은 문제 | 원인 | 다음엔 | 단계 | 반영한 곳 | 범위 | 횟수 |
|---|---|---|---|---|---|---|
| 한 그림으로 대사가 너무 오래 이어짐 | 장면당 그림 1장 | 대사 10~15줄마다 컷이나 표정 변형으로 화면을 바꿈 (컷 115장 추가) | 지침 | `references/script-grammar.md` | 공통 | 1 |
| 왼팔 끝에 오른손 모양 | 손 방향 오류 | 화면 기준으로 쓴 편집 프롬프트 두 개를 동시에 돌려 고르고 그 영역만 합성 | 지침 | `skills/art-animation/ai-character-consistency/references/prompts.md` | 공통 | 1 |
| 장면마다 인물이 달라 보임 | 레퍼런스 없이 생성 | 인물 × 나이대 캐릭터 시트를 모든 생성·편집에 레퍼런스로 연결 | 확인 목록 | `skills/art-animation/ai-character-consistency/SKILL.md` | 공통 | 1 |
| 30대 장면의 아빠가 너무 늙음 | 나이를 말로만 적음 | 해당 나이 시트를 레퍼런스로 다시 그림. 나이는 숫자로 적음 | 확인 목록 | `skills/art-animation/ai-character-consistency/SKILL.md` | 공통 | 1 |
| 5장 이후 아빠가 젊어졌다 늙었다 함 (47장) | 대화 컷을 30대 기준 장면에서 만들어 30대 모습이 옮겨 감 | 장 순서 대조표를 그 장의 캐릭터 시트와 나란히 보고, 40대 시트로 머리·얼굴만 편집해 합성 | 확인 목록 | `scripts/scene_sheet.py` | 공통 | 1 |
| 젊은 얼굴에 흰머리만 있음, 장면마다 나이가 흔들림 | 흰머리로만 나이를 표현하고 장 범위마다 단계를 다르게 줌 | 나이대마다 시트 하나(얼굴형·피부·머리색 명시), 모든 장면에 같은 시트·같은 문장 | 확인 목록 | `skills/art-animation/ai-character-consistency/SKILL.md` | 공통 | 1 |
| 연인보다 지나치게 늙어 보임 | 한 인물만 보고 나이를 정함 | 상대역과 함께 나오는 장면으로 시험한 뒤 시트 확정 | 확인 목록 | `skills/art-animation/ai-character-consistency/SKILL.md` | 공통 | 1 |
| 거울에 비친 인물만 안 고쳐짐 | 합성이 가장 큰 변화 한 곳만 잡음 | 전후 비교표의 전체 그림에서 빠진 곳을 찾고, 두 번째 곳은 상자 합성 | 확인 목록 | `skills/art-animation/ai-character-consistency/scripts/review_pairs.py` | 공통 | 1 |
| 화풍 두 가지를 같이 유지 | 처음에 결정을 미룸 | 화풍 하나로 정리하고 쓰지 않는 그림 삭제. 시작할 때 화풍·해상도를 먼저 확정 | 확인 목록 | `SKILL.md` | 공통 | 1 |
| 손잡이 두 개인 컵, 뒤에서 화면이 보이는 노트북 | 생성 그림의 소품 오류 | 그림 검수 목록으로 확인하고 부분 수정 | 확인 목록 | `skills/art-animation/ai-character-consistency/SKILL.md` | 공통 | 1 |
| 실제 브랜드 로고가 그림에 들어감 | 생성 그림에 섞여 나옴 | 검수 항목에 넣고 지워서 수정 | 확인 목록 | `skills/art-animation/ai-character-consistency/SKILL.md` | 공통 | 1 |
| 공개 게임에 제작 자료 메뉴(기획서·프롬프트)가 있음 | 개발용 화면을 그대로 둠 | 출시 전 화면과 그 화면만 쓰던 데이터를 함께 뺌 | 확인 목록 | `SKILL.md` | 공통 | 1 |
| 내려받은 그림 합성 실패 | 다운로드가 중간에 끊김 | 받은 그림을 끝까지 열어 보고 잘렸으면 다시 받는 스크립트로 내려받음 | 자동 검사 | `skills/art-animation/ai-character-consistency/scripts/varco_results.py` | 공통 | 1 |
| 말하는 사람이 바뀔 때 얼굴 창 흐림이 늦게 켜지며 깜박임 | 얼굴 창의 조상에 opacity 애니메이션 | 시작 키트 엔진에 고친 구조(조상은 transform만, 페이드는 흐림 요소 자신이)가 들어 있음. 엔진을 고쳤으면 web-game-mobile-polish의 check_blur_flicker.py로 확인 | 구조 | `assets/starter/tools/engine.html` | 공통 | 1 |
| 휴대폰에서 백그라운드로 가도 소리가 계속 남 | 숨겨진 페이지 처리 없음 | 시작 키트 엔진에 숨김·복귀 처리가 들어 있음. 엔진을 고쳤으면 web-game-mobile-polish의 check_background_audio.py로 확인 | 구조 | `assets/starter/tools/engine.html` | 공통 | 1 |
