# Wolf game mesh, step 2: seams along hidden lines, two materials (0 body 4K, 1 head 2K), least-stretch unwrap, packing, numbers.
#   blender --factory-startup -b -P PNWolfUnwrapV001.py -- <reduced.npz> <PNWolf_SculptV002.blend> <out.blend>
import bpy, sys, time, json, heapq, numpy as np
from pathlib import Path
a = sys.argv[sys.argv.index('--') + 1:]; src, sculpt, out = (Path(x).resolve() for x in a[:3]); T0 = time.time()
with bpy.data.libraries.load(str(sculpt)) as (f, t): t.objects = ['PNWolf_SculptV002']
so = bpy.data.objects['PNWolf_SculptV002']; EYE = np.array(so['eye']); R_EYE = so['eye_radius']; MO = {k: np.array(v) for k, v in json.loads(so['mouth']).items()}; keep = {k: so[k] for k in ('eye', 'eye_radius', 'lid', 'eye_dir', 'mouth')}
keep = {k: (v if isinstance(v, (str, float)) else [float(x) for x in v]) for k, v in keep.items()}
for x in list(bpy.data.objects): bpy.data.objects.remove(x)
for x in list(bpy.data.meshes): bpy.data.meshes.remove(x)
z = np.load(src); P, F = z['P'], z['F']; C = P[F].mean(1); N = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); A = np.linalg.norm(N, axis=1) / 2; N /= np.maximum(2 * A, 1e-15)[:, None]
he = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); hf = np.tile(np.arange(len(F)), 3); key = np.minimum(he[:, 0], he[:, 1]) * len(P) + np.maximum(he[:, 0], he[:, 1]); od = np.argsort(key, kind='stable'); ks = key[od]; pr = np.nonzero(ks[1:] == ks[:-1])[0]
EV = he[od[pr]]; EF = np.stack([hf[od[pr]], hf[od[pr + 1]]], 1)                               # inner edges: vertices, the two faces
adj = [[] for _ in P]; el = np.linalg.norm(P[EV[:, 0]] - P[EV[:, 1]], axis=1)
for (p, q), l in zip(EV.tolist(), el.tolist()): adj[p].append((q, l)); adj[q].append((p, l))
def walk(seeds, lim):                                                                         # distance along the skin
    d = np.full(len(P), 9.); h = [(0., int(s)) for s in seeds]; d[seeds] = 0
    while h:
        x, i = heapq.heappop(h)
        if x > d[i] or x > lim: continue
        for j, l in adj[i]:
            if x + l < d[j]: d[j] = x + l; heapq.heappush(h, (x + l, j))
    return d
TORSO, TAIL, FL, FR, HL, HR, SOLE, HEAD, EARL, EARR, POCKET, SOCKET = range(12); NAME = 'torso tail legFL legFR legHL legHR sole head earL earR mouth socket'.split()
lab = np.zeros(len(F), int); D = {}
g = (C[:, 1] - .12) * .9 + (.68 - C[:, 2]) * .43; lab[(g < .075) & (C[:, 2] > .42) & (C[:, 1] < .30)] = HEAD
tip = lambda k, v: [int(np.argmax(np.where(k, v, -9)))]; low = P[:, 2] < .03; yb = P[:, 1] < .6
def foot(k):                                                                                  # the two feet of a pair are separate low patches
    ids = set(np.nonzero(low & k)[0].tolist()); parts = []
    while ids:
        q, c = [ids.pop()], []
        while q:
            i = q.pop(); c.append(i)
            for j, _ in adj[i]:
                if j in ids: ids.remove(j); q.append(j)
        parts.append(c)
    parts = sorted(parts, key=len)[-2:]; return sorted(parts, key=lambda c: -P[c, 0].mean())
(fl, fr), (hl, hr) = foot(yb), foot(~yb)
for k, seeds, lim in ((TAIL, tip(P[:, 2] > .1, P[:, 1]), .385), (FL, fl, .365), (FR, fr, .355), (HL, hl, .415), (HR, hr, .395), (EARL, tip(P[:, 0] > 0, P[:, 2]), .088), (EARR, tip(P[:, 0] < 0, P[:, 2]), .088)): D[k] = walk(seeds, lim + .06); lab[D[k][F].mean(1) < lim] = k
for f_ in (fl, fr, hl, hr): k = D[{id(fl): FL, id(fr): FR, id(hl): HL, id(hr): HR}[id(f_)]][F].mean(1) < .1; lab[k & (C[:, 2] < P[f_, 2].min() + .0105)] = SOLE      # each sole is cut off flat, 1.2 cm above the ground
y = C[:, 1]; w = np.where(C[:, 2] > np.interp(y, MO['y'], MO['mid']), np.interp(y, MO['y'], MO['wu']), np.interp(y, MO['y'], MO['wl'])) + .0010; mz = np.interp(y, MO['y'], MO['mid']); h = np.where(C[:, 2] > mz, np.interp(y, MO['y'], MO['roof']) - mz, mz - np.interp(y, MO['y'], MO['floor'])) + .0010
lab[((np.abs(C[:, 0]) / w) ** (2 / .72) + (np.abs(C[:, 2] - mz) / h) ** (2 / .72) < 1) & (y > -.048) & (y < .0475)] = POCKET
for s in (1, -1): lab[np.linalg.norm(C - EYE * [s, 1, 1], axis=1) < R_EYE + .0010] = SOCKET
for _ in range(5):                                                                            # smooth borders, remove single-triangle teeth
    cnt = np.zeros((len(F), 12), int); np.add.at(cnt, (EF[:, 0], lab[EF[:, 1]]), 1); np.add.at(cnt, (EF[:, 1], lab[EF[:, 0]]), 1); lab = np.where(cnt.max(1) >= 2, cnt.argmax(1), lab)
def comps(cut):                                                                               # connected pieces of faces, not crossing cut edges
    l = np.arange(len(F)); e = EF[~cut]
    while True:
        w = l.copy(); np.minimum.at(w, e[:, 0], l[e[:, 1]]); np.minimum.at(w, e[:, 1], l[e[:, 0]]); w = w[w]
        if (w == l).all(): return l
        l = w
for _ in range(3):                                                                            # crumbs join the neighbour they touch most
    cp = comps(lab[EF[:, 0]] != lab[EF[:, 1]]); u, n = np.unique(cp, return_counts=True); sz = dict(zip(u.tolist(), n.tolist())); tiny = [c for c in u[n < 60]]
    for c in tiny: k = cp == c; e = k[EF[:, 0]] != k[EF[:, 1]]; o_ = np.where(k[EF[e, 0]], EF[e, 1], EF[e, 0]); lab[k] = np.bincount(lab[o_], minlength=12).argmax() if len(o_) else lab[k]
cp = comps(lab[EF[:, 0]] != lab[EF[:, 1]])
for c, n in zip(*np.unique(cp[lab == SOLE], return_counts=True)):                             # toe pads too small for an island of their own stay on the leg
    if n < 60: k = cp == c; e = k[EF[:, 0]] != k[EF[:, 1]]; o_ = np.where(k[EF[e, 0]], EF[e, 1], EF[e, 0]); lab[k] = np.bincount(lab[o_], minlength=12).argmax()
# slits inside the regions: cheapest walk along mesh edges from one border to the other, pulled to the side nobody sees
S = lab[EF[:, 0]] != lab[EF[:, 1]]; EI = {(min(p, q), max(p, q)): i for i, (p, q) in enumerate(EV.tolist())}
def border(k1, k2): e = EV[((lab[EF[:, 0]] == k1) & (lab[EF[:, 1]] == k2)) | ((lab[EF[:, 0]] == k2) & (lab[EF[:, 1]] == k1))]; return np.unique(e)
def slit(k, start, goal, cost):                                                               # cost: per vertex, 0 on the wished line
    ok = np.zeros(len(P), bool); ok[F[lab == k].ravel()] = True; goal = set(int(i) for i in goal); d = {int(i): cost[i] * .05 for i in start}; h = [(v, i) for i, v in d.items()]; heapq.heapify(h); prev = {}
    while h:
        x, i = heapq.heappop(h)
        if x > d[i]: continue
        if i in goal: break
        for j, l in adj[i]:
            if ok[j]:
                v = x + l * (1 + cost[j]) + (cost[j] * .05 if j in goal else 0)
                if v < d.get(j, 1e9): d[j] = v; prev[j] = i; heapq.heappush(h, (v, j))
    n = 0
    while i in prev: j = prev[i]; S[EI[(min(i, j), max(i, j))]] = True; i = j; n += 1
    print('  slit', NAME[k], n, 'edges')
X, Y, Z = P.T; ventral = np.maximum(Z - np.interp(Y, [.12, .25, .4, .9, .97], [.60, .56, .50, .47, .47]), 0)
slit(TORSO, border(TORSO, HEAD), border(TORSO, TAIL), np.abs(X) * 60 + ventral * 200)
slit(HEAD, border(HEAD, POCKET), border(HEAD, TORSO), np.abs(X) * 60 + np.maximum(Z - np.interp(Y, [-.03, 0, .02, .05, .2], [.531, .535, .55, .565, .60]), 0) * 400)
def axis(k):
    d = D[k]; b = np.arange(0, .46, .015); v = np.zeros(len(P), bool); v[F[lab == k].ravel()] = True; ce = np.array([P[v & (np.abs(d - x) < .012)].mean(0) if (v & (np.abs(d - x) < .012)).sum() > 3 else [np.nan] * 3 for x in b]); ok = ~np.isnan(ce[:, 0]); r = P - np.stack([np.interp(d, b[ok], ce[ok, c]) for c in range(3)], 1); return r / np.maximum(np.linalg.norm(r, axis=1), 1e-9)[:, None]
for k, w_ in ((FL, (-.8, .6, 0)), (FR, (.8, .6, 0)), (HL, (-.8, .6, 0)), (HR, (.8, .6, 0))): slit(k, border(k, TORSO), border(k, SOLE), 8 * (1 - axis(k) @ np.array(w_)))
for k, w_ in ((TAIL, (0, -.8, -.6)), (EARL, (.85, .45, -.2)), (EARR, (-.85, .45, -.2))): slit(k, border(k, HEAD if k != TAIL else TORSO), [int(np.argmin(D[k]))], 8 * (1 - axis(k) @ np.array(w_)))
cp = comps(S); u, isl = np.unique(cp, return_inverse=True); isl = isl.reshape(-1); print('islands', len(u), {NAME[k]: len(np.unique(isl[lab == k])) for k in range(12)}, 'sec', round(time.time() - T0, 1))
# mesh
m = bpy.data.meshes.new('PNWolf_Body'); m.from_pydata(P.tolist(), [], F.tolist()); m.update(); o = bpy.data.objects.new('PNWolf_Body', m); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
for n in ('PNWolf_BodySkin', 'PNWolf_HeadSkin'): m.materials.append(bpy.data.materials.new(n))
head = np.isin(lab, (HEAD, EARL, EARR, POCKET, SOCKET)); m.polygons.foreach_set('material_index', head.astype(np.int32)); m.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); at = m.attributes.new('PNRegion', 'INT', 'FACE'); at.data.foreach_set('value', lab.astype(np.int32))
ev = np.empty(len(m.edges) * 2, np.int32); m.edges.foreach_get('vertices', ev); ev = np.sort(ev.reshape(-1, 2), 1).astype(np.int64); sk = np.unique(np.minimum(EV[S][:, 0], EV[S][:, 1]) * len(P) + np.maximum(EV[S][:, 0], EV[S][:, 1])); seam = np.isin(ev[:, 0] * len(P) + ev[:, 1], sk); m.edges.foreach_set('use_seam', seam); m.uv_layers.new(name='UVMap')
bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', fill_holes=True, no_flip=True, iterations=30, margin=.002); print('unwrapped sec', round(time.time() - T0, 1)); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
mul = np.ones(12); mul[[POCKET, SOCKET, SOLE]] = .6, .35, .6; uv = np.empty(len(m.loops) * 2, np.float32); m.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2) * mul[lab][:, None, None]; m.uv_layers[0].data.foreach_set('uv', uv.astype(np.float32).ravel())
for mi, px in ((0, 4096), (1, 2048)):
    m.polygons.foreach_set('select', head == bool(mi)); m.polygons.foreach_set('hide', head != bool(mi)); m.update(); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='SCALED', margin=.003, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT'); print('packed', mi, 'sec', round(time.time() - T0, 1))
m.polygons.foreach_set('hide', np.zeros(len(F), bool)); m.vertices.foreach_set('hide', np.zeros(len(P), bool)); m.edges.foreach_set('hide', np.zeros(len(m.edges), bool)); m.update()
m.uv_layers[0].data.foreach_get('uv', (b := np.empty(len(m.loops) * 2, np.float32))); uv = b.reshape(-1, 3, 2).astype(float); e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; ua = (e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2; cm = 113.6
for mi, px in ((0, 4096), (1, 2048)):
    k = head == bool(mi); den = np.sqrt(np.abs(ua[k]) * px * px / np.maximum(A[k] * cm * cm, 1e-9)); wt = A[k] / A[k].sum(); q = np.argsort(den); cw = np.cumsum(wt[q]); f = lambda t: round(float(den[q][min(np.searchsorted(cw, t), len(q) - 1)]), 1); print('material', mi, 'area cm2', round(A[k].sum() * cm * cm), 'px/cm p5/p50/p95', f(.05), f(.5), f(.95), 'fill', round(float(np.abs(ua[k]).sum()), 3), 'mirrored', int((ua[k] < 0).sum()))
E1, E2 = P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]; x1 = np.linalg.norm(E1, axis=1); ex = E1 / x1[:, None]; x2 = np.einsum('ij,ij->i', E2, ex); y2 = np.linalg.norm(E2 - ex * x2[:, None], axis=1); Ju = e1 / x1[:, None]; Jv = (e2 - Ju * x2[:, None]) / np.maximum(y2, 1e-12)[:, None]; E_, G_, F_ = (Ju ** 2).sum(1), (Jv ** 2).sum(1), (Ju * Jv).sum(1); r = np.sqrt(((E_ - G_) / 2) ** 2 + F_ ** 2); s1, s2 = np.sqrt((E_ + G_) / 2 + r), np.sqrt(np.maximum((E_ + G_) / 2 - r, 1e-18)); an = s1 / s2
print('stretch ratio (1 = none) p50/p95 by region', {NAME[k]: np.quantile(an[lab == k], [.5, .95]).round(2).tolist() for k in range(12) if (lab == k).any()})
for k, v in keep.items(): o[k] = v
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=False); np.savez(out.with_suffix('.npz'), P=P, F=F, uv=uv, lab=lab, isl=isl, seam=ev[seam]); print('done', round(time.time() - T0, 1))
