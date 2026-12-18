#!/usr/bin/env python3
"""노래가 실제로 뭐라고 부르는지 받아쓴다. AI 작곡은 준 가사를 안 지킬 수 있으니 고르기 전에 반드시 돌린다.

  python3 transcribe.py take1.mp3 take2.mp3 [--window 16] [--from 0 --to 60]
  python3 transcribe.py song.wav --guess 21.5 27 "후보 가사 1" "후보 가사 2"   # 애매한 줄: 점수가 0에 가까운 쪽
"""
import argparse

from songkit import align, hear, load16, whisper

a = argparse.ArgumentParser()
a.add_argument("files", nargs="+")
a.add_argument("--window", type=float, default=20)
a.add_argument("--from", dest="a", type=float, default=0)
a.add_argument("--to", dest="b", type=float)
a.add_argument("--lang", default="ko")
a.add_argument("--guess", nargs="+", metavar="A B 가사…")
o = a.parse_args()
m = whisper()
for f in o.files:
    y = load16(f)
    print(f"== {f} ({len(y) / 16000:.1f}초)")
    if o.guess:
        p, q = map(float, o.guess[:2])
        for s, t in sorted(((align(m, y, p, q, t, o.lang)[0], t) for t in o.guess[2:]), reverse=True):
            print(f"  {s:6.2f}  {t}")
        continue
    t, end = o.a, min(o.b or 1e9, len(y) / 16000)
    while t < end - 1:
        got = hear(m, y, t, min(t + o.window, end), o.lang)
        # 창 끝에 걸린 마지막 줄은 다음 창에서 처음부터 다시 듣는다
        nxt = t + o.window
        if len(got) > 1 and nxt < end and got[-1][1] > nxt - 1:
            nxt = max(got[-1][0] - .3, t + 5)
            got = got[:-1]
        for s, e, x, p in got:
            print(f"{s:7.2f}-{e:7.2f}  {x}  ({p:.2f})")
        t = nxt
