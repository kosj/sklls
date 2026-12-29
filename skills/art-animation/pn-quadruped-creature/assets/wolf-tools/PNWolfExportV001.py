# Writes the wolf and its clips as FBX for Unreal, plus the poses Unreal has to reproduce (PNWolf_Export.json).
#   blender --factory-startup -b -P PNWolfExportV001.py -- <RigV001 dir> <out dir> [--clips Walk,Run] [--no-mesh]
# The game expects a wolf that looks along +X (no yaw is set for M_WOLF) in centimetres, so both are baked into bones, keys and skin: front -Y becomes +X, 1 unit becomes 113.6 cm.
# HitGame is the 0.15 s additive flinch of the game's hit slot: neck, head and tail of HitFront, ears and jaw of Bite. No legs, so the feet stay where the clip below puts them.
import bpy, sys, json, math, time, numpy as np
from pathlib import Path
from mathutils import Matrix
T0 = time.time(); a = sys.argv[sys.argv.index('--') + 1:]; D, O = Path(a[0]).resolve(), Path(a[1]).resolve(); O.mkdir(parents=True, exist_ok=True); CM = 113.6
bpy.ops.wm.open_mainfile(filepath=str(D / 'PNWolf_AnimV001.blend')); sc = bpy.context.scene; ar = bpy.data.objects['PNWolf_Rig']; meshes = [o for o in sc.objects if o.type == 'MESH' and o.parent == ar]
rg = np.load(D / 'PNWolf_RiggedV001.npz'); N = [str(n) for n in rg['names']]; par = rg['parent']; J = rg['head']; ix = N.index
clip = lambda c: np.load(D / f'PNWolf_Clip_{c}.npz'); LOOP = {'Idle', 'IdleGame', 'Walk', 'Run', 'Gallop', 'StrafeL', 'StrafeR', 'TrotL', 'TrotR', 'SpinL', 'SpinR'}
CLIPS = [x.name[7:] for x in bpy.data.actions if x.name.startswith('PNWolf_') and not x.name.endswith('_Blink')] + ['HitGame']
want = a[a.index('--clips') + 1].split(',') if '--clips' in a else CLIPS; ue = lambda p: np.stack([-p[..., 1], -p[..., 0], p[..., 2]], -1) * CM          # joints in our frame -> Unreal component space

# ---- the flinch, as a pose track over the standing pose
hf, bi = clip('HitFront'), clip('Bite'); rel = lambda z, t, i: (z['R'][t, par[i]].T @ z['R'][t, i])
part = {**{b: (hf, .30, 1.) for b in ('neck_01', 'neck_02', 'head')}, 'tail_01': (hf, .133, .6), 'ear_l': (bi, .35, .8), 'ear_r': (bi, .35, .8), 'jaw': (bi, .35, .5)}
delta = {b: Matrix((rel(z, 0, ix(b)).T @ rel(z, int(t * 120), ix(b))).tolist()).to_quaternion() for b, (z, t, w) in part.items()}; ENV = [0, .55, 1, 1, .85, .65, .42, .22, .07, 0]
R0, X0 = hf['R'][0], hf['X'][0]; HR = np.zeros((10, 38, 3, 3)); HX = np.zeros((10, 38, 3))
for k, e in enumerate(ENV):
    for i, b in enumerate(N):
        p = par[i]
        if p < 0: HR[k, i], HX[k, i] = R0[i], X0[i]; continue
        L = R0[p].T @ R0[i]
        if b in part: q = delta[b].copy(); q = Matrix.Identity(3).to_quaternion().slerp(q, e * part[b][2]); L = L @ np.array(q.to_matrix())
        HR[k, i] = HR[k, p] @ L; HX[k, i] = HX[k, p] + HR[k, p] @ R0[p].T @ (X0[i] - X0[p])
rest = np.array([np.array(ar.data.bones[n].matrix_local) for n in N])
for b in ar.pose.bones: b.rotation_mode = 'QUATERNION'
if 'HitGame' in want:
    act = bpy.data.actions.new('PNWolf_HitGame'); act.use_fake_user = True; ar.animation_data.action = act
    for i, nm in enumerate(N):
        p = par[i]; G = lambda k, j: np.block([[HR[k, j] @ rest[j][:3, :3], HX[k, j][:, None]], [np.zeros((1, 3)), 1]]); r = rest[i] if p < 0 else np.linalg.inv(rest[p]) @ rest[i]; pb = ar.pose.bones[nm]
        for k in range(10):
            B = np.linalg.inv(r) @ (G(k, i) if p < 0 else np.linalg.inv(G(k, p)) @ G(k, i)); pb.rotation_quaternion = Matrix(B.tolist()).to_quaternion(); pb.keyframe_insert('rotation_quaternion', frame=k)
            if nm == 'pelvis': pb.location = B[:3, 3]; pb.keyframe_insert('location', frame=k)

# ---- centimetres and the +X front, baked
ar.animation_data.action = None
for b in ar.pose.bones: b.matrix_basis = Matrix.Identity(4)
turn = Matrix.Rotation(math.radians(90), 4, 'Z'); S = turn @ Matrix.Scale(CM, 4); bpy.ops.object.select_all(action='DESELECT')
for m in meshes: assert max(abs(x) for r in (m.matrix_world - Matrix.Identity(4)) for x in r) < 1e-6, m.name
ar.data.transform(S)                                                             # bones keep their roll
for m in meshes:
    m.data.transform(S, shape_keys=True); m.matrix_parent_inverse = Matrix.Identity(4); m.matrix_basis = Matrix.Identity(4)
def curves(x):
    return [f for l in x.layers for s in l.strips for b in s.channelbags for f in b.fcurves]
for x in bpy.data.actions:
    if x.name.startswith('PNWolf_') and not x.name.endswith('_Blink'):
        for f in curves(x):
            if f.data_path.endswith('.location'):
                for k in f.keyframe_points: k.co.y *= CM; k.handle_left.y *= CM; k.handle_right.y *= CM
                f.update()
sc.unit_settings.scale_length = .01; bpy.context.view_layer.update()
hz = [(m.name, max(v.co.z for v in m.data.vertices)) for m in meshes]; print('PNWOLF top of the skin, cm:', hz[0], '| head bone', tuple(round(x, 2) for x in ar.data.bones['head'].head_local))
want_rest = {n: ue(J[i]).round(4).tolist() for i, n in enumerate(N)}
err = max((np.array(ar.data.bones[n].head_local) * [1, -1, 1] - want_rest[n]).__abs__().max() for n in N); print('PNWOLF rest joints against the rig file, cm:', round(err, 4)); assert err < .02

COMMON = dict(use_selection=True, object_types={'ARMATURE', 'MESH'}, global_scale=1, apply_unit_scale=False, apply_scale_options='FBX_SCALE_NONE', axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False,
              mesh_smooth_type='FACE', use_tspace=True, use_mesh_modifiers=False, add_leaf_bones=False, use_armature_deform_only=False, armature_nodetype='NULL', path_mode='STRIP', embed_textures=False)
def pick(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = ar
ar.name = 'Armature'; old = json.loads((O / 'PNWolf_Export.json').read_text()) if (O / 'PNWolf_Export.json').exists() else {}; doc = {'rest': want_rest, 'clips': old.get('clips', {})}
if '--no-mesh' not in a: pick([ar] + meshes); bpy.ops.export_scene.fbx(filepath=str(O / 'PNSK_Wolf.fbx'), bake_anim=False, **COMMON)
for c in want:
    act = bpy.data.actions['PNWolf_' + c]; ar.animation_data.action = act; act.slots and setattr(ar.animation_data, 'action_slot', act.slots[0]); n = int(round(act.frame_range[1])); fps = 60 if c == 'HitGame' else 30
    sc.render.fps = fps; sc.frame_start, sc.frame_end = 0, n; sc.frame_set(0); pick([ar])
    bpy.ops.export_scene.fbx(filepath=str(O / f'PNAS_Wolf_{c}.fbx'), bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True, bake_anim_step=1, bake_anim_simplify_factor=0, **COMMON)
    if c == 'HitGame': X = HX; at = list(range(10)); row = {}
    else:
        z = clip(c); m = len(z['X']); one = 'once' in z.files and bool(z['once']); at = np.round(np.arange(n + 1) * (m - 1) / n).astype(int) if one else np.round(np.arange(n + 1) * m / n).astype(int) % m; X = z['X'][at]; row = {'speed_cms': float(z['speed']) * CM if float(z['speed']) < 10 else float(z['speed'])}
        if 'blink' in z.files: row['blink'] = [round(float(z['blink'][i]), 4) for i in at]
        if 'travel' in z.files: row['travel'] = True
    ks = sorted({0, n // 5, 2 * n // 5, n // 2, 3 * n // 4, n}); row.update(fps=fps, frames=n, seconds=n / fps, loop=c in LOOP, additive=c == 'HitGame', check={str(k): ue(X[k]).round(3).tolist() for k in ks}); doc['clips'][c] = row
doc['names'] = N; (O / 'PNWolf_Export.json').write_text(json.dumps(doc)); print('PNWOLF_EXPORT_DONE', len(want), 'clips', round(time.time() - T0, 1), 's')
