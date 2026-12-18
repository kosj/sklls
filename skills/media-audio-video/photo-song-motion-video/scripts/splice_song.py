#!/usr/bin/env python3
"""남길 구간만 이어 붙여 노래를 줄인다. 들어낸 길이가 박의 정수배가 아니면 실패한다.

  python3 splice_song.py song.wav out.wav --keep 0:22.60 30.405:124.08 170.91: --period 0.48781
"""
import argparse
import json
import sys

import numpy as np
import soundfile as sf

a = argparse.ArgumentParser()
a.add_argument("song")
a.add_argument("out")
a.add_argument("--keep", nargs="+", required=True, metavar="A:B")
a.add_argument("--period", type=float, required=True, help="beatgrid.py가 준 박 길이")
a.add_argument("--fade", type=float, default=.03)
a.add_argument("--tolerance", type=float, default=.03, help="허용하는 박자 어긋남(초)")
o = a.parse_args()
y, sr = sf.read(o.song, always_2d=True)
K = [(float(p or 0), float(q or len(y) / sr)) for p, q in (k.split(":") for k in o.keep)]
for (_, q), (p, _) in zip(K, K[1:]):
    n = (p - q) / o.period
    print(f"{q:.3f}초에서 {p - q:.3f}초({n:.2f}박)를 들어냄")
    if p <= q or abs(n - round(n)) * o.period > o.tolerance:
        sys.exit(f"실패: 정수 박이 아닙니다. 다음 구간을 {q + max(1, round(n)) * o.period:.3f}초에서 시작하세요")
x = int(o.fade * sr)
h = x // 2
th = np.linspace(0, np.pi / 2, x)[:, None]
out, at, pos = None, [], 0.0
for i, (p, q) in enumerate(K):
    part = y[max(0, int(p * sr) - (h if i else 0)):int(q * sr) + (h if i < len(K) - 1 else 0)]
    at.append({"from": p, "to": q, "shift": round(pos - p, 4)})  # 새 시각 = 옛 시각 + shift
    pos += q - p
    out = part if out is None else np.vstack([out[:-x], out[-x:] * np.cos(th) + part[:x] * np.sin(th), part[x:]])
sf.write(o.out, out, sr, subtype="PCM_16")
print(json.dumps({"duration": round(len(out) / sr, 3), "map": at}))
