# 노래 다듬기

순서가 중요하다: **자르기 → 분리 → 가사 밖 목소리 → 지우기 → 가사 시각.** 자르기 전에 잰 시각은 쓸 수 없다.

## 1. 줄이기

```bash
python3 scripts/beatgrid.py song.wav                       # 박 길이와 첫 박
python3 scripts/beatgrid.py song.wav --repeat 110 26       # 2절 후렴이 몇 박 뒤에 또 나오나
python3 scripts/beatgrid.py song.wav --cut 104 139 96      # 96박을 들어내기 좋은 자리
python3 scripts/splice_song.py song.wav cut.wav --keep 0:22.60 30.405:124.08 170.91: --period 0.48781
```

- 사진 14장에는 2분 20초 안팎이 알맞았다. 3분 14초 곡에서 절의 두 줄(16박)과 '2절 후렴 뒷반 ~ 마지막 후렴 앞반'(96박)을 들어냈다.
- 가장 잘 붙는 자리는 **같은 구간끼리**다. 후렴 시작보다 후렴 한가운데(줄과 줄 사이)가 앞뒤 소리가 더 닮았다. `--cut`이 닮은 순서로 알려 준다.
- 이음매는 0.03초 교차 페이드면 충분하다. 박이 어긋나면 길게 겹쳐도 티가 난다.
- 이은 자리 앞뒤 10초를 `transcribe.py --from --to`로 다시 들어 낱말이 잘리지 않았는지 본다.
- `splice_song.py`가 내는 `shift`로 옛 시각을 새 시각으로 옮긴다.

## 2. 보컬 분리

```bash
python3 scripts/separate_vocals.py cut.wav cut      # cut_voc.wav, cut_inst.wav
```

2코어에서 노래 길이의 2배 안팎이 걸린다(16초에 25초). 배경으로 돌리고 그동안 장면을 그린다. 받아쓰기나 크롬을 무겁게 같이 돌리면 8GB에서 죽을 수 있다.

## 3. 가사 밖 목소리

```bash
python3 scripts/align_lyrics.py cut_voc.wav lines.json lyrics.json
python3 scripts/stray_vocals.py cut_voc.wav lyrics.json --listen
```

그 영상에서는 세 곳이 나왔다.

- 전주의 구호와 하나·둘·셋·넷: 오히려 좋아서 살리고, 오프닝 글자를 그 시각에 맞췄다(`shout`). `--allow`로 받아들인다.
- 간주의 "헤이!": 화면에도 글자로 띄웠다(`rope`의 `hey`).
- 끝의 "electric guitar finish": 연주 지시문을 노래한 것. 지웠다.

## 4. 지우기

```bash
python3 scripts/remove_vocal.py cut.wav cut_voc.wav final.wav --drop 135.40:139.6 --mute 136.72:137.70 --ring 1.6
```

- 반주와 겹친 자리는 `--drop`, 목소리만 있던 자리는 `--mute`(분리 찌꺼기가 남는다).
- 마지막 타격 사이가 비면 `--ring`으로 잔향을 준다. 노래가 그만큼 길어지므로 순서표의 끝 박도 늘린다.
- 지운 뒤 `transcribe.py final.wav --from …`으로 그 말이 정말 사라졌는지 확인한다.

## 5. 자막 시각

- `lines.json`의 구간은 앞뒤 줄이 조금 걸쳐도 되게 넉넉히(한 줄 4~5초) 잡는다. 같은 가사의 후렴도 나올 때마다 따로 적는다.
- 반드시 분리한 보컬로 잰다. 반주가 섞이면 첫 낱말 시작이 흔들린다.
- 점수: 맞는 가사는 -3.3 이상, 틀린 가사는 -4.2 이하였다(33줄). 기준은 -3.8. -2보다 낮으면 `--guess`로 한 번 더 본다.
- 숫자는 부르는 대로 세야 한다(2026년 = 여섯 음절). 도구가 처리한다.

## 소리 크기

`check_video.py`는 -18~-11 LUFS를 통과시킨다. 검증 영상은 -14.2 LUFS, 피크 -1.9 dBTP였다.
