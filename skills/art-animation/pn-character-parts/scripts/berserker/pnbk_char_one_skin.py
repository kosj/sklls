"""CHR_003 berserker: one skin on neck, collar, chest, back and belly (down to --low, metres; the belt covers the rest). Runs on the rig after pnbk_char_face_fit.py, before the beard and pnbk_char_stage5_fbx.py. Run it twice.

  blender -b --factory-startup -P pnbk_char_one_skin.py -- --blend W/body_v001/rig_harness_fit.blend --out W/body_v001/rig_harness.blend --mask W/body_v001/tex
  blender -b --factory-startup -P pnbk_char_one_skin.py -- --blend W/body_v001/rig_harness.blend     --out W/body_v001/rig_harness.blend --mask W/body_v001/tex --tuck

The sculpt's head, neck, trunk and the chest that came with the straps are two to five layers of skin lying on each other, the rims torn and up to 2 mm above the layer below: black
dashes beside the jaw, a torn paper edge over the collar bones and between the shoulder blades.
1. Outwards is away from the middle of the body: a third of the outer faces is wound the wrong way round (drawn two-sided), so the winding says nothing.
2. Faces that lie within COVER under another layer at all seven tested places are cut away, and leather of the sculpt under whole skin as well.
3. What still overlaps is laid onto one smooth surface: a curved patch through the outermost skin within REACH of each vertex (moving least squares); covered strips go BELOW it.
4. Points that lie together get the same bone weights and the same face movement, or the pose and the open jaw tear them apart (28 mm in the idle pose).
5. The normals of the region come from the same patch. Faces wound the wrong way keep their normal on their own side. Pores and veins are in the normal map and stay.
What did not work (2026-12-26): joining open edges, turning odd normals, pressing rims, hiding small pieces: each left new marks, because layers under .1 mm apart fight for the surface.
"""
import sys, os, time
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index('--') + 1:]
arg = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d
REACH, SOFT, MOST, BELOW, LOW, t0 = .013, .0055, .0035, .00012, float(arg('--low', '1.10')), time.time(); R = np.random.default_rng(3)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-20); ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
bpy.ops.wm.open_mainfile(filepath=arg('--blend')); ob = bpy.data.objects['PNBK_Body']; me = ob.data; n = len(me.vertices); T = len(me.polygons)
get = lambda c, a, d, t: (lambda x: (c.foreach_get(a, x), x.reshape(-1, d) if d > 1 else x)[1])(np.empty(len(c) * d, t))
K = me.shape_keys.key_blocks; rest = get(K[0].data, 'co', 3, np.float32).astype(float); tri = get(me.loops, 'vertex_index', 1, np.int32).reshape(-1, 3); tm = get(me.polygons, 'material_index', 1, np.int32); uv = get(me.uv_layers[0].data, 'uv', 2, np.float32).reshape(-1, 3, 2)
slot = {m.name.replace('PNM_Bsk_', ''): i for i, m in enumerate(me.materials)}; c = rest[tri].mean(1)
# ---- the region: neck, collar, upper back; bare skin only (red of the mask), not the face
red = np.zeros(T)
for part in ('Head', 'Upper', 'Strap'):
    im = bpy.data.images.load(os.path.join(arg('--mask'), 'PNT_Bsk_%s_M.png' % part)); im.colorspace_settings.name = 'Non-Color'; w_, h_ = im.size; px = np.empty(w_ * h_ * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h_, w_, 4)[..., 0]; k = tm == slot[part]; q = uv[k].mean(1); red[k] = px[np.clip((q[:, 1] * h_).astype(int), 0, h_ - 1), np.clip((q[:, 0] * w_).astype(int), 0, w_ - 1)]
def share(p):
    """how far a place is laid flat: whole on neck and collar, nothing on the face, jaw, scalp and arms"""
    top = np.interp(p[:, 1], [-.09, -.05, -.01, .02, .05, .09], [1.640, 1.660, 1.690, 1.715, 1.735, 1.745]); return (1 - ss(p[:, 2], top - .012, top + .004)) * ss(p[:, 2], LOW, LOW + .025) * (1 - ss(np.abs(p[:, 0]), .205, .23))
area = np.linalg.norm(np.cross(rest[tri[:, 1]] - rest[tri[:, 0]], rest[tri[:, 2]] - rest[tri[:, 0]]), axis=1) / 2; box = (c[:, 2] > LOW - .025) & (c[:, 2] < 1.78) & (np.abs(c[:, 0]) < .255) & np.isin(tm, [slot['Head'], slot['Upper'], slot['Strap']]) & (area > 1e-13)
bare = np.nonzero(box & (red > .5) & ~((c[:, 1] < -.055) & (c[:, 2] > 1.700)))[0]; fn = unit(np.cross(rest[tri[bare][:, 1]] - rest[tri[bare][:, 0]], rest[tri[bare][:, 2]] - rest[tri[bare][:, 0]])); q = c[bare]; axis = np.stack([np.clip(q[:, 0], -.12, .12) * (1 - ss(q[:, 2], 1.47, 1.56)), np.full(len(q), .025), np.minimum(q[:, 2], 1.42 + .30 * ss(q[:, 2], 1.47, 1.60))], 1)
out = np.where((fn * unit(q - axis)).sum(1) < 0, -1., 1.)[:, None]      # much of the outer skin on chest and shoulders is wound the wrong way round (drawn two-sided): outwards is away from the middle of the body
skin = BVHTree.FromPolygons(rest.tolist(), tri[bare].tolist(), all_triangles=True)
# ---- layers that lie under another one (within COVER) are cut away: seven places of a triangle all covered
print('PNBK_ONE bare by height', {int(z): (int(((c[box][:, 2] * 100 // 4 * 4) == z).sum()), int(((c[bare][:, 2] * 100 // 4 * 4) == z).sum())) for z in range(136, 180, 4)})
COVER = .004; uk = np.unique(rest.round(6), axis=0, return_inverse=True)[1].ravel(); no = fn * out; P0 = rest[tri[bare]]; cov = np.zeros(len(bare), bool); cand = np.nonzero(share(c[bare]) > .02)[0]
W7 = np.array([[.9, .05, .05], [.05, .9, .05], [.05, .05, .9], [.48, .48, .04], [.04, .48, .48], [.48, .04, .48], [1 / 3, 1 / 3, 1 / 3]]); key = uk[tri[bare]]
def lid_over(i, q, m):
    o, left = Vector(q + m * 1e-6), COVER
    for _ in range(5):
        h = skin.ray_cast(o, Vector(m), left)
        if h[0] is None: return False
        d = (h[0] - o).length
        if h[2] != i and not cov[h[2]] and abs(no[h[2]] @ m) > .5 and not set(key[h[2]]) & set(key[i]): return True
        left -= d + 2e-6; o = h[0] + Vector(m) * 2e-6
        if left <= 0: return False
    return False
for i in cand: cov[i] = all(lid_over(i, q, no[i]) for q in W7 @ P0[i])      # a face already cut is no cover: two faces that hide each other lost both and left a hole
back_ = 0
for _ in range(6):                                                           # what stays must close every place that is cut
    left_ = np.nonzero(~cov)[0]; stay = BVHTree.FromPolygons(rest.tolist(), tri[bare[left_]].tolist(), all_triangles=True); bad = [i for i in np.nonzero(cov)[0] if any(stay.ray_cast(Vector(q + no[i] * COVER * 1.1), Vector(-no[i]), COVER * 1.1 + 2e-4)[0] is None for q in W7 @ P0[i])]
    if not bad: break
    cov[bad] = False; back_ += len(bad)
print('PNBK_ONE put back', back_, 'open places left', len(bad))
print('PNBK_ONE covered faces', int(cov.sum()), 'of', len(cand), round(time.time() - t0, 1), flush=True)
# leather left from the sculpt (straps, collar) under whole skin: standing, the joints push it through the skin as black triangles
sunk = []; stay = BVHTree.FromPolygons(rest.tolist(), tri[bare[~cov]].tolist(), all_triangles=True)
for j in np.nonzero(box & ~np.isin(np.arange(T), bare) & (share(c) > .02) & (np.abs(c[:, 0]) < .17))[0]:
    q = rest[tri[j]]; m = np.cross(q[1] - q[0], q[2] - q[0]); m /= max(np.linalg.norm(m), 1e-20); cz = c[j]; o_ = cz - np.array([np.clip(cz[0], -.12, .12) * (1 - ss(cz[2], 1.47, 1.56)), .025, min(cz[2], 1.42 + .30 * ss(cz[2], 1.47, 1.60))]); m = m if m @ o_ >= 0 else -m
    if m @ unit(o_) > .3 and all(stay.ray_cast(Vector(p_ + m * 1e-5), Vector(m), .012)[0] is not None for p_ in W7 @ q): sunk.append(int(j))
print('PNBK_ONE leather under the skin', len(sunk)); gone_ = np.concatenate([bare[cov], np.array(sunk, int)])
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[int(j)] for j in gone_], context='FACES'); bm.to_mesh(me); bm.free(); me.update(); n = len(me.vertices); T = len(me.polygons); K = me.shape_keys.key_blocks
keep = np.ones(len(tri), bool); keep[gone_] = False; rest = get(K[0].data, 'co', 3, np.float32).astype(float); tri = get(me.loops, 'vertex_index', 1, np.int32).reshape(-1, 3); newi = np.cumsum(keep) - 1; bare = newi[bare[~cov]]; fn, out = fn[~cov], out[~cov]; area = area[keep]; c = c[keep]
assert np.allclose(rest[tri].mean(1), c, atol=1e-5); skin = BVHTree.FromPolygons(rest.tolist(), tri[bare].tolist(), all_triangles=True)
# ---- even points over it, with a smooth normal; the outermost ones carry the new surface
N = int(area[bare].sum() / 1.6e-6); f = R.choice(len(bare), N, p=area[bare] / area[bare].sum()); a, b = R.random(N), R.random(N); s = a + b > 1; a[s], b[s] = 1 - a[s], 1 - b[s]; P0 = rest[tri[bare][f]]; p = P0[:, 0] + a[:, None] * (P0[:, 1] - P0[:, 0]) + b[:, None] * (P0[:, 2] - P0[:, 0]); pn = (fn * out)[f]
def smooth_normals(at, p, pn, r):
    """mean normal of the points within r (grid sums, 27 cells)"""
    g = np.floor(p / r).astype(np.int64); o = g.min(0) - 2; g -= o; dim = g.max(0) + 3; key = lambda q: q[:, 0] * dim[1] * dim[2] + q[:, 1] * dim[2] + q[:, 2]; S = np.zeros((int(np.prod(dim)), 3)); np.add.at(S, key(g), pn); h = np.floor(at / r).astype(np.int64) - o; out = np.zeros_like(at)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k in (-1, 0, 1): q = np.clip(h + [i, j, k], 0, dim - 1); out += S[key(q)]
    return unit(out)
sn = smooth_normals(p, p, pn, .006); ok = (sn * pn).sum(1) > .3; p, sn = p[ok], sn[ok]
def covered(p, nrm, lift=5e-5, far=.006): return np.array([skin.ray_cast(Vector(q + m * lift), Vector(m), far)[0] is not None for q, m in zip(p, nrm)])
top = ~covered(p, sn); p, sn = p[top], sn[top]; kd = KDTree(len(p)); [kd.insert(Vector(q), i) for i, q in enumerate(p)]; kd.balance(); print('PNBK_ONE points', N, 'outermost', len(p), round(time.time() - t0, 1), flush=True)
# ---- every vertex of the region onto the patch through the points around it
v = np.unique(tri[bare]); w = share(rest[v]); v, w = v[w > .002], w[w > .002]; u, back = np.unique(rest[v].round(7), axis=0, return_inverse=True); back = back.ravel(); un = smooth_normals(u, p, sn, .006); lid = covered(u, un, 1.2e-4); move, nor, count = np.zeros_like(u), un.copy(), 0; calm = np.zeros(len(u))      # calm: 0 in a fold (armpit), where no single surface fits
for i in range(len(u)):
    near = kd.find_range(Vector(u[i]), REACH); m = un[i]
    if len(near) < 14: continue
    j = np.array([k for _, k, _ in near]); calm[i] = ss(np.linalg.norm(sn[j].mean(0)), .78, .93); j = j[(sn[j] @ m) > .5]
    if len(j) < 14: continue
    e1 = unit(np.cross(m, [0, 0, 1.] if abs(m[2]) < .9 else [1., 0, 0])); e2 = np.cross(m, e1); d = p[j] - u[i]; x, y, h = d @ e1, d @ e2, d @ m; k = np.abs(h) < .005; x, y, h, j = x[k], y[k], h[k], j[k]
    if len(j) < 14: continue
    g = np.exp(-(x * x + y * y) / (2 * SOFT ** 2)); A = np.stack([np.ones_like(x), x / SOFT, y / SOFT, (x / SOFT) ** 2, x * y / SOFT ** 2, (y / SOFT) ** 2], 1); Aw = A * g[:, None]; q = np.linalg.solve(Aw.T @ A + np.diag([0, 1e-3, 1e-3, .5, .5, .5]) * g.sum() * .02, Aw.T @ h)
    move[i] = m * np.clip(q[0] - (BELOW if lid[i] else 0), -MOST, MOST); nor[i] = unit(m - (q[1] * e1 + q[2] * e2) / SOFT); count += 1
w = w * calm[back]; D = {k.name: get(k.data, 'co', 3, np.float32).astype(float) - rest for k in list(K)[1:]}; cn = get(me.corner_normals, 'vector', 3, np.float32).astype(float); new = rest.copy(); new[v] += move[back] * w[:, None]; L = np.linalg.norm(move, axis=1) * 1e3
# ---- places that lie together move together: same weights and same face movement for one place (up to 28 mm apart in the idle pose before: points that hung on other bones pulled black triangles out)
near_box = np.nonzero((rest[:, 2] > LOW - .035) & (rest[:, 2] < 1.76) & (np.abs(rest[:, 0]) < .26))[0]; mat_of = np.zeros(n, bool); mat_of[tri[np.isin(get(me.polygons, 'material_index', 1, np.int32), [slot[x] for x in ('Head', 'Upper', 'Strap', 'Lion') if x in slot])].ravel()] = True; near_box = near_box[mat_of[near_box]]
G = len(ob.vertex_groups); slotv = np.full(n, -1); slotv[near_box] = np.arange(len(near_box)); WG = np.zeros((len(near_box), G), np.float32); INF = 0
for a, k in enumerate(near_box):
    for g in me.vertices[int(k)].groups: WG[a, g.group] = g.weight
INF = int((WG > 0).sum(1).max()); WG /= np.maximum(WG.sum(1, keepdims=True), 1e-9); W0 = WG.copy(); names_ = list(D); DG = np.concatenate([D[k][near_box] for k in names_], 1) if names_ else np.zeros((len(near_box), 0)); DG0 = DG.copy()
sv = slotv[v]; good = sv >= 0; first = np.zeros(len(u), int); first[back] = np.arange(len(v)); kd = KDTree(len(v)); [kd.insert(Vector(rest[k]), i) for i, k in enumerate(v)]; kd.balance(); sh = share(rest[v]); NW = np.zeros((len(u), G), np.float32); ND = np.zeros((len(u), DG.shape[1])); done = np.zeros(len(u), bool)
for i in range(len(u)):
    near = kd.find_range(Vector(u[i]), .008); j = np.array([k for _, k, _ in near]); r = np.array([d for _, _, d in near]); k = good[j] & ((un[back[j]] @ un[i]) > .3); j, r = j[k], r[k]
    if len(j) < 4: continue
    X = W0[sv[j]]; g = np.exp(-(r / .0032) ** 2); q = g
    for _ in range(3): M_ = q @ X / q.sum(); q = g * np.exp(-(np.abs(X - M_).sum(1) / .35) ** 2) + g * 1e-4      # a point on other bones than its neighbours has no say
    NW[i] = M_; ND[i] = q @ DG0[sv[j]] / q.sum(); done[i] = True
k = good & done[back]; WG[sv[k]] = W0[sv[k]] * (1 - sh[k, None]) + NW[back[k]] * sh[k, None]; DG[sv[k]] = DG0[sv[k]] * (1 - sh[k, None]) + ND[back[k]] * sh[k, None]
# the chest straps ride on the skin beside them (they slid 1.5 cm up in the idle pose and showed the torn end of the skin under them); the medallion stays stiff
strap = np.setdiff1d(np.unique(tri[(tm[keep] == slot['Strap']) & (red[keep] <= .5)]), v); strap = strap[slotv[strap] >= 0]; q = rest[strap]; f = ss(np.hypot(q[:, 0], q[:, 2] - 1.415), .085, .115) * (1 - ss(q[:, 2], 1.40, 1.44)); strap, f = strap[f > 0], f[f > 0]; sup = np.nonzero(good)[0]; kd = KDTree(len(sup)); [kd.insert(Vector(rest[v[i]]), a) for a, i in enumerate(sup)]; kd.balance()
pl, bk = np.unique(rest[strap].round(4), axis=0, return_inverse=True); bk = bk.ravel(); RW = np.zeros((len(pl), G), np.float32)
for a, q in enumerate(pl):
    near = kd.find_n(Vector(q), 260); r = np.array([d for _, _, d in near]); g = np.exp(-((r - r[0]) / .010) ** 2); RW[a] = g @ WG[sv[sup[[i for _, i, _ in near]]]] / g.sum()
WG[slotv[strap]] = WG[slotv[strap]] * (1 - f[:, None]) + RW[bk] * f[:, None]; print('PNBK_ONE strap points tied to the skin', len(strap), flush=True)
kd = KDTree(len(near_box)); [kd.insert(Vector(rest[k]), i) for i, k in enumerate(near_box)]; kd.balance(); hem = 0; X0 = WG.copy()                # and every other place where parts touch (strap on skin): what most points around it do
for a, k in enumerate(near_box):
    j = np.array([q for _, q, _ in kd.find_range(Vector(rest[k]), .0004)])
    if len(j) < 2 or np.abs(X0[j] - X0[a]).sum(1).max() < .03: continue
    j = np.array([q for _, q, _ in kd.find_range(Vector(rest[k].round(4)), .012)]); X = X0[j]; g = np.exp(-(np.linalg.norm(rest[near_box[j]] - rest[k].round(4), axis=1) / .005) ** 2); M_ = np.median(X, axis=0)
    for _ in range(3): q = g * np.exp(-(np.abs(X - M_).sum(1) / .35) ** 2) + 1e-9; M_ = q @ X / q.sum()
    WG[a] = M_; hem += 1
keep8 = np.argsort(-WG, axis=1)[:, :8]; Y = np.zeros_like(WG); np.put_along_axis(Y, keep8, np.take_along_axis(WG, keep8, 1), 1); Y[Y < .004] = 0; Y /= np.maximum(Y.sum(1, keepdims=True), 1e-9); changed = np.abs(Y - W0).sum(1) > .002
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); dl = bm.verts.layers.deform.active
for a in np.nonzero(changed)[0]:
    dv = bm.verts[int(near_box[a])][dl]; dv.clear()
    for g in np.nonzero(Y[a])[0]: dv[int(g)] = float(Y[a, g])
bm.to_mesh(me); bm.free(); K = me.shape_keys.key_blocks; assert len(me.vertices) == n
for i, k in enumerate(names_): D[k][near_box] = DG[:, 3 * i:3 * i + 3]
print('PNBK_ONE weights', dict(points=len(near_box), changed=int(changed.sum()), by_much=int((np.abs(Y - W0).sum(1) > .6).sum()), touching_places=hem, most_bones=INF, seconds=round(time.time() - t0, 1)), flush=True)
me.vertices.foreach_set('co', new.astype(np.float32).ravel()); K[0].data.foreach_set('co', new.astype(np.float32).ravel())
for k in list(K)[1:]: k.data.foreach_set('co', (new + D[k.name]).astype(np.float32).ravel())
at = np.full(n, -1); at[v] = np.arange(len(v)); loops = tri[bare].ravel(); li = (bare[:, None] * 3 + np.arange(3)).ravel(); k = at[loops] >= 0; q = at[loops[k]]; side = np.where((np.repeat(fn, 3, axis=0)[k] * nor[back[q]]).sum(1) < 0, -1., 1.)[:, None]      # some faces lie there twice, once turned over: those keep looking inwards
cn[li[k]] = unit(cn[li[k]] * (1 - w[q])[:, None] + nor[back[q]] * side * w[q][:, None]); me.update(); me.normals_split_custom_set(cn.tolist()); me.update()
print('PNBK_ONE', dict(inward_faces=int((out < 0).sum()), turned_over=int((side < 0).sum() // 3), at_limit=int((L > MOST * 1e3 - .01).sum()), vertices=len(v), fitted=count, covered=int(lid.sum()), move_mm=np.percentile(L, [50, 90, 99]).round(2).tolist(), seconds=round(time.time() - t0, 1)), flush=True)
if '--tuck' in argv:      # last pass: the torn rim of the skin beside the chest straps runs 11 mm further under them
    get(me.vertices, 'co', 3, np.float32); X = new; uk = np.unique(X.round(5), axis=0, return_inverse=True)[1].ravel(); F = tri[bare]; e = np.concatenate([F[:, [0, 1, 2]], F[:, [1, 2, 0]], F[:, [2, 0, 1]]]); key = np.sort(uk[e[:, :2]], axis=1); _, bk, ct = np.unique(key, axis=0, return_inverse=True, return_counts=True); e = e[(ct[bk.ravel()] == 1) & (key[:, 0] != key[:, 1])]
    st = np.setdiff1d(np.unique(tri[(tm[keep] == slot['Strap']) & (red[keep] <= .5)]), v); st = st[(X[st, 2] < 1.43) & (X[st, 2] > LOW)]; kd = KDTree(len(st)); [kd.insert(Vector(X[k]), a) for a, k in enumerate(st)]; kd.balance(); mid = X[e[:, :2]].mean(1); e = e[[kd.find(Vector(q))[2] < .009 for q in mid]]
    d = unit(X[e[:, 1]] - X[e[:, 0]]); t = X[e[:, 0]] - X[e[:, 2]]; t = unit(t - (t * d).sum(1)[:, None] * d); lid_ = BVHTree.FromPolygons(X.tolist(), tri[(tm[keep] == slot['Strap']) & (red[keep] <= .5)].tolist(), all_triangles=True); ax = lambda q: unit(np.array(q) - np.array([np.clip(q[0], -.12, .12), .025, min(q[2], 1.42)]))
    k = np.array([all(lid_.ray_cast(Vector(X[p_] + g_ * h_ - ax(X[p_]) * .0022), Vector(ax(X[p_])), .03)[0] is not None for p_ in (a, b) for h_ in (.006, .011, .013)) for (a, b, _), g_ in zip(e, t)]); e, d, t = e[k], d[k], t[k]; L_ = np.linalg.norm(X[e[:, 1]] - X[e[:, 0]], axis=1)[:, None]; off = {}
    for (a, b, _), q in zip(e, t * L_): off[uk[a]] = off.get(uk[a], 0) + q; off[uk[b]] = off.get(uk[b], 0) + q
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); ed = [bm.edges.get((bm.verts[int(a)], bm.verts[int(b)])) for a, b, _ in e]; r = bmesh.ops.extrude_edge_only(bm, edges=[x for x in ed if x]); nv = [x for x in r['geom'] if isinstance(x, bmesh.types.BMVert)]; nf = [x for x in r['geom'] if isinstance(x, bmesh.types.BMFace)]
    kd = KDTree(len(X)); [kd.insert(Vector(q), i) for i, q in enumerate(X)]; kd.balance(); L4 = [bm.verts.layers.shape[k] for k in bm.verts.layers.shape.keys()]
    for x in nv:
        q = np.array(x.co); m = Vector(unit(off[uk[kd.find(x.co)[1]]]) * .011 - ax(q) * .0022); x.co += m
        for l in L4: x[l] = x[l] + m
    bmesh.ops.triangulate(bm, faces=nf); bm.to_mesh(me); bm.free(); me.update(); K = me.shape_keys.key_blocks; t2 = get(me.loops, 'vertex_index', 1, np.int32); z = get(me.vertices, 'co', 3, np.float32).astype(float); assert (t2[:len(cn)] == tri.ravel()).all(); add = np.array([ax(q) for q in z[t2[len(cn):]]]); f2 = t2[len(cn):].reshape(-1, 3); g = np.cross(z[f2[:, 1]] - z[f2[:, 0]], z[f2[:, 2]] - z[f2[:, 0]]); add *= np.repeat(np.where((g * add.reshape(-1, 3, 3).mean(1)).sum(1) < 0, -1, 1), 3)[:, None]
    me.normals_split_custom_set(np.concatenate([cn, add]).tolist()); me.update(); print('PNBK_ONE tucked under the straps: rim edges', len(e), 'new faces', len(f2), 'without weight', sum(len(x.groups) == 0 for x in me.vertices))
bpy.ops.wm.save_as_mainfile(filepath=arg('--out'), compress=False); print('PNBK_ONE_OK', arg('--out'))
