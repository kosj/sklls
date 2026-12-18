#!/usr/bin/env python3
"""박자 격자(박 길이, 첫 박)를 구하고, 자르기 좋은 자리를 찾는다.

  python3 beatgrid.py song.wav                        # {"period","offset"} → film.json의 beat에 넣는다
  python3 beatgrid.py song.wav --repeat 110 26        # 110초부터 26초와 같은 구간이 몇 박 뒤에 또 나오나
  python3 beatgrid.py song.wav --cut 104 139 96       # 104~139초에서 96박을 들어낼 때 앞뒤가 가장 닮은 박
템포가 흔들려 격자가 안 맞으면 실패한다(그런 곡은 박자 컷을 쓰지 말 것).
"""
import argparse
import json
import sys

import librosa
import numpy as np

a = argparse.ArgumentParser()
a.add_argument("song")
a.add_argument("--repeat", nargs=2, type=float, metavar=("시작", "길이"))
a.add_argument("--cut", nargs=3, type=float, metavar=("부터", "까지", "박수"))
a.add_argument("--max-drift", type=float, default=.08)
o = a.parse_args()
y, sr = librosa.load(o.song, sr=22050)
b = librosa.beat.beat_track(y=y, sr=sr, units="time", trim=False)[1]
A = np.vstack([np.arange(len(b)), np.ones(len(b))]).T
P, c = np.linalg.lstsq(A, b, rcond=None)[0]
drift = float(np.percentile(np.abs(A @ [P, c] - b), 95))
c -= np.floor(c / P) * P
print(json.dumps({"period": round(float(P), 8), "offset": round(float(c), 5)}), f" BPM {60 / P:.2f}, 격자와의 차이 {drift * 1000:.0f}ms(95%)")
if drift > o.max_drift:
    sys.exit("실패: 템포가 일정하지 않습니다")
if o.repeat:
    on, fps = librosa.onset.onset_strength(y=y, sr=sr, hop_length=256), sr / 256
    s, d = o.repeat
    X, res = on[int(s * fps):int((s + d) * fps)], []
    for k in range(8, int((len(on) / fps - s - d) / P)):
        i = int(round((s + k * P) * fps))
        Y = on[i:i + len(X)]
        if len(Y) == len(X):
            res.append((float(np.corrcoef(X, Y)[0, 1]), k))
    for r, k in sorted(res, reverse=True)[:5]:
        print(f"  {k}박 뒤({s + k * P:.2f}초): 닮음 {r:.2f}")
if o.cut:
    p, q, n = o.cut
    M, f = librosa.power_to_db(librosa.feature.melspectrogram(y=y, sr=sr, hop_length=256, n_mels=64) + 1e-6), sr / 256
    res = []
    for k in range(int((p - c) / P) + 1, int((q - c) / P)):
        t, w = c + k * P, int(P * f)
        i, j = int(t * f), int((t + n * P) * f)
        if j + w < M.shape[1]:
            res.append((float(np.abs(M[:, i:i + w] - M[:, j:j + w]).mean()), t))
    for r, t in sorted(res)[:6]:
        print(f"  {t:.2f} → {t + n * P:.2f}: 차이 {r:.1f}dB  (작을수록 좋음. 노래가 쉬는 자리인지 transcribe로 확인)")
