# Independent foot check: whatever skin of a paw is on the ground (below 0.5 cm) must not move against the ground. Does not use the retarget's own planted flags.
#   python PNWolfFootCheckV001.py <PNWolf_RiggedV001.npz> <clip.npz> ...
import sys, numpy as np
from pathlib import Path
rg = np.load(sys.argv[1]); N = [str(n) for n in rg['names']]; P, W, J = rg['P'].astype(float), rg['W'].astype(float), rg['head']; CM = 113.6
for c in sys.argv[2:]:
    z = np.load(c); R, X = z['R'], z['X']; n = len(R); dt = float(z['seconds']) / (n - 1 if 'once' in z.files and bool(z['once']) else n); v = z['way'] * float(z['speed']) * dt; print(Path(c).stem)
    for f in ('forepaw_l', 'forepaw_r', 'hindpaw_l', 'hindpaw_r'):
        i = N.index(f); q = np.nonzero(W[:, i] > .3)[0]; q = q[P[q, 2] < np.quantile(P[q, 2], .6)]; Q = np.zeros((n, len(q), 3))
        for b in np.nonzero(W[q].max(0) > 0)[0]: Q += W[q, b][None, :, None] * (np.einsum('kij,vj->kvi', R[:, b], P[q] - J[b]) + X[:, b][:, None])
        N1 = np.roll(Q, -1, 0); on = (Q[..., 2] < .5 / CM) & (N1[..., 2] < .5 / CM); m = N1 - Q + v + (float(z['turn']) * dt * np.stack([-(Q[..., 1] - z['about'][1]), Q[..., 0] - z['about'][0], 0 * Q[..., 0]], -1) if 'turn' in z.files else 0); one = 'once' in z.files and bool(z['once']); cnt = on.sum(1) * (np.arange(n) < n - 1 if one else 1); step = np.where(cnt > 3, np.linalg.norm((m[..., :2] * on[..., None]).sum(1) / np.maximum(cnt, 1)[:, None], axis=1), 0) * CM; con = cnt > 3; r = []
        if con.all(): r.append((0, round(n * dt, 2), round(float(step.sum()), 2), round(float(step.max() / dt), 0)))
        for u in np.nonzero(con & ~np.roll(con, 1))[0]:
            k = [(u + j) % n for j in range(next((j for j in range(1, n + 1) if not con[(u + j) % n]), n))]; r.append((round(u * dt, 2), round(len(k) * dt, 2), round(float(step[k].sum()), 2), round(float(step[k].max() / dt), 0)))
        print(f'  {f}: on the ground {con.mean():.0%} | (start s, long s, slides cm, fastest cm/s)', r, '| lowest cm', round(float(Q[..., 2].min()) * CM, 2))
