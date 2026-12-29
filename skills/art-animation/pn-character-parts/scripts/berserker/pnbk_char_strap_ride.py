"""CHR_003 berserker: the four chest straps, the sun disc and the lion medal follow the body as pieces of leather and metal (2026-12-26).

  blender -b --factory-startup -P pnbk_char_strap_ride.py -- --blend W/body_v001/rig_harness_beforestrap.blend --out W/body_v001/rig_harness.blend
          --mask W/body_v001/tex/PNT_Bsk_Upper_M.png [--dump weights.npz]

In the rest pose the harness is clean. With the arms down or thrown back, neighbouring points of a strap followed different bones (chest, collar bone, upper arm): the straps folded, rode
up over the disc, and the skin under them came through as a torn edge (capture-neck89: standing beside the medal, and all four straps in the roar before SunFall). Here every place along
a strap gets ONE set of weights, the same across its width: the skin round it within WIDE, evened out over ALONG. Under the disc and under the medal a strap is as stiff as they are;
rivets and the small lion follow the place they sit on; the skin under the harness goes with it and fades back to its own weights beside it. The few points of
skin that stood out through a strap are laid under it; everything else stays where it is. Run once, after pnbk_char_one_skin.py / pnbk_char_crack_fan.py, before pnbk_char_stage5_fbx.py."""
import sys, numpy as np
WIDE, ALONG = 3.0, 5.0                                                 # cm
DISC_R = 7.4                                                            # the disc of the chest: all four straps start under its middle
ATLAS, ROW, PXCM = 4096, 568, 88.                                      # as in pnbk_char_harness.py: strap 'LU' is the first row, u runs along it
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (np.asarray(b, float) - a), 0, 1))


def pieces(T, n):
    """number of the connected piece of every point that T uses (-1: not used)"""
    v = np.unique(T); ix = np.full(n, -1); ix[v] = np.arange(len(v)); t = ix[T]; par = np.arange(len(v))
    while True:
        new = par.copy(); np.minimum.at(new, t.ravel(), np.repeat(par[t].min(1), 3)); new = new[new]
        if (new == par).all(): break
        par = new
    out = np.full(n, -1); out[v] = par; return out


def ride(P, T, mi, U, names, W0, groups, belt):
    """P: points in cm, W0: weights (points, bones), belt: points of the belt (keep their weights, the skin near them too: they were pulled up at the side).
    Returns the new weights, which points changed and the points of the skin that stood out through a strap, laid under it."""
    names = [str(x).split('.')[0] for x in names]; no = lambda k: names.index('PNM_Bsk_' + k); W = W0.astype(float).copy(); f = mi == no('Strap'); pc = pieces(T[f], len(P)); size = np.bincount(pc[pc >= 0]); uv = np.full((len(P), 2), np.nan); uv[T[f].ravel()] = U[f].reshape(-1, 2)
    big = [c for c in np.unique(pc[pc >= 0]) if size[c] > 300]; x, y = uv[:, 0] * ATLAS, (1 - uv[:, 1]) * ATLAS; chest = int(size.argmax()); of = {}
    for c in big:
        q = np.nonzero(pc == c)[0]
        if c != chest: of[c] = 'medal' if size[c] < 1200 else 'disc' if np.median(x[q]) > 2840 else int(np.median(y[q]) // ROW)
    where = {v: np.nonzero(pc == c)[0] for c, v in of.items()}; assert set(where) == {'disc', 'medal', 0, 1, 2, 3} and len(of) == 6, of
    leather = np.concatenate([where[r] for r in range(4)]); near_skin = np.setdiff1d(np.unique(np.concatenate([T[np.isin(mi, [no('Upper'), no('Head')])].ravel(), np.nonzero(pc == chest)[0]])), leather); lo, hi = P[leather].min(0) - 12, P[leather].max(0) + 12; skin = near_skin[((P[near_skin] > lo) & (P[near_skin] < hi)).all(1)]
    def around(c, wide): d = np.linalg.norm(P[skin] - c, axis=1); m = d < 3 * wide; g = np.exp(-(d[m] / wide) ** 2); return g @ W0[skin[m]] / g.sum()
    D = W0[where['disc']].mean(0); D /= D.sum(); W[where['disc']] = D; dc = (P[where['medal']].min(0) + P[where['medal']].max(0)) / 2; rad = np.linalg.norm(P[where['medal']] - dc, axis=1).max(); rep = {}
    for r in range(4):
        q = where[r]; s = x[q] / PXCM; bins = np.arange(0, s.max() + .5, .5); has = np.array([(np.abs(s - b) < .6).any() for b in bins]); mid = np.array([P[q[np.abs(s - b) < .6]].mean(0) for b in bins[has]]); cen = np.stack([np.interp(bins, bins[has], mid[:, i]) for i in range(3)], 1)
        R = np.array([around(c, WIDE) for c in cen]); G = np.exp(-((bins[:, None] - bins[None]) / ALONG) ** 2); R = G @ R / G.sum(1, keepdims=True); h = (1 - ss(bins, DISC_R - 1, DISC_R + 5.5))[:, None]; R = R * (1 - h) + D * h
        if r == 0:                                                     # the medal sits on the strap over his left shoulder
            sm = s[np.linalg.norm(P[q] - dc, axis=1).argmin()]; M = R[int(round(sm / .5))].copy(); h = ((1 - ss(np.abs(bins - sm), rad - 1, rad + 5.5)) * ss(bins, DISC_R - 1.5, DISC_R + 1))[:, None]; R = R * (1 - h) + M * h
        i = np.minimum((s / .5).astype(int), len(bins) - 2); t = (s / .5 - i)[:, None]; W[q] = R[i] * (1 - t) + R[i + 1] * t; rep[r] = round(float(s.max()), 1)
    lion = np.unique(T[mi == no('Lion')]); lion = lion[np.linalg.norm(P[lion] - dc, axis=1) < rad + 2]; W[where['medal']] = M; W[lion] = M; hard = np.concatenate([leather, where['disc']]); H, C = W[hard], P[hard]; nr = ns = 0
    for c in np.unique(pc[pc >= 0]):                                   # rivets: small pieces on a strap
        if size[c] <= 300: q = np.nonzero(pc == c)[0]; W[q] = H[np.linalg.norm(C - P[q].mean(0), axis=1).argmin()]; nr += 1
    q = skin[((P[skin] > C.min(0) - 4) & (P[skin] < C.max(0) + 4)).all(1)]; q = q[~np.isin(q, np.concatenate([where['medal'], where['disc'], lion]))]
    mid0 = P[where['disc']].mean(0); arm = [i for i, g in enumerate(groups) if g.startswith(('upperarm', 'lowerarm'))]      # round the disc the skin between the straps fades out over 7 cm: over 3 cm it folded; the arms keep their own weights
    PB = P[belt[::3]]; q = q[~np.isin(q, belt)]
    for i in range(0, len(q), 800):                                    # skin under and beside the harness: wide, but narrow above the strap on the shoulder, where thin layers of skin would part
        k = q[i:i + 800]; d = np.sqrt(((P[k][:, None] - C[None]) ** 2).sum(2)); j = d.argmin(1); m = d.min(1); go = m < 7.; k, d, j, m = k[go], d[go], j[go], m[go]
        if not len(k): continue
        top = (hard[j] == where[0][np.minimum(np.searchsorted(where[0], hard[j]), len(where[0]) - 1)]) & (C[j, 2] > 158) & (P[k, 2] > C[j, 2] - .5 * m); far = 3.2 + 3.8 * (1 - ss(np.linalg.norm(P[k] - mid0, axis=1), 11., 18.)); a = (np.where(top, 1 - ss(m, .6, 2.4), 1 - ss(m, 1.2, far)) * (1 - ss(W0[k][:, arm].sum(1), .25, .6)) * ss(np.sqrt(((P[k][:, None] - PB[None]) ** 2).sum(2).min(1)), .4, 2.5))[:, None]; g = np.exp(-((d - m[:, None]) / .8) ** 2); W[k] = W0[k] * (1 - a) + (g @ H / g.sum(1, keepdims=True)) * a; ns += int((a > .01).sum())
    order = np.argsort(-W, 1)[:, :8]; Y = np.zeros_like(W); np.put_along_axis(Y, order, np.take_along_axis(W, order, 1), 1); Y[Y < .004] = 0; Y /= np.maximum(Y.sum(1, keepdims=True), 1e-9); ch = np.abs(W - W0).sum(1) > .002; Y[~ch] = W0[~ch]
    print('PNBK_RIDE', dict(strap_cm=rep, medal_at=round(float(sm), 1), rivets=nr, small_lion=len(lion), skin=ns, changed=int(ch.sum())), flush=True)
    # skin that stands out through the flat part of a strap goes 3 mm under its face
    N = np.zeros_like(P); fn = np.cross(P[T[f][:, 1]] - P[T[f][:, 0]], P[T[f][:, 2]] - P[T[f][:, 0]]); [np.add.at(N, T[f][:, i], fn) for i in range(3)]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    flat = leather[np.abs((y[leather] % ROW) - ROW / 2) < .36 * ROW]; new = P.copy(); q = skin[~np.isin(skin, np.concatenate([where['medal'], where['disc'], lion]))]; out = 0
    for i in range(0, len(q), 1500):
        k = q[i:i + 1500]; d = np.sqrt(((P[k][:, None] - P[flat][None]) ** 2).sum(2)); j = flat[d.argmin(1)]; h = ((P[k] - P[j]) * N[j]).sum(1); side = np.sqrt(np.maximum(d.min(1) ** 2 - h ** 2, 0)); go = (side < .5) & (h > -.2) & (h < 1.5); new[k[go]] = P[k[go]] - N[j[go]] * (h[go] + .3)[:, None]; out += int(go.sum())
    print('PNBK_RIDE skin points laid under a strap', out, flush=True); return Y, ch, new


if __name__ == '__main__':
    import bpy, bmesh
    argv = sys.argv[sys.argv.index('--') + 1:]; arg = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d; bpy.ops.wm.open_mainfile(filepath=arg('--blend')); ob = bpy.data.objects['PNBK_Body']; me = ob.data; n = len(me.vertices)
    get = lambda c, k, d, t=np.float32: (lambda a: (c.foreach_get(k, a), a.reshape(-1, d) if d > 1 else a)[1])(np.empty(len(c) * d, t)); P = get(me.shape_keys.key_blocks[0].data, 'co', 3).astype(float) * 100; T = get(me.loops, 'vertex_index', 1, np.int32).reshape(-1, 3); mi = get(me.polygons, 'material_index', 1, np.int32); U = get(me.uv_layers[0].data, 'uv', 2).reshape(-1, 3, 2)
    box = np.nonzero((P[:, 2] > 112) & (P[:, 2] < 184) & (np.abs(P[:, 0]) < 40))[0]; W0 = np.zeros((n, len(ob.vertex_groups)), np.float32)
    for k in box:
        for g in me.vertices[int(k)].groups: W0[k, g.group] = g.weight
    N0 = get(me.corner_normals, 'vector', 3).copy(); nm = [m.name.split('.')[0] for m in me.materials]
    im = bpy.data.images.load(arg('--mask')); im.colorspace_settings.name = 'Non-Color'; w = im.size[0]; A = np.empty(w * w * 4, np.float32); im.pixels.foreach_get(A); A = A.reshape(w, w, 4)[:, :, 0]; c = np.clip((U.mean(1) * w).astype(int), 0, w - 1); belt = np.unique(T[(mi == nm.index('PNM_Bsk_Upper')) & (A[c[:, 1], c[:, 0]] < .5) & (P[T].mean(1)[:, 2] < 128)])
    W, ch, new = ride(P, T, mi, U, nm, W0, [g.name for g in ob.vertex_groups], belt); ch = np.nonzero(ch)[0]; assert np.isin(ch, box).all()
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); dl = bm.verts.layers.deform.active
    for k in ch:
        dv = bm.verts[int(k)][dl]; dv.clear()
        for g in np.nonzero(W[k])[0]: dv[int(g)] = float(W[k, g])
    bm.to_mesh(me); bm.free(); me.update(); assert len(me.vertices) == n and np.abs(get(me.shape_keys.key_blocks[0].data, 'co', 3) * 100 - P).max() < 1e-3; shift = ((new - P) / 100).astype(np.float32)
    for kb in me.shape_keys.key_blocks: kb.data.foreach_set('co', (get(kb.data, 'co', 3) + shift).ravel())
    me.vertices.foreach_set('co', (get(me.vertices, 'co', 3) + shift).ravel()); me.update()
    if np.abs(get(me.corner_normals, 'vector', 3) - N0).max() > .002: me.normals_split_custom_set(N0.tolist()); me.update()
    print('PNBK_RIDE normals off', round(float(np.abs(get(me.corner_normals, 'vector', 3) - N0).max()), 4)); bpy.ops.wm.save_as_mainfile(filepath=arg('--out'), compress=True)
    if '--dump' in argv: np.savez(arg('--dump'), k=box, W=W[box], W0=W0[box], groups=[g.name for g in ob.vertex_groups], P=new)
    print('PNBK_RIDE_OK', len(ch))
