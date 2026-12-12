---
name: itch-io-html5-release
description: HTML5 웹 게임을 itch.io나 GitHub Pages에 출시하거나, itch.io로 수익화(후원·유료 다운로드판·정산·세금 정보)를 준비하거나, 출시 전에 라이브러리·글꼴·AI 생성 에셋 라이선스를 점검할 때 사용. itch.io upload zip, html5 embed settings, sell game on itch, payouts tax interview, license audit, THIRD_PARTY_NOTICES, GitHub Pages deploy.
metadata:
  category: game-dev
  tags: [itch.io, html5, release, 출시, 배포, github-pages, monetization, 수익화, license, 라이선스, zip]
  version: 1.0.0
  status: stable
  source: https://itch.io/docs/creators/html5
---

# HTML5 게임 출시 (itch.io · GitHub Pages)

가위바위비트(kosj/gawibawi-beat)를 GitHub Pages와 itch.io에 올리며 정리한 절차입니다.
itch.io 규칙은 공식 문서(https://itch.io/docs/creators/html5, https://itch.io/docs/creators/payments)를 바탕으로 했고, 바뀌었을 수 있으니 올리기 전에 다시 확인합니다.

## 언제 쓰나

- "itch.io에 올릴 파일 만들어줘", "웹 게임 배포", "GitHub Pages 404"
- "itch.io로 돈 벌려면?", "유료로 팔고 싶어", "라이선스 문제없나?"

## 준비물

- 정적 웹 게임 폴더(루트에 `index.html`, 상대 경로만 사용)
- Python 3(`scripts/build_itch_zip.py`), GitHub 저장소(Pages용), itch.io 계정

## 작업 순서

1. **경로 점검.** 모든 경로를 상대 경로로(`/assets/…` 금지), 파일 이름 대소문자 정확히(서버가 구분), 외부 요청은 HTTPS만, 폴더 주소(`…/`) 요청 금지.
2. **zip 만들기.** `python3 scripts/build_itch_zip.py --root . --out dist/game-itch.zip --include index.html js assets THIRD_PARTY_NOTICES.md`
   → 파일 1,000개·파일 하나 200MB·전체 500MB·경로 240자 제한을 검사하고, 개발용 파일은 뺀다.
3. **itch.io 프로젝트 설정.** Kind of project: HTML, zip 업로드 후 "This file will be played in the browser" 체크.
   - 화면: 폰·창 크기에 맞춰 늘어나는 게임이면 "Click to launch in fullscreen", 고정 크기면 "Embed in page" + 크기.
   - "Mobile friendly" 체크(폰에서 항상 전체 화면으로 실행).
   - "Click to play"는 켜 둔다(끄면 자동 시작 때 소리가 막힐 수 있다).
   - 카메라·마이크를 쓰는 게임은 iframe 안에서 막힐 때를 대비해 게임 안에 "새 탭에서 열기" 버튼을 둔다.
4. **페이지 꾸미기.** 표지 630×500, 스크린샷 3~5장(실제 화면), 짧은 설명·조작법·AI 생성물 표시·크레딧. 틀: `assets/PAGE.template.md`.
5. **라이선스 점검.** [references/license-audit.md](references/license-audit.md) 순서대로 확인하고 `THIRD_PARTY_NOTICES.md`(`assets/THIRD_PARTY_NOTICES.template.md`)와 게임 안 크레딧에 적는다.
6. **수익화 방식 정하기.** [references/monetization.md](references/monetization.md):
   - **브라우저 게임은 가격을 매길 수 없고 후원만 받는다.** 팔려면 다운로드판(Kind: Downloadable)이 필요하다.
   - 권장 구조: 무료 웹 체험판 + 후원(제안 금액) / 유료 다운로드판(정식판).
7. **GitHub Pages(선택).** Settings → Pages → Deploy from a branch(main, / root). 루트에 `.nojekyll`. 배포 확인:
   `gh api repos/OWNER/REPO/deployments --jq '.[0].sha'` → `gh api repos/OWNER/REPO/deployments/ID/statuses --jq '.[0].state'`가 success인지.
8. **업데이트.** itch.io는 새 zip을 올리고 옛 파일을 지운다. 사용자에게는 "새로 고침"을 안내(브라우저 캐시).

## 확인 목록

- [ ] zip 검사 통과, 루트에 `index.html`, 상대 경로만
- [ ] 폰(세로·가로)과 PC에서 itch.io 페이지 안·전체 화면 둘 다 실행 확인
- [ ] 소리는 첫 클릭 뒤에 나온다(자동 재생 정책)
- [ ] `THIRD_PARTY_NOTICES.md`와 게임 안 크레딧, itch 페이지에 AI 생성물 표시
- [ ] 유료 판매라면: AI 생성 에셋의 상업적 이용 권리, 국내 등급분류 필요 여부, 세금 정보(tax interview) 확인

## 참고 자료

- [references/monetization.md](references/monetization.md) — 후원·유료·정산·세금·수수료, 판매 구조
- [references/license-audit.md](references/license-audit.md) — 라이브러리·글꼴·음원·이미지·AI 생성물 점검 순서와 흔한 함정
- `assets/PAGE.template.md`, `assets/THIRD_PARTY_NOTICES.template.md`
