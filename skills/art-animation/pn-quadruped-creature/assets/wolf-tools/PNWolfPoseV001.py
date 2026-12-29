# Hand-made clips for the wolf, the ones VARCO does not have: idle, bite, leap, howling at the sun. No Blender needed.
#   python PNWolfPoseV001.py <RigV001 dir> <out dir> [Idle IdleGame Bite Leap Howl]
# A clip is a set of curves over the standing pose of PNWolf_Clip_LookL: trunk, neck and head are given as turns in the world, paws as places on the ground, legs are solved from both. Tail and ears lag behind on springs.
# Angles in degrees, lengths in cm. Pitch + = nose down, yaw + = to the wolf's left, y - = forward.
import sys, numpy as np
from pathlib import Path
CM = 113.6; FPS = 120; rig, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True); ss = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))
def between(a, b): a, b = np.broadcast_arrays(unit(a), unit(b)); v = np.cross(a, b); c = (a * b).sum(-1)[..., None, None]; O = np.zeros(v.shape[:-1]); K = np.stack([np.stack([O, -v[..., 2], v[..., 1]], -1), np.stack([v[..., 2], O, -v[..., 0]], -1), np.stack([-v[..., 1], v[..., 0], O], -1)], -2); return np.eye(3) + K + K @ K / (1 + c)
def nearest(M): U, _, V = np.linalg.svd(M); D = np.ones(M.shape[:-2] + (3,)); D[..., 2] = np.linalg.det(U @ V); return (U * D[..., None, :]) @ V
def rot(ax, deg): a = np.radians(np.asarray(deg, float)); c, s, o, i = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a); M = {'x': ((i, o, o), (o, c, -s), (o, s, c)), 'y': ((c, o, s), (o, i, o), (-s, o, c)), 'z': ((c, -s, o), (s, c, o), (o, o, i))}[ax]; return np.stack([np.stack(r, -1) for r in M], -2)
def curve(keys, t):                                                            # monotone cubic through (time, value): flat stays flat, nothing overshoots
    k = np.array(sorted(keys), float); x, y = k[:, 0], k[:, 1]
    if len(x) == 1: return np.full(len(t), y[0])
    h, d = np.diff(x), np.diff(y) / np.diff(x); m = np.zeros(len(x))
    for i in range(1, len(x) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else (lambda a, b: (a + b) / (a / d[i - 1] + b / d[i]))(2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1])
    i = np.clip(np.searchsorted(x, t, 'right') - 1, 0, len(h) - 1); u = np.clip((t - x[i]) / h[i], 0, 1); return y[i] * (1 + 2 * u) * (1 - u) ** 2 + h[i] * m[i] * u * (1 - u) ** 2 + y[i + 1] * u * u * (3 - 2 * u) + h[i] * m[i + 1] * u * u * (u - 1)
def spring(drive, hz, damp, loop):                                             # what hangs on a moving body: follows its drive late and swings past it
    w, dt = 2 * np.pi * hz, 1 / FPS; q = np.concatenate([drive, drive]) if loop else drive; x, v, r = q[0], 0., []
    for d in q: v += dt * (w * w * (d - x) - 2 * damp * w * v); x += dt * v; r.append(x)
    return np.array(r[-len(drive):])
def blur(x, k): ker = np.hanning(k + 2)[1:-1]; ker /= ker.sum(); p = np.concatenate([np.repeat(x[:1], k // 2, 0), x, np.repeat(x[-1:], k // 2, 0)]); return np.stack([np.convolve(c, ker, 'valid') for c in p.reshape(len(p), -1).T], -1).reshape(x.shape)
z = np.load(rig / 'PNWolf_RiggedV001.npz'); N = [str(n) for n in z['names']]; ix = N.index; par = z['parent']; J, V, W = z['head'] * CM, z['P'] * CM, z['W']; b0 = np.load(rig / 'PNWolf_Clip_LookL.npz'); RB, XB = b0['R'][0], b0['X'][0] * CM
LEGS = {'fl': ('upperarm_l', 'lowerarm_l', 'hand_l', 'forepaw_l'), 'fr': ('upperarm_r', 'lowerarm_r', 'hand_r', 'forepaw_r'), 'hl': ('thigh_l', 'calf_l', 'foot_l', 'hindpaw_l'), 'hr': ('thigh_r', 'calf_r', 'foot_r', 'hindpaw_r')}
PIV = {}
def roll(Rp, sole, down, flat, loop):                                          # where a sole that rolls over its toes without slipping carries the paw joint, cm on the ground
    n = len(Rp); Q = np.einsum('kij,vj->kvi', Rp, sole); low = Q[..., 2] < Q[..., 2].min(1)[:, None] + .25; d = np.zeros((n, 2)); set_ = np.zeros(n, bool); f = np.nonzero(down & flat)[0]
    if not len(f): return d
    set_[f] = True
    for order, s in ((range(1, n), -1), (range(n - 2, -1, -1), 1)):
        for k in order:
            j = k + s
            if down[k] and not set_[k] and set_[j] and down[j]: c = low[j] | low[k]; d[k] = d[j] - (Q[k][c] - Q[j][c])[:, :2].mean(0); set_[k] = True
    s = np.nonzero(set_)[0]
    for a, b in zip(s[:-1], s[1:]):
        if b > a + 1: u = ss(np.arange(1, b - a) / (b - a))[:, None]; d[a + 1:b] = d[a] * (1 - u) + d[b] * u
    return d
for q, c in LEGS.items():                                                       # toe and heel of each sole, as seen from the paw joint in the standing pose
    i = ix(c[3]); p = (V[W[:, i] > .5] - J[i]) @ RB[i].T; lo = p[p[:, 2] < p[:, 2].min() + .7]; PIV[q] = p[p[:, 2] < p[:, 2].min() + 2.5][::4]
def path(cost, grid, loop, stiff=1.5):                                         # the cheapest way through all frames: a joint may not jump from one good angle to another
    C = np.concatenate([cost] * 3, 1) if loop else cost; n = C.shape[1]; J_ = stiff * (grid[:, None] - grid[None]) ** 2; back = np.zeros((n, len(grid)), int); acc = C[:, 0]
    for k in range(1, n): v = acc[:, None] + J_; back[k] = v.argmin(0); acc = v.min(0) + C[:, k]
    m = np.zeros(n, int); m[-1] = acc.argmin()
    for k in range(n - 1, 0, -1): m[k - 1] = back[k, m[k]]
    return m[cost.shape[1]:2 * cost.shape[1]] if loop else m
class Clip:
    def __init__(s, name, sec, loop=False): s.name, s.sec, s.loop = name, sec, loop; s.n = int(round(sec * FPS)) + (0 if loop else 1); s.t = np.arange(s.n) / FPS; s.c = {}; s.add = {}
    def key(s, **k):
        for n, v in k.items(): s.c[n] = v
        return s
    def more(s, **k):                                                           # a ready curve on top of the keys
        for n, v in k.items(): s.add[n] = s.add.get(n, 0) + v
        return s
    def get(s, n):
        k = s.c.get(n, [(0, 0.)]); k = [(a + d, v) for d in (-s.sec, 0, s.sec) for a, v in k if not ((d < 0 and a == s.sec) or (d > 0 and a == 0))] if s.loop else k; return curve(k, s.t) + s.add.get(n, 0)
    def step(s, paw, t0, t1, dy, dx=0., h=5., flip=30.):                        # lifts, travels, lands: heel leaves first
        T = t1 - t0
        for ch, new in (('y', dy), ('x', dx)): k = s.c.setdefault(f'{paw}_{ch}', [(0, 0.)]); last = k[-1][1]; k += [(t0 + .15 * T, last), (t1 - .10 * T, last + new)]      # up before it goes, still before it lands
        s.c.setdefault(f'{paw}_z', [(0, 0.)]).extend([(t0, 0), (t0 + .45 * T, h), (t1, 0)]); s.c.setdefault(f'{paw}_p', [(0, 0.)]).extend([(t0 - .35 * T, 0), (t0, flip * .5), (t0 + .35 * T, flip), (t1 - .12 * T, -5), (t1 + .04, 0)]); return s
    def solve(s):
        g, n, nb = s.get, s.n, len(N); R = np.zeros((n, nb, 3, 3)); R[:] = np.eye(3); X = np.zeros((n, nb, 3)); W3 = lambda a: rot('z', g(a + 'z')) @ rot('x', g(a + 'x')) @ rot('y', g(a + 'y'))
        pel, che, nek, hed = (W3(a) for a in ('p', 'c', 'n', 'h')); mix = lambda a, b, w: nearest(a * (1 - w) + b * w); O = {'pelvis': pel, 'spine_01': mix(pel, che, .3), 'spine_02': mix(pel, che, .7), 'spine_03': che, 'neck_01': mix(che, nek, .8), 'neck_02': mix(nek, hed, .35), 'head': hed}
        for b, o in O.items(): R[:, ix(b)] = o @ RB[ix(b)]
        trav = np.stack([0 * s.t, g('travel'), 0 * s.t], -1); X[:, 0] = J[0] + trav; X[:, 1] = XB[1] + trav + np.stack([g('mx'), g('my'), g('mz')], -1)
        # tail: hangs from the pelvis, swings against its accelerations
        acc = lambda q: np.gradient(np.gradient(q, 1 / FPS), 1 / FPS) if not s.loop else (np.roll(q, -1) - 2 * q + np.roll(q, 1)) * FPS ** 2
        ay, az, ax = (blur(acc(X[:, 1, i]), 15) for i in (1, 2, 0))
        for i, b in enumerate(('tail_01', 'tail_02', 'tail_03', 'tail_04')):
            hz = 2.6 - .35 * i; p = spring(g('px') * .5 + g('tail') * (.7 + .2 * i) + g('curl') * i + np.clip(ay * .012, -22, 22) - np.clip(az * .006, -10, 10), hz, .55, s.loop); y = spring(g('pz') + g('wag') * (.6 + .3 * i) + np.clip(ax * .05, -8, 8), hz, .5, s.loop); R[:, ix(b)] = rot('z', y) @ rot('x', p) @ RB[ix(b)]
        H = R[:, ix('head')]; HB = RB[ix('head')]
        for b, o in (('jaw', rot('x', g('jaw'))), ('eye_l', rot('z', g('eyey')) @ rot('x', g('eyex'))), ('eye_r', rot('z', g('eyey')) @ rot('x', g('eyex')))): R[:, ix(b)] = H @ HB.T @ o @ HB @ HB.T @ RB[ix(b)]
        for i, b in enumerate(('tongue_01', 'tongue_02', 'tongue_03')): R[:, ix(b)] = H @ HB.T @ rot('x', g('jaw') * .92 + g('tongue') * (i + 1) / 3) @ RB[ix(b)]
        hp = np.gradient(g('hx'), 1 / FPS) if not s.loop else (np.roll(g('hx'), -1) - np.roll(g('hx'), 1)) * FPS / 2
        for d, b, sg in (('l', 'ear_l', 1), ('r', 'ear_r', -1)): back = spring(g('ear') + g('ear' + d) - np.clip(hp * .02, -8, 8), 7, .5, s.loop); R[:, ix(b)] = H @ HB.T @ rot('x', -back * 1.25) @ rot('y', sg * back * .38) @ rot('z', sg * back * .35) @ RB[ix(b)]
        def place(names):
            for b in names: i = ix(b); p = par[i]; X[:, i] = X[:, p] + np.einsum('kij,j->ki', R[:, p], J[i] - J[p])
        place([b for b in N[2:] if not any(b.startswith(q) for q in ('scapula', 'upperarm', 'lowerarm', 'hand', 'forepaw', 'thigh', 'calf', 'foot', 'hindpaw'))]); s.miss = {}; plant = {}
        for q, c in LEGS.items():
            A, B, C, D = (ix(b) for b in c); base = ix('spine_03') if q[0] == 'f' else 1; Tr = R[:, base] @ RB[base].T; sole = PIV[q]; pit = g(q + '_p'); Rp = rot('z', g(q + '_w')) @ rot('x', pit); tz = g(q + '_z'); down = tz < .02
            goal = XB[D] + np.stack([g(q + '_x'), g(q + '_y'), 0 * tz], -1); goal[:, :2] += roll(Rp, sole, down, np.abs(pit) < .05, s.loop)
            goal[:, 2] += tz + sole[:, 2].min() - np.einsum('kj,vj->kv', Rp[:, 2], sole).min(1); R[:, D] = Rp @ RB[D]
            plant['forepaw_' + q[1] if q[0] == 'f' else 'hindpaw_' + q[1]] = down & (np.linalg.norm(np.gradient(goal[:, :2], 1 / FPS, axis=0), axis=1) < 25)
            if q[0] == 'f':                                                     # the shoulder blade goes along with the leg
                sc = ix('scapula_' + q[1]); X[:, sc] = X[:, base] + np.einsum('kij,j->ki', R[:, base], J[sc] - J[base]); reach = lambda v: np.degrees(np.arctan2(-v[..., 1], -v[..., 2])); loc = np.einsum('kji,kj->ki', Tr, goal - X[:, sc]); d = reach(loc) - reach(XB[D] - XB[sc]); up = (np.linalg.norm(loc, axis=1) - np.linalg.norm(XB[D] - XB[sc])); R[:, sc] = Tr @ rot('x', -np.clip(.38 * d, -22, 22) - np.clip(up, -20, 6) * .5) @ RB[sc]
            pp = ix(N[par[A]]); X[:, A] = X[:, pp] + np.einsum('kij,j->ki', R[:, pp], J[A] - J[pp])
            la, lb, lc = (np.linalg.norm(J[j] - J[i]) for i, j in ((A, B), (B, C), (C, D))); d0 = XB[C] - XB[A]; e0 = XB[B] - XB[A]; e0 = unit(e0 - (e0 @ unit(d0)) * unit(d0)); l0 = unit(XB[D] - XB[C]); ang = lambda dd: np.degrees(np.arccos(np.clip((la * la + lb * lb - dd * dd) / (2 * la * lb), -1, 1))); k0 = ang(np.linalg.norm(d0))
            grid = np.arange(-75, 76, 3.); lag = np.einsum('kij,j->ki', rot('x', np.zeros(n)), l0); best = []
            w0 = np.einsum('kij,j->ki', Tr, unit(d0))
            def chain(last):                                                    # elbow or knee, and wrist or ankle, for a given last bone
                w_ = goal - last - X[:, A]; dd = np.clip(np.linalg.norm(w_, axis=1), .28 * (la + lb), (la + lb) * .998); wu = unit(w_); e = np.einsum('kij,kj->ki', between(w0, wu) @ Tr, np.broadcast_to(e0, (n, 3))); ca = np.clip((la * la + dd * dd - lb * lb) / (2 * la * dd), -1, 1); return dd, X[:, A] + wu * (la * ca)[:, None] + e * (la * np.sqrt(1 - ca * ca))[:, None], X[:, A] + wu * dd[:, None]
            def joint(last):                                                    # cost of the ankle or wrist angle. Never past what the bought clips reach (-28, wrist -33); a hind ankle folds with its knee: 0.85 * knee - 21, measured over nine bought clips (r 0.83)
                last = np.broadcast_to(last, (n, 3)); dd, el, wr = chain(last); u = wr - el; h_ = np.degrees(np.arctan2(u[:, 1] * last[:, 2] - u[:, 2] * last[:, 1], u[:, 1] * last[:, 1] + u[:, 2] * last[:, 2])) * (-1 if q[0] == 'h' else 1)
                return 12 * np.maximum(-28 - h_, 0) ** 2 if q[0] == 'f' else 12 * np.maximum(-6 - h_, 0) ** 2 + (h_ - (.85 * (180 - ang(dd)) - 21)) ** 2
            for dl in grid: w_ = goal - lc * (rot('x', dl) @ l0) - X[:, A]; dd = np.linalg.norm(w_, axis=1); over = np.maximum(dd - .985 * (la + lb), 0) + np.maximum(.33 * (la + lb) - dd, 0); swing = np.degrees(np.arccos(np.clip((unit(w_) * unit(np.einsum('kij,j->ki', Tr, d0))).sum(1), -1, 1))); best.append((1 if q[0] == 'f' else .3) * (ang(dd) - k0) ** 2 + .55 * (dl - .45 * pit) ** 2 + .25 * swing ** 2 + 400 * over ** 2 + joint(lc * (rot('x', dl) @ l0)))
            best = np.array(best); m = path(best, grid, s.loop).clip(1, len(grid) - 2); a_, b_, c_ = (best[m + j, np.arange(n)] for j in (-1, 0, 1)); dl = blur(grid[m] + 3 * np.clip(.5 * (a_ - c_) / np.maximum(a_ - 2 * b_ + c_, 1e-6), -.5, .5), 7); last = np.einsum('kij,j->ki', rot('x', dl), l0) * lc
            for _ in range(30):
                w_ = goal - last - X[:, A]; dd = np.linalg.norm(w_, axis=1); far = np.maximum(dd - (la + lb) * .985, 0)
                if far.max() < 1e-3: break
                last = unit(last + unit(w_) * (far * 1.5)[:, None]) * lc
            dd, el, wr = chain(last)
            for i, j, v in ((A, B, el - X[:, A]), (B, C, wr - el), (C, D, last)): d_ = Tr @ RB[i] @ (J[j] - J[i]); R[:, i] = between(d_, v) @ Tr @ RB[i]
            X[:, B], X[:, C], X[:, D] = el, wr, wr + last; s.miss[q] = np.linalg.norm(X[:, D] - goal, axis=1).max(); knee = 180 - ang(dd); s.miss[q + ' bend'] = (round(float(knee.min())), round(float(knee.max())))
        s.R, s.X, s.plant = R, X, plant; s.blink = np.clip(g('blink'), 0, 1); return s
    def save(s):
        s.solve(); np.savez(out / f'PNWolf_Clip_{s.name}.npz', once=not s.loop, turn=0., about=np.zeros(3), R=s.R, X=s.X / CM, names=np.array(N), fps=FPS, seconds=s.sec, speed=0., way=np.array([0, -1., 0]), blink=s.blink, travel=s.X[:, 0, 1] / CM - J[0, 1] / CM, **{f'plant_{k}': v for k, v in s.plant.items()})
        mz = np.degrees(np.arcsin((s.R[:, ix('head')] @ (np.array([0, -.030, .610]) - np.array([0, .165, .676])))[:, 2] / np.linalg.norm([.195, .066]))); sh = s.X[:, ix('upperarm_l'), 2]
        print(f"{s.name}: {s.sec} s, {'loop' if s.loop else 'once'} | muzzle above level {mz.min():.0f}..{mz.max():.0f} deg | shoulder joint {sh.min():.1f}..{sh.max():.1f} cm | paws miss cm", {k: round(float(v), 2) for k, v in s.miss.items() if ' ' not in k}, '| bend', {k[:2]: v for k, v in s.miss.items() if ' ' in k})
def blinks(c, *ts):
    k = [(0, 0.)]
    for t in ts: k += [(t, 0), (t + .07, 1), (t + .11, 1), (t + .24, 0)]
    return c.key(blink=k)
def breath(c, period, chest=1., t0=0.):                                         # in faster than out
    u = ((c.t - t0) / period) % 1; b = np.where(u < .42, ss(u / .42), 1 - ss((u - .42) / .58)); b = b - b[0]; return c.more(cx=-.8 * chest * b, mz=.3 * chest * b, nx=-.5 * chest * np.roll(b, 8), hx=.4 * chest * b)
from PNWolfPoseClips import CLIPS                                               # the clips themselves
if __name__ == '__main__':
    for name in sys.argv[3:] or list(CLIPS): CLIPS[name](Clip, blinks, breath).save()
