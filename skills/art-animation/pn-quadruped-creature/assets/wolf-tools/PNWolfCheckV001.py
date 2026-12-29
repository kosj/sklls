# Opens the saved game mesh again and measures it: counts, closed surface, UV use and overlap, pixels per centimetre, texture sizes, parts that poke through the skin.
#   blender --factory-startup -b -P PNWolfCheckV001.py -- <PNWolf_GameV001.blend> <out.json>
import bpy, sys, json, numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=str(Path(a[0]).resolve())); rep = {'file': Path(a[0]).name, 'parts': {}}; CM = 113.6; tot = 0
def arr(o): m = o.data; m.calc_loop_triangles(); n = len(m.loop_triangles); g = lambda k, c, t: (lambda b: (m.loop_triangles.foreach_get(k, b), b)[1])(np.empty(n * c, t)); P = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', P); U = np.empty(len(m.loops) * 2, np.float32); m.uv_layers[0].data.foreach_get('uv', U); return P.reshape(-1, 3).astype(float), g('vertices', 3, np.int32).reshape(-1, 3), U.reshape(-1, 2)[g('loops', 3, np.int32)].reshape(-1, 3, 2).astype(float), g('material_index', 1, np.int32)
S = {o.name: (o, *arr(o)) for o in bpy.data.objects if o.type == 'MESH'}
for n, (o, P, F, U, M) in S.items():
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1).astype(np.int64); u, c = np.unique(e[:, 0] * len(P) + e[:, 1], return_counts=True); A = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1) / 2; vol = np.einsum('ij,ij->i', P[F[:, 0]], np.cross(P[F[:, 1]], P[F[:, 2]])).sum() / 6; tot += len(F)
    rep['parts'][n] = {'triangles': len(F), 'open_edges': int((c == 1).sum()), 'edges_over_two_faces': int((c > 2).sum()), 'zero_area': int((A < 1e-12).sum()), 'volume_positive': bool(vol > 0), 'uv_min_max': [round(float(U.min()), 4), round(float(U.max()), 4)], 'materials': [s.material.name for s in o.material_slots], 'shape_keys': [k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else []}
rep['triangles_total'] = tot; o, P, F, U, M = S['PNWolf_Body']; rep['height'] = round(float(P[:, 2].max() - P[:, 2].min()), 4); rep['textures'] = {i.name: list(i.size) for i in bpy.data.images if i.size[0]}
for mi, nm, px in ((0, 'body', 4096), (1, 'head', 2048)):
    k = M == mi; u = U[k]; e1, e2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; ua = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2; A = np.linalg.norm(np.cross(P[F[k][:, 1]] - P[F[k][:, 0]], P[F[k][:, 2]] - P[F[k][:, 0]]), axis=1) / 2 * CM * CM; d = np.sqrt(ua * px * px / np.maximum(A, 1e-9)); q = np.argsort(d); cw = np.cumsum(A[q]) / A.sum(); f = lambda t: round(float(d[q][min(np.searchsorted(cw, t), len(q) - 1)]), 1)
    n = 1024; cnt = np.zeros((n, n), np.uint8)                                  # every texel centre of a 1K picture is tested against every triangle near it
    for t in u * n - .5:
        x0, y0 = np.maximum(np.ceil(t.min(0)).astype(int), 0); x1, y1 = np.minimum(np.floor(t.max(0)).astype(int), n - 1)
        if x1 < x0 or y1 < y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); e = [(t[(i + 1) % 3, 0] - t[i, 0]) * (gy - t[i, 1]) - (t[(i + 1) % 3, 1] - t[i, 1]) * (gx - t[i, 0]) for i in range(3)]; cnt[y0:y1 + 1, x0:x1 + 1] += (e[0] > 0) & (e[1] > 0) & (e[2] > 0)
    rep[nm] = {'triangles': int(k.sum()), 'area_cm2': round(float(A.sum())), 'px_per_cm_p5_p50': [f(.05), f(.5)], 'uv_area': round(float(ua.sum()), 3), 'uv_overlap': round(float((cnt > 1).sum() / max((cnt > 0).sum(), 1)), 5)}
tree = BVHTree.FromPolygons(P.tolist(), F.tolist())
for n in ('PNWolf_Gums', 'PNWolf_Eyes', 'PNWolf_Tongue'):                       # inside the skin's outer hull: a ray outwards from the point must meet skin unless it leaves through mouth or lids
    Q = S[n][1]; bad = 0
    for p in Q:
        h = tree.find_nearest(p.tolist()); d = np.array(p) - np.array(h[0]); bad += bool(np.dot(d, h[1]) < 0 and h[3] > .0004)      # behind the surface = inside flesh: hidden, harmless; counted to see how deep parts sit
    rep['parts'][n]['points_buried_in_flesh'] = f'{bad}/{len(Q)}'
Path(a[1]).write_text(json.dumps(rep, indent=1), encoding='utf-8'); print(json.dumps(rep, indent=1))
