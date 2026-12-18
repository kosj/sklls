#!/usr/bin/env python3
"""가사 줄마다 낱말 시각을 재서 노래방 자막(lyrics.json)을 만든다. 안 맞는 줄이 있으면 실패한다.

  python3 align_lyrics.py song_voc.wav lines.json <작품 폴더>/lyrics.json

lines.json: [{"a": 13.6, "b": 18.5, "text": "첫째 줄 가사"}, ...]  a·b는 그 줄이 들어가는 넉넉한 구간(초).
반드시 최종 길이로 자른 노래에서 분리한 보컬을 넣는다.
"""
import argparse
import json
import sys

import numpy as np

from songkit import align, load16, syllables, whisper

a = argparse.ArgumentParser()
a.add_argument("vocal")
a.add_argument("lines")
a.add_argument("out")
a.add_argument("--lang", default="ko")
# 검증 곡의 분리 보컬에서 맞는 가사는 -3.3 이상, 다른 줄을 넣으면 -4.2 이하였다
a.add_argument("--min-score", type=float, default=-3.8)
o = a.parse_args()
y, L, m, HOP = load16(o.vocal), json.load(open(o.lines)), whisper(), 320
out, bad = [], []
for k, l in enumerate(L):
    score, w = align(m, y, l["a"], l["b"], l["text"], o.lang)
    # 위스퍼는 첫 낱말의 시작을 구간 처음으로 당겨 잡는다. 둘째 낱말 직전의 조용한 자리와 음절 길이로 다시 잡는다
    prev = out[-1]["words"][-1][2] if out else 0
    end, n = w[0][2], syllables(w[0][0])
    s = max(l["a"], prev + .10, end - 2.1)
    seg = y[int(s * 16000):int(end * 16000)]
    if len(seg) > HOP * 4:
        e = np.sqrt(np.convolve(seg ** 2, np.ones(HOP * 2) / (HOP * 2), "same"))[::HOP]
        quiet = np.where(e[:max(1, int(len(e) - n * 10))] < np.percentile(e, 90) * .3)[0]
        if len(quiet):
            s += (quiet[-1] + 1) * HOP / 16000
    w[0][1] = round(float(max(prev + .04, min(s, end - .22 * n), end - .36 * n)), 2)
    out.append({"words": w, "score": round(score, 2)})
    note = ""
    if score < o.min_score:
        note = "가사가 소리와 다름"
    elif any(q - p < 0 for _, p, q in w) or w[-1][2] - w[0][1] < .6:
        note = "시각이 이상함(구간 a·b 확인)"
    if note:
        bad.append(f"{k}번 '{l['text']}': {note}")
    elif score < -2:
        print("    아래 줄은 점수가 낮은 편: transcribe.py --guess로 한 번 더 확인")
    print(f"{k:3d} {score:6.2f} {w[0][1]:7.2f}-{w[-1][2]:7.2f} {l['text']} {note}")
for i, l in enumerate(out):  # 다음 줄과 겹치지 않게 보이는 시간을 정한다
    nxt = out[i + 1]["words"][0][1] if i + 1 < len(out) else 1e9
    st, en = l["words"][0][1], l["words"][-1][2]
    l["show"] = round(max(st - .45, out[i - 1]["hide"] if i else 0), 2)
    l["hide"] = round(min(en + .7, max(nxt - .18, en - .05)), 2)
json.dump(out, open(o.out, "w"), ensure_ascii=False)
if bad:
    sys.exit("실패:\n  " + "\n  ".join(bad))
print(f"OK: {len(out)}줄 → {o.out}")
