# How far every ankle, knee and wrist of the wolf bends the wrong way, per clip (degrees past the straight line, 0 = never).
#   python PNWolfHockCheckV001.py <PNWolf_RiggedV001.npz> <clip.npz> ...
# Last line: how the hock folds with the knee over all given clips (hock = a * knee + b), the rule PNWolfPoseV001.py needs. Give it only bought clips in which the animal stands on its feet, not death or rising.
# A hind ankle (hock) folds the foot forward of the calf, a knee folds the calf behind the thigh, a wrist folds the paw behind the forearm.
import sys, os, numpy as np
r = np.load(sys.argv[1]); N = [str(q) for q in r['names']]; I = {q: i for i, q in enumerate(N)}; REST = r['head']
J = {'hock': ('calf', 'foot', 'hindpaw', 1), 'knee': ('thigh', 'calf', 'foot', -1), 'wrist': ('lowerarm', 'hand', 'forepaw', -1), 'elbow': ('upperarm', 'lowerarm', 'hand', 1)}
def bend(X, a, b, c, sign):
    f = X[:, I['neck_01']] - X[:, I['pelvis']]; f[:, 2] = 0; f /= np.linalg.norm(f, axis=1, keepdims=True)
    p, q = X[:, I[b]] - X[:, I[a]], X[:, I[c]] - X[:, I[b]]; s = lambda v: (np.sum(v * f, 1), -v[:, 2]); (px, pz), (qx, qz) = s(p), s(q)
    return sign * np.degrees(np.arctan2(qx * pz - qz * px, px * qx + pz * qz))
K, H = [], []
print('%-10s' % 'clip', *['%-22s' % (k + ' ' + s) for k in J for s in 'lr'])
for path in [None] + sys.argv[2:]:
    X = REST[None] if path is None else np.load(path)['X'] ; row = []
    for k, (a, b, c, sg) in J.items():
        for s in 'lr': d = bend(X.astype(float).copy(), f'{a}_{s}', f'{b}_{s}', f'{c}_{s}', sg); row.append('%-22s' % ('%.0f..%.0f @%d' % (d.min(), d.max(), d.argmin()))); path and k in ('hock', 'knee') and (H if k == 'hock' else K).append(d)
    print('%-10s' % ('rest' if path is None else os.path.basename(path)[12:-4]), *row)
if K: k, h = np.concatenate(K), np.concatenate(H); a, b = np.polyfit(k, h, 1); print(f'hock = {a:.2f} * knee {b:+.0f} over {len(sys.argv) - 2} clips, typical miss {np.sqrt(np.mean((h - a * k - b) ** 2)):.0f} deg | hock {h.min():.0f}..{h.max():.0f}')
