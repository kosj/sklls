---
name: photo-song-motion-video
description: 모임·여행·가족 사진 여러 장으로 모션그래픽 영상을 만들고 AI 자작곡과 노래방 자막을 넣을 때 사용. 송년회·동창회·결혼·졸업·회고 영상, 사진 슬라이드쇼 영상, 뮤직비디오형 사진 영상, 박자에 맞춘 컷 편집, AI 노래 길이 줄이기, 잘못 부른 구절 지우기, 보컬 분리, 가사 싱크. photo slideshow video, motion graphics, year-end party or reunion video, AI song with vocals (VARCO Sound), karaoke captions, beat-synced editing, vocal separation, lyric alignment, HTML canvas to mp4.
metadata:
  category: media-audio-video
  tags: [photo-video, 사진영상, 송년회, 동창회, motion-graphics, 모션그래픽, karaoke, 노래방자막, ai-music, 자작곡, varco-sound, beat-sync, vocal-separation, 보컬분리, whisper, lyric-alignment, canvas, playwright, ffmpeg, pixel-art]
  version: 1.0.0
  status: stable
  source: ""
---

# 사진 + 자작곡 모션그래픽 영상

사진 여러 장과 AI가 만든 노래로 2분 안팎의 축하 영상을 만든다. 화면은 HTML 캔버스로 그려 한 프레임씩 찍고, 컷은 노래의 박에, 자막은 실제로 부르는 시각에 맞춘다.
2026년 12월의 동창 송년영상(사진 14장, 2분 21초, 1080p)을 만들며 검증했다. 아래 수치는 따로 적지 않으면 그 영상 기준 시작점이다.

## 언제 쓰나

- "모임 사진으로 영상 만들어줘", "송년회·동창회·결혼·졸업 영상", "사진에 자작곡 넣어서 모션그래픽으로"
- AI 노래를 줄이거나, 이상하게 부른 자리를 지우거나, 노래방 자막을 맞춰야 할 때(노래 도구만 따로 써도 된다)
- 반대로 이미 찍어 둔 동영상을 편집하는 일에는 맞지 않는다.

## 준비물

- `pip install playwright pillow numpy scipy soundfile librosa faster-whisper onnxruntime`, 크롬(또는 `playwright install chromium`), ffmpeg
- 작곡 도구: VARCO Sound `varco_music_generate` 또는 음악을 만드는 다른 도구. 커넥터 기능은 바뀌므로 그때의 도구 목록을 먼저 본다.
- 첫 실행 때 받는 모델: 받아쓰기(위스퍼 터보), 보컬 분리(Kim_Vocal_2). 메모리 8GB, CPU 2코어면 된다.

## 들어 있는 것

| 파일 | 하는 일 |
|---|---|
| `assets/starter/` | 시작 묶음. `film.html`, `film.json`(박자·사진별 자르기), `timeline.js`(순서표), `lib/`(장면·도트 그림·달리는 말·노래방 자막) |
| `scripts/prep_photos.py` | 사진 회전 바로잡기, 위치 정보 지우기, 뒤집힌 셀카 되돌리기, 시험용 그림 만들기 |
| `scripts/fetch_fonts.py` | 시작 묶음이 쓰는 무료 글꼴(OFL) 받기 |
| `scripts/transcribe.py` | 노래가 실제로 뭐라고 부르는지 받아쓰기, 애매한 줄의 후보 비교 |
| `scripts/beatgrid.py` | 박 길이·첫 박, 반복 구간, 자르기 좋은 자리 |
| `scripts/splice_song.py` | 남길 구간만 이어 붙이기(정수 박이 아니면 실패) |
| `scripts/separate_vocals.py` | 보컬·반주 분리 |
| `scripts/stray_vocals.py` | 가사에 없는 목소리 찾기 |
| `scripts/remove_vocal.py` | 정한 구간의 목소리만 지우기 |
| `scripts/align_lyrics.py` | 낱말 시각을 재서 노래방 자막 만들기 |
| `scripts/sheet.py` | 장면마다 세 순간을 한 장으로 모아 보기 |
| `scripts/render.py` | 장면별 렌더링, 고친 장면만 다시, 노래만 바꾸기 |
| `scripts/check_video.py` | 완성 파일 검사 |

## 작업 순서

1. **사진 읽기.** 모든 사진을 보고 장소·순서·사람 수·표정·읽히는 글자를 적는다. 파일 번호와 옷차림으로 하루의 순서(1차 → 2차 → 3차)를 짐작한다.
   짐작으로 쓴 문구는 사용자에게 짐작이라고 알린다. 사람 이름·관계는 사용자가 알려 준 것만 쓴다.
   `prep_photos.py`로 `img/`에 넣는다. 간판이나 병의 글자가 거꾸로면 `--flip`.
2. **이야기 정하기.** 모임에서 주제 하나를 뽑아 화면 전체의 주인공으로 삼는다(그 영상은 모임 이름과 2026년 말의 해에서 '달리는 말'을 골라 로딩 화면·제목·진행선·끝까지 이었다).
   흐름은 옛날(도트 그림) → 오늘의 사진 → 모두 함께(사진 벽) → 인사.
3. **노래 만들기.** 주제·분위기·꼭 들어갈 낱말을 적어 요청하고, 나온 곡을 모두 `transcribe.py`로 받아써서 고른다. 자세히: [references/music-generation.md](references/music-generation.md)
4. **노래 다듬기.** 길면 박에 맞춰 줄이고, 최종 길이의 노래에서 보컬을 분리해 가사 밖 목소리를 찾고, 가사 시각을 잰다. 자세히: [references/song-editing.md](references/song-editing.md)
   **노래 길이와 가사가 정해지기 전에는 순서표를 확정하지 않는다.** 컷이 모두 박에 물려 있어 노래가 바뀌면 다시 짜야 한다.
5. **순서표 짜기.** `assets/starter/`를 복사해 `film.json`에 박자를 넣고 `timeline.js`를 박 단위로 채운다. 가사 한 줄(대개 8박)에 장면 하나, 가사 뜻과 그림을 맞춘다("건배"에 잔 부딪히는 사진).
   장면 종류와 고르는 법: [references/scene-catalog.md](references/scene-catalog.md)
6. **모아 보기.** `sheet.py`로 전 장면을 보고 고친다. 얼굴이 자막·큰 글자·색종이에 가리는지, 컷에서 반쪽이 되는지 본다. 글자가 많은 장면은 `--cols 1`로 실제 크기도 본다.
7. **렌더링.** `render.py`로 한 번에 그리고 `check_video.py`를 통과시킨다. 2분 21초(4,236프레임)가 2코어에서 3분쯤 걸렸다.
8. **전달.** 영상과 노래 파일을 함께 준다. 소리를 직접 듣지 못했으면 받아쓰기로만 확인했다고 밝히고 한 번 들어 봐 달라고 한다.
   짐작으로 쓴 문구, 줄이거나 지운 노래 부분, 쓴 크레딧, 작곡 도구가 요구하는 출처 문구를 함께 적는다.
9. **고치기.** `python3 render.py <작품> song.wav out.mp4 --scenes 1`처럼 그 장면만 다시 그린다. 요청한 자리만 고치고, 같은 문구가 다른 장면에도 있으면 바꿀지 묻는다. 고친 파일은 새 이름으로 준다.

## 빠른 시작

```bash
cp -r assets/starter 작품 && python3 scripts/fetch_fonts.py 작품
python3 scripts/prep_photos.py 작품 --placeholder group1 group2 table:p toast:p food:p duo:p   # 진짜 사진은 이름=파일
python3 scripts/sheet.py 작품 sheet.jpg
python3 scripts/render.py 작품 song.wav out.mp4 && python3 scripts/check_video.py out.mp4 --project 작품 --song song.wav
```

## 관문

앞 단계의 관문을 통과하기 전에는 다음 단계로 넘어가지 않는다.

| 단계 | 통과 기준 | 확인 방법 |
|---|---|---|
| 1 사진 | 글자가 거꾸로 보이는 사진이 없고, `img/`의 사진에 위치 정보가 없다 | `scripts/prep_photos.py`로 옮긴 사진을 눈으로 확인 |
| 3 노래 | 받아쓴 가사가 주제와 분위기에 맞고, 이야기와 어긋나는 구절이 없다 | `scripts/transcribe.py` 출력을 끝까지 읽기 |
| 4 자르기 | 들어낸 길이가 모두 정수 박이고, 이은 자리의 낱말이 온전하다 | `scripts/splice_song.py`가 통과, 이은 앞뒤를 `scripts/transcribe.py`로 다시 듣기 |
| 4 목소리 | 자막에 없는 목소리가 없거나, 있는 것은 일부러 남겼다 | `scripts/stray_vocals.py` OK |
| 4 자막 | 모든 줄의 점수와 시각이 정상이다 | `scripts/align_lyrics.py` OK |
| 6 그림 | 페이지 오류가 없고, 얼굴·손글씨가 자막이나 큰 글자에 가리지 않는다 | `scripts/sheet.py` 통과 후 눈으로 확인 |
| 7 완성 | 프레임 수·길이·소리 크기가 맞고 중간 검은 화면이 없다 | `scripts/check_video.py` OK |
| 8 전달 | 짐작한 문구와 직접 듣지 못한 점을 알렸다 | 전달 글 다시 읽기 |

## 개인 자료

- 사진, 완성 영상, 사람 이름, 모임 이름은 저장소나 공개 주소에 올리지 않는다. 시작 묶음의 `.gitignore`가 `img/`와 영상·노래 파일을 막는다.
- 도트 그림 사람은 특징(옷 색, 안경)만 닮게 하고 놀리는 그림이 되지 않게 한다. 실제 얼굴은 고치지 않는다. 자르기·색 덮기·좌우 되돌리기까지만 한다.

## 참고 자료

- [references/music-generation.md](references/music-generation.md) — 작곡 요청문, 가사가 안 지켜질 때, 곡 고르기, 크레딧
- [references/song-editing.md](references/song-editing.md) — 줄이기, 보컬 분리, 잘못 부른 자리 지우기, 자막 시각
- [references/scene-catalog.md](references/scene-catalog.md) — 장면·전환 목록, 자리 잡는 수치, 새 장면 만드는 법
