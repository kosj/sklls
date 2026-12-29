# Wolf form source: one closed skin made from PNWolf_HighV001 (the mirrored scan, which stays the colour source).
#  1. the torn strip beside the tail root is cut out and its openings are capped   2. voxel remesh joins the shells
#  3. only the seam lines (shoulder ring, middle line of head and neck) and the capped spot are smoothed
#   blender --factory-startup -b -P PNWolfSculptV001.py -- <PNWolf_HighV001.blend> <out.blend> [voxel]
import bpy, sys, time, numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; src, out = Path(a[0]).resolve(), Path(a[1]).resolve(); vox = float(a[2]) if len(a) > 2 else .0012
bpy.ops.wm.open_mainfile(filepath=str(src)); T0 = time.time()
for x in [x for x in bpy.data.objects if x.type == 'MESH' and x.name != 'PNWolf_HighV001']: bpy.data.objects.remove(x)
o = bpy.data.objects['PNWolf_HighV001']; m = o.data
def get(c, k, n, t): b = np.empty(n, t); c.foreach_get(k, b); return b
def build(name, P, F):
    n = bpy.data.meshes.new(name); n.vertices.add(len(P)); n.vertices.foreach_set('co', P.astype(np.float32).ravel()); n.loops.add(F.size); n.loops.foreach_set('vertex_index', F.astype(np.int32).ravel())
    n.polygons.add(len(F)); n.polygons.foreach_set('loop_start', np.arange(0, F.size, F.shape[1], dtype=np.int32)); n.polygons.foreach_set('loop_total', np.full(len(F), F.shape[1], np.int32)); n.update(); n.validate(); return n
P = get(m.vertices, 'co', len(m.vertices) * 3, np.float32).reshape(-1, 3).astype(float); F = get(m.loops, 'vertex_index', len(m.loops), np.int32).reshape(-1, 3)
# 0. weld: the import is split along every UV border, so equal positions become one vertex (shape source only, the colour source keeps its UVs)
part = np.ones(len(P), bool); part[F[:int(o['rest_faces'])].ravel()] = False                        # body and mirrored front stay apart until the voxel step
q = np.round(P * 2e5).astype(np.int64) + (1 << 20); _, first, inv = np.unique((q[:, 0] << 42) | (q[:, 1] << 21) | q[:, 2] | (part.astype(np.int64) << 63 >> 1), return_index=True, return_inverse=True)
print('welded', len(P), '->', len(first)); P = P[first]; F = inv.reshape(-1)[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]
# 0b. both parts become closed solids: every open ring gets a cap, so a step between them cannot open the inside
def rings(f, N):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]).astype(np.int64); k = np.minimum(e[:, 0], e[:, 1]) * N + np.maximum(e[:, 0], e[:, 1]); _, i, c_ = np.unique(k, return_index=True, return_counts=True); nx = {}
    for p, q in e[i[c_ == 1]].tolist(): nx.setdefault(p, []).append(q)
    res = []
    while nx:
        st = k = next(iter(nx)); r = []
        while k in nx: r.append(k); j = nx[k].pop(); (nx.pop(k) if not nx[k] else None); k = j
        res.append(r)
    return res
cf, cv = [], []
for r in rings(F, len(P)):
    if len(r) < 3: continue
    k = len(P) + len(cv); cv.append(P[r].mean(0)); cf += [(r[(i + 1) % len(r)], r[i], k) for i in range(len(r))]
    if len(r) > 20: print('part ring', len(r), 'min', P[r].min(0).round(3), 'max', P[r].max(0).round(3))
print('rings capped', len(cv)); P = np.concatenate([P, np.array(cv).reshape(-1, 3)]); F = np.concatenate([F, np.array(cf, dtype=F.dtype).reshape(-1, 3)])
# 1. strip: faces with less than .013 of solid behind them, inside a box at the left of the tail root
C = P[F].mean(1); near = np.nonzero((np.abs(C - [.048, .96, .49]) < [.07, .07, .11]).all(1))[0]; u, fi = np.unique(F[near], return_inverse=True); fi = fi.reshape(-1, 3); V = P[u]; c = V[fi].mean(1)
bt = BVHTree.FromPolygons(V.tolist(), fi.tolist()); n = np.cross(V[fi[:, 1]] - V[fi[:, 0]], V[fi[:, 2]] - V[fi[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-15)[:, None]
box = (c[:, 0] > .030) & (c[:, 0] < .066) & (c[:, 1] > .935) & (c[:, 1] < .985) & (c[:, 2] > .435) & (c[:, 2] < .54); cut = np.zeros(len(fi), bool)
for i in np.nonzero(box)[0]: q = bt.ray_cast((c[i] - n[i] * 1e-5).tolist(), (-n[i]).tolist(), .02); cut[i] = q[0] is not None and q[3] < .013
vs = np.zeros(len(V), bool)
for _ in range(6): vs[fi[cut].ravel()] = True; cut |= vs[fi].any(1)
def loops(faces):                                                            # directed border edges, chained into closed rings
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]); s = set(map(tuple, e.tolist())); nx = {}
    for p, q in s:
        if (q, p) not in s: nx.setdefault(p, []).append(q)
    out_ = []
    while nx:
        st = next(iter(nx)); r = [st]; k = nx[st].pop();
        if not nx[st]: del nx[st]
        while k != st and k in nx: r.append(k); j = nx[k].pop(); (nx.pop(k) if not nx[k] else None); k = j
        out_.append(r)
    return out_
caps, extra = [], []; flag = np.zeros(len(P), bool); flag[np.delete(F, near, 0).ravel()] = True; rim = flag[u]      # rim: where this work area joins the rest of the body
keep = fi[~cut]; used = np.unique(keep)
isl = np.arange(len(V)); ke = np.concatenate([keep[:, [0, 1]], keep[:, [1, 2]]])                       # crumbs cut loose from the body go too
while True:
    w = isl.copy(); np.minimum.at(w, ke[:, 0], isl[ke[:, 1]]); np.minimum.at(w, ke[:, 1], isl[ke[:, 0]]); w = w[w]
    if (w == isl).all(): break
    isl = w
held = np.zeros(len(V), bool); held[isl[np.nonzero(rim)[0]]] = True; drop = ~held[isl[keep[:, 0]]]; keep = keep[~drop]                 # only pieces that touch nothing else
for r in loops(keep):
    if rim[r].any() or len(r) < 3: continue
    k = len(V) + len(extra); extra.append(V[r].mean(0)); caps += [(r[(i + 1) % len(r)], r[i], k) for i in range(len(r))]; print('cap ring', len(r), 'centre', V[r].mean(0).round(3), 'extent', np.ptp(V[r], 0).round(3))
keep_big = np.ones(len(F), bool); keep_big[near] = False; gm = np.concatenate([u, np.arange(len(extra)) + len(P)]); allV = np.concatenate([P, np.array(extra).reshape(-1, 3)])
F2 = np.concatenate([F[keep_big], gm[keep]] + ([gm[np.array(caps)]] if caps else [])); spot = np.array(extra).mean(0) if extra else np.array([.048, .96, .49])
print('strip faces cut', int(cut.sum()), 'loose crumbs', int(drop.sum()), 'sec', round(time.time() - T0, 1))
# 2. one skin
area = lambda p, f: float(np.linalg.norm(np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]), axis=1).sum() / 2)
A0 = area(allV, F2)
used, inv = np.unique(F2, return_inverse=True); bpy.data.objects.remove(o); nm = build('PNWolf_SculptV001', allV[used], inv.reshape(-1, 3)); o = bpy.data.objects.new('PNWolf_SculptV001', nm); bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.objects.active = o; o.select_set(True); nm.remesh_voxel_size = vox; nm.remesh_voxel_adaptivity = 0; bpy.ops.object.voxel_remesh(); m = o.data; n0 = len(m.polygons)
z = get(m.vertices, 'co', len(m.vertices) * 3, np.float32)[2::3]; s = np.zeros(len(z), bool); s[z.argmax()] = True                                # keep the outer skin, drop inner leftovers
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT'); m.vertices.foreach_set('select', s)
bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (True, False, False); bpy.ops.mesh.select_linked(); bpy.ops.mesh.select_all(action='INVERT'); bpy.ops.mesh.delete(type='VERT'); bpy.ops.object.mode_set(mode='OBJECT')
P = get(m.vertices, 'co', len(m.vertices) * 3, np.float32).reshape(-1, 3).astype(float); F = get(m.loops, 'vertex_index', len(m.loops), np.int32).reshape(-1, 4); A1 = area(P, F[:, [0, 1, 2]]) + area(P, F[:, [0, 2, 3]]); print('voxel', vox, 'quads', n0, 'outer', len(F), 'area source/result', round(A0, 3), round(A1, 3), 'DOUBLE SKIN' if A1 > 1.3 * A0 else 'ok', 'sec', round(time.time() - T0, 1))
# 3. local smoothing, weight 1 on the lines and 0 a little away from them
sm = lambda x, lo, hi: 1 - (lambda t: t * t * (3 - 2 * t))(np.clip((np.abs(x) - lo) / (hi - lo), 0, 1))
g = (P[:, 1] - .12) * .9 + (.68 - P[:, 2]) * .43; w = sm(g - .256, .006, .018) * (P[:, 0] < .004) * (P[:, 2] > .33)
w = np.maximum(w, sm(P[:, 0], .0012, .005) * (g < .27) * (P[:, 2] > .33)); w = np.maximum(w, sm(np.linalg.norm((P - spot) / [1, 1, 1.6], axis=1), .012, .026))
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); E = np.concatenate([E, E[:, ::-1]]); E = E[w[E[:, 0]] > 0]; k, ei = np.unique(E, return_inverse=True); ei = ei.reshape(-1, 2)
R = P[k]; wk = w[k][:, None]; deg = np.maximum(np.bincount(ei[:, 0], minlength=len(k)), 1)[:, None]; R0 = R.copy()
for it in range(24):
    av = np.stack([np.bincount(ei[:, 0], R[ei[:, 1], a_], len(k)) for a_ in range(3)], 1) / deg; R += (av - R) * wk * (.6 if it % 2 == 0 else -.62)     # Taubin: smooths without shrinking
P[k] = R
fin = build('PNWolf_SculptV001', P, F); fin.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); fin.materials.append(bpy.data.materials.new('PNWolf_Clay')); o.data = fin
print('smoothed vertices', int((wk > 0).sum()), 'moved up to', round(float(np.linalg.norm(R - R0, axis=1).max()), 4)); bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=False); print('done sec', round(time.time() - T0, 1))
