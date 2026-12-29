# Wolf body scan, first repair (high-poly source, UVs and texture kept):
#  1. torso axis turned to -Y, centred on x = 0, feet on z = 0   2. head turned straight by bending the neck
#  3. the good left half of head and neck mirrored to the right (the generator put a second eye there), blended into
#     the original right neck   4. texture tone matched to the approved picture
#   blender --factory-startup -b -P PNWolfHeadRepairV001.py -- <PNMeshReview.blend> <plane.npz> <out.blend>
# <plane.npz>: head mirror plane n, d in the torso frame, from the self-registration fit (recorded in the production note).
import bpy, sys, math, numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
src, plane, out = (Path(a).resolve() for a in sys.argv[sys.argv.index('--') + 1:][:3])
bpy.ops.wm.open_mainfile(filepath=str(src))
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]; m = o.data
def get(c, a, n, t): b = np.empty(n, t); c.foreach_get(a, b); return b
P = get(m.vertices, 'co', len(m.vertices) * 3, np.float32).reshape(-1, 3).astype(np.float64)
F = get(m.loops, 'vertex_index', len(m.loops), np.int32).reshape(-1, 3); UV = get(m.uv_layers[0].data, 'uv', len(m.loops) * 2, np.float32).reshape(-1, 3, 2)
smooth = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
# 1. torso frame, same steps as the fit
h = P[:, :2] - P[:, :2].mean(0); f = np.linalg.eigh(h.T @ h)[1][:, 1]; u = h @ f
if P[u > np.quantile(u, .9), 2].max() < P[u < np.quantile(u, .1), 2].max(): f = -f
Q = np.stack([P[:, :2] @ np.array([-f[1], f[0]]), -(P[:, :2] @ f), P[:, 2]], 1); Q -= [np.median(Q[:, 0]), Q[:, 1].min(), Q[:, 2].min()]
k = (Q[:, 1] > .3) & (Q[:, 1] < .92) & (Q[:, 2] > .45); ys = np.arange(.3, .895, .02); c = []
for a in ys: s = Q[k & (Q[:, 1] >= a) & (Q[:, 1] < a + .02), 0]; c.append((s.min() + s.max()) / 2)
sl, ic = np.polyfit(ys + .01, c, 1); an = math.atan(sl); Q = (Q - [ic, 0, 0]) @ np.array([[math.cos(an), -math.sin(an), 0], [math.sin(an), math.cos(an), 0], [0, 0, 1]]).T
Q[:, 1] -= Q[:, 1].min()
# 2. straighten the neck: turn about the vertical line where the head plane meets the body's middle plane
z = np.load(plane); n, d = z['n'], float(z['d']); piv = np.array([0., d / n[1]]); yaw = math.atan2(n[1], n[0]); hf = np.array([n[1], -n[0]])
b = hf + [0, -1]; b /= np.linalg.norm(b); r = Q[:, :2] - piv; w = smooth(r @ b, -.10, .07) * smooth(Q[:, 2], .42, .52); t = -yaw * w
Q[:, :2] = piv + np.stack([r[:, 0] * np.cos(t) - r[:, 1] * np.sin(t), r[:, 0] * np.sin(t) + r[:, 1] * np.cos(t)], 1)
# 3. mirror
g = (Q[:, 1] - .12) * .9 + (.68 - Q[:, 2]) * .43                                        # runs from the skull (0) down the neck to the withers (.18)
G0, G1 = .19, .25;   # the seam sits where both sides of the straightened neck are equally wide (under .01 apart); at .10-.18 they differ by up to .07
fg = g[F].mean(1); left = Q[F][:, :, 0].max(1) > 0; zone = fg < G1
keepL = (fg < G1 + .012) & left; rest = ~zone; tree_f = F[(fg > G0 - .05) & (fg < G1 + .05) & (Q[F][:, :, 0].min(1) < .02)]
used, inv = np.unique(tree_f, return_inverse=True); tree = BVHTree.FromPolygons(Q[used].tolist(), inv.reshape(-1, 3).tolist())
L, li = np.unique(F[keepL], return_inverse=True); li = li.reshape(-1, 3); A = Q[L].copy(); gl = g[L]
stay = smooth(gl, G0, G1); A[:, 0] = np.maximum(A[:, 0], 0)                                            # the cut lies on x = 0
Mi = A * [-1, 1, 1]
# pull towards the old right neck: measured at sparse points where both surfaces face the same way, smoothed, then applied to all,
# so that the shell keeps its own fine relief (pulling every vertex to its nearest point combed the surface)
fn = np.cross(Mi[li[:, 2]] - Mi[li[:, 0]], Mi[li[:, 1]] - Mi[li[:, 0]]); vn = np.zeros_like(Mi)
for c_ in range(3): np.add.at(vn, li[:, c_], fn)
vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
zi = np.nonzero((gl > G0 - .02) & (Mi[:, 0] < -.001))[0]; zs = np.nonzero(stay > 0)[0]; D = np.zeros_like(Mi); rg = np.random.default_rng(1)
for sg, nc in ((.018, 4000), (.008, 7000), (.004, 10000)):                                  # wide differences first, then the fine rest: the rim meets the old skin
    cp, cd = [], []
    for i in rg.choice(zi, min(nc, len(zi)), False):
        x = Mi[i] + D[i]; q = tree.find_nearest(x, .06)
        if q[0] is not None and np.dot(q[1], vn[i]) > .35: cp.append(Mi[i]); cd.append(np.array(q[0]) - x)
    cp, cd = np.array(cp, np.float32), np.array(cd, np.float32); sm = np.empty_like(cd)
    for a in range(0, len(cp), 500): e = np.exp(-((cp[a:a + 500, None] - cp[None]) ** 2).sum(2) / (2 * sg * sg)); sm[a:a + 500] = e @ cd / e.sum(1)[:, None]
    kd = KDTree(len(cp)); [kd.insert(p, i) for i, p in enumerate(cp)]; kd.balance()
    for i in zs:
        q = kd.find_n(Mi[i], 6); e = np.exp(-np.array([x[2] for x in q]) ** 2 / (2 * (sg * .5) ** 2)) + 1e-9; D[i] += (sm[[x[1] for x in q]] * e[:, None]).sum(0) / e.sum()
    far_ = np.linalg.norm(cd, axis=1) > .01; print('  over .01 off:', int(far_.sum()), 'of', len(cd), 'at', cp[far_].min(0).round(2) if far_.any() else '', cp[far_].max(0).round(2) if far_.any() else '', 'median', np.median(cp[far_], 0).round(2) if far_.any() else '')
    print('blend scale', sg, 'rest p50/p95', np.quantile(np.linalg.norm(cd, axis=1), [.5, .95]).round(4))
Mi += D * (stay * smooth(-Mi[:, 0], 0, .006))[:, None]; far = float(np.linalg.norm(D[zs], axis=1).max())
sink = smooth(gl, G1 - .002, G1 + .012) * .002; Mi -= vn * sink[:, None]; A[:, :] -= (vn * [-1, 1, 1]) * (sink * (gl > G1))[:, None]   # the overlap ends just under the old skin
R, ri = np.unique(F[rest], return_inverse=True); ri = ri.reshape(-1, 3)
NP = np.concatenate([Q[R], A, Mi]); NF = np.concatenate([ri, li + len(R), li[:, ::-1] + len(R) + len(A)]); NU = np.concatenate([UV[rest], UV[keepL], UV[keepL][:, ::-1]])
nm = bpy.data.meshes.new('PNWolf_HighV001'); nm.vertices.add(len(NP)); nm.vertices.foreach_set('co', NP.astype(np.float32).ravel()); nm.loops.add(NF.size); nm.loops.foreach_set('vertex_index', NF.astype(np.int32).ravel())
nm.polygons.add(len(NF)); nm.polygons.foreach_set('loop_start', np.arange(0, NF.size, 3, dtype=np.int32)); nm.polygons.foreach_set('loop_total', np.full(len(NF), 3, np.int32)); nm.polygons.foreach_set('use_smooth', np.ones(len(NF), bool))
nm.uv_layers.new(name='UVMap').data.foreach_set('uv', NU.astype(np.float32).ravel()); nm.materials.append(m.materials[0]); nm.update(); nm.validate()
no = bpy.data.objects.new('PNWolf_HighV001', nm); no['rest_faces'] = len(ri); bpy.context.scene.collection.objects.link(no)
m.vertices.foreach_set('co', Q.astype(np.float32).ravel()); m.update(); o.name = m.name = 'PNWolf_ScanStraightV001'; o.hide_render = True   # the unmirrored scan, second colour source for the shoulder cross-fade
# 4. tone: three points of the texture's brightness (5, 50, 95 %) moved to those of the approved picture, hue kept
im = nm.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_node.image; px = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4)
lum = px[:, :3] @ np.array([.2126, .7152, .0722], np.float32); new = np.interp(lum, np.array([0, 113, 153, 204, 255]) / 255, np.array([0, 55, 92, 171, 235]) / 255).astype(np.float32)
px[:, :3] = np.clip(px[:, :3] * (new / np.maximum(lum, 1e-3))[:, None], 0, 1); im2 = bpy.data.images.new('T_PNWolf_Tone', *im.size); im2.pixels.foreach_set(px.ravel()); im2.filepath_raw = str(out.parent / 'T_PNWolf_Tone.png'); im2.file_format = 'PNG'; im2.save()
nm.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_node.image = im2
bpy.ops.wm.save_as_mainfile(filepath=str(out)); print('tris', len(NF), 'of', len(F), 'pivot', piv.round(3), 'yaw', round(math.degrees(yaw), 1), 'largest pull in the blend', round(far, 4))
