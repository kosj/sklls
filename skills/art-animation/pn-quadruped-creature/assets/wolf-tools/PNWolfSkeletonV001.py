# Skeleton and skin weights for the game wolf. Body and legs: the weights of the VARCO skeleton, read from the nearest skin
# (Blender's bone heat found no solution on this mesh). Shoulder blades, neck, head, jaw, ears and the tail end follow rules.
#   blender --factory-startup -b -P PNWolfSkeletonV001.py -- <PNWolf_GameV001.blend> <PNWolf_RigFrame.npz> <out PNWolf_RiggedV001.blend>
import bpy, sys, json, numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; src, frame, out = (Path(x).resolve() for x in a[:3]); sys.path.insert(0, str(Path(__file__).parent)); sys.dont_write_bytecode = True; from PNWolfBones import bones, SRC
bpy.ops.wm.open_mainfile(filepath=str(src)); o = bpy.data.objects['PNWolf_Body']; m = o.data; BN = bones(frame, o['eye']); ss = lambda x, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((x - lo) / (hi - lo), 0, 1))
ar = bpy.data.objects.new('PNWolf_Rig', bpy.data.armatures.new('PNWolf_Rig')); bpy.context.scene.collection.objects.link(ar); bpy.context.view_layer.objects.active = ar; ar.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); FACE = {'root', 'jaw', 'tongue_01', 'tongue_02', 'tongue_03', 'eye_l', 'eye_r', 'ear_l', 'ear_r'}
for n, p, h, t in BN:
    b = ar.data.edit_bones.new(n); b.head, b.tail = h, t; b.parent = ar.data.edit_bones[p] if p else None; b.align_roll(Vector((0, -1, 0)) if abs((t - h)[1]) < .75 * np.linalg.norm(t - h) else Vector((0, 0, 1))); b.use_deform = n not in FACE
bpy.ops.object.mode_set(mode='OBJECT'); o.parent = ar; md = o.modifiers.new('Armature', 'ARMATURE'); md.object = ar
N = [b[0] for b in BN]; ix = N.index; P = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float); W = np.zeros((len(P), len(N)))
z = np.load(frame); zn = [str(n) for n in z['names']]; SP, SF, SW = z['P'], z['F'], z['S'].astype(float); M = np.zeros((len(zn), len(N)))                      # VARCO bone -> game bone
for k, v in SRC.items(): M[zn.index(v), ix(k)] = 1
M[zn.index('spine.005'), ix('head')] = M[zn.index('spine.006'), ix('head')] = 1; M[zn.index('Root'), ix('pelvis')] = 1
for s_ in 'LR': M[zn.index(f'shoulder.{s_}'), ix(f'scapula_{s_.lower()}')] = 1
SW = SW @ M; tree = BVHTree.FromPolygons(SP.tolist(), SF.tolist()); swap = [ix(n[:-1] + {'l': 'r', 'r': 'l'}[n[-1]]) if n[-2:] in ('_l', '_r') else i for i, n in enumerate(N)]; g0 = (P[:, 1] - .12) * .9 + (.68 - P[:, 2]) * .43; far = 0
for i, p in enumerate(P):
    mir = g0[i] < .21 and p[0] < 0; q = p * [-1, 1, 1] if mir else p; h = tree.find_nearest(q.tolist()); t = SF[h[2]]; A, Bq, C = SP[t]; v0, v1, v2 = Bq - A, C - A, np.array(h[0]) - A; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; dn = max(d00 * d11 - d01 * d01, 1e-18); v = (d11 * d20 - d01 * d21) / dn; w = (d00 * d21 - d01 * d20) / dn
    r = np.clip([1 - v - w, v, w], 0, 1) @ SW[t]; W[i] = r[swap] if mir else r; far = max(far, h[3])
print('farthest from the VARCO skin, cm', round(far * 113.6, 2))
lost = W.sum(1) < 1e-4; print('no weight for', int(lost.sum()), 'of', len(P)); m.calc_loop_triangles(); F = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get('vertices', F); F = F.reshape(-1, 3)
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]]); dg = np.bincount(E[:, 0], minlength=len(P))[:, None]; avg = lambda X: np.stack([np.bincount(E[:, 0], X[E[:, 1], c], len(P)) for c in range(X.shape[1])], 1) / dg
for _ in range(400):
    if not lost.any(): break
    X = avg(W); W[lost] = X[lost]; lost = W.sum(1) < 1e-4
W /= W.sum(1, keepdims=True); reg = np.empty(len(m.polygons), np.int32); m.attributes['PNRegion'].data.foreach_get('value', reg); R = np.zeros((len(P), 12), bool)
for r in range(12): R[np.unique(F[reg == r]), r] = True
# head: one rigid piece in front of the ears, handed over to the neck behind them
g = (P[:, 1] - .12) * .9 + (.68 - P[:, 2]) * .43; hd = 1 - ss(g, .030, .120); hd[R[:, [8, 9, 10, 11]].any(1)] = 1; neck = [ix(k) for k in ('neck_01', 'neck_02', 'spine_03')]
oth = W.copy(); oth[:, ix('head')] = 0; s = oth.sum(1, keepdims=True); oth = np.where(s > 1e-3, oth / np.maximum(s, 1e-9), np.eye(len(N))[ix('neck_02')]); W = oth * (1 - hd)[:, None]; W[:, ix('head')] += hd
JH = {n: h for n, _, h, _ in BN}; na, nb = JH['neck_01'], JH['head']; tn = ((P - na) @ (nb - na)) / ((nb - na) @ (nb - na)); k2 = ss(tn, .18, .80); mv = W[:, ix('neck_01')] * k2; W[:, ix('neck_01')] -= mv; W[:, ix('neck_02')] += mv      # one neck bone becomes two
ta, tb = JH['tail_04'], [t for n, _, _, t in BN if n == 'tail_04'][0]; tt = ((P - ta) @ (tb - ta)) / ((tb - ta) @ (tb - ta)); mv = W[:, ix('tail_03')] * ss(tt, -.35, .35); W[:, ix('tail_03')] -= mv; W[:, ix('tail_04')] += mv
for s_, sg in (('l', 1), ('r', -1)):                                          # shoulder blade: the skin over it follows, out of what spine and neck held
    A, C = JH[f'scapula_{s_}'][1:], JH[f'upperarm_{s_}'][1:]; t = np.clip(((P[:, 1:] - A) @ (C - A)) / ((C - A) @ (C - A)), 0, 1); d = np.linalg.norm(P[:, 1:] - A - t[:, None] * (C - A), axis=1); k = .85 * (1 - ss(d, .020, .090)) * ss(P[:, 0] * sg, .025, .070)
    for n in ('spine_02', 'spine_03', 'neck_01', 'neck_02'): mv = W[:, ix(n)] * k; W[:, ix(n)] -= mv; W[:, ix(f'scapula_{s_}')] += mv
# limbs must not pull across: left leg bones stop at the right side and the other way round, the belly keeps clear of the lower legs
for i, n in enumerate(N):
    if n[-2:] in ('_l', '_r') and n not in FACE: sg = 1 if n.endswith('l') else -1; top = n.startswith(('scapula', 'upperarm', 'thigh')); c = np.nonzero(W[:, i] > 0)[0]; lim = R[:, [4 if sg > 0 else 5, 2 if sg > 0 else 3, 6]].any(1); W[c, i] *= np.where(lim[c], 1, ss(P[c, 0] * sg, -.012, .020) if top else ss(P[c, 0] * sg, -.030, .000))
W /= W.sum(1, keepdims=True)
# between the legs the trunk carries the skin: left and right leg must not meet there
mid_ = (1 - ss(np.abs(P[:, 0]), .012, .050)) * ss(P[:, 2], .365, .425) * (g > .1); fr = P[:, 1] < .60; tr = np.where(fr, 1 - ss(P[:, 1], .27, .33), 0)
for i, n in enumerate(N):
    if n.startswith(('upperarm', 'lowerarm', 'thigh', 'calf')):
        mv = W[:, i] * mid_ * .92; W[:, i] -= mv
        if n[1] in 'po': W[:, ix('neck_01')] += mv * tr * .5; W[:, ix('spine_03')] += mv * (1 - tr * .5)
        else: W[:, ix('pelvis')] += mv
for _ in range(6): W = .5 * W + .5 * avg(W)                                      # evens out the steps that are left
zone = (ss(P[:, 2], .345, .385) * (g > .1) * (1 - ss(P[:, 1], .93, .97)))[:, None]
for _ in range(26): W = W + zone * .5 * (avg(W) - W)                              # wider still over shoulder, chest and groin
for k in range(12): (W.__setitem__((R[:, [8, 9, 10, 11]].any(1), slice(None)), np.eye(len(N))[ix('head')]) if k == 0 else None)
# jaw: all below the lip opening, fading out over cheek and throat (the same rule as the trial in PNWolfPoseTestV001.py)
MO = {k: np.array(v) for k, v in json.loads(o['mouth']).items()}; y, z = P[:, 1], P[:, 2]; mid = np.where(y < .0212, np.interp(y, MO['y'], MO['mid']), .5662 + (y - .0212) * (.602 - .5662) / (.078 - .0212)); wd = np.interp(y, [.0, .0212, .06, .10], [.0006, .003, .020, .030]); jw = (1 - ss(z - mid, -wd * 1.4, wd * .6)) * (1 - ss(y, .055, .125)) * (z > .47)
W[:, ix('jaw')] = W[:, ix('head')] * jw; W[:, ix('head')] *= 1 - jw
for s_, sg, r in (('l', 1, 8), ('r', -1, 9)):                                   # ears: from the root ring upwards
    J = {n: h for n, _, h, _ in BN}; T = {n: t for n, _, _, t in BN}; ax = T[f'ear_{s_}'] - J[f'ear_{s_}']; L = np.linalg.norm(ax); t = (P - J[f'ear_{s_}']) @ (ax / L) / L; e = ss(t, .02, .42) * R[:, r]; W[:, ix(f'ear_{s_}')] = W[:, ix('head')] * e; W[:, ix('head')] *= 1 - e
q = np.argsort(W, 1)[:, :-4]; np.put_along_axis(W, q, 0, 1); W[W < .004] = 0; W /= W.sum(1, keepdims=True)
o.vertex_groups.clear()
for i, n in enumerate(N):
    vg = o.vertex_groups.new(name=n); k = np.nonzero(W[:, i] > 0)[0]; wq = np.round(W[k, i], 4)
    for w_ in np.unique(wq): vg.add(k[wq == w_].tolist(), float(w_), 'REPLACE')
for n in FACE | set(): ar.data.bones[n].use_deform = n != 'root'
for x in bpy.data.objects:
    if x.type == 'MESH' and x is not o: x.parent = ar; md = x.modifiers.new('Armature', 'ARMATURE'); md.object = ar
ar.show_in_front = True; print('most bones on a vertex', int((W > 0).sum(1).max()), '| share per bone', {n: round(float(W[:, i].mean()), 4) for i, n in enumerate(N) if W[:, i].any()}); print('bones without skin on the body', [n for i, n in enumerate(N) if not W[:, i].any()])
np.savez(out.with_suffix('.npz'), W=W.astype(np.float32), P=P, F=F, names=np.array(N), parent=np.array([N.index(p) if p else -1 for _, p, _, _ in BN]), head=np.array([h for _, _, h, _ in BN]), tail=np.array([t for _, _, _, t in BN]), region=reg); bpy.ops.wm.save_as_mainfile(filepath=str(out))
