# itch.io 페이지 예시: 고정 화면 비주얼 노벨 (한·영·일)

웹 비주얼 노벨 '우리 아빠'(https://cozyloop.itch.io/my-dad)에 실제로 넣은 값입니다(2026-11).
화면 크기가 1280×720으로 고정된 스토리 게임에 맞춘 값이라, 폰·창 크기에 맞춰 늘어나는 게임은 `PAGE.template.md`를 따릅니다.
`[ ]` 부분과 작품 내용만 바꿔서 쓰세요.

## 기본 설정 (Create new project)

| 항목 | 값 |
| --- | --- |
| Title | My Dad (우리 아빠) |
| Project URL | `[계정].itch.io/[짧은-영어-이름]` |
| Short description | 한 줄 소개 (아래 예시) |
| Classification | Games |
| Kind of project | HTML |
| Release status | Released |
| Pricing | $0 or donate (후원 방식), Suggested donation $3.00 |

Short description 예시:

```
A single dad who believes he can't be loved, and the daughter who draws him for the whole world to see.
```

## Uploads와 Embed options

1. **Upload files**로 게임 zip을 올립니다(맨 위에 `index.html`).
2. 업로드된 파일에 **This file will be played in the browser** 체크.
3. Embed options: **Embed in page**, **Manually set size**, Viewport **1280 × 720**.
4. Frame options: **Mobile friendly**, **Fullscreen button** 체크. **Automatically start on page load**는 선택(끄면 Run game 버튼, 켜면 타이틀 화면이 바로 보임). 스크롤바와 SharedArrayBuffer는 끔.

zip을 바꿀 때는 새 파일을 올리고 체크한 뒤 예전 파일을 지웁니다. 설정값은 유지됩니다.

## Details

| 항목 | 값 |
| --- | --- |
| Genre | Visual Novel |
| Tags (최대 10개) | visual-novel, story-rich, multiple-endings, family, wholesome, slice-of-life, emotional, korean, choices-matter, 3d |
| AI generation disclosure | Yes → Graphics, Sound, Text and dialog, Code |
| Community | Comments |
| Visibility | 먼저 Draft로 저장해 확인한 뒤 Public |

이 밖에 언어(Korean, English, Japanese), 입력(Mouse, Keyboard, Touchscreen), 평균 플레이 시간(A few hours) 같은 항목이 보이면 함께 채웁니다.

## 이미지

| 항목 | 크기 | 비고 |
| --- | --- | --- |
| Cover image | 630 × 500 | 목록에 보이는 표지 |
| Screenshots | 1280 × 720, 6장 | 장면·시간대가 다른 것으로 |
| Banner (테마) | 960 × 320 | `scripts/itch_art.py banner`, 배너에 제목이 있으면 테마에서 제목 숨김 |
| Embed BG (테마) | 1280 × 720 | `scripts/itch_art.py embed`, 가운데를 Run game 버튼 자리로 비움 |

## 테마 (Edit theme)

게임 화면 색과 맞춥니다. '우리 아빠'는 밤 부엌의 램프 느낌으로 맞췄습니다.

| 항목 | 값 |
| --- | --- |
| BG color (바깥) | `#10162B` |
| BG2 / Inner column (본문 판) | `#1D2742` (배너 가장자리 색과 같게) |
| Text | `#F1F3F6` |
| Link | `#F4B740` |
| Button | `#F4B740` (글자가 흐리면 `#D9634A`) |
| Header font | 손글씨체 (Caveat, Patrick Hand 등) |
| Body font | Nunito |
| 스크린샷 위치 | 오른쪽 사이드바 |

## 설명문 (Description)

편집기에는 HTML 태그 없이 일반 텍스트로 붙여 넣습니다. 영어 → 한국어 → 일본어 순서이고, 내용 안내와 AI 사용 문단을 꼭 넣습니다.

```
My Dad is a story-driven visual novel about Jeongwoo, a game developer and single father who quietly believes he can't be loved, and his daughter Seoyun, who grows up drawing him until she draws him for the whole world to see.

Follow seventeen years of a small family: burst kimbap at dawn, a sports-day race run in dress shoes, a sketchbook full of Dad's back, a spring in Kyoto. Your choices decide whether Jeongwoo keeps saying "I'm fine" or finally lets the people around him in.

Features
• 17 chapters and 4 endings shaped by your choices
• Korean, English and Japanese
• Plays in the browser on PC and mobile, with auto-save, backlog and auto mode
• An ending album of instant photos that changes with the path you took

Content notes: divorce, a parent's illness, hospital scenes, loneliness. No violence or sexual content.

AI disclosure: Scene art and character faces were generated with VARCO (NC AI). Music and sound effects were created in collaboration with ElevenLabs. The English and Japanese translations and the game code were written with Claude (Anthropic).

The game is free. If it made you think of someone, a small donation helps me make the next one.

————————

우리 아빠는 사랑받지 못한다고 믿는 게임 개발자이자 혼자 딸을 키우는 아빠 정우, 그리고 그런 아빠를 그리며 자라 마침내 세상에 그려 보인 딸 서윤의 이야기를 담은 비주얼 노벨입니다.

새벽의 터진 김밥, 구두 신고 달린 운동회, 아빠의 뒷모습으로 가득한 스케치북, 교토의 봄. 열일곱 해 동안 작은 가족의 시간을 따라가며, 정우가 계속 "괜찮아"라고만 할지, 곁의 사람들에게 기댈지는 당신의 선택이 정합니다.

• 전 17장, 선택에 따라 엔딩 넷
• 한국어·영어·일본어 지원
• PC와 모바일 브라우저에서 바로 플레이, 자동 저장·지난 대사·자동 넘김
• 고른 길에 따라 달라지는 엔딩 즉석사진 앨범

내용 안내: 이혼, 부모의 병, 병원 장면, 외로움을 다룹니다. 폭력·선정적 내용은 없습니다.

AI 사용: 장면 그림과 인물 표정은 VARCO(NC AI)로 생성했고, 음악과 효과음은 ElevenLabs와 함께 만들었습니다. 영어·일본어 번역과 게임 코드는 Claude(Anthropic)로 작성했습니다.

무료로 즐기실 수 있습니다. 누군가가 떠올랐다면, 작은 후원이 다음 이야기를 만드는 힘이 됩니다.

————————

うちのパパは、自分は愛されないと思い込んでいるゲーム開発者でシングルファーザーのジョンウと、そんなパパを描きながら育ち、ついに世界に描いてみせた娘ソユンの物語です。

夜明けの破れキンパ、革靴で走った運動会、パパの背中でいっぱいのスケッチブック、京都の春。小さな家族の十七年をたどりながら、ジョンウが「大丈夫」と言い続けるのか、そばにいる人に頼れるのかは、あなたの選択で決まります。

• 全17章、選択によってエンディングは四つ
• 韓国語・英語・日本語に対応
• PC・スマホのブラウザでそのまま遊べます。オートセーブ、バックログ、オート送り
• 選んだ道で変わる、エンディングのインスタント写真アルバム

内容について：離婚、親の病気、病院の場面、孤独を扱います。暴力・性的な表現はありません。

AIの使用：場面の絵と表情は VARCO（NC AI）で生成し、音楽と効果音は ElevenLabs と共に制作しました。英語・日本語の翻訳とゲームのコードは Claude（Anthropic）で作成しました。

無料で遊べます。誰かを思い出したら、小さな支援が次の物語の力になります。
```

## 출시 후

- [ ] 데브로그 올리기 ([devlog-launch.md](devlog-launch.md))
- [ ] Payouts에서 정산 계정과 세금 정보(Tax interview) 입력 (기본 수수료 10%)
- [ ] 음악·그림 도구 약관을 현재 원문으로 다시 확인
