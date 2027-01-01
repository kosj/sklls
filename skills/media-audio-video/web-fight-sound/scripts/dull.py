#!/usr/bin/env python3
"""쇠붙이 타격음에서 종소리를 뺀다. 타격 순간은 그대로 두고, 그 뒤에 둘레 잡음보다 튀어나온 좁은 음만 잡음 높이까지 누른다.
사용: dull.py 원본 결과.wav [--keep-from 0.018] [--full-by 0.06] [--limit 1.5] [--low 180] [--tail 0]
  low    이 주파수 아래(타격의 무게)는 손대지 않는다   limit  둘레 잡음의 몇 배까지 남기나. 작을수록 마르고 둔하다
  tail   음이 빽빽하게 뭉친 쇳소리는 '튀어나온 음'이 없어 limit로 줄지 않는다. 이때 0.08쯤을 주면 low 위의 꼬리가 그 초마다 1/e로 줄어든다
결과는 ring_check.py로 확인한다. 이퀄라이저로 음 하나를 깎으면 다음 음이 드러나므로 모든 좁은 음을 한꺼번에 누른다. numpy, scipy 필요."""
import argparse, os, sys, wave
import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import istft, stft
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ring_check import SR, load
def dull(x, limit=1.5, t0=.018, t1=.06, wide=61, low=0, n=1536, tail=0):
    base = 0
    if low: w = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1); h = np.fft.irfft(np.fft.rfft(x) / np.sqrt(1 + (low / w) ** 6), len(x)); base = x - h; x = h
    env = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, 'same')); p = int(np.argmax(env > .5 * env.max())) / SR;  # 타격의 시작: 가장 큰 표본은 울림 한가운데일 수 있다
    f, t, Z = stft(x, SR, nperseg=n, noverlap=n - 192); M = np.abs(Z); floor = median_filter(M, (wide, 1)) + 1e-7
    g = np.minimum(1, limit * floor / (M + 1e-9)); k = np.clip((t - p - t0) / max(1e-3, t1 - t0), 0, 1)[None, :]; y = istft(Z * (g * k + 1 - k), SR, nperseg=n, noverlap=n - 192)[1]
    y = np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)]
    if tail: y = y * np.exp(-np.maximum(0, np.arange(len(y)) / SR - p - t1) / tail)
    return y + base
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('src'); p.add_argument('out'); p.add_argument('--keep-from', type=float, default=.018); p.add_argument('--full-by', type=float, default=.06); p.add_argument('--limit', type=float, default=1.5); p.add_argument('--low', type=float, default=180); p.add_argument('--tail', type=float, default=0); a = p.parse_args()
    y = dull(load(a.src), a.limit, a.keep_from, a.full_by, low=a.low, tail=a.tail); y *= min(1, .95 / (np.abs(y).max() + 1e-9))
    with wave.open(a.out, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes())
    print(a.out, f'{len(y) / SR:.2f}초')
