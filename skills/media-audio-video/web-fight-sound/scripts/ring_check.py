#!/usr/bin/env python3
"""타격음에 종소리처럼 남는 맑은 음이 있는지 잰다. 쇠붙이 소리가 종처럼 들리는 것은 타격 뒤에 좁은 음 하나가 오래 서 있기 때문이다.
사용: ring_check.py 소리.wav|mp3 ... [--over 14] [--level -30]
  over   둘레 잡음보다 몇 dB 튀어나오면 '서 있는 음'으로 보나   level  타격의 가장 큰 순간보다 몇 dB 안쪽이면 들린다고 보나
둘 다 넘는 소리가 있으면 종료 코드 1. 값은 '수은 결투' 기준 시작점이다: 사용자가 종소리 같다고 한 두 소리가 -19dB와 -23dB, 고친 소리가 -45dB와 -42dB였다. 마지막 판단은 사람 귀로 한다."""
import argparse, subprocess, sys
import numpy as np
SR = 48000
def load(f):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True)
    if r.returncode: raise SystemExit(f'읽지 못함: {f}')
    return np.frombuffer(r.stdout, np.float32).astype(float)
def ring(x):
    """타격 0.10초 뒤부터 0.40초 동안: 가장 센 좁은 음의 높이(dB, 둘레 잡음 대비), 세기(dB, 타격 대비), 음높이(Hz), T30(초)"""
    e = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, 'same')); p = int(np.argmax(e)); pk = e[p] + 1e-12; d = 20 * np.log10(e[p:] / pk + 1e-9); below = np.where(d < -30)[0]; t30 = (below[0] if len(below) else len(d)) / SR
    t = x[p + int(.10 * SR):p + int(.50 * SR)]
    if len(t) < 4800: return 0.0, -99.0, 0, t30
    X = np.abs(np.fft.rfft(t * np.hanning(len(t)), 32768)); f = np.fft.rfftfreq(32768, 1 / SR); i = np.arange(0, len(X), 40); floor = np.interp(np.arange(len(X)), i, [np.median(X[max(0, k - 170):k + 170]) for k in i]) + 1e-9; m = (f > 500) & (f < 9000); q = int(np.argmax(np.where(m, X, 0)))
    return float(20 * np.log10(X[q] / floor[q] + 1e-9)), float(20 * np.log10(2 * X[q] / (len(t) * .5) / pk + 1e-9)), int(f[q]), t30
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('files', nargs='+'); p.add_argument('--over', type=float, default=14); p.add_argument('--level', type=float, default=-30); a = p.parse_args(); bad = 0
    for f in a.files:
        o, l, hz, t = ring(load(f)); b = o > a.over and l > a.level; bad += b; print(f"{'종소리' if b else 'ok    '} {f}  음 {hz}Hz, 잡음보다 {o:.0f}dB 위, 타격보다 {l:.0f}dB, T30 {t:.2f}초")
    sys.exit(bool(bad))
