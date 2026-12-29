# Puts a VARCO dog clip on the game wolf. No Blender needed.
#   python PNWolfRetargetV001.py <RigV001 dir> <clip file name without .glb> <out.npz> cycles=<strides in the clip> use=<strides kept, averaged when 1> seconds=<loop length> speed=<cm/s> [dir=0,-1] [mirror=1]
# One-shot clips (hit, death, getting up): once=1 seconds=<length> [from= to= seconds of the source] [still=<cm/s below which a paw stands>] [turn=<deg/s the ground turns under a turn in place>] [flat=1 paw angles taken from the walk]. They run forward and back inside, so the loop maths holds; only the way forward is saved.
# What VARCO delivers: leg bones point the right way in the world for an animal that faces -Y, the trunk only carries its turn away from the rest pose. The scan faces -X, so its own playback walks sideways.
# What is done here: legs are rebuilt from the directions, trunk from the turns, both on our joints; then the stride is set to the game's speed and every planted paw is held still by leg IK.
import sys, numpy as np
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).parent)); import PNGlbClip; from PNWolfBones import SRC
CM = 113.6; ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
def between(a, b): a, b = unit(a), unit(b); v = np.cross(a, b); c = (a * b).sum(-1)[..., None, None]; O = np.zeros(v.shape[:-1]); K = np.stack([np.stack([O, -v[..., 2], v[..., 1]], -1), np.stack([v[..., 2], O, -v[..., 0]], -1), np.stack([-v[..., 1], v[..., 0], O], -1)], -2); return np.eye(3) + K + K @ K / (1 + c)
def nearest(M): U, _, V = np.linalg.svd(M); D = np.ones(M.shape[:-2] + (3,)); D[..., 2] = np.linalg.det(U @ V); return (U * D[..., None, :]) @ V
def rotx(a): c, s, o, i = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a); return np.stack([np.stack([i, o, o], -1), np.stack([o, c, -s], -1), np.stack([o, s, c], -1)], -2)
def loop(X, n):                                                               # periodic resample to n samples by Fourier series
    K = len(X); f = np.fft.rfft(X, axis=0); m = n // 2 + 1; g = np.zeros((m,) + f.shape[1:], complex); k = min(m, len(f)); g[:k] = f[:k]; return np.fft.irfft(g, n, axis=0) * n / K
rig, clip, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]); opt = dict(a.split('=') for a in sys.argv[4:]); cyc, use, sec, speed = int(opt['cycles']), int(opt['use']), float(opt['seconds']), float(opt['speed']) / CM; once = opt.get('once') == '1'; place = once or opt.get('place') == '1'; body = place or opt.get('body') == '1'; way = np.array([float(v) for v in opt.get('dir', '0,-1').split(',')] + [0.]); FPS = 120
z = np.load(rig / 'PNWolf_RiggedV001.npz'); N = [str(n) for n in z['names']]; ix = N.index; par = z['parent']; J = z['head']; V, W = z['P'], z['W']
order = [str(n) for n in np.load(rig / 'PNWolf_RigFrame.npz')['names']]; d = PNGlbClip.read(rig / (clip + '.glb'), order); t = d['times']; k = np.concatenate([[True], np.diff(t) > .005]); t = t[k]; pose, bind = d['pose'][k][:-1], d['bind']; K = len(pose); src_sec = t[-1] - t[0]
D = pose[:, :, :3, :3] @ np.linalg.inv(bind[:, :3, :3]); H = pose[:, :, :3, 3]; travel = d['pose'][k][-1, 1, :3, 3] - pose[0, 1, :3, 3]; bind = bind.copy()
if opt.get('mirror') == '1':                                                    # left clip -> right clip
    sw = [order.index(n[:-2] + {'.L': '.R', '.R': '.L'}[n[-2:]]) if n[-2:] in ('.L', '.R') else i for i, n in enumerate(order)]; F_ = np.diag([-1., 1, 1]); assert sw != list(range(len(order))); D = F_ @ D[:, sw] @ F_; H = H[:, sw] * [-1, 1, 1]; travel = travel * [-1, 1, 1]; bind[:, :3, 3] = bind[sw, :3, 3] * [-1, 1, 1]
if once:
    ka, kb = int(round(float(opt.get('from', 0)) * 30)), int(round(float(opt.get('to', src_sec)) * 30)) + 1; full = d['pose'][k]; D = full[:, :, :3, :3] @ np.linalg.inv(d['bind'][:, :3, :3]); H = full[:, :, :3, 3]
    if opt.get('mirror') == '1': D = F_ @ D[:, sw] @ F_; H = H[:, sw] * [-1, 1, 1]
    D, H = D[ka:kb], H[ka:kb]; pal = np.r_[np.arange(len(D)), np.arange(len(D) - 2, 0, -1)]; D, H = D[pal], H[pal]; K = len(D); src_sec = K / 30; travel = np.zeros(3); sec *= 2
src_v = np.linalg.norm(travel) / src_sec; print(f'{clip}: {K} keys, {src_sec:.3f} s, {src_v * CM:.0f} cm/s, stride {src_v * CM * src_sec / cyc:.0f} cm in {src_sec / cyc:.3f} s')
n = int(round(FPS * sec)); per = n // use; o = order.index; drift = np.arange(K)[:, None] / K * travel
def loop1(X, n):                                                              # smooth resample for one-shots, no ringing at the sharp start
    q = np.arange(n) * len(X) / n; i = np.floor(q).astype(int); u = (q - i).reshape((-1,) + (1,) * (X.ndim - 1)); a, b_, c_, e_ = (X[(i + j) % len(X)] for j in (-1, 0, 1, 2)); return b_ + .5 * u * (c_ - a + u * (2 * a - 5 * b_ + 4 * c_ - e_ + u * (3 * (b_ - c_) + e_ - a)))
def prep(X, rotation=False):                                                  # whole clip -> kept strides, evenly timed
    Y = (loop1 if once else loop)(X, per * cyc); Y = Y.reshape((cyc, per) + Y.shape[1:]); Y = Y.mean(0) if use == 1 else Y[:use].reshape((-1,) + Y.shape[2:]); return nearest(Y) if rotation else Y
R = np.zeros((n, len(N), 3, 3)); R[:] = np.eye(3); src = lambda b: prep(D[:, o(SRC.get(b, b))], True)
for b in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'tail_01', 'tail_02', 'tail_03'): R[:, ix(b)] = src(b)
R[:, ix('head')] = src('spine.005'); R[:, ix('neck_02')] = nearest(.6 * R[:, ix('neck_01')] + .4 * R[:, ix('head')]); R[:, ix('tail_04')] = R[:, ix('tail_03')]
bob = prep(H[:, 1] - drift - bind[1, :3, 3]); seg = {}
for s in 'lr':
    for a, b in (('upperarm', 'lowerarm'), ('lowerarm', 'hand'), ('hand', 'forepaw'), ('thigh', 'calf'), ('calf', 'foot'), ('foot', 'hindpaw')): i, j = o(SRC[f'{a}_{s}']), o(SRC[f'{b}_{s}']); seg[f'{a}_{s}'] = unit(prep(unit(H[:, j] - H[:, i])))
    i, j = o(f'shoulder.{s.upper()}'), o(SRC[f'upperarm_{s}']); v = unit(prep(unit(H[:, j] - H[:, i]))); v = np.einsum('kji,kj->ki', R[:, ix('spine_03')], v) if body else v; a = np.unwrap(np.arctan2(v[:, 2], -v[:, 1])); R[:, ix(f'scapula_{s}')] = R[:, ix('spine_03')] @ rotx(-(a - a.mean()) * float(opt.get('blade', 1)))
LEG = [(f, s, c) for s in 'lr' for f, c in (('forepaw', ('upperarm', 'lowerarm', 'hand')), ('hindpaw', ('thigh', 'calf', 'foot')))]; REST = {f'{a}_{s}': J[ix(f'{b}_{s}')] - J[ix(f'{a}_{s}')] for s in 'lr' for a, b in (('upperarm', 'lowerarm'), ('lowerarm', 'hand'), ('hand', 'forepaw'), ('thigh', 'calf'), ('calf', 'foot'), ('foot', 'hindpaw'))}
BASE = {'forepaw': 'spine_03', 'hindpaw': 'pelvis'}; kid = {'upperarm': 'lowerarm', 'lowerarm': 'hand', 'hand': 'forepaw', 'thigh': 'calf', 'calf': 'foot', 'foot': 'hindpaw'}
def aim(b, base, v): r = REST[b]; B = R[:, ix(base)]; return between(np.einsum('kij,j->ki', B, r), v) @ B                    # smallest turn that points the bone, on top of the trunk's turn
turn = np.radians(float(opt.get('turn', 0))); TC = np.array([float(v) for v in opt.get('about', '0,.55').split(',')] + [0.]); sag = np.zeros((n, 3))
def solve(lift=0.):
    X = np.zeros((n, len(N), 3)); X[:, 0] = J[0]
    for i in range(1, len(N)): p = par[i]; X[:, i] = J[i] + bob * np.array([1, 1, 1]) + [0, 0, lift] + sag if N[i] == 'pelvis' else X[:, p] + np.einsum('kij,j->ki', R[:, p], J[i] - J[p])
    return X
for f, s, c in LEG:
    for a in c: R[:, ix(f'{a}_{s}')] = aim(f'{a}_{s}', BASE[f], seg[f'{a}_{s}'])
FACE = ('jaw', 'tongue_01', 'tongue_02', 'tongue_03', 'eye_l', 'eye_r', 'ear_l', 'ear_r')
for b in FACE: R[:, ix(b)] = R[:, ix('head')]                                   # the face rides on the head
X = solve(); time = np.arange(n) / n * sec; dt = sec / n; ratio = 1. if place else speed * sec / use / (src_v * src_sec / cyc); print(f'stride scale {ratio:.3f}')
def pawturn(f, s):
    fl = np.load(rig / 'PNWolf_PawFlat.npz')[f"{f}_{s if opt.get('mirror') != '1' else 'lr'['rl'.index(s)]}"]; m_ = np.diag([-1., 1, 1]) if opt.get('mirror') == '1' else np.eye(3); return src(f'{f}_{s}') @ (m_ @ fl @ m_).T
LOOSE = {}
def loosen(M, s, flex): w_ = LOOSE[s][:, None, None]; return nearest(M * (1 - w_) + (R[:, ix('spine_03')] @ rotx(np.radians(np.full(n, flex)))) * w_)
def pawskin(i): q = V[W[:, i] > .4] - J[i]; return q[q[:, 2] < np.quantile(q[:, 2], .6)]
if place:                                                                      # one-shots: VARCO sets the paws (place and angle) right but folds the front legs wrongly as soon as the trunk tilts, so paws come from their place, not from the leg directions
    LOW, SLOW, PW = {}, {}, {}; file_ = rig / 'PNWolf_PawPlace.npz'; cal = 'saveplace' in opt; C0 = {} if cal else dict(np.load(file_)); sd = lambda s: s if opt.get('mirror') != '1' else 'lr'['rl'.index(s)]; mr = np.array([-1., 1, 1]) if opt.get('mirror') == '1' else np.ones(3)
    for f, s, c in LEG:
        i, k_ = ix(f'{f}_{s}'), f'{f}_{s}'; j_ = o(SRC[k_]); pw = J[i] + prep(H[:, j_] - bind[j_, :3, 3]); turned = pawturn(f, s); lowest_ = np.einsum('kj,vj->kv', turned[:, 2], pawskin(i)).min(1)
        if cal: cst = (X[:, i] - pw).mean(0); cst[2] = -(pw[:, 2] + lowest_).mean(); C0[k_] = cst; C0['L_' + k_] = (X[:, i, 2] + lowest_).mean()
        pw = pw + C0[f'{f}_{sd(s)}'] * mr; tall = X[:, 1, 2] > .85 * J[1, 2]; up_ = np.clip(np.quantile((pw[:, 2] + lowest_)[tall], .06), -4 / CM, 4 / CM); pw[:, 2] -= up_
        if opt.get('settle') == '1':                                            # lying on the side: the lower front leg rests on the ground, the upper one on top of it
            rl = np.arcsin(np.clip(R[:, ix('spine_03'), 2, 0], -1, 1)); rolled = ss(np.abs(rl), np.radians(45), np.radians(78)); under = (rl < 0) == (s == 'l')
            if f == 'forepaw':                                                  # once the body rolls over, VARCO's front paws end up behind the back (its scan faces another way): from there they hang loosely from our own trunk
                T3 = R[:, ix('spine_03')]; hip_ = X[:, ix(f'upperarm_{s}')]; wl_ = ss(np.abs(rl), np.radians(12), np.radians(55)); print(f'  {k_}: roll deg along the clip', np.degrees(rl[:n // 2 + 1:max(n // 24, 1)]).round().tolist()) if s == 'l' else 0
                loc = np.einsum('kji,kj->ki', T3, pw - hip_); L_ = np.linalg.norm(J[i] - J[ix(f'upperarm_{s}')]); fw = np.radians(34. if s == 'l' else 12.); hang = np.array([0, -np.sin(fw), -np.cos(fw)]) * L_ * (.9 if s == 'l' else .82); loc = loc * (1 - wl_[:, None]) + hang * wl_[:, None]; pw = hip_ + np.einsum('kij,kj->ki', T3, loc)
                LOOSE[s] = wl_; turned = loosen(turned, s, 30.); lowest_ = np.einsum('kj,vj->kv', turned[:, 2], pawskin(i)).min(1); R[:, ix(f'hand_{s}')] = loosen(R[:, ix(f'hand_{s}')], s, 8.)
            if f == 'forepaw': pw[:, 2] = pw[:, 2] * (1 - rolled) + rolled * (np.where(under, .3, 6.) / CM - lowest_)
            over = pw[:, 2] + lowest_ - .3 / CM; pw[:, 2] += .5 * (np.sqrt(over ** 2 + (1. / CM) ** 2) - over) * ss(np.abs(rl), np.radians(8), np.radians(20))      # never into the ground while it rolls
        PW[f, s] = pw; LOW[f, s] = pw[:, 2] + lowest_
        SLOW[f, s] = np.linalg.norm((np.roll(PW[f, s], -1, 0) - np.roll(PW[f, s], 1, 0)) / (2 * dt), axis=1) * sec / src_sec < float(opt.get('still', 22)) / CM
    if cal: C0['floor'] = np.mean([C0[q_] for q_ in C0 if q_.startswith('L_')]); np.savez(file_, **C0); print('paw places and standing height taken from this clip, cm', {q_: np.round(v_ * CM, 1).tolist() for q_, v_ in C0.items()})
    if opt.get('settle') == '1':                                              # a dead animal does not hold its head up: neck and head go limp with the trunk and roll onto the cheek
        late = np.minimum(rolled, 1)[:, None, None]
        for b_, part, nod in (('neck_01', .75, 6.), ('neck_02', .9, 10.), ('head', 1., 14.)): R[:, ix(b_)] = nearest(R[:, ix(b_)] * (1 - late * part) + (R[:, ix('spine_03')] @ rotx(np.radians(np.full(n, nod)))) * late * part)
        for b_ in FACE: R[:, ix(b_)] = R[:, ix('head')]
    FLOOR = float(C0['floor']); print('paws above the ground while slow, cm', {f'{a_}_{b_}': np.round(np.quantile(LOW[a_, b_][SLOW[a_, b_]], [.1, .5, .9]) * CM, 1).tolist() if SLOW[a_, b_].any() else None for a_, b_ in LOW})
    for f, s, c in LEG:                                                         # the two upper bones start from the trunk's own turn
        for a in c[:2]: R[:, ix(f'{a}_{s}')] = R[:, ix(BASE[f])]
# planted or not: the paw joint, seen from the body, slides back at the body's own speed while it stands
plant, sole, rep, FL = {}, {}, {}, {}
v_src = src_v * src_sec / cyc * use / sec                                      # body speed after the new timing, before the stride is scaled
for f, s, c in LEG:
    i = ix(f'{f}_{s}'); x = PW[f, s] if place else X[:, i]; vel = (np.roll(x, -1, 0) - np.roll(x, 1, 0)) / (2 * dt); w = np.linalg.norm(vel[:, :2] + v_src * way[:2], axis=1); p = w < .42 * v_src
    if place: p = SLOW[f, s] & (LOW[f, s] < float(opt.get('step', 3.5)) / CM)
    #  height is no guide: legs of another build rise and sink a little while they stand
    for _ in range(2):                                                         # close short gaps, drop short specks
        for want, mn in ((False, .05), (True, .07)):
            m = max(int(mn * (sec / use if not once else 1.4 * sec / src_sec) / dt), 1); q = np.nonzero(p != np.roll(p, 1))[0]
            for u, e in zip(q, np.roll(q, -1)):
                ln = (e - u) % n
                if p[u] == want and 0 < ln <= m: p[(u + np.arange(ln)) % n] = not want
    cap = int(float(opt.get('cap', 1)) * n / use)                                  # a paw may not stand longer than this share: a longer stand asks for more reach than the leg has
    for u in np.nonzero(p & ~np.roll(p, 1))[0]:
        ln = next(q_ for q_ in range(1, n + 1) if not p[(u + q_) % n] or q_ == n); ex = max(ln - cap, 0); h0 = ex // 2; p[(u + np.arange(h0)) % n] = False; p[(u + ln - 1 - np.arange(ex - h0)) % n] = False
    plant[f, s] = p; k_ = W[:, i] > .6; q = V[k_]; lo = q[:, 2] < np.quantile(q[:, 2], .02) + .004; sole[f, s] = q[lo].mean(0) * [1, 1, 0] + [0, 0, np.quantile(q[:, 2], .005)] - J[i]
    Dp = src(f'{f}_{s}'); flat = nearest(Dp[p].mean(0)) if p.any() else np.eye(3); FL[f'{f}_{s}'] = flat; R[:, i] = (loosen(pawturn(f, s), s, 30.) if f == 'forepaw' and s in LOOSE else pawturn(f, s)) if 'flat' in opt else Dp @ flat.T
    rep[f, s] = (p.mean(), w[p].mean() / (v_src or 1) if p.any() else 9)
print('planted share of the stride', {f'{f}_{s}': round(float(v[0]), 2) for (f, s), v in rep.items()}, '| left-over slip as part of the speed', {f'{f}_{s}': round(float(v[1]), 2) for (f, s), v in rep.items()})
# paw paths: stride scaled along the way, planted parts made exactly straight, level and as fast as the ground
goal = {}; up = []
for f, s, c in LEG: i = ix(f'{f}_{s}'); tip = (PW[f, s] if place else X[:, i]) + np.einsum('kij,j->ki', R[:, i], sole[f, s]); goal[f, s] = tip; up.append(tip[plant[f, s], 2])
lift = -FLOOR if place else -np.median(np.concatenate(up)); print('trunk moved up by cm', round(lift * CM, 2))
def runs(p):
    if p.all(): return [(0, n)]
    q = np.nonzero(p & ~np.roll(p, 1))[0]; r = []
    for u in q: e = u; L = 0; (r.append((u, next(L for L in range(1, n + 1) if not p[(u + L) % n] or L == n))))
    return r
clear = float(opt.get('clear', 4)) / CM
TRUNK = [ix(b) for b in ('pelvis', 'spine_01', 'spine_02', 'spine_03')]; tv = np.nonzero(W[:, TRUNK].sum(1) > .9)[0][::7]
def skin(X, vs):
    Q = np.zeros((n, len(vs), 3))
    for b in np.nonzero(W[vs].max(0) > 0)[0]: Q += W[vs, b][None, :, None] * (np.einsum('kij,vj->kvi', R[:, b], V[vs] - J[b]) + X[:, b][:, None])
    return Q
def smooth(x, k):  ker = np.hanning(k + 2)[1:-1]; ker /= ker.sum(); return sum(w_ * np.roll(x, j - k // 2, 0) for j, w_ in enumerate(ker))
if once:                                                                       # a body that lies down rests on the ground: not in it, not above it
    low_ = skin(solve(lift), tv)[..., 2].min(1); lie = ss(-low_, -float(opt.get('rest', 6)) / CM, -2 / CM); want = (0 if opt.get('settle') == '1' else -.8) / CM; sag[:, 2] = smooth(np.where(low_ < want, want - low_, (want - low_) * lie), 13); print('belly, chest or side above the ground, cm: lowest', round(float(low_.min()) * CM, 1), 'after', round(float(skin(solve(lift), tv)[..., 2].min()) * CM, 1), '| trunk moved by', round(float(sag[:, 2].min()) * CM, 1), round(float(sag[:, 2].max()) * CM, 1))
for (f, s), g in goal.items():                                                  # g: path of the paw joint from here on
    i = ix(f'{f}_{s}'); g = g + [0, 0, 0 if place else lift]; a = g @ way; g = g + np.outer((a - a.mean()) * (ratio - 1), way); p = plant[f, s]
    if f == 'forepaw' and 'center' in opt: m_ = ((g - X[:, ix(f'upperarm_{s}')])[p] @ way).mean(); print(f'  {f}_{s}: middle of its stand was {-m_ * CM:.1f} cm behind the shoulder, set to', opt['center']); g = g + (-float(opt['center']) / CM - m_) * way
    g = g - np.einsum('kij,j->ki', R[:, i], sole[f, s]); q = V[W[:, i] > .4] - J[i]; q = q[q[:, 2] < np.quantile(q[:, 2], .6)]; zq = np.einsum('kj,vj->kv', R[:, i, 2], q); zl = zq.min(1); wq = np.exp(-(zq - zl[:, None]) * CM / .25); qc = (wq @ q) / wq.sum(1, keepdims=True)      # the skin that carries the paw at each moment: it wanders from heel to toes
    if turn:                                                                    # yaw of the paw against the body: with the ground while it stands, back again in the air
        yw = np.full(n, np.nan)
        for u, L in runs(p): yw[(u + np.arange(L)) % n] = -turn * dt * (np.arange(L) - (L - 1) / 2)
        for u, L in runs(~p): a0, a1 = yw[(u - 1) % n], yw[(u + L) % n]; yw[(u + np.arange(L)) % n] = a0 + (a1 - a0) * ss(np.arange(1, L + 1) / (L + 1), 0, 1)
        R[:, i] = np.stack([np.stack([np.cos(yw), -np.sin(yw), 0 * yw], -1), np.stack([np.sin(yw), np.cos(yw), 0 * yw], -1), np.stack([0 * yw, 0 * yw, 0 * yw + 1], -1)], -2) @ R[:, i]
    off = np.full((n, 3), np.nan)
    for u, L in runs(p):                                                        # rolls without slipping: the carrying skin moves with the ground
        idx = (u + np.arange(L)) % n; dR_ = R[idx[1:], i] - R[idx[:-1], i]; st_ = -speed * way * dt - np.einsum('kij,kj->ki', dR_, (qc[idx[1:]] + qc[idx[:-1]]) / 2); line = np.concatenate([np.zeros((1, 3)), np.cumsum(st_, 0)])
        if turn:                                                                # same, on a circle about the turning point
            line[0] = g[idx[L // 2]] - (line[L // 2] - line[0]); mid = line[0].copy()
            for _ in range(3):
                for q_ in range(1, L): cp = line[q_ - 1] + R[idx[q_ - 1], i] @ qc[idx[q_ - 1]] - TC; line[q_] = line[q_ - 1] + st_[q_ - 1] + turn * dt * np.array([cp[1], -cp[0], 0])
                line = line + [*(g[idx].mean(0) - line.mean(0))[:2], 0]
        c0 = (g[idx] - line).mean(0); path = c0 + line; path[:, 2] = -zl[idx] - .0025; off[idx] = path - g[idx]
    if p.any():                                                                 # in the air the correction passes smoothly from the last contact to the next
        for u, L in runs(~p):
            idx = (u + np.arange(L)) % n; o0, o1 = off[(u - 1) % n], off[(u + L) % n]; e = ss(np.arange(1, L + 1) / (L + 1), 0, 1)[:, None]; off[idx] = o0 * (1 - e) + o1 * e
        g = g + off
        for u, L in runs(~p):                                                   # and the lowest toe clears the ground
            idx = (u + np.arange(L)) % n; x_ = np.arange(1, L + 1) / (L + 1); ed = float(opt.get('edge', .15)); prof = ss(x_, 0, ed) * ss(1 - x_, 0, ed); need = prof * clear - .0025 * (1 - prof) - (g[idx, 2] + zl[idx]); g[idx, 2] += .5 * (need + np.sqrt(need ** 2 + (.4 / CM) ** 2 * np.minimum(1, np.minimum(x_, 1 - x_) / .1) ** 2))
    goal[f, s] = g + np.einsum('kij,j->ki', R[:, i], sole[f, s])
R0 = R.copy(); lateral = np.array([1., 0, 0]); BEND = {'forepaw': 1, 'hindpaw': -1}                 # elbows point back (+Y), knees forward
air = {}
def reach(lift):                                                               # last leg bone keeps its own angle, the two above reach for the paw
    R[:] = R0; X = solve(lift); miss = {}; air.clear()
    for f, s, c in LEG:
        i = ix(f'{f}_{s}'); tgt = goal[f, s] - np.einsum('kij,j->ki', R[:, i], sole[f, s]); A, B_, C_ = (f'{a}_{s}' for a in c); la, lb = np.linalg.norm(REST[A]), np.linalg.norm(REST[B_]); hip = X[:, ix(A)]; last = np.einsum('kij,j->ki', R[:, ix(C_)], REST[C_]); lc = np.linalg.norm(REST[C_])
        for _ in range(25):                                                    # when the leg is too short the last bone leans towards the target as well
            w = tgt - last - hip; dd = np.linalg.norm(w, axis=1); far = np.maximum(dd - (la + lb) * float(opt.get('ext', .985)), 0)
            if far.max() < 1e-5: break
            last = unit(last + unit(w) * (far * 1.5)[:, None]) * lc
        dd = np.clip(np.linalg.norm(w, axis=1), (.17 if body else .3) * (la + lb), (la + lb) * .9985); wu = unit(w); lat = np.einsum('kij,j->ki', R[:, ix(BASE[f])], lateral); old = np.einsum('kij,j->ki', R[:, ix(BASE[f] if place else A)], REST[A]); back = np.tile([0, 1., 0], (n, 1)); sidev = old - (old * wu).sum(1, keepdims=True) * wu; sidev = sidev * (1 - rolled[:, None]) if opt.get('settle') == '1' else sidev; bend = np.cross(wu, lat) * BEND[f]; bend *= (-np.ones(n) * 1. if body else np.sign((bend * back).sum(1) * BEND[f]))[:, None]; bend = unit(unit(bend) * la * .6 + sidev * .6)
        if body:                                                               # a leg that points straight out of a rolling trunk has no bend of its own there: the trunk's tail end (elbow) or head end (knee) decides, and the bend may not jump
            pole = R[:, ix(BASE[f]), :, 1] * BEND[f]; pole = pole - (pole * wu).sum(1, keepdims=True) * wu; sn_ = np.linalg.norm(np.cross(wu, lat), axis=1, keepdims=True); bend = bend * sn_ + .6 * pole * (1 - sn_ ** 4); bend = smooth(bend, 13) if once else bend; bend = unit(bend - (bend * wu).sum(1, keepdims=True) * wu)
        ca = np.clip((la * la + dd * dd - lb * lb) / (2 * la * dd), -1, 1); el = hip + wu * (la * ca)[:, None] + bend * (la * np.sqrt(1 - ca * ca))[:, None]; wr = hip + wu * dd[:, None]
        for b, v in ((A, el - hip), (B_, wr - el), (C_, last)): R[:, ix(b)] = between(np.einsum('kij,j->ki', R[:, ix(b)], REST[b]), v) @ R[:, ix(b)]
        e_ = np.linalg.norm(wr + last - tgt, axis=1) * CM; miss[f, s] = (e_ * plant[f, s]).max(); air[f, s] = (e_ * ~plant[f, s]).max()
    return miss
for drop in np.arange(float(opt.get('sink', 0)), float(opt.get('drop', 6)) + .1, .5):                                              # the trunk sinks only as far as the shortest leg needs
    miss = reach(lift - drop / CM)
    if max(miss.values()) < .15: break
lift -= drop / CM; print('trunk sinks another cm', drop)
if once:                                                                       # tail, neck and head stay on the ground instead of in it; on a dead body they rest on it
    zz = np.array([0, 0, 1.]); loose = rolled if opt.get('settle') == '1' else np.zeros(n); worst = {}
    for chain, sgn in ((('tail_01', 'tail_02', 'tail_03', 'tail_04'), 1), (('neck_01', 'neck_02', 'head'), -1)):
        for b in chain * 2:
            i = ix(b); vs = np.nonzero(W[:, i] > .5)[0]; vs = vs[::max(len(vs) // 150, 1)]; Q = skin(solve(lift), vs); X_ = solve(lift)[:, i]; w_ = np.exp(-(Q[..., 2] - Q[..., 2].min(1)[:, None]) * CM / .4); pt = (Q * w_[..., None]).sum(1) / w_.sum(1)[:, None]; ud = pt - X_; ln = np.linalg.norm(ud, axis=1); away = R[:, ix('pelvis' if sgn > 0 else 'spine_03'), :, 1] * sgn * [1, 1, 0]
            th = np.arcsin(np.clip((.2 / CM - X_[:, 2]) / ln, -.98, .98)) - np.arcsin(np.clip(ud[:, 2] / ln, -1, 1)); th = np.where(th > 0, th, th * loose * (.5 if sgn < 0 else 1)); worst[b] = round(float(np.degrees(np.abs(th).max()))); th = np.clip(th, -1.2, 1.2) if sgn > 0 else th; th = smooth(np.max([np.roll(th, j) for j in range(-6, 7)], 0) if loose.max() == 0 else th, 25 if sgn > 0 else 9); ax = np.cross(ud + .35 * ln[:, None] * away, zz); ax = unit(ax); K_ = np.zeros((n, 3, 3)); K_[:, 0, 1], K_[:, 0, 2], K_[:, 1, 0], K_[:, 1, 2], K_[:, 2, 0], K_[:, 2, 1] = -ax[:, 2], ax[:, 1], ax[:, 2], -ax[:, 0], -ax[:, 1], ax[:, 0]; Rt = np.eye(3) + np.sin(th)[:, None, None] * K_ + (1 - np.cos(th))[:, None, None] * K_ @ K_
            sub = [i]; [sub.append(q_) for q_ in range(i + 1, len(N)) if par[q_] in sub]
            R[:, sub] = Rt[:, None] @ R[:, sub]
    print('turned to stay on the ground, last pass, deg', worst)
X = solve(lift); print('paw reaches its place, worst miss cm', {f'{f}_{s}': (round(float(v), 2), round(float(air[f, s]), 2)) for (f, s), v in miss.items()}, '(standing, in the air)')
for f, s, c in LEG:
    i = ix(f'{f}_{s}'); tip = X[:, i] + np.einsum('kij,j->ki', R[:, i], sole[f, s]) + np.outer(np.arange(n) * dt * speed, way); w = 0
    for u, L in runs(plant[f, s]): q = tip[(u + np.arange(L)) % n] + np.outer((u + np.arange(L)) // n * sec * speed, way); w = max(w, np.linalg.norm((q - q[0])[:, :2], axis=1).max())
    knee = np.degrees(np.arccos(np.clip((unit(np.einsum('kij,j->ki', R[:, ix(f'{c[0]}_{s}')], REST[f'{c[0]}_{s}'])) * unit(np.einsum('kij,j->ki', R[:, ix(f'{c[1]}_{s}')], REST[f'{c[1]}_{s}']))).sum(1), -1, 1)))
    print(f'  {f}_{s}: paw centre moves {w * CM:.2f} cm while it rolls over, lifted to {tip[:, 2].max() * CM:.1f} cm, joint bend {knee.min():.0f}..{knee.max():.0f} deg, lands at', [round(u * dt, 2) for u, _ in runs(plant[f, s])])
dR = np.einsum('kbij,kbij->kb', R, np.roll(R, -1, 0)); step = np.degrees(np.arccos(np.clip((dR - 1) / 2, -1, 1))) / dt; print('fastest turn deg/s', round(float(step.max())), 'in', N[int(step.max(0).argmax())], '| at the loop seam', round(float(step[-1].max())))
if once: m = n // 2 + 1; R, X, sec = R[:m], X[:m], sec / 2; plant = {q_: v_[:m] for q_, v_ in plant.items()}
if 'saveflat' in opt: np.savez(rig / 'PNWolf_PawFlat.npz', **FL)
np.savez(out, once=once, turn=turn, about=TC, R=R, X=X, names=np.array(N), fps=FPS, seconds=sec, speed=speed, way=way, **{f'plant_{f}_{s}': p for (f, s), p in plant.items()})
