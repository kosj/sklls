# The new head (user, 2026-12-25: "he looks stupid ... take what makes a handsome man and make it perfect"). The first face came out of a picture of the whole body: a few per cent of its polygons were face,
# and two rounds of pushing it about did not make it handsome. This one was generated alone (VARCO, 3 million triangles for the head) from a portrait drawn for the purpose. The game mesh keeps its polygons, UVs,
# weights, lids, teeth and morphs: its skin is laid onto the new head, everything else follows the same map of space.
#   blender -b --factory-startup -P <this> -- --work <dir> --src <rig .blend> --head <npz of pnbk_char_head_pose.py: v t uv n marks> --out <rig .blend>
# His left half is the mirrored right half of the new head (its left cheek came out rough and its picture was in shadow there); the halves are blended over the middle 2 cm.
import bpy, sys, os, json, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
argv = sys.argv[sys.argv.index('--') + 1:]
arg = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d
WORK, SRC, HEAD, OUT = (arg('--' + k) for k in ('work', 'src', 'head', 'out')); t0 = time.time()
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
EYE, BALL = np.array([3.15, -7.18, 179.75]), 1.25
say = lambda *a: print('PNBK_WRAP', *a, round(time.time() - t0, 1), flush=True)

# ---- the new head
h = np.load(HEAD); HV, HT = h['v'].astype(float), h['t']; tree = BVHTree.FromPolygons(HV.tolist(), HT.tolist(), all_triangles=True); say('target triangles', len(HT)); FL = np.array([-1., 1., 1.]); side_w = lambda x: float(ss(x, -1., 1.))


def near(p, cap):
    """nearest place on the new head and its normal; his left side looks into the mirror"""
    m = side_w(p[0]); a = tree.find_nearest(Vector(p), cap) if m < 1 else (None,); b = tree.find_nearest(Vector(p * FL), cap) if m > 0 else (None,)
    if a[0] is None and b[0] is None: return None, None
    if a[0] is None: m = 1.
    if b[0] is None: m = 0.
    q = (np.array(a[0]) * (1 - m) if m < 1 else 0) + (np.array(b[0]) * FL * m if m > 0 else 0); w = (np.array(a[1]) * (1 - m) if m < 1 else 0) + (np.array(b[1]) * FL * m if m > 0 else 0); return q, unit(w)


def ray(tr, o, d):
    r = tr.ray_cast(Vector(o), Vector(d)); return None if r[0] is None else np.array(r[0])


# ---- the game mesh
bpy.ops.wm.open_mainfile(filepath=SRC); ob = bpy.data.objects['PNBK_Body']; me = ob.data; kb = me.shape_keys.key_blocks
get = lambda c, n, d, t=np.float32: (lambda a: (c.foreach_get(n, a), a.reshape(-1, d) if d > 1 else a)[1])(np.empty(len(c) * d, t))
K = {b.name: get(b.data, 'co', 3).astype(float) * 100 for b in kb}; P = K['Basis']; mats = [m.name for m in me.materials]; T = get(me.loops, 'vertex_index', 1, np.int32).reshape(-1, 3); mi = get(me.polygons, 'material_index', 1, np.int32)
N0 = get(me.corner_normals, 'vector', 3).astype(float); slot = lambda n: mats.index('PNM_Bsk_' + n)
SK = np.isin(mi, [slot('Head'), slot('Upper')]) & (P[T][:, :, 2].min(1) > 157.5) & (np.abs(P[T][:, :, 0]).max(1) < 13.5)
inv = np.unique(np.round(P * 100).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1); n = inv.max() + 1; cnt = np.bincount(inv, minlength=n)
mean = lambda v: np.stack([np.bincount(inv, v[:, i], n) for i in range(3)], 1) / cnt[:, None]
q = mean(P); W3 = inv[T[SK]]; W3 = W3[(W3[:, 0] != W3[:, 1]) & (W3[:, 1] != W3[:, 2]) & (W3[:, 0] != W3[:, 2])]
E = np.unique(np.sort(np.concatenate([W3[:, [0, 1]], W3[:, [1, 2]], W3[:, [2, 0]]]), 1), axis=0); deg = np.bincount(E.ravel(), minlength=n); used = deg > 0
# pieces of the sculpt that meet with a hair's breadth between them are tied together by short extra edges, so no seam opens
ed = np.sort(np.concatenate([W3[:, [0, 1]], W3[:, [1, 2]], W3[:, [2, 0]]]), 1); uq, c2 = np.unique(ed, axis=0, return_counts=True); rim = np.unique(uq[c2 == 1]); kd = KDTree(len(rim)); [kd.insert(Vector(q[r]), i) for i, r in enumerate(rim)]; kd.balance(); tie = []
for r in rim:
    for co, i, d in kd.find_range(Vector(q[r]), .35):
        if rim[i] > r: tie.append((r, rim[i], d))
TIE = np.array([(a, b) for a, b, d in tie], int).reshape(-1, 2); say('skin points', int(used.sum()), 'edges', len(E), 'ties', len(TIE))
EE = np.concatenate([E, TIE]); dg = np.maximum(np.bincount(EE.ravel(), minlength=n), 1)
nbr = lambda v: np.stack([np.bincount(EE[:, 0], v[EE[:, 1], i], n) + np.bincount(EE[:, 1], v[EE[:, 0], i], n) for i in range(v.shape[1])], 1) / dg[:, None]


def vnormals(v):
    f = np.cross(v[W3[:, 1]] - v[W3[:, 0]], v[W3[:, 2]] - v[W3[:, 0]]); return unit(np.stack([np.bincount(W3.ravel(), np.repeat(f[:, i], 3), n) for i in range(3)], 1))


# ---- places that belong together: the pose script's marks (features, rays, ears; right and left in turn), the same places on the old face
skin_tri = T[SK]; oldtree = BVHTree.FromPolygons(P.tolist(), skin_tri.tolist(), all_triangles=True); eyetree = BVHTree.FromPolygons(P.tolist(), T[mi == slot('Eye')].tolist(), all_triangles=True); src, dst, names = [], [], []
front = lambda tr, x, z: ray(tr, (x, -40, z), (0, 1, 0)); su = np.unique(skin_tri); su = su[(P[su][:, 1] < -5.5) & (np.abs(P[su][:, 2] - 179.7) < 1.6) & (np.abs(np.abs(P[su][:, 0]) - 3.2) < 1.8)]


def lid_edge(x, up):
    """where the ball begins under the lid, seen from the front, and the skin point there"""
    zs = np.arange(180.9, 179.6, -.02) if up else np.arange(178.6, 179.8, .02); prev = None
    for z in zs:
        s_, e_ = front(oldtree, x, z), front(eyetree, x, z)
        if e_ is not None and (s_ is None or s_[1] > e_[1]): return prev if prev is not None else P[su[np.argmin(((P[su] - e_) ** 2).sum(1))]]
        prev = s_
    return None


M_ = h['marks'].astype(float); nf, nl, nr = int(h['nf']), int(h['nl']), int(h['nr'])
def add(a, b, name):
    if a is None or b is None: say('no ground under', name); return
    if np.linalg.norm(np.array(a) - b) > 4.5: say('left out, too far', name, np.round(a, 1).tolist(), np.round(b, 1).tolist()); return
    src.append(np.array(a, float)); dst.append(np.array(b, float)); names.append(name)


for i in range(nl):                                                     # lids: corners, 5 of the upper edge, 4 of the lower
    for s_ in (0, 1):
        t_ = M_[2 * i + s_]; sg = 1 if s_ else -1
        if i < 2: want = np.array([sg * (4.47 if i == 0 else 1.92), 180.0 if i == 0 else 179.83]); c_ = su[np.sign(P[su][:, 0]) == sg]; a_ = P[c_[np.argmin(np.linalg.norm(P[c_][:, [0, 2]] - want, axis=1) + .15 * np.abs(P[c_][:, 1] + 7.6))]]
        else: a_ = lid_edge(t_[0] * (1 if abs(t_[0]) < 4.05 else .985), i < 7)
        add(a_, t_, 'lid%d%s' % (i, 'RL'[s_]))
FO = [None] * 4 + [((-1.85, 175.9), (1.85, 175.9)), ((-1.45, 175.52), (1.45, 175.52)), None, None, ((-2.45, 173.30), (2.45, 173.47)), ((-1.8, 173.28), (1.8, 173.38)), ((-.9, 173.24), (.9, 173.24)), ((-.55, 174.0), (.55, 174.0)), ((-1.5, 172.3), (1.5, 172.3)), ((-2.05, 169.75), (2.05, 169.75)), ((-1.4, 169.0), (1.2, 169.0)), ((-3.2, 171.4), (3.2, 171.4)), None, None, None, None]
for i, f_ in enumerate(FO):
    for s_ in (0, 1):
        t_ = M_[2 * (nl + i) + s_]; xz = f_[s_] if f_ else (t_[0], t_[2]); a_ = front(oldtree, *xz)
        if a_ is None or a_[1] > -5: c_ = np.unique(skin_tri); c_ = c_[(P[c_][:, 1] < -6)]; a_ = P[c_[np.argmin(np.linalg.norm(P[c_][:, [0, 2]] - xz, axis=1))]]      # through the slit of the mouth
        add(a_, t_, 'face%d%s' % (i, 'RL'[s_]))
for i, z in enumerate((None, None, None, None, None, 175.9, 175.35, 175.14, 174.55, 173.95, 173.55, 173.33, 172.85, 172.1, 171.75, 170.7, 169.8, 169.0)): t_ = M_[2 * (nl + len(FO)) + i]; add(front(oldtree, 0., t_[2] if z is None else z), t_, 'mid%d' % i)
C_ = np.array([0, .5, 178.5])
for i in range(nf, nf + 2 * nr):
    t_ = M_[i]; w_ = unit(t_ - C_)
    if t_[2] < 170.5 and t_[1] > -3 or t_[2] < 168: continue
    a_ = ray(oldtree, C_ + w_ * 60, -w_)
    if a_ is None or np.linalg.norm(a_ - C_) > np.linalg.norm(t_ - C_) + 1.6 or np.linalg.norm(a_ - C_) < np.linalg.norm(t_ - C_) - 4: continue
    add(a_, t_, 'ray%d' % i)
for i, yz in enumerate(((.75, 181.7), (1.45, 180.8), (1.45, 179.3), (1.0, 177.5), (.3, 176.5), (-.3, 177.5), (-.7, 180.8))):
    for s_ in (0, 1): sg = 1 if s_ else -1; add(ray(oldtree, (sg * 40, *yz), (-sg, 0, 0)), M_[nf + 2 * nr + 2 * i + s_], 'ear%d%s' % (i, 'RL'[s_]))
fixed = [[x, y, z] for z in (162., 156., 150.) for x, y in ((-9, 4), (9, 4), (0, -7), (0, 12), (-6, -6), (6, -6))] + [[x, 6, 168.5] for x in (-10, 10)] + [[0, 12, 167.5]]; src += [np.array(f, float) for f in fixed]; dst += [np.array(f, float) for f in fixed]
S_, D_ = np.array(src), np.array(dst); say('marks', len(names), 'moved cm mean %.2f max %.2f' % (np.linalg.norm(D_ - S_, axis=1).mean(), np.linalg.norm(D_ - S_, axis=1).max()))


def rbf(S, D, stiff=.02):
    m = len(S); U = lambda a, b: np.linalg.norm(a[:, None] - b[None], axis=2); G = np.zeros((m + 4, m + 4)); G[:m, :m] = U(S, S) - stiff * 0; G[:m, :m] += np.eye(m) * -stiff; G[:m, m] = 1; G[:m, m + 1:] = S; G[m, :m] = 1; G[m + 1:, :m] = S.T; Y = np.zeros((m + 4, 3)); Y[:m] = D - S; C = np.linalg.solve(G, Y)
    return lambda p: p + np.concatenate([U(b, S) @ C[:m] + C[m] + b @ C[m + 1:] for b in np.array_split(p, max(1, len(p) // 4000))])


phi = rbf(S_, D_); res = np.linalg.norm(phi(S_) - D_, axis=1); say('left at the marks max %.3f' % res.max())
eyed = lambda p: np.sqrt(((np.abs(p[:, 0]) - EYE[0]) * .95) ** 2 + ((p[:, 2] - EYE[2]) * 1.9) ** 2 + 1e4 * (p[:, 1] > -5.))      # 1 = round the opening of the lids
fade = lambda p: ss(p[:, 2] - 2.4 * np.maximum(np.abs(p[:, 0]) - 5., 0) * (1 - ss(p[:, 2], 171., 175.)) - 1.2 * np.maximum(p[:, 1] - 6, 0) * (1 - ss(p[:, 2], 171., 175.)), 161., 166.5)                              # the body's own neck and shoulders below

# ---- skin that can be seen from outside; the insides of nose, mouth and ears only follow
x0 = q.copy(); nn = vnormals(q); ids = np.nonzero(used)[0]; seen = np.zeros(n); dirs = [np.array(d, float) for d in ((0, 0, 0), (.6, 0, 0), (-.6, 0, 0), (0, 0, .5), (0, 0, -.5))]
for i in ids:
    if q[i, 2] < 160: continue
    s = 0
    for d in dirs:
        w = unit(nn[i] + d); r = oldtree.ray_cast(Vector(q[i] + nn[i] * .03), Vector(w), 2.5); s += r[0] is None
    seen[i] = s / len(dirs)
seen = np.where(seen > .5, 1., 0.); say('seen', int(seen.sum()))

# ---- laid on: nearest place, evened displacement, wide to narrow
X = np.where(used[:, None], phi(q), q); EARFIT = []
for sg in (-1, 1):
    ix = [i for i, m in enumerate(names) if m.startswith('ear') and m.endswith('R' if sg < 0 else 'L')]; a, b = S_[ix], D_[ix]; ca, cb = a.mean(0), b.mean(0); u_, s_, v_ = np.linalg.svd((a - ca).T @ (b - cb)); R_ = (u_ @ np.diag([1, 1, np.sign(np.linalg.det(u_ @ v_))]) @ v_).T; sc_ = float(np.clip(s_.sum() / ((a - ca) ** 2).sum(), .98, 1.10)); EARFIT.append((ca, cb, R_ * sc_)); say('ear', sg, 'size %.2f' % sc_, 'left %.2f' % np.linalg.norm((a - ca) @ (R_ * sc_).T + cb - b, axis=1).max())


def ear_place(p): return np.where((p[:, 0] < 0)[:, None], (p - EARFIT[0][0]) @ EARFIT[0][2].T + EARFIT[0][1], (p - EARFIT[1][0]) @ EARFIT[1][2].T + EARFIT[1][1])


knot = np.zeros(n)                                                       # the sculpted top-knot keeps its form
for i in np.nonzero(used & (q[:, 1] > 3.5) & (q[:, 2] > 187))[0]: knot[i] = float(near(X[i], 1.1)[0] is None)
for _ in range(25): knot = np.maximum(knot, 0) * .4 + .6 * nbr(knot[:, None])[:, 0]
KC, KA, KT = np.array([0, 4.5, 192.3]), np.radians(6.), np.array([0, .25, -1.35]); KR = np.array([[1, 0, 0], [0, np.cos(KA), np.sin(KA)], [0, -np.sin(KA), np.cos(KA)]])     # set down on the lower skull as one piece
knot = ss(knot, .15, .6); X = X * (1 - knot[:, None]) + ((q - KC) @ KR.T + KC + KT) * knot[:, None]; say('top-knot points', int((knot > .5).sum())); w_fit = seen * fade(q) * (1 - knot) * ss(eyed(q), 1.35, 1.9) * used
# ears: the old ones are carried over whole (moved, turned and sized as one piece to fit their marks): laid on point by point their folds crumpled
ear = (np.abs(q[:, 0]) > 6.75) & (q[:, 1] > -1.1) & (q[:, 1] < 2.6) & (q[:, 2] > 175.8) & (q[:, 2] < 182.6) & used; em = ear.astype(float)
for _ in range(10): em = np.maximum(em * ear, .5 * em + .5 * nbr(em[:, None])[:, 0])
em = ss(em, .1, .8); X = X * (1 - em[:, None]) + ear_place(q) * em[:, None]; w_fit = w_fit * (1 - em); say('ear points', int(ear.sum()))
ROUND = [(1.6, 60)] * 5 + [(1.0, 28)] * 6 + [(.7, 12)] * 6 + [(.5, 5)] * 6 + [(.4, 2)] * 5
for it, (cap, even) in enumerate(ROUND):
    nn = vnormals(X); d = np.zeros((n, 3)); w = np.zeros(n)
    for i in np.nonzero(w_fit > .01)[0]:
        r = near(X[i], cap)
        if r[0] is None: continue
        dt = float(nn[i] @ r[1])
        if dt > .35: d[i] = r[0] - X[i]; w[i] = w_fit[i] * ss(dt, .35, .7)
    # evened over the mesh: weighted means, places without an answer take their neighbours'
    a, b = d * w[:, None], w.copy()[:, None]
    for _ in range(even): a, b = .5 * a + .5 * nbr(a), .5 * b + .5 * nbr(b)
    s = a / np.maximum(b, 1e-6) * np.minimum(b * 6, 1); lim = np.linalg.norm(s, axis=1, keepdims=True); s *= np.minimum(1, .6 / np.maximum(lim, 1e-9)); X += s * (used * (1 - em) * (1 - knot))[:, None]
    if it % 4 == 3 or it == len(ROUND) - 1: r_ = np.linalg.norm(d, axis=1)[w > .3]; say('round', it, 'off the new head mean %.3f p95 %.3f' % (r_.mean(), np.percentile(r_, 95)))
    if it in (4, 10, 16, 22):                                                                                                                         # the mesh evened along the surface: no crowded or folded triangles
        for _ in range(3): m_ = nbr(X) - X; nv = vnormals(X); m_ -= nv * (m_ * nv).sum(1, keepdims=True); X += .35 * m_ * (w_fit * (1 - ear))[:, None]
# at last onto the surface itself
nn = vnormals(X); snap = np.zeros((n, 3))
for i in np.nonzero(w_fit > .01)[0]:
    r = near(X[i], .35)
    if r[0] is not None and nn[i] @ r[1] > .3: snap[i] = (r[0] - X[i]) * w_fit[i]
X += snap; base = phi(q); ring = ss(eyed(q), 1.0, 1.35) * (1 - ss(eyed(q), 2.2, 2.9)) * used; dl = X - base
for _ in range(30): dl = dl * (1 - .5 * ring[:, None]) + nbr(dl) * .5 * ring[:, None]
X = np.where((ring > 0)[:, None], base + dl, X); flips = (np.sum(np.cross(X[W3[:, 1]] - X[W3[:, 0]], X[W3[:, 2]] - X[W3[:, 0]]) * np.repeat(vnormals(X)[W3].mean(1)[:, None], 1, 1)[:, 0], axis=1) < 0).sum(); say('turned over', int(flips), 'of', len(W3))

# ---- single triangles still standing across the skin (cheeks, forehead, temples): their corners go to the middle of their neighbours, then back onto the head
def unfold(plain, rounds, keep, name):
    global X
    for r_ in range(rounds):
        vn = vnormals(X)
        for _ in range(3): vn = unit(vn + nbr(vn))
        fn = unit(np.cross(X[W3[:, 1]] - X[W3[:, 0]], X[W3[:, 2]] - X[W3[:, 0]])); bad = (np.sum(fn * unit(vn[W3].sum(1)), axis=1) < .55) & (plain[W3].min(1) > .3); bv = np.zeros(n, bool); bv[W3[bad].ravel()] = True
        if r_ in (0, rounds - 1): say(name, 'standing triangles', int(bad.sum()))
        m_ = nbr(X); X[bv] = m_[bv]
        if keep:
            for i in np.nonzero(bv)[0]:
                r = near(X[i], .6)
                if r[0] is not None: X[i] = r[0]


plain = fade(q) * (1 - knot) * (1 - em) * used * np.array([near(X[i], .4)[0] is not None if used[i] else False for i in range(n)]) * ss(eyed(q), 1.9, 2.4) * ((q[:, 2] > 166) & (q[:, 2] < 190) & ~((np.abs(q[:, 0]) < 3.2) & (q[:, 2] > 171.3) & (q[:, 2] < 177.8) & (q[:, 1] < -6.5)))
unfold(plain, 24, True, 'face')

# ---- the neck: separate pieces of skin lie on each other there and must move together, so what was moved is evened by place, not along the mesh
nz = used & (q[:, 2] > 158) & (q[:, 2] < 175) & (np.abs(q[:, 0]) < 9.5); wn = nz * (1 - ss(q[:, 2] - .55 * np.clip(q[:, 1] + 2, -2, 6), 170.2, 172.4)) * ss(q[:, 1], -6.2, -4.0); nk = np.nonzero(nz)[0]; mv = X - q; kn = KDTree(len(nk)); [kn.insert(Vector(q[c]), i) for i, c in enumerate(nk)]; kn.balance(); mv2 = mv.copy()
for i in np.nonzero(wn > .01)[0]:
    f = kn.find_range(Vector(q[i]), 1.3); g_ = np.array([np.exp(-(d / .6) ** 2) for _, _, d in f]) * (.05 + w_fit[nk[[k for _, k, _ in f]]]); mv2[i] = (mv[nk[[k for _, k, _ in f]]] * g_[:, None]).sum(0) / g_.sum()
X = q + mv + (mv2 - mv) * wn[:, None]; say('neck pieces together', int((wn > .5).sum()), 'changed max %.2f' % np.linalg.norm((mv2 - mv) * wn[:, None], axis=1).max())

unfold((nz & (q[:, 2] > 161.5) & (q[:, 2] < 173.5) & (q[:, 1] > -5.) & (q[:, 1] < 9)).astype(float), 20, False, 'neck')

# what still stands across the skin after that: the shortest side of such a triangle is drawn together, so it has no face left to show
zone = nz | (used & (q[:, 2] > 166) & (q[:, 2] < 186.5) & ~((np.abs(q[:, 0]) < 3.4) & (q[:, 2] > 171.2) & (q[:, 2] < 177.6) & (q[:, 1] < -5)) & (ss(eyed(q), 1.9, 2.4) > .5) & ~((np.abs(q[:, 0]) > 6.3) & (q[:, 1] > -1.2) & (q[:, 1] < 3.4) & (q[:, 2] > 175.4) & (q[:, 2] < 183.2)))
for r_ in range(12):
    vn = vnormals(X)
    for _ in range(3): vn = unit(vn + nbr(vn))
    cr = np.cross(X[W3[:, 1]] - X[W3[:, 0]], X[W3[:, 2]] - X[W3[:, 0]]); ar = np.linalg.norm(cr, axis=1); bad = np.nonzero((np.sum(cr * unit(vn[W3].sum(1)), axis=1) < .35 * ar) & (ar > 2e-4) & zone[W3].all(1))[0]
    if r_ in (0, 11): say('drawn together', len(bad), 'cm2 %.2f' % (ar[bad].sum() / 2))
    for i in bad:
        v = W3[i]; k = int(np.argmin([np.linalg.norm(X[v[j]] - X[v[(j + 1) % 3]]) for j in range(3)])); a_, b_ = v[k], v[(k + 1) % 3]; X[a_] = X[b_] = (X[a_] + X[b_]) / 2

# ---- everything else by the map: phi everywhere, what the skin moved beyond it by the nearest skin
left = X - np.where(used[:, None], phi(q), q); cand = np.nonzero(used & (q[:, 2] > 158))[0]; kd = KDTree(len(cand)); [kd.insert(Vector(q[c]), i) for i, c in enumerate(cand)]; kd.balance()


def field(p):
    near = p[:, 2] > 156.5; out = p.copy(); r = np.zeros((len(p), 3)); j = np.nonzero(near)[0]
    for i in j:
        f = kd.find_n(Vector(p[i]), 8); w = np.array([1 / (.02 + d) ** 2 for _, _, d in f]); r[i] = (left[cand[[k for _, k, _ in f]]] * w[:, None]).sum(0) / w.sum()
    a = fade(p) if False else np.ones(len(p)); out[j] = phi(p[j]) + r[j]
    g = ss(p[:, 2], 156.5, 161.)[:, None]; return p * (1 - g) + out * g


head = (P[:, 2] > 156.5) & (np.abs(P[:, 0]) < 13.5); is_skin = np.zeros(len(P), bool); is_skin[T[SK].ravel()] = True; eye_ = np.zeros(len(P), bool); eye_[T[mi == slot('Eye')].ravel()] = True; mouth_ = np.zeros(len(P), bool); mouth_[T[mi == slot('Mouth')].ravel()] = True
f = fade(P)[:, None]; NEW = P.copy(); NEW[is_skin] = (P * (1 - f) + X[inv] * f)[is_skin]
other = head & ~is_skin & ~eye_ & ~mouth_; NEW[other] = field(P[other])
lip = np.nonzero(is_skin & (np.abs(P[:, 0]) < 2.4) & (np.abs(P[:, 2] - 173.) < 1.2) & (P[:, 1] < -7.5))[0]; dm = np.median((NEW - P)[lip], 0); say('teeth go with the lips', dm.round(2).tolist()); inside = mouth_ & (P[:, 2] > 165)
NEW[inside] = P[inside] + dm + np.array([0, .10, 0])

# ---- lids: open and closed by the same map, never inside the ball
BL, MD = K['PNBlink'], K['PNBlinkMid']; lid = np.linalg.norm(BL - P, axis=1) > 1e-4


def clear(p, gap):
    c = np.stack([np.where(p[:, 0] > 0, 1, -1) * EYE[0], np.full(len(p), EYE[1]), np.full(len(p), EYE[2])], 1); d = p - c; r = np.linalg.norm(d, axis=1); k = (r < BALL + gap) & (d[:, 1] < 0); out = p.copy(); out[k] = c[k] + d[k] / r[k][:, None] * (BALL + gap); return out, int(k.sum())


orb = head & ~eye_ & (np.hypot(np.abs(P[:, 0]) - EYE[0], P[:, 2] - EYE[2]) < 1.7) & (P[:, 1] < -5.0) & (P[:, 1] > -10.2)
rad = np.linalg.norm(P - np.stack([np.where(P[:, 0] > 0, 1, -1) * EYE[0], np.full(len(P), EYE[1]), np.full(len(P), EYE[2])], 1), axis=1); front_ = orb & (rad > BALL)
NEW[front_], c1 = clear(NEW[front_], .012); KEY = {}
for k, v in K.items():
    if k == 'Basis': KEY[k] = NEW; continue
    d = v - P; mv = np.linalg.norm(d, axis=1) > 1e-4
    if k.startswith('PNBlink'):
        o = NEW.copy(); m = mv & head; tgt = field(v[m]); o[m] = tgt; fr = m & front_; o[fr], c1 = clear(o[fr], .014); KEY[k] = o
    else: KEY[k] = NEW + d
for b in kb: b.data.foreach_set('co', (KEY[b.name] / 100).astype(np.float32).ravel())
me.vertices.foreach_set('co', (NEW / 100).astype(np.float32).ravel()); me.update()

# ---- shading: the new head's own smooth normal where the skin lies on it, the mesh's own beside it, the old one below
Tl = T.reshape(-1); vn = vnormals(mean(NEW)); body = N0.copy(); touched = np.linalg.norm(NEW - P, axis=1)[Tl] > .01; nw = vn[inv][Tl]; sk = np.repeat(SK, 3)
wf = (fade(P) * is_skin)[Tl][:, None]; body = np.where(sk[:, None], unit(N0 * (1 - wf) + nw * wf), body)
rest = touched & ~sk; fa = np.repeat(unit(np.cross(NEW[T[:, 1]] - NEW[T[:, 0]], NEW[T[:, 2]] - NEW[T[:, 0]])) - unit(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])), 3, 0); body[rest] = unit(N0[rest] + fa[rest]); body[np.repeat(np.isin(mi, [slot('Eye'), slot('Mouth')]), 3)] = N0[np.repeat(np.isin(mi, [slot('Eye'), slot('Mouth')]), 3)]
me.normals_split_custom_set(body.astype(np.float32).tolist()); bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=False)
np.savez(os.path.join(WORK, 'rig_uv.npz'), mi=mi, uv=get(me.uv_layers[0].uv, 'vector', 2).reshape(-1, 3, 2), mats=[m.replace('PNM_Bsk_', '') for m in mats])                         # where the pieces lie in the pictures (pnbk_char_head_paint.py)
np.savez(os.path.join(WORK, 'head_wrap.npz'), old=P.astype(np.float32), new=NEW.astype(np.float32), fade=(fade(P) * is_skin * (1 - em[inv]) * (1 - knot[inv])).astype(np.float32), knot=np.concatenate([KR, KC[None], KT[None]]), fit=w_fit[inv].astype(np.float32)); say('moved max %.2f' % np.linalg.norm(NEW - P, axis=1).max(), 'below the neck %.4f' % np.linalg.norm(NEW - P, axis=1)[P[:, 2] < 157].max()); print('PNBK_WRAP_OK')
