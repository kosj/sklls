# Reads a rigged or animated GLB from VARCO 3D: bones, skin weights, clip length, and per frame the bone matrices and heads. Writes one .npz and prints a short table.
#   blender --factory-startup -b -P PNWolfRigInspectV001.py -- <in.glb> <out.npz>
import bpy, sys, numpy as np
from pathlib import Path
a = sys.argv[sys.argv.index('--') + 1:]; src, out = Path(a[0]).resolve(), Path(a[1]).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(); bpy.ops.import_scene.gltf(filepath=str(src), bone_heuristic='TEMPERANCE'); sc = bpy.context.scene
arm = [x for x in bpy.data.objects if x.type == 'ARMATURE'][0]; ms = [x for x in bpy.data.objects if x.type == 'MESH' and x.find_armature() == arm]; print('objects', [(x.name, x.type, [round(v, 4) for v in x.matrix_world.to_scale()]) for x in bpy.data.objects])
B = arm.data.bones; names = [b.name for b in B]; par = np.array([names.index(b.parent.name) if b.parent else -1 for b in B]); W = arm.matrix_world; rest = np.array([W @ b.matrix_local for b in B]); tail = np.array([(W @ b.tail_local)[:] for b in B])
P, F, S = [], [], []; base = 0
for o in ms:
    m = o.data; m.calc_loop_triangles(); p = np.array([(o.matrix_world @ v.co)[:] for v in m.vertices]); f = np.array([t.vertices[:] for t in m.loop_triangles]); w = np.zeros((len(p), len(names)), np.float32); gi = {g.index: names.index(g.name) for g in o.vertex_groups if g.name in names}
    for v in m.vertices:
        for g in v.groups:
            if g.group in gi: w[v.index, gi[g.group]] = g.weight
    P.append(p); F.append(f + base); S.append(w); base += len(p)
P, F, S = np.concatenate(P), np.concatenate(F), np.concatenate(S); acts = list(bpy.data.actions); fps = sc.render.fps / sc.render.fps_base; print('mesh', len(P), 'triangles', len(F), 'min', P.min(0).round(3), 'max', P.max(0).round(3), '| fps', fps, '| actions', [(x.name, [round(v, 2) for v in x.frame_range]) for x in acts])
print('weight sum min/max', S.sum(1).min().round(3), S.sum(1).max().round(3), 'bones per vertex max', int((S > 1e-4).sum(1).max()))
pose = np.zeros((0, len(names), 4, 4))
if acts:
    if not arm.animation_data.action: arm.animation_data.action = acts[0]
    r = arm.animation_data.action.frame_range; fr = range(int(np.floor(r[0])), int(np.ceil(r[1])) + 1); pose = []
    for f in fr: sc.frame_set(f); pose.append([np.array(W @ arm.pose.bones[n].matrix) for n in names])
    pose = np.array(pose); print('frames', len(pose), 'seconds', round((len(pose) - 1) / fps, 4))
for i, n in enumerate(names): print(f'{i:3d} {n:28s} parent {par[i]:3d} head {rest[i][:3, 3].round(3)} share {S[:, i].sum() / len(P):.4f}')
np.savez(out, P=P, F=F, S=S, names=np.array(names), parent=par, rest=rest, tail=tail, pose=pose, fps=fps)
