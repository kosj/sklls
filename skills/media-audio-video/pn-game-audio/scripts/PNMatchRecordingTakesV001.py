# Find sound events in a game recording and match each one to the closest reference take (Blender background, aud + numpy).
#   blender -b --factory-startup --python SkillPackages/pn-game-audio/scripts/PNMatchRecordingTakesV001.py -- <audio.wav> <take.wav> [<take.wav> ...]
# Why (2026-11-21): a Random SoundCue picks one of several takes at run time, and the capture log only names the cue.
# Each event (50 ms RMS > -50 dBFS, gaps <= 0.3 s merged) is cross-correlated with every take: a normalised correlation
# near 1.0 names the take that played; "level vs source" is the in-game gain (volume, cue multiplier, pan, headroom,
# distance) to reconcile against the settings. Recording: capture -Audio (frames/audio.wav). Prints only; no files.
import sys, aud, numpy as np
args = sys.argv[sys.argv.index('--') + 1:]
R = 48000
def mono(p):
    s = aud.Sound(p).resample(R, False)
    d = s.data().astype(np.float64)
    return d.mean(axis=1) if d.ndim == 2 else d, (d.shape[1] if d.ndim == 2 else 1)
rec, ch = mono(args[0])
print('recording %.2f s, %d ch, peak %.1f dBFS' % (len(rec) / R, ch, 20 * np.log10(max(1e-9, np.abs(rec).max()))))
n = 2400
env = np.array([np.sqrt(np.mean(rec[i:i + n] ** 2)) for i in range(0, len(rec) - n, n)])
db = 20 * np.log10(np.maximum(env, 1e-9))
print('envelope 50ms dB:', ' '.join('%d' % round(x) for x in db))
loud = db > -50
segs, s = [], None
for k, v in enumerate(list(loud) + [False]):
    if v and s is None: s = k
    if not v and s is not None:
        if segs and k - segs[-1][1] <= 6 and s - segs[-1][1] <= 6: segs[-1] = (segs[-1][0], k)
        else: segs.append((s, k))
        s = None
refs = [(p.split('/')[-1].split(chr(92))[-1], mono(p)[0]) for p in args[1:]]
for s, e in segs:
    x = rec[max(0, s * n - 4800): e * n + 4800]
    rms = 20 * np.log10(np.sqrt(np.mean(rec[s * n:e * n] ** 2)) + 1e-12)
    best = []
    for name, r in refs:
        L = 1 << int(np.ceil(np.log2(len(x) + len(r))))
        c = np.fft.irfft(np.fft.rfft(x, L) * np.conj(np.fft.rfft(r, L)), L)
        k = int(np.argmax(np.abs(c)))
        lag = k if k < L // 2 else k - L
        seg = x[max(0, lag): max(0, lag) + len(r)]
        rr = r[: len(seg)]
        corr = float(np.dot(seg, rr) / (np.linalg.norm(seg) * np.linalg.norm(rr) + 1e-12)) if len(seg) > 100 else 0.0
        gain_db = 20 * np.log10((np.linalg.norm(seg) + 1e-12) / (np.linalg.norm(rr) + 1e-12))
        best.append((corr, name, gain_db, (max(0, s * n - 4800) + lag) / R))
    best.sort(reverse=True)
    c, name, g, t0 = best[0]
    print('event %.2f-%.2f s  rms %.1f dBFS  best %s corr %.2f (next %.2f)  start %.3f s  level vs source %.1f dB' % (
        s * n / R, e * n / R, rms, name, c, best[1][0] if len(best) > 1 else 0, t0, g))
