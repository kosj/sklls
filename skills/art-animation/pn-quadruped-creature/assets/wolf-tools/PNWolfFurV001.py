# Grows the wolf's fur on the game mesh in its rest pose: long mane, back, tail, chest and belly hair, short hair elsewhere, none on nose, lips, soles.
#   blender --factory-startup -b -P PNWolfFurV001.py -- <Wolf3DV001 dir> <out dir> [--strands 60000] [--points 8] [--preview Side,Q,Face] [--seed 7] [--head HeadBoss]
# Every strand walks over the skin along a flow field (bone directions blended by the skin weights), is lifted off it, bends down with
# gravity and is drawn towards the tip of its clump. Its colour is the skin texture at the root, darker at the root and lighter at the tip.
# Out: PNWolf_Fur.npz (Blender frame, cm) and PNWolf_Fur.usda (Unreal component space with Y negated, cm: primvars groom_color, groom_root_uv, widths).
import bpy, sys, os, math, time, json
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = (os.path.abspath(q).replace(os.sep, '/') for q in a[:2]); os.makedirs(OUT, exist_ok=True); T0 = time.time()
arg = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d
N, K, R = arg('--strands', 60000), arg('--points', 8), np.random.default_rng(arg('--seed', 7)); CM = 113.6
ss = lambda x, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - lo) / (hi - lo), 0, 1)); unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
r = np.load(SRC + '/RigV001/PNWolf_RiggedV001.npz'); g = np.load(SRC + '/GameV001/PNWolf_UnwrapV001.npz'); P, F, W, reg, uv = r['P'] * CM, r['F'].astype(int), r['W'].astype(float), r['region'], g['uv']; nm = [str(x) for x in r['names']]; H, T = r['head'] * CM, r['tail'] * CM
fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); area = np.linalg.norm(fn, axis=1) / 2; VN = np.zeros_like(P); [np.add.at(VN, F[:, k], fn) for k in range(3)]; VN = unit(VN)
w = lambda *k: W[:, [nm.index(x) for x in k]].sum(1)
# flow: which way the hair lies, one direction per bone (the head's hair runs back from the nose, the body's to the tail, the legs' down to the paws)
B = np.zeros((len(nm), 3))
for i, k in enumerate(nm):
    d = unit(T[i] - H[i])
    if k.startswith(('pelvis', 'spine', 'neck', 'head', 'jaw', 'tongue', 'eye')): d = -d + np.array([0, .0, -.12 if k.startswith(('head', 'jaw')) else -.38])
    elif k.startswith('scapula'): d = np.array([0, .75, -.65])
    elif k.startswith(('upperarm', 'thigh')): d = d + np.array([0, .38, 0])
    B[i] = unit(d)
flow = W @ B
x, y, z = P.T; nx, ny, nz = VN.T; top = ss(nz, .25, .85); back = ss(np.interp(y, [18, 30, 60, 100], [0, .6, 1, 1]), 0, 1); neck = np.clip(w('neck_01', 'neck_02') + .55 * w('spine_03', 'scapula_l', 'scapula_r'), 0, 1); body = w('pelvis', 'spine_01', 'spine_02', 'spine_03')
leg = np.isin(np.arange(len(P)), np.unique(F[np.isin(reg, (2, 3, 4, 5))])).astype(float); tail = w('tail_01', 'tail_02', 'tail_03', 'tail_04'); head = w('head', 'jaw'); ear = w('ear_l', 'ear_r')
# length in cm at every vertex
L = 2.1 + 1.1 * ss(z, 58, 72)
strip = ss(nz, .35, .85) * ss(8 - np.abs(x), 0, 5); L += strip * np.interp(y, [14, 22, 34, 46, 58, 80, 100, 108], [2.5, 5.5, 6.8, 6.0, 3.6, 2.6, 3.0, 4.0])      # the pale stripe from the crown to the tail: longest over the withers
side = (1 - top) * ss(y, 14, 22) * (1 - ss(y, 40, 52)) * ss(z, 50, 58); L = np.maximum(L, 6.4 * side)      # sides of the neck and shoulder
chest = ss(-ny, .1, .7) * ss(y, 14, 20) * (1 - ss(y, 40, 46)) * ss(z, 44, 52) * (1 - ss(z, 66, 74)); L = np.maximum(L, 5.6 * chest); throat = ss(-nz, .1, .7) * ss(y, 6, 14) * (1 - ss(y, 34, 44)) * ss(z, 48, 54); L = np.maximum(L, 5.0 * throat)
ribs = ss(np.abs(x), 5, 8) * ss(y, 50, 58) * (1 - ss(y, 80, 88)) * ss(z, 46, 52) * (1 - ss(z, 66, 71)); L *= 1 - .45 * ribs      # thin over the ribs, so that they stay visible
belly = ss(-nz, .2, .75) * ss(y, 42, 52) * (1 - ss(y, 84, 92)) * ss(z, 40, 46); L = np.maximum(L, 3.6 * belly)
rump = ss(ny, .3, .8) * ss(y, 92, 100) * ss(z, 38, 50); L = np.maximum(L, 4.2 * rump)
L = L * (1 - tail) + tail * np.interp(z, [15, 24, 45, 62, 72], [5.0, 6.5, 7.0, 5.2, 3.8])
down = np.clip((48 - z) / 40, 0, 1); lo = np.interp(z, [0, 4, 12, 30, 44, 52], [.35, .55, .8, 1.0, 1.7, 2.4]); lo += 1.7 * ss(ny, .25, .8) * ss(z, 12, 22); L = np.where(leg > 0, lo, np.minimum(L, np.where(z < 52, np.maximum(lo, L * ss(z, 38, 52)), L)))      # feathers behind the legs
fy = y; face = .38 + 1.0 * ss(fy, 0, 8) + 1.6 * ss(fy, 9, 16) * ss(nz, .2, .8) + 3.6 * ss(np.abs(x), 5.5, 8.5) * ss(fy, 7, 13) * (1 - ss(z, 74, 79)) + 1.8 * ss(-nz, .3, .8) * ss(fy, 5, 12); L = L * (1 - head) + head * face
L = L * (1 - ear) + ear * (1.0 + .5 * ss(-ny, .1, .6)); L = np.clip(L, .3, 10)
nose = ss(2.6 - np.linalg.norm(P - np.array([0, -6.0, 66.2]), axis=1), 0, .8); bare = nose.copy(); [bare.__setitem__(np.unique(F[reg == q]), 1.) for q in (6, 10, 11)]
eye = np.minimum(np.linalg.norm(P - r['head'][nm.index('eye_l')] * CM, axis=1), np.linalg.norm(P - r['head'][nm.index('eye_r')] * CM, axis=1)); bare = np.maximum(bare, ss(2.0 - eye, 0, .5)); L *= .35 + .65 * ss(eye, 1.8, 4.5)
# density: fewer but longer strands where the hair is long; the very short hair of muzzle and paws mostly stays in the texture
dens = (1 - bare) * (.35 + .65 * ss(L, .5, 1.6)) * (1 + .5 * ss(L, 3, 6)); pf = area * dens[F].mean(1) * ~np.isin(reg, (6, 10, 11)); f = R.choice(len(F), N, p=pf / pf.sum())
b = R.random((N, 2)); s_ = np.sqrt(b[:, :1]); bc = np.concatenate([1 - s_, s_ * (1 - b[:, 1:]), s_ * b[:, 1:]], 1); at = lambda A: np.einsum('ij,ij...->i...', bc, A[F[f]])
X, n0, ln, tuv = at(P), unit(at(VN)), at(L), np.einsum('ij,ijk->ik', bc, uv[f]); hd = np.isin(reg[f], (7, 8, 9, 10, 11)); print('roots', round(time.time() - T0, 1), 'hair/cm2', round(N / area.sum(), 1))
# clumps: every root follows the nearest of a sparser set, whose spacing grows with the length
order = np.arange(N); share = np.clip(.055 / (.25 + .18 * ln), .012, .10); cc = order[R.random(N) < share]; kd = KDTree(len(cc)); [kd.insert(X[i], j) for j, i in enumerate(cc)]; kd.balance(); cl = cc[np.array([kd.find(p)[1] for p in X])]
jit = R.normal(size=(N, 3)); own = R.normal(size=(N, 3)); ln = ln * np.exp(.10 * R.normal(size=N)) * np.exp(.10 * R.normal(size=N))[cl]; fly = R.random(N) < .035; ln[fly] *= 1.12
tree = BVHTree.FromPolygons([tuple(p) for p in P], [tuple(t) for t in F]); Q = np.empty((N, K, 3)); Q[:, 0] = X - n0 * .08; seg = ln / (K - 1); lift = np.radians(np.interp(ln, [.3, 1.5, 4, 8], [24, 30, 34, 38])) + .10 * R.normal(size=N)[cl] + .05 * R.normal(size=N); lift[fly] += .22
p, nn, fl = Q[:, 0].copy(), n0.copy(), at(flow); prev = None
for k in range(1, K):
    t = (k - 1) / (K - 2); fl2 = unit(fl - nn * (fl * nn).sum(1, keepdims=True)); fl2 = unit(fl2 + .16 * jit[cl] + .07 * own); al = lift * (1 - .82 * t); d = fl2 * np.cos(al)[:, None] + nn * np.sin(al)[:, None]; d[:, 2] -= .030 * ln * t      # gravity
    d = unit(d) if prev is None else unit(.55 * unit(d) + .45 * prev); prev = d; q = p + d * seg[:, None]
    hit = [tree.find_nearest(Vector(v)) for v in q]; loc = np.array([h[0] for h in hit]); fi = np.array([h[2] for h in hit]); nf = unit(VN[F[fi]].mean(1)); hgt = ((q - loc) * nf).sum(1); need = np.minimum(.10 + .22 * np.arange(K)[k] * seg, .9); q = q + nf * np.maximum(need - hgt, 0)[:, None]
    Q[:, k] = p = q; nn, fl = unit(nn * .4 + nf * .6), flow[F[fi]].mean(1)
tt = np.linspace(0, 1, K)[None, :, None]; off = Q[cl] - Q; pull = np.interp(ln, [.6, 2, 6], [.15, .42, .60]); pull[fly] = .05; stretch = np.linspace(0, 1, K)
Q = Q + off * (pull[:, None] * stretch ** 1.4)[:, :, None] * np.minimum(1, 1.6 * ln / np.maximum(np.linalg.norm(off[:, -1], axis=1), 1e-6))[:, None, None]; ph = R.random(N) * 6.283; Q += (own * (.035 * ln)[:, None])[:, None] * (np.sin(ph[:, None] + tt[:, :, 0] * 5) * tt[:, :, 0])[:, :, None]; print('strands', round(time.time() - T0, 1))
def tex(name):
    im = bpy.data.images.load(f'{SRC}/GameV001/Textures/T_PNWolf_{name}_BC.png'); im.colorspace_settings.name = 'Non-Color'; q = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(q); q = q.reshape(im.size[1], im.size[0], 4)[..., :3]; return np.where(q <= .04045, q / 12.92, ((q + .055) / 1.055) ** 2.4)
HEAD = arg('--head', 'Head'); TX = [tex('Body'), tex(HEAD)]; pick = lambda im, q: im[np.clip((q[:, 1] * im.shape[0]).astype(int), 0, im.shape[0] - 1), np.clip((q[:, 0] * im.shape[1]).astype(int), 0, im.shape[1] - 1)]
col = np.where(hd[:, None], pick(TX[1], tuv), pick(TX[0], tuv)); col = .72 * col + .28 * col[cl]; lum = col.mean(1, keepdims=True); lng = ss(ln, 1.5, 5)[:, None]
tone = np.exp(.16 * R.normal(size=(N, 1)) + .12 * R.normal(size=(N, 1))[cl]); dark = (R.random((N, 1)) < .16 * lng); ramp = np.linspace(0, 1, K)[None, :, None]; rootk = 1 - .50 * lng[:, None]; tipk = 1 + .32 * lng[:, None]
C = col[:, None] * tone[:, None] * (rootk + (tipk - rootk) * ss(ramp, .05, .75)); C = np.where(dark[:, None], C * (1 - .55 * ss(ramp, .5, 1)), C); C = np.clip(C, .003, .85)      # banded guard hairs: some end in black
rad = np.interp(ln, [.5, 2, 6], [.022, .032, .044])[:, None] * (1 - .82 * np.linspace(0, 1, K)[None] ** 1.6); rad[:, 0] *= .8
np.savez_compressed(OUT + '/PNWolf_Fur.npz', Q=Q.astype(np.float32), C=C.astype(np.float32), rad=rad.astype(np.float32), uv=tuv.astype(np.float32), head=hd, length=ln.astype(np.float32), clump=cl)
U = np.stack([-Q[..., 1], Q[..., 0], Q[..., 2]], -1);      # Unreal component space with Y negated: the engine's USD reader negates it again (left out, the fur lands mirrored)
v3 = lambda A, d: ','.join('(' + ','.join(f'{c:.{d}f}' for c in q) + ')' for q in A.reshape(-1, A.shape[-1]).tolist())
# the engine only reads float3 or vector3f here: a color3f primvar is dropped without a word and the fur turns black
with open(OUT + '/PNWolf_Fur.usda', 'w') as fh:
    fh.write('#usda 1.0\n(\n defaultPrim = "PNWolfFur"\n metersPerUnit = 0.01\n upAxis = "Z"\n)\ndef Xform "PNWolfFur" (\n prepend apiSchemas = ["GroomAPI"]\n)\n{\ndef BasisCurves "Strands"\n{\n uniform token type = "linear"\n uniform token wrap = "nonperiodic"\n')
    fh.write(f' int[] curveVertexCounts = [{",".join([str(K)] * N)}]\n point3f[] points = [{v3(U, 3)}]\n float[] widths = [{",".join(f"{q:.4f}" for q in (rad * 2).ravel().tolist())}] (\n  interpolation = "vertex"\n )\n')
    fh.write(f' float3[] primvars:groom_color = [{v3(C, 4)}] (\n  interpolation = "vertex"\n )\n texCoord2f[] primvars:groom_root_uv = [{v3(tuv, 5)}] (\n  interpolation = "uniform"\n )\n}}\n}}\n')
print('files', round(time.time() - T0, 1)); json.dump(dict(strands=N, points=K, length_p50=float(np.median(ln)), length_max=float(ln.max()), clumps=len(cc), box=[(U.reshape(-1, 3) * (1, -1, 1)).min(0).tolist(), (U.reshape(-1, 3) * (1, -1, 1)).max(0).tolist()]), open(OUT + '/PNWolf_Fur.json', 'w'))
VW = {'Side': ((1, 0, .05), (0, .58, .44), 1.42), 'Q': ((.8, -.75, .22), (0, .42, .48), 1.15), 'Face': ((.72, -.8, .12), (0, .10, .64), .46), 'Front': ((.1, -1, .06), (0, .4, .44), .95)}; views = [q for q in arg('--preview', '').split(',') if q]
if views:
    bpy.ops.wm.open_mainfile(filepath=SRC + '/RigV001/PNWolf_AnimV001.blend'); sc = bpy.context.scene; ar = bpy.data.objects['PNWolf_Rig']; ar.data.pose_position = 'REST'
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA'): bpy.data.objects.remove(o)
    if HEAD != 'Head':
        for q in bpy.data.images:
            if 'PNWolf_Head_BC' in q.filepath.replace(os.sep, '/') or 'PNWolf_Head_BC' in q.name: q.filepath = f'{SRC}/GameV001/Textures/T_PNWolf_{HEAD}_BC.png'; q.reload(); print('head texture', q.filepath)
    cu = bpy.data.hair_curves.new('fur'); cu.add_curves([K] * N); cu.points.foreach_set('position', (Q / CM).astype(np.float32).ravel()); (cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', (rad / CM).astype(np.float32).ravel()); cu.attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([C, np.ones((N, K, 1))], 2).astype(np.float32).ravel())
    o = bpy.data.objects.new('fur', cu); sc.collection.objects.link(o); m = bpy.data.materials.new('fur'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); h = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); h.model = 'CHIANG'; h.parametrization = 'COLOR'; h.inputs['Roughness'].default_value = .42; h.inputs['Radial Roughness'].default_value = .6; ab = nt.nodes.new('ShaderNodeAttribute'); ab.attribute_name = 'col'; ou = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(ab.outputs['Color'], h.inputs['Color']); nt.links.new(h.outputs[0], ou.inputs[0]); cu.materials.append(m)
    wl = sc.world or bpy.data.worlds.new('w'); sc.world = wl; wl.use_nodes = True; bg = wl.node_tree.nodes.get('Background') or wl.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (.55, .60, .68, 1); bg.inputs[1].default_value = .8; sn = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sn.data.energy = 3.4; sn.data.angle = .05; sn.rotation_euler = (math.radians(48), 0, math.radians(35)); sc.collection.objects.link(sn)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70; e = sc.render; e.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 6; e.use_persistent_data = True; e.threads_mode = 'FIXED'; e.threads = 10; e.resolution_x, e.resolution_y, e.resolution_percentage = 1100, 800, 100; sc.view_settings.view_transform = 'Standard'; e.image_settings.file_format = 'PNG'
    for q in views: dr, c, wd = VW[q]; c = Vector(c); cam.location = c + Vector(dr).normalized() * wd * 70 / 36 * 1.06; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler(); e.filepath = f'{OUT}/Fur_{q}.png'; bpy.ops.render.render(write_still=True); print(q, round(time.time() - T0, 1))
