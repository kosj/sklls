# How close do fore and hind legs of the same side come to each other, skin to skin, and how close does the jaw come to the ground?
#   python PNWolfTouchCheckV001.py <PNWolf_RiggedV001.npz> <clip.npz> ...
import sys, numpy as np
from pathlib import Path
rg = np.load(sys.argv[1]); N = [str(n) for n in rg['names']]; P, W, J = rg['P'].astype(float), rg['W'].astype(float), rg['head']; CM = 113.6; rng = np.random.default_rng(1)
def pick(names, m): q = np.nonzero(W[:, [N.index(n) for n in names]].sum(1) > .7)[0]; return np.sort(rng.choice(q, min(m, len(q)), False))
G = {s: (pick([f'lowerarm_{s}', f'hand_{s}', f'forepaw_{s}'], 900), pick([f'thigh_{s}', f'calf_{s}', f'foot_{s}', f'hindpaw_{s}'], 1100)) for s in 'lr'}
def skin(z, q, k):
    Q = np.zeros((len(k), len(q), 3))
    for b in np.nonzero(W[q].max(0) > 0)[0]: Q += W[q, b][None, :, None] * (np.einsum('kij,vj->kvi', z['R'][k][:, b], P[q] - J[b]) + z['X'][k][:, b][:, None])
    return Q * CM
for c in sys.argv[2:]:
    z = np.load(c); k = np.arange(0, len(z['R']), 4); r = []
    for s in 'lr': A, B = (skin(z, q, k).astype(np.float32) for q in G[s]); d = np.array([np.sqrt(np.maximum((a * a).sum(1)[:, None] + (b * b).sum(1)[None] - 2 * a @ b.T, 0).min()) for a, b in zip(A, B)]); i = d.argmin(); r.append(f'{s}: {d[i]:.1f} cm at {k[i] / 120:.2f} s, under 1.5 cm for {(d < 1.5).sum() / 30:.2f} s')
    print(f"{Path(c).stem[12:]:>9} | " + ' | '.join(r))
