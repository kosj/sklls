# Writes the clips as actions on the wolf's skeleton (30 keys per second) and saves the animated file. Measures the skinned mesh itself: paw soles while they stand, stretched skin.
#   blender --factory-startup -b -P PNWolfClipApplyV001.py -- <PNWolf_RiggedV001.blend> <RigV001 dir> <out.blend> Walk Run StrafeL
import bpy, sys, numpy as np
from pathlib import Path
from mathutils import Matrix
a = sys.argv[sys.argv.index('--') + 1:]; src, d, out = Path(a[0]).resolve(), Path(a[1]).resolve(), Path(a[2]).resolve(); bpy.ops.wm.open_mainfile(filepath=str(src)); ar = bpy.data.objects['PNWolf_Rig']; sc = bpy.context.scene; sc.render.fps = 30; CM = 113.6
rg = np.load(d / 'PNWolf_RiggedV001.npz'); N = [str(n) for n in rg['names']]; par = rg['parent']; P, W, F, J = rg['P'], rg['W'], rg['F'], rg['head']; ar.animation_data_create(); rest = np.array([np.array(ar.data.bones[n].matrix_local) for n in N]); E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); L0 = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); big = L0 > .002
for b in ar.pose.bones: b.rotation_mode = 'QUATERNION'
for clip in a[3:]:
    z = np.load(d / f'PNWolf_Clip_{clip}.npz'); n = len(z['R']); K = int(round(float(z['seconds']) * 30)); one = 'once' in z.files and bool(z['once']); ix = np.round(np.arange(K + 1) * (n - 1) / K).astype(int) if one else np.round(np.arange(K + 1) * n / K).astype(int) % n; R, X = z['R'][ix], z['X'][ix]; G = np.zeros((K + 1, len(N), 4, 4)); G[..., 3, 3] = 1; G[..., :3, :3] = R @ rest[None, :, :3, :3]; G[..., :3, 3] = X
    old = bpy.data.actions.get(f'PNWolf_{clip}'); old and bpy.data.actions.remove(old); act = bpy.data.actions.new(f'PNWolf_{clip}'); act.use_fake_user = True; ar.animation_data.action = act
    for i, nm in enumerate(N):
        p = par[i]; L = G[:, i] if p < 0 else np.linalg.inv(G[:, p]) @ G[:, i]; r = rest[i] if p < 0 else np.linalg.inv(rest[p]) @ rest[i]; B = np.linalg.inv(r) @ L; q = np.array([Matrix(b).to_quaternion()[:] for b in B]); f = np.sign((q[1:] * q[:-1]).sum(1)); q[1:] *= np.cumprod(np.where(f == 0, 1, f))[:, None]; pb = ar.pose.bones[nm]
        for k in range(K + 1): pb.rotation_quaternion = q[k]; pb.keyframe_insert('rotation_quaternion', frame=k)
        if nm == 'pelvis' or (nm == 'root' and 'travel' in z.files):
            for k in range(K + 1): pb.location = B[k, :3, 3]; pb.keyframe_insert('location', frame=k)
    sk = bpy.data.objects['PNWolf_Body'].data.shape_keys; old = bpy.data.actions.get(f'PNWolf_{clip}_Blink'); old and bpy.data.actions.remove(old)
    if 'blink' in z.files:                                                      # eyelids are shape keys, with an action of their own
        sk.animation_data_create(); ba = bpy.data.actions.new(f'PNWolf_{clip}_Blink'); ba.use_fake_user = True; sk.animation_data.action = ba
        for k in range(K + 1):
            for e in ('PNBlink_L', 'PNBlink_R'): sk.key_blocks[e].value = float(z['blink'][ix[k]]); sk.key_blocks[e].keyframe_insert('value', frame=k)
    worst = (0, '', 0); slide = {}; low = 9
    for k in range(0, K + 1):
        M = np.zeros((len(N), 3, 4)); M[:, :, :3] = R[k]; M[:, :, 3] = X[k] - np.einsum('bij,bj->bi', R[k], J); V = np.einsum('vb,bij->vij', W, M); Q = np.einsum('vij,vj->vi', V[:, :, :3], P) + V[:, :, 3]; low = min(low, Q[:, 2].min()); st = np.linalg.norm(Q[E[:, 0]] - Q[E[:, 1]], axis=1) / L0; s999 = np.quantile(st[big], .999)
        if s999 > worst[0]: worst = (s999, k, st[big].max())
        for f in ('forepaw_l', 'forepaw_r', 'hindpaw_l', 'hindpaw_r'):
            if z[f'plant_{f}'][ix[k]]: v = (W[:, N.index(f)] > .9) & (P[:, 2] < P[W[:, N.index(f)] > .9, 2].min() + .006); slide.setdefault(f, []).append((k, *(Q[v].mean(0)[:2] + z['way'][:2] * float(z['speed']) * k / 30)))
    msg = []
    for f, v in slide.items():                                                  # frame to frame, inside one stand
        v = np.array(v); g = np.split(v, np.nonzero(np.diff(v[:, 0]) > 1)[0] + 1); msg.append(f"{f} {max(np.linalg.norm(x[:, 1:] - x[0, 1:], axis=1).max() for x in g) * CM:.2f}")
    print(f'{clip}: {K} frames | sole of the skin slides while standing, cm:', ', '.join(msg), f'| lowest skin {low * CM:.2f} cm | stretch p99.9 {worst[0]:.2f}, max {worst[2]:.2f} at frame {worst[1]}')
bpy.ops.wm.save_as_mainfile(filepath=str(out))
