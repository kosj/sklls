#!/usr/bin/env python3
"""자막에 없는 목소리를 찾는다. AI 작곡이 노래해 버린 연주 지시문·구호를 잡는다. 하나라도 있으면 실패한다.

  python3 stray_vocals.py song_voc.wav lyrics.json [--allow 4.3:8.0 66.5:69.2] [--listen]

듣고 일부러 남기는 구호는 --allow로 받아들인다(화면에도 글자로 보여 주면 좋다). --listen은 뭐라고 하는지 받아쓴다.
"""
import argparse
import json
import sys

import numpy as np

from songkit import hear, load16

a = argparse.ArgumentParser()
a.add_argument("vocal")
a.add_argument("lyrics")
a.add_argument("--allow", nargs="+", default=[])
a.add_argument("--min-len", type=float, default=.4)
a.add_argument("--listen", action="store_true")
o = a.parse_args()
y = load16(o.vocal)
H = 800  # 0.05초
e = np.sqrt((y[:len(y) // H * H].reshape(-1, H) ** 2).mean(1))
ly = json.load(open(o.lyrics))
t = np.arange(len(e)) * H / 16000
sung = np.zeros(len(e), bool)
for l in ly:
    sung |= (t >= l["words"][0][1] - .5) & (t < l["words"][-1][2] + .8)  # 끝소리 여운까지
on = e > np.percentile(e[sung], 75) * .2
ok = sung.copy()
for r in o.allow:
    p, q = map(float, r.split(":"))
    ok |= (t >= p) & (t < q)
runs, i = [], 0
hit = on & ~ok
while i < len(hit):
    if hit[i]:
        j = k = i
        while k < len(hit) and k - j < 8:  # 0.4초 안의 빈틈은 이어진 것으로 본다
            if hit[k]:
                j = k
            k += 1
        if hit[i:j + 1].sum() * .05 >= o.min_len:
            runs.append((t[i], t[j] + .05))
        i = j
    i += 1
m = None
for p, q in runs:
    x = ""
    if o.listen:
        from songkit import whisper
        m = m or whisper()
        x = " / ".join(s[2] for s in hear(m, y, max(0, p - .3), q + .3, None))
    print(f"가사에 없는 목소리 {p:.2f}~{q:.2f}초 {x}")
if runs:
    sys.exit(f"실패: {len(runs)}곳. 지우려면 remove_vocal.py, 남기려면 --allow")
print("OK: 가사 밖 목소리 없음")
