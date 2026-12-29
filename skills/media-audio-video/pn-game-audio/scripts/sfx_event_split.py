#!/usr/bin/env python3
"""생성한 효과음 WAV를 '소리 한 번' 단위로 쪼개고 재서 고를 수 있게 한다.

  python3 sfx_event_split.py raw/*.wav                      # 표: 시작, 길이, 어택, 음량, 음색
  python3 sfx_event_split.py raw/*.wav --out cut            # 한 번씩 잘라 cut/<이름>_<번호>.wav 로 저장
  python3 sfx_event_split.py final/*.wav --single           # 게임에 넣기 전: 소리가 정확히 한 번이 아니면 실패(종료 코드 1)

단발로 요청해도 한 파일에 같은 소리가 3~7번 들어 있는 일이 흔하다(VARCO Sound). 버리지 말고 쪼개면 변형 후보가 된다.
attack: 시작에서 가장 큰 곳까지(초). centroid: 음색의 밝기(Hz). low: 150Hz 아래 에너지 비율(1에 가까우면 휴대폰 스피커에서 안 들린다).
필요한 것: numpy, soundfile
"""
import argparse, sys
from pathlib import Path
import numpy as np, soundfile as sf

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('files', nargs='+')
ap.add_argument('--floor', type=float, default=0.07, help='가장 큰 음량 대비 이 비율보다 작으면 조용한 곳으로 본다')
ap.add_argument('--gap', type=float, default=0.08, help='이만큼(초) 조용하면 다른 소리로 본다')
ap.add_argument('--min', type=float, default=0.04, help='이보다 짧은 소리는 버린다(초)')
ap.add_argument('--tail', type=float, default=0.12, help='잘라 낼 때 뒤에 남길 여운(초)')
ap.add_argument('--out')
ap.add_argument('--single', action='store_true')
a = ap.parse_args()

bad = 0
for name in a.files:
    x, sr = sf.read(name, always_2d=True)
    m = x.mean(1); h = max(1, int(sr * .01))
    e = np.sqrt(np.convolve(m ** 2, np.ones(h) / h, 'same'))[::h]
    on = e > e.max() * a.floor if e.max() > 1e-4 else np.zeros(len(e), bool)
    ev, i, gap = [], 0, max(1, round(a.gap * 100))
    while i < len(e):
        if not on[i]:
            i += 1; continue
        j = k = i
        while k < len(e) and k - j <= gap:
            if on[k]: j = k
            k += 1
        if (j + 1 - i) * .01 >= a.min: ev.append((i, j + 1))
        i = j + gap
    stem = Path(name).stem
    print(f'{stem}  {len(m) / sr:.2f}s  소리 {len(ev)}번')
    if a.single and len(ev) != 1: bad += 1
    for n, (s, t) in enumerate(ev):
        c = m[s * h:t * h]; p = np.abs(np.fft.rfft(c)) ** 2; q = np.fft.rfftfreq(len(c), 1 / sr); tot = p.sum() or 1; k = e[s:t]
        print(f'  [{n}] {s * .01:5.2f}s +{(t - s) * .01:.2f}s  attack {k.argmax() * .01:.2f}  {20 * np.log10(k.max() + 1e-9):5.1f}dB  centroid {(p * q).sum() / tot:6.0f}  low {p[q < 150].sum() / tot:.2f}')
        if a.out:
            Path(a.out).mkdir(parents=True, exist_ok=True)
            end = min(len(x), int(t * h + a.tail * sr), ev[n + 1][0] * h - h if n + 1 < len(ev) else len(x)); y = x[max(0, s * h - h):end].copy(); f = min(len(y) // 2, int(.05 * sr)); y[-f:] *= np.linspace(1, 0, f)[:, None] ** 2
            sf.write(Path(a.out) / f'{stem}_{n}.wav', y, sr, subtype='PCM_16')
if bad: print(f'실패: 소리가 한 번이 아닌 파일 {bad}개')
sys.exit(1 if bad else 0)
