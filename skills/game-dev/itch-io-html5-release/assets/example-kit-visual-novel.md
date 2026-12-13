# 예시: '빛 없는 자(The Lightless)' 체험판 업로드 묶음 (2026-12)

고정 16:9 웹 비주얼 노벨, 기본 언어 영어 + 한국어·일본어, 손으로 하는 연출(길게 누르기·문지르기)이 차별점인 작품의 실제 값.
다른 작품에서는 출발점으로만 쓴다.

## 묶음 구성 (`kit_check.py` 통과, zip 40MB)

| 폴더 | 내용 |
|---|---|
| 01_game | 게임 zip: 파일 137개, 풀면 17MB |
| 02_cover | 정지 표지 630×500(영어 제목 크게, 한·일 제목 작게), 움직이는 표지 GIF 1.9MB·30장·80ms, 옛 한국어 제목판 |
| 03_screenshots | 1280×720 6장: 1 가장 화려한 장면(금빛 각인식), 2·3·4 새 연출(손 얹기, 베일 너머 속마음, 불길 문지르기), 5 이야기 장치(기억을 잃은 흑백 장면), 6 수수께끼 인물 |
| 04_page_art | 배너 960×320(양 끝을 테마 BG2로), Embed BG 1280×720 |
| 05_description_gifs | 560px·10fps 움짤 3개 2.4~2.8MB(손 얹기 4초, 베일 6초, 문지르기는 빨리 감기) |
| 06_video | 세로 소개 영상 69초(한국어 자막). 유튜브에 올려 Gameplay video 칸에 주소 |
| 07_text | page_text.txt(제목·한 줄 소개·설명 영→한→일·태그), settings.txt(칸별 값), devlog.txt |

## 칸별 값

| 칸 | 값 |
|---|---|
| Title / URL | The Lightless (Demo) / the-lightless |
| Kind · Release status · Pricing | HTML · In development · No payments(AI 에셋의 상업 이용 조건 확인 전) |
| Embed | Embed in page 1280×720, Mobile friendly(방향 Default — 세로·가로 모두 지원), Fullscreen button 켬, 자동 시작 끔 |
| Genre · Tags(10) | Visual Novel · Fantasy, Anime, Female Protagonist, Story Rich, Choices Matter, Multiple Endings, Short, Emotional, Magic, Atmospheric |
| AI generation disclosure | Yes → Graphics, Sound, Text and dialog, Code |
| Metadata | Languages: English, Korean, Japanese · Inputs: Mouse, Keyboard, Touchscreen · Average session: About a half-hour |
| Theme | BG #10162B, BG2 #1D2742, Text #F1F3F6, Link·Button #F4B740 |

## 움직이는 표지 명령 (불길 속에서 손을 뻗은 주인공)

```bash
python3 scripts/title_layer.py --title "The Lightless" --subtitle "빛 없는 자 · 光なき者" --out title.png
python3 scripts/cover_gif.py --base cover_art.png --overlay title.png --out 02_cover/cover_630x500_animated.gif \
  --shimmer 0,0,265,500 --protect 150,190,100,90 --protect 270,225,80,42,8 \
  --glow 160,222 --shards 160,222 --embers 5,260,230,500 --twinkle 506,286 --glint 360 \
  --first-png 02_cover/cover_630x500.png
```

## 겪은 것

- 스크린샷을 새 연출을 넣기 전에 찍어 두었다가 그대로 쓸 뻔함 → 마지막 빌드로 다시 찍음(`kit_check.py`가 막음).
- 캐릭터 테두리를 고친 뒤에도 같은 일 → 캐릭터가 나오는 스크린샷 4장과 움짤 1개를 다시 찍음.
- 문지르기 움짤이 3.04MB → 540px로 다시 만듦(`mkgif.py --max-mb 3`).
- 영어 페이지인데 표지에 한국어 제목이 크게 → 영어 제목판을 만들고 한국어판은 따로 둠.
