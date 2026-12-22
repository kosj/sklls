# 웹 비주얼 노벨 시작 키트

브라우저에서 바로 하는 비주얼 노벨을 만드는 틀이다. '우리 아빠'(kosj/novel-farther)의 엔진에서 작품 내용을 모두 빼고, 작품마다 바뀌는 것을 `game.json` 한 파일로 모았다.
예제로 2장짜리 짧은 이야기 '작은 화분'(엔딩 2개, 한·영·일)이 들어 있다.

## 바로 해 보기

```bash
cp -r starter 내게임 && cd 내게임
python3 tools/build.py          # 대본 검사, 번역 정리, index.html 만들기 (빠진 그림·소리는 경고)
python3 tools/placeholders.py   # 빠진 그림·소리를 자리표시로 만들기 (있는 파일은 건드리지 않음)
python3 tools/build.py          # 다시 빌드
# index.html 을 브라우저로 연다
```

필요한 것: Python 3, Pillow(`pip install pillow`, 자리표시용), Node.js(선택, 스크립트 문법 검사).

## 폴더

| 경로 | 내용 | 손으로 고치나 |
| --- | --- | --- |
| `game.json` | 작품 설정: 언어, 인물, 장면, 소리, 엔딩, 화면 문구 | 고친다 |
| `script/s10.txt …` | 장별 대본. 번호 사이를 비워 두면 장을 끼워 넣기 쉽다 | 고친다 |
| `i18n/strings.json` | 번역할 문장 목록. 빌드가 새 문장을 빈 칸으로 더한다 | 번역 칸을 채운다 |
| `i18n/unused.json` | 대본에서 빠진 문장의 옛 번역 (다시 쓸 때 참고) | 빌드가 만든다 |
| `images/anim/` | 장면 `bg_장면.jpg`, 변형·컷 `bg_장면_이름.jpg`, 얼굴 `face_세트_표정.webp` | 그림을 넣는다 |
| `images/photo/` | 엔딩 앨범 사진(선택) | 그림을 넣는다 |
| `audio/` | 배경음·효과음 | 소리를 넣는다 |
| `index.html`, `i18n/<언어>.js` | 게임. 빌드 결과 | 고치지 않는다 (배포를 위해 커밋은 한다) |
| `build/` | 빌드 중간 파일(`assets.json` 필요한 파일 목록, `S.gen.js` 대본 데이터) | 커밋하지 않는다 |
| `tools/engine.html` | 엔진 틀(화면, 연출, 저장, 메뉴, 갤러리) | 엔진을 바꿀 때만 |
| `tools/ext/*.js` | 엔진에 덧붙는 모듈: `stage.js`(움직이는 스탠딩), `ink.js`(먹 번짐 전환), `acts.js`(멈추는 연출 `%title`·`%battle`). 빌드가 이름순으로 합친다 | 연출을 더할 때 |
| `tools/ext/skin.css` | (선택) 작품 스킨. 엔진 CSS 뒤에 들어간다. 크기를 바꾼 요소는 휴대폰 가로 규칙도 같이 적는다 | 작품마다 |
| `tools/ui_base.json` | 메뉴 같은 기본 화면 문구 (한·영·일) | 거의 안 고친다 |

## 대본 문법

```
@room ~motes               장면 전환 (~효과: rain drizzle sleet storm snow petal leaf motes firefly star confetti none)
#ch 1 시든 잎               장 시작 (번호는 자동, 앞의 숫자는 아무거나)
N: 내레이션 !phone          내레이션, 끝에 !효과음
하나[sad]: 대사             인물[표정]: 대사 (표정을 안 쓰면 n)
하나[thk]: (속마음)          주인공(protagonist)의 괄호 대사는 속마음으로 보인다
엄마: (문자) 내용            "(문자) "로 시작하면 문자 메시지 상자, "(답장) "은 답장
메모: 책·편지 내용           book_speaker 로 정한 화자는 종이 한 장처럼 보인다
@=sad / @=                 같은 장면의 표정 변형 그림 bg_room_sad.jpg (카메라 이어받음) / 원래대로
@+pot / @+                 같은 장면의 다른 컷 bg_shop_pot.jpg (새 카메라) / 원래대로
? 질문                      선택지 시작 (2~4개)
> 문구 | 점수 | brave+1     선택지: 문구 | 마음 점수 | 플래그 (+ - =)
  하나[s]: 응답              두 칸 들여쓰기 = 그 선택의 응답 줄
?? 마음 높을 때 내레이션     ?: 낮을 때 내레이션 (heart.high 기준)
?if brave>=1 … ?else … ?end 조건 분기 (조건: 이름, !이름, 이름>=2, 여러 개면 모두 만족)
:라벨 / -> 라벨 / ?go 조건 -> 라벨 / $ love=1
#end A                     엔딩 (game.json endings 에 있어야 함)
%title 淸風拂塵 | 맑은 바람   멈추는 연출: 먹빛 바탕에 붓글씨가 한 자씩 찍힌다 (큰 글씨 | 작은 글씨). 누르면 넘어간다
%battle bamboo             멈추는 연출: 3D 전투 (game.json battles 의 id, battle.js 가 있어야 함. 없으면 그냥 넘어간다)
// 메모                     빌드가 무시하는 줄
```

표정 16종: n 보통, s 미소, l 활짝, sad 슬픔, cry 눈물, sur 놀람, ang 화남, emb 부끄러움, wor 걱정, tsm 눈물 고인 미소, ser 진지, tir 지침, pout 삐침, smk 장난, thk 머뭇, pan 당황.
표정에 따라 화면 분위기(슬픔은 푸르게, 웃음은 밝게 …)와 작은 효과가 바뀐다. 그 표정 그림이 없으면 `_n` 그림을 쓴다.

대사 10~15줄마다 `@+컷`이나 `@=변형`으로 화면을 바꾸면 한 그림에 너무 오래 머물지 않는다.

## 설정 파일 (game.json)

| 키 | 뜻 |
| --- | --- |
| `id` | 저장 키 앞부분. 작품마다 다르게 (같은 도메인의 다른 게임과 저장이 섞이지 않게) |
| `langs` | 언어 목록. 첫 언어가 대본 원문. 하나만 두면 언어 버튼이 숨는다 |
| `protagonist` | 주인공 이름(대본의 화자 이름). 속마음과 선택지 얼굴에 쓴다 |
| `book_speaker` | 책·편지처럼 보일 화자 이름. 안 쓰면 `""` |
| `cover` | 타이틀 배경으로 쓸 장면 키 |
| `default_bgm` | 장면에 배경음을 안 정했을 때의 곡 |
| `heart` | 마음 눈금 0~10: `start` 시작값, `range` 선택지 점수를 모두 땄을 때 더해지는 양, `high` 이상이면 `??` 줄, `show` 메뉴에 보일지 |
| `chapter_label` | 언어별 장 번호 형식 (`{n}` 자리에 번호) |
| `theme` | CSS 색·글꼴 덮어쓰기. 예: `{"--lamp": "#f4b740", "--night": "#10162b", "--display": "\"Caveat\", cursive"}` |
| `jpg_fallback` | 장면 그림을 AVIF만 둘 때, AVIF를 못 여는 브라우저가 JPG를 받을 주소(끝에 `/`). JPG도 같이 두면 비워 둔다 |
| `ui` | 화면 문구 덮어쓰기: `title`, `tagline`(필수), `bookLab`, `bookName`, 크레딧 `rollArtV`·`rollSoundV`·`rollTransV`, 마지막 줄 `rollLast`, 앨범 사진 캡션 `ph_<키>` |
| `characters` | 화자별 이름 번역 `names`, 얼굴 세트 `faces`: `[{"until": 4, "set": "jw30"}, {"set": "jw40"}]` (4장까지 jw30, 그 뒤 jw40). 얼굴이 없는 인물은 `faces`를 빼고, 대사창에 이름만 나온다 |
| `cast` | 엔딩 크레딧에 얼굴을 보일 인물 `[{"who": "하나", "set": "hana"}]` |
| `scenes` | 장면 키별 `name`(언어별), `fx`(기본 효과), `bgm`(들어갈 때 곡), `sfx`(들어갈 때 효과음) |
| `bgm`, `sfx` | 소리 파일. 효과음은 `vol`(0~1), `fx`(`flash` 번쩍, `wipe` 책장 넘김, `sms` 문자 상자 흔들림). `choice`, `chapter`는 선택·장 시작에 쓰인다 |
| `chapters` | 장 카드에 제목 아래로 보일 한 줄(언어별), 예: "봄 · 하나 27세" |
| `endings` | 엔딩 ID별 `img`(장면 키), `fx`, `bgm`, `t` 제목, `got` 이 길을 고른 이유, `hint` 아직 못 본 사람에게 주는 힌트, `photo`(앨범에 `end<ID>` 사진), `sad`(크레딧 얼굴을 슬픈 표정으로) |
| `characters.<이름>.sprite` | 움직이는 스탠딩: `{"set": "mj", "ex": ["n","s","sad"], "side": "left", "blink": true, "map": {"cry": "sad"}, "noblink": ["s"], "bex": ["s"], "mex": ["n","s"]}`. `ex`는 가진 표정 그림, 없는 표정은 가까운 것으로(또는 `map`으로) 바꿔 쓴다. 그림은 `images/ch/<set>_<표정>.webp`(768×1024 투명), 눈 감은 그림 `<set>_blink.webp`, `bex` 표정은 제 눈 감은 그림 `<set>_<표정>_blink.webp`, `mex` 표정은 음성 립싱크용 입 벌린 그림 `<set>_<표정>_o.webp`. `"cut": true`면 `<set>_body.webp`·`<set>_cut.webp`(스킬의 `scripts/make_cutout.py`)로 머리·몸·뒷머리를 따로 움직인다. 없으면 한 장 그대로 숨만 쉰다 |
| `stage_meta.<set>` | 스탠딩을 움직이는 기준(그림 너비·높이를 1로): `{"head": [cx, cy, 반지름], "neck": y, "waist": y, "eye": [x, y, w, h], "mouth": [x, y, w, h], "lip": {"n": y}}`. `lip`은 표정별 다문 입술 선 높이(입 그림을 접는 축). `eye`가 없으면 눈을 깜박이지 않고, `mouth`가 없으면 입을 움직이지 않는다(`mex`가 있으면 빌드가 멈춘다) |
| `routes` | 선택(갤러리의 갈림길 지도): `{"start": "trust", "nodes": {"trust": {"at": "6.1", "out": [{"opts": [0,1], "next": "t2"}, {"opts": [2], "end": "D"}]}}}`. `at`은 '장.그 장의 몇 번째 선택지', `opts`는 고른 번호(0부터), 갈래는 `next`(다음 갈림길) 또는 `end`(엔딩). 빌드가 번호·엔딩을 검사한다. 본 선택지·엔딩만 밝히고, 갈림길을 누르면 그 앞까지의 선택을 적용해 바로 다시 시작한다 |
| `scenes.<키>.stage` | `false`면 그 장면에서는 스탠딩을 숨긴다(그림만으로 가는 장면). `@+컷`이 떠 있는 동안에도 숨는다 |
| `chapter_labels` | 장 번호 이름을 직접 정할 때: `{"ko": ["서장", "제1장", …]}` |
| `ink` | `true`면 장면이 바뀔 때 먹이 번져 덮었다 걷힌다 |
| `battles` | `%battle id`가 쓸 전투: `{"id": {"arena": 장면 키, "bgm": 곡, "a": 주인공, "b": 상대}}`. 전투 모듈은 `game-dev/web-3d-fight-scene` |
| `head` | `<title>` 뒤에 넣을 HTML(검색용 meta 등) |
| `album` | 엔딩을 하나라도 보면 열리는 공통 앨범 사진 키 목록 (`images/photo/<키>.webp`). 비우면 앨범이 숨는다 |

## 번역

1. 빌드하면 `i18n/strings.json`에 번역할 문장이 대본 순서로 정리된다. 항목마다 `kind`(line 대사, ch 장 제목, q 질문, opt 선택지), `who`(화자), `at`(대본 위치), 원문, 언어별 칸이 있다.
2. 빈 칸을 채운다. 번역은 '종류 + 화자 + 원문'으로 찾으므로 대본 순서를 바꿔도 이어진다. 원문을 고친 줄만 다시 빈 칸이 된다(옛 번역은 `i18n/unused.json`).
3. 지킬 것(빌드가 검사): 주인공 속마음은 번역도 ASCII 괄호 `( )`로 감싼다. 문자·답장 줄은 그 언어의 표식(`(text) `, `(メッセージ) ` 등, `tools/ui_base.json`의 `smsTag`·`replyTag`)으로 시작한다.
4. 인물별 말투표를 먼저 정하고, 이름 표기는 언어마다 하나로 고정한다(`characters.names`).
5. 출시 전에는 `python3 tools/build.py --strict`가 경고 없이 끝나야 한다.

## 그림과 소리

- 장면 1280×720 JPG(품질 86). 웹용으로 같은 이름의 `.avif`를 두면 AVIF를 여는 브라우저는 그것을 쓴다.
- 얼굴 300×336 투명 WebP. 세트 이름은 인물 × 나이대(`hana`, `jw30`, `jw40` …).
- 필요한 파일 목록은 빌드 뒤 `build/assets.json`에 있다(`exists: false`가 빠진 것). 진짜 그림을 같은 이름으로 넣으면 자리표시를 덮는다.
- 그림 만들기·고치기는 sklls의 `art-animation/ai-character-consistency`, 소리 라이선스는 `game-dev/web-visual-novel/references/sound.md`.

## 시험과 출시

sklls의 `game-dev/web-visual-novel/scripts/`에 있는 도구를 쓴다(`VN=그 폴더 경로`).

```bash
python3 $VN/playtest.py --url file://$PWD/index.html first second high low   # 처음부터 엔딩까지 자동 플레이
python3 $VN/scene_sheet.py --game . --script build/S.gen.js                   # 장면 순서 대조표
```

- 자동 플레이는 전략마다 엔딩에 도착하고 오류·빠진 파일이 0이어야 한다.
- 휴대폰 백그라운드 소리는 sklls `web-frontend/web-game-mobile-polish`의 `check_background_audio.py`로 확인한다(`--click '#mNew' --click '#chcard'`).
- 웹: 폴더째 GitHub Pages로 올린다(`build/`, `tools/`는 있어도 되지만 공개하고 싶지 않으면 빼고 올린다).
- itch.io: sklls `game-dev/itch-io-html5-release`의 `build_itch_zip.py --include index.html i18n images audio`.

## 엔진이 하는 일

자동 저장·이어하기, 지난 대사, 자동 넘김, 그림만 보기, 장 이동(지나간 장까지), 언어 전환(보던 자리 유지, 처음엔 브라우저 언어), 글자 속도, 소리·감정 연출 켜고 끄기, 엔딩·앨범·장면 갤러리, 엔딩 크레딧.
장면 켄 번스, 날씨 입자, 빗소리·천둥 합성, 표정별 화면 분위기, 장 카드, 문자 상자, 책 페이지.
휴대폰에서 화면을 벗어나면 소리와 자동 넘김을 멈추고 돌아오면 이어 튼다. 얼굴 창 유리 흐림은 깜박이지 않게 짜여 있다.
조작: 화면 터치, Space·Enter, Esc 메뉴, A 자동, L 지난 대사, H 그림만.
자동 테스트용으로 `cur()`, `advance()`, `st`, `heart()`, `curBg`, `faceSrc`, `BG`, `$`가 전역에 있다.
