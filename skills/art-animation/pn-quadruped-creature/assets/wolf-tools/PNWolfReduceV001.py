# Wolf game mesh, step 1: PNWolf_SculptV002 reduced to the game count, finer on face, ears and paws, coarser on the flanks; triangles evened out and put back on the sculpt.
#   blender --factory-startup -b -P PNWolfReduceV001.py -- <PNWolf_SculptV002.blend> <out.npz> [triangles]
import bpy, sys, time, numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; src, out = Path(a[0]).resolve(), Path(a[1]).resolve(); want = int(a[2]) if len(a) > 2 else 88000; T0 = time.time()
bpy.ops.wm.open_mainfile(filepath=str(src)); o = bpy.data.objects['PNWolf_SculptV002']; bpy.context.view_layer.objects.active = o
def get(c, k, n, t): b = np.empty(n, t); c.foreach_get(k, b); return b
def arr(m): m.calc_loop_triangles(); return get(m.vertices, 'co', len(m.vertices) * 3, np.float32).reshape(-1, 3).astype(float), get(m.loop_triangles, 'vertices', len(m.loop_triangles) * 3, np.int32).reshape(-1, 3).astype(np.int64)
P0, F0 = arr(o.data); tree = BVHTree.FromPolygons(P0.tolist(), F0.tolist()); print('sculpt', len(F0), 'sec', round(time.time() - T0, 1))
ss = lambda x, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((x - lo) / (hi - lo), 0, 1)); EYE = np.array(o['eye'])
def hold(P):                                                                # 0..1, how strongly the edges there are kept: eye, mouth, face, ears, a little on the paws
    g = (P[:, 1] - .12) * .9 + (.68 - P[:, 2]) * .43; h = .055 * (1 - ss(g, .02, .14)) * ss(P[:, 2], .42, .50); e = np.minimum(np.linalg.norm(P - EYE, axis=1), np.linalg.norm(P - EYE * [-1, 1, 1], axis=1))
    m = np.linalg.norm((P - [0, -.012, .545]) / [1.3, 1.5, 1], axis=1); return np.maximum.reduce([h, 1 - ss(e, .012, .035), .16 * (1 - ss(m, .035, .08)), .02 * (1 - ss(P[:, 2], .06, .16))])
# the decimate modifier adds edge length x (1 - weight) x factor to the collapse cost, and quadric costs here are about 1e-6, so the factor must stay near .01
def dec(n, grp=None, f=1.):
    md = o.modifiers.new('D', 'DECIMATE'); md.ratio = n / len(o.data.loop_triangles); md.use_collapse_triangulate = True
    if grp: md.vertex_group = grp; md.vertex_group_factor = f
    bpy.ops.object.modifier_apply(modifier=md.name); o.data.calc_loop_triangles(); print('reduced to', len(o.data.loop_triangles), 'sec', round(time.time() - T0, 1))
dec(700000); P, F = arr(o.data); s = (hold(P) * 200).round() / 200; vg = o.vertex_groups.new(name='D')
for lv in np.unique(s): vg.add(np.nonzero(s == lv)[0].tolist(), float(1 - lv), 'REPLACE')
dec(want, 'D', .008)
import bmesh                                                               # spots where two sheets touch (a few after the boolean): cut out and closed again
b = bmesh.new(); b.from_mesh(o.data)
for _ in range(6):
    bad = {v for e in b.edges if len(e.link_faces) != 2 for v in e.verts} | {v for v in b.verts if not v.is_manifold}
    if not bad: break
    print('  touching sheets at', [tuple(round(c, 3) for c in v.co) for v in list(bad)[:6]], len(bad)); bmesh.ops.delete(b, geom=list(bad), context='VERTS'); r = bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0); bmesh.ops.triangulate(b, faces=r['faces'])
seen, parts = set(), []
for v in b.verts:
    if v in seen: continue
    st, c = [v], []; seen.add(v)
    while st:
        q = st.pop(); c.append(q)
        for e in q.link_edges:
            w = e.other_vert(q)
            if w not in seen: seen.add(w); st.append(w)
    parts.append(c)
parts.sort(key=len); print('  pieces', [len(c) for c in parts]); bmesh.ops.delete(b, geom=[v for c in parts[:-1] for v in c], context='VERTS'); b.to_mesh(o.data); b.free(); P, F = arr(o.data)
sys.path.insert(0, str(Path(__file__).resolve().parent)); from PNMeshTunnels import close_tunnels, euler; P, F = close_tunnels(P, F); k, F = np.unique(F, return_inverse=True); P, F = P[k], F.reshape(-1, 3); print('  euler', euler(P, F))
def edges(F): e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); return np.concatenate([e, e[:, ::-1]])
def normals(P, F): n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); v = np.stack([np.bincount(F.ravel(), np.repeat(n[:, c], 3), len(P)) for c in range(3)], 1); return v / np.maximum(np.linalg.norm(v, axis=1), 1e-15)[:, None]
def quality(P, F): l = [np.linalg.norm(P[F[:, i]] - P[F[:, (i + 1) % 3]], axis=1) for i in range(3)]; A = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1) / 2; return 4 * np.sqrt(3) * A / np.maximum(sum(x * x for x in l), 1e-18)
E = edges(F); dg = np.bincount(E[:, 0], minlength=len(P))[:, None]; print('triangle shape before (1 = equal sides) p5/p50', np.quantile(quality(P, F), [.05, .5]).round(2))
for it in range(6):                                                         # sideways only, then back to the sculpt; sharp rims (lips, lids, claws, ear edges) hold still
    n = normals(P, F); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-15)[:, None]
    flat = np.ones(len(P)); np.minimum.at(flat, F.ravel(), np.einsum('ij,ij->i', np.repeat(fn, 3, 0), n[F.ravel()])); w = ss(flat, .55, .85)[:, None]
    av = np.stack([np.bincount(E[:, 0], P[E[:, 1], c], len(P)) for c in range(3)], 1) / dg; d = av - P; d -= n * np.einsum('ij,ij->i', d, n)[:, None]; Q = P + d * .55 * w
    for i in range(len(Q)):
        q = tree.find_nearest(Q[i].tolist(), .01)
        if q[0] is not None and np.dot(q[1], n[i]) > .3: Q[i] = q[0]
        else: Q[i] = P[i]
    P = Q
q = quality(P, F); print('after', np.quantile(q, [.05, .5]).round(2), 'sec', round(time.time() - T0, 1))
rg = np.random.default_rng(0); k = rg.choice(len(P0), 40000, False); t2 = BVHTree.FromPolygons(P.tolist(), F.tolist()); d = np.array([t2.find_nearest(p.tolist())[3] for p in P0[k]]) * 1136
print('distance sculpt to game mesh, millimetres at 90 cm: p50/p95/p99.9', np.quantile(d, [.5, .95, .999]).round(2)); e = np.sort(edges(F)[:len(F) * 3], 1); ku, c = np.unique(e[:, 0] * len(P) + e[:, 1], return_counts=True)
for q_ in ku[c > 2]: print('  edge with more than two faces at', ((P[q_ // len(P)] + P[q_ % len(P)]) / 2).round(3))
print('triangles', len(F), 'vertices', len(P), 'open', int((c == 1).sum()), 'over two', int((c > 2).sum()), 'euler', len(P) - len(c) + len(F)); C = P[F].mean(1); L = np.sqrt(np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1) / 2) * 113.6 * 1.52
g = (C[:, 1] - .12) * .9 + (.68 - C[:, 2]) * .43; hd = (g < .06) & (C[:, 2] > .45); ey = np.linalg.norm(C * [1, 1, 1] - EYE, axis=1) < .02; pw = C[:, 2] < .05; print('edge length cm / triangles: head', L[hd].mean().round(2), int(hd.sum()), 'eye', L[ey].mean().round(2), int(ey.sum()), 'paws', L[pw].mean().round(2), int(pw.sum()), 'rest', L[~hd & ~pw].mean().round(2), int((~hd & ~pw).sum()))
np.savez(out, P=P, F=F); print('done', round(time.time() - T0, 1))
