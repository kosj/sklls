---
name: itch-io-html5-release
description: HTML5 웹 게임(리듬 게임, 비주얼 노벨 등)을 itch.io나 GitHub Pages에 출시하거나 고친 빌드를 다시 올릴 때, itch.io로 수익화(후원·유료 다운로드판·정산·세금 정보)를 준비하거나, 출시 전에 라이브러리·글꼴·AI 생성 에셋 라이선스를 점검할 때 사용. itch.io upload zip, update build, zip diff, html5 embed settings, banner, Embed BG, theme, devlog, sell game on itch, payouts tax interview, license audit, THIRD_PARTY_NOTICES, GitHub Pages deploy.
metadata:
  category: game-dev
  tags: [itch.io, html5, release, 출시, 배포, github-pages, monetization, 수익화, license, 라이선스, zip, update, banner, devlog, visual-novel]
  version: 1.4.0
  status: stable
  source: https://itch.io/docs/creators/html5
---

# HTML5 게임 출시 (itch.io · GitHub Pages)

가위바위비트(kosj/gawibawi-beat)를 GitHub Pages와 itch.io에 올리며 정리한 절차에, 웹 비주얼 노벨 '우리 아빠'(kosj/novel-farther, https://cozyloop.itch.io/my-dad)를 내고 여러 번 고쳐 올리며 얻은 업데이트·꾸미기·데브로그 절차를 더했습니다.
itch.io 규칙은 공식 문서(https://itch.io/docs/creators/html5, https://itch.io/docs/creators/payments)를 바탕으로 했고, 바뀌었을 수 있으니 올리기 전에 다시 확인합니다.

## 언제 쓰나

- "itch.io에 올릴 파일 만들어줘", "웹 게임 배포", "GitHub Pages 404"
- "itch.io로 돈 벌려면?", "유료로 팔고 싶어", "라이선스 문제없나?"
- "고친 버전 다시 올려줘", "배너·플레이 버튼 뒤 배경 꾸며줘", "데브로그 써줘"

## 준비물

- 정적 웹 게임 폴더(루트에 `index.html`, 상대 경로만 사용)
- Python 3(`scripts/build_itch_zip.py`), GitHub 저장소(Pages용), itch.io 계정
- 점검·비교: `scripts/zip_check.py` (공개 폴더 점검, zip과 폴더 비교)
- 꾸미기: `scripts/itch_art.py` (배너 960×320, Embed BG 1280×720). 글꼴 Caveat, Nanum Pen Script, Gowun Dodum(Google Fonts)을 `~/.fonts`에 둔다

## 작업 순서

1. **경로·공개 자료 점검.** 모든 경로를 상대 경로로(`/assets/…` 금지), 파일 이름 대소문자 정확히(서버가 구분), 외부 요청은 HTTPS만, 폴더 주소(`…/`) 요청 금지.
   `python3 scripts/zip_check.py folder <게임폴더>`로 index.html이 가리키는데 없는 파일과 내부 자료처럼 보이는 파일(기획서·프롬프트·메모·.env)을 본다. 하나라도 있으면 종료 코드 1로 끝난다. 확인해 보니 괜찮은 파일은 `--allow <패턴>`으로 받아들인다.
   게임 안의 '제작 자료'·디버그 화면처럼 index.html에 들어간 내부 자료는 화면과 그 화면만 쓰던 데이터(생성 프롬프트 문자열 등)까지 빌드에서 뺀다. 소스 보기로 다 보인다.
2. **zip 만들기.** `python3 scripts/build_itch_zip.py --root . --out dist/game-itch.zip --include index.html js assets THIRD_PARTY_NOTICES.md`
   - **Godot 웹 빌드를 gzip 파트로 나눠 올리는 구성이면**(청크 로더): itch CDN이 .wasm·.pck·.js·.html을 스스로 gzip하고, gzip처럼 생긴 파일에 `Content-Encoding: gzip`을 붙여 브라우저가 먼저 풀어 버린다.
     엔진과 팩은 원래 파일로 넣고 서비스 워커는 빼야 한다. `game-dev/godot-web-performance`의 `itch_package.py`로 만들고 `itch_frame_test.py`(다른 출처 iframe + CDN gzip 흉내)로 시험한다.
   - CI가 배포하는 게임이면 배포 브랜치(gh-pages)에 올라간 파일로 zip을 만든다. 사용자가 받는 것과 같고, CI 아티팩트 다운로드가 막힌 환경에서도 된다.
   → 파일 1,000개·파일 하나 200MB·전체 500MB·경로 240자 제한을 검사하고, 개발용 파일은 뺀다.
3. **itch.io 프로젝트 설정.** Kind of project: HTML, zip 업로드 후 "This file will be played in the browser" 체크.
   - 화면: 폰·창 크기에 맞춰 늘어나는 게임이면 "Click to launch in fullscreen", 고정 크기면 "Embed in page" + 크기(비주얼 노벨: Manually set size 1280×720, Fullscreen button 켬. 예시 `assets/example-page-visual-novel.md`).
   - "Mobile friendly" 체크(폰에서 항상 전체 화면으로 실행).
   - "Click to play"는 켜 둔다(끄면 자동 시작 때 소리가 막힐 수 있다).
   - 카메라·마이크를 쓰는 게임은 iframe 안에서 막힐 때를 대비해 게임 안에 "새 탭에서 열기" 버튼을 둔다.
4. **페이지 꾸미기.** 표지 630×500, 스크린샷 3~5장(실제 화면), 짧은 설명·조작법·AI 생성물 표시·크레딧. 틀: `assets/PAGE.template.md`.
   - 테마(Edit theme) 색을 게임 화면 색에 맞춘다(바깥 BG, 본문 판 BG2, 글자, 링크·버튼).
   - 배너 960×320과 Embed BG 1280×720을 게임 장면으로 만든다. Embed BG를 넣으면 Run game 버튼 뒤가 비어 보이지 않는다.
     ```bash
     python3 scripts/itch_art.py banner 장면.jpg banner_960x320.png --title "My Dad" --subtitle "우리 아빠" --tag "A VISUAL NOVEL · KO / EN / JA" --panel '#1D2742'
     python3 scripts/itch_art.py embed  장면.jpg embed_bg_1280x720.png --title "My Dad" --subtitle "우리 아빠" --tag "KO · EN · JA"
     ```
     `--panel`은 테마 BG2와 같은 색이어야 배너 가장자리가 판과 이어진다. 배너에 제목을 넣었으면 테마의 제목 글자는 숨긴다.
   - 여러 언어를 지원하면 설명을 영어 → 한국어 → 일본어처럼 이어 쓰고, 내용 안내(다루는 주제)와 AI 사용 문단을 넣는다. itch 편집기에는 HTML 태그 없는 일반 텍스트로 붙여 넣는다.
   - Visibility는 Draft로 저장해 미리 본 뒤 Public.
5. **라이선스 점검.** [references/license-audit.md](references/license-audit.md) 순서대로 확인하고 `THIRD_PARTY_NOTICES.md`(`assets/THIRD_PARTY_NOTICES.template.md`)와 게임 안 크레딧에 적는다.
6. **수익화 방식 정하기.** [references/monetization.md](references/monetization.md):
   - **브라우저 게임은 가격을 매길 수 없고 후원만 받는다.** 팔려면 다운로드판(Kind: Downloadable)이 필요하다.
   - 권장 구조: 무료 웹 체험판 + 후원(제안 금액) / 유료 다운로드판(정식판).
7. **GitHub Pages(선택).** Settings → Pages → Deploy from a branch(main, / root). 루트에 `.nojekyll`. 배포 확인:
   `gh api repos/OWNER/REPO/deployments --jq '.[0].sha'` → `gh api repos/OWNER/REPO/deployments/ID/statuses --jq '.[0].state'`가 success인지.
8. **업데이트.**
   1. `python3 scripts/zip_check.py diff <게임폴더> <지금 올라간 zip>`으로 무엇이 바뀌었는지 본다. 그림 형식을 바꿨으면(AVIF → JPG) 옛 파일이 'zip에만 있음'으로 나온다.
   2. 새 zip을 만들고(2번) `zip_check.py diff`가 `same`인지 확인한다.
   3. Edit game → Uploads에서 새 zip 올리기 → "This file will be played in the browser" 체크 → 옛 zip 삭제 → Save. 공개된 페이지는 저장하면 바로 바뀐다. 사용자에게는 "새로 고침"을 안내(브라우저 캐시).
   4. 큰 변경이면 데브로그를 쓴다(9번).
9. **데브로그.** 출시 직후와 큰 업데이트 때 Edit game → Devlog 탭(Dashboard의 New post가 아님)에서 글 종류 **Major Update or Launch**, 대표 그림 16:9, 마지막에 Published 체크. 소개, 특징 3~4줄, 만든 방식(AI 도구 공개), 의견 요청을 넣는다. 틀: `assets/devlog-launch.md`.

## Claude가 도울 때의 도구 제약 (2026-12 확인)

- Claude in Chrome과 내장 브라우저는 itch.io에서 막힌다. 입력과 클릭은 사람이 한다.
- 컴퓨터 사용(computer use)으로 Chrome 화면은 볼 수 있지만, 브라우저는 보기 전용 등급이라 클릭·입력이 안 된다.
- 붙여 넣을 문구는 클립보드에 써 준다(`clipboardWrite` 권한). 컴퓨터 사용 잠금을 풀면 클립보드가 원래대로 돌아가니, 사용자가 붙여 넣을 때까지 잠금을 유지한다.
- zip·그림은 사용자 PC 폴더에 바로 넣는다(`device_commit_files`). 읽지 않은 기존 파일 덮어쓰기는 거부되므로 새 이름(날짜 붙임)으로 넣는다. 25MB가 넘는 파일은 먼저 대화에 파일로 보낸 뒤 그 파일 id로 넣는다. PC가 연결되지 않았으면 대화의 파일 카드로 받게 하고, 연결되면 다시 넣는다.
- 공개(Publish), 가격, 정산 정보는 사용자가 직접 한다.

## 관문

앞 단계의 관문을 통과하기 전에는 다음 단계로 넘어가지 않는다.

| 단계 | 통과 기준 | 확인 방법 |
|---|---|---|
| 1 점검 | 없는 파일 경고와 내부 자료 경고가 없다. index.html 안의 제작 자료 화면도 뺐다 | `scripts/zip_check.py folder`가 `ok`(종료 코드 0), 화면 직접 확인 |
| 2 zip | itch.io 제한을 통과하고 루트에 `index.html`이 있다 | `scripts/build_itch_zip.py` (걸리면 zip을 만들지 않고 끝남) |
| 5 라이선스 | 모든 에셋이 목록에 있고 AI 생성물을 표시했다. 약관은 원문을 다시 읽었다 | [references/license-audit.md](references/license-audit.md), `THIRD_PARTY_NOTICES.md` |
| 8 업데이트 | 새 zip이 폴더와 `same` | `scripts/zip_check.py diff` |
| 공개 전 | 폰과 PC에서 페이지 안·전체 화면 모두 실행된다 | Draft로 저장해 직접 실행 |

## 확인 목록

- [ ] zip 검사 통과, 루트에 `index.html`, 상대 경로만
- [ ] `zip_check.py folder`에서 내부 자료 경고 없음, 업데이트라면 `zip_check.py diff`가 새 zip과 폴더를 `same`으로 봄
- [ ] 폰(세로·가로)과 PC에서 itch.io 페이지 안·전체 화면 둘 다 실행 확인
- [ ] 소리는 첫 클릭 뒤에 나온다(자동 재생 정책)
- [ ] `THIRD_PARTY_NOTICES.md`와 게임 안 크레딧, itch 페이지에 AI 생성물 표시
- [ ] 유료 판매라면: AI 생성 에셋의 상업적 이용 권리, 국내 등급분류 필요 여부, 세금 정보(tax interview) 확인

## 참고 자료

- [references/monetization.md](references/monetization.md) — 후원·유료·정산·세금·수수료, 판매 구조
- [references/license-audit.md](references/license-audit.md) — 라이브러리·글꼴·음원·이미지·AI 생성물 점검 순서와 흔한 함정
- `assets/PAGE.template.md`, `assets/THIRD_PARTY_NOTICES.template.md`
- `assets/example-page-visual-novel.md` — 고정 화면 비주얼 노벨 페이지 실제 값(설정, 테마 색, 3개 국어 설명문)
- `assets/devlog-launch.md` — 출시 데브로그 칸별 값과 본문 예시
- `lessons.yaml` — 겪은 문제, 반영한 곳, 겪은 횟수. 새 작품을 시작할 때 먼저 훑고, 같은 문제를 다시 겪으면 횟수를 올린다
