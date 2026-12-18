#!/usr/bin/env python3
"""정한 구간에서 목소리만 지우고 반주는 남긴다. AI가 연주 지시문을 노래해 버린 자리에 쓴다.

  python3 remove_vocal.py song.wav song_voc.wav out.wav --drop 135.40:139.2 [--mute 136.72:137.70] [--ring 1.6]

--mute: 반주도 없이 목소리만 있던 자리. 분리 찌꺼기가 남으므로 아예 끈다.
--ring: 지운 뒤 이어지는 마지막 타격에 잔향을 입혀 빈틈을 메우고, 그만큼 끝을 늘려 서서히 줄인다.
"""
import argparse

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

a = argparse.ArgumentParser()
a.add_argument("song")
a.add_argument("vocal")
a.add_argument("out")
a.add_argument("--drop", nargs="+", required=True)
a.add_argument("--mute", nargs="+", default=[])
a.add_argument("--ring", type=float, default=0)
o = a.parse_args()
y, sr = sf.read(o.song, always_2d=True)
v, sv = sf.read(o.vocal, always_2d=True)
if sr != sv or abs(len(y) - len(v)) > 64 or y.shape[1] != v.shape[1]:
    raise SystemExit("노래와 보컬 파일의 길이·형식이 다릅니다. 같은 파일에서 분리한 것인지 확인하세요")
n = min(len(y), len(v))
y, v = y[:n], v[:n]
t = np.arange(n) / sr
R = lambda L: [tuple(map(float, x.split(":"))) for x in L]


def gate(p, q, f=.12):
    return (np.clip((t - p) / f, 0, 1) * np.clip((q - t) / f + (q >= n / sr), 0, 1))[:, None]


for p, q in R(o.drop):
    y = y - v * gate(p, q)
for p, q in R(o.mute):
    y = y * (1 - gate(p, q, .06))
if o.ring:
    y = np.vstack([y, np.zeros((int(o.ring * sr), y.shape[1]))])
    L = int(1.9 * sr)
    ir = np.random.default_rng(3).normal(size=(L, y.shape[1])) * np.exp(-np.arange(L) / sr * 3.6)[:, None]
    ir = sosfilt(butter(2, [180, 5200], "band", fs=sr, output="sos"), ir, axis=0)
    ir /= np.sqrt((ir ** 2).sum(0))
    s = int(min(p for p, _ in R(o.drop)) * sr)
    dry = y[s:].copy()
    y[s:] += .33 * np.stack([fftconvolve(dry[:, c], ir[:, c])[:len(dry)] for c in range(y.shape[1])], 1)
    tt = np.arange(len(y)) / sr
    y *= np.clip((len(y) / sr - tt) / 1.0, 0, 1)[:, None]
y /= max(1, np.abs(y).max() / .89)
sf.write(o.out, y, sr, subtype="PCM_16")
print(f"{o.out}: {len(y) / sr:.2f}초")
