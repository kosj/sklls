# Moves the VARCO skeleton and its skinned mesh from the raw scan's frame into the game wolf's frame: the same turn and the same neck bend as PNWolfHeadRepairV001.py.
#   blender --factory-startup -b -P PNWolfRigFrameV001.py -- <PNWolf_BodyRaw.glb> <PNWolf_HighV001.blend> <PNWolf_HeadPlane.npz> <PNWolf_VarcoRig.npz> <out.npz>
import bpy, sys, math, numpy as np
from pathlib import Path
raw, high, plane, rig, out = (Path(a).resolve() for a in sys.argv[sys.argv.index('--') + 1:][:5])
co = lambda m: (lambda b: (m.vertices.foreach_get('co', b), b.reshape(-1, 3).astype(float))[1])(np.empty(len(m.vertices) * 3, np.float32)); smooth = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(raw)); o = [x for x in bpy.data.objects if x.type == 'MESH'][0]; M = np.array(o.matrix_world); P = co(o.data) @ M[:3, :3].T + M[:3, 3]
with bpy.data.libraries.load(str(high)) as (f, t): t.objects = ['PNWolf_ScanStraightV001']
Q = co(bpy.data.objects['PNWolf_ScanStraightV001'].data); assert len(P) == len(Q); z = np.load(rig); print('raw box', P.min(0).round(3), P.max(0).round(3), '| rig box', z['P'].min(0).round(3), z['P'].max(0).round(3))
off = ((P.min(0) - z['P'].min(0)) + (P.max(0) - z['P'].max(0))) / 2; print('the rig file is moved by', (-off).round(4)); k = Q[:, 1] > .45; a, b = P[k], Q[k]; ca, cb = a.mean(0), b.mean(0); U, s, V = np.linalg.svd((a - ca).T @ (b - cb)); D = np.diag([1, 1, np.sign(np.linalg.det(V.T @ U.T))]); R = V.T @ D @ U.T; t0 = cb - R @ ca; print('rigid fit, largest miss', np.abs(a @ R.T + t0 - b).max(), 'turn about up, degrees', round(math.degrees(math.atan2(R[1, 0], R[0, 0])), 2))
p = np.load(plane); n, d = p['n'], float(p['d']); piv = np.array([0., d / n[1]]); yaw = math.atan2(n[1], n[0]); hf = np.array([n[1], -n[0]]); bb = hf + [0, -1]; bb /= np.linalg.norm(bb)
def bend(X):
    X = X @ R.T + t0; r = X[:, :2] - piv; w = smooth(r @ bb, -.10, .07) * smooth(X[:, 2], .42, .52); t = -yaw * w; X[:, :2] = piv + np.stack([r[:, 0] * np.cos(t) - r[:, 1] * np.sin(t), r[:, 0] * np.sin(t) + r[:, 1] * np.cos(t)], 1); return X
print('bend repeats the repair, largest miss', np.abs(bend(P[::50]) - Q[::50]).max()); H = bend(z['rest'][:, :3, 3] + off)
np.savez(out, R=R, t=t0, yaw=yaw, P=bend(z['P'] + off), F=z['F'], S=z['S'], head=H, names=z['names'], parent=z['parent'])
for i, nm in enumerate(z['names']): print(f'{i:3d} {str(nm):14s} {H[i].round(4)}')
