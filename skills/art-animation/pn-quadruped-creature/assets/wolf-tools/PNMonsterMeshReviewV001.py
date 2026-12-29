# Review of a generated monster mesh: numbers (JSON) and pictures, textured and clay, body turned square to the views.
# Cycles on the CPU only, so that it never takes the GPU from an engine session.
#   blender --factory-startup -b -P PNMonsterMeshReviewV001.py -- <mesh.glb|fbx|blend> <out dir> <part> [threads]
# <part>: 'numbers' (counts, welds, pieces; also saves <out>/PNMeshReview.blend, which loads faster than the GLB)
#         'Tex:Side,Front,...' or 'Clay:...'  views: Front Q1 Side Q2 Back Q3 Far Q4 Top Below HeadF HeadQ HeadS HeadFar NeckR PawsF PawsH TailL TailR TailB
# Run 'numbers' first, then several picture parts on the .blend at the same time.
import bpy, sys, json, math
import numpy as np
from pathlib import Path
from mathutils import Vector
src, out = (Path(a).resolve() for a in sys.argv[sys.argv.index('--') + 1:][:2])   # absolute: Blender puts relative render paths at the drive root
part = sys.argv[sys.argv.index('--') + 3]
threads = int(sys.argv[sys.argv.index('--') + 4]) if len(sys.argv) > sys.argv.index('--') + 4 else 4
out.mkdir(parents=True, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
if src.suffix.lower() == '.blend': bpy.ops.wm.open_mainfile(filepath=str(src))
else: (bpy.ops.import_scene.gltf if src.suffix.lower() == '.glb' else bpy.ops.import_scene.fbx)(filepath=str(src))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render]
rep = {'file': src.name, 'bytes': src.stat().st_size, 'objects': []}
lo, hi, pts = np.full(3, 1e9), np.full(3, -1e9), []
for o in meshes:
    if part != 'numbers':                                         # pictures need only the bounds
        n = len(o.data.vertices); co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', co); M = np.array(o.matrix_world)
        pts.append((co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])[::7]); continue
    m = o.data; n = len(m.vertices); co = np.empty(n * 3, np.float32); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    m.calc_loop_triangles(); t = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
    M = np.array(o.matrix_world); w = co @ M[:3, :3].T + M[:3, 3]
    lo, hi = np.minimum(lo, w.min(0)), np.maximum(hi, w.max(0))
    size = float((w.max(0) - w.min(0)).max())
    _, inv = np.unique(np.round(w / (size * 1e-6)).astype(np.int64), axis=0, return_inverse=True); inv = inv.reshape(-1)   # weld UV seams
    f = inv[t]; k = int(inv.max()) + 1
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); key = e[:, 0].astype(np.int64) * k + e[:, 1]
    u, c = np.unique(key, return_counts=True); a, b = u // k, u % k
    lab = np.arange(k)
    while True:                                                   # connected pieces: smallest label along edges, with pointer jumping
        new = lab.copy(); np.minimum.at(new, a, lab[b]); np.minimum.at(new, b, lab[a]); new = new[new]
        if np.array_equal(new, lab): break
        lab = new
    pf = np.bincount(np.unique(lab, return_inverse=True)[1].reshape(-1)[f[:, 0]]); pf = np.sort(pf)[::-1]
    v = w[t]; area = float(np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1).sum() / 2)
    rep['objects'].append({'name': o.name, 'triangles': int(len(t)), 'welded_vertices': k, 'open_edges': int((c == 1).sum()), 'edges_over_2_faces': int((c > 2).sum()),
        'pieces': int(len(pf)), 'largest_pieces_tris': pf[:8].tolist(), 'surface_area': area, 'uv_layers': len(m.uv_layers),
        'materials': [s.material.name if s.material else None for s in o.material_slots]})
rep['bounds_size_xyz'] = (hi - lo).tolist()
rep['images'] = [{'name': i.name, 'size': list(i.size)} for i in bpy.data.images if i.size[0]]
if part == 'numbers':
    (out / 'PNMeshReview.json').write_text(json.dumps(rep, indent=1), encoding='utf-8'); print(json.dumps(rep, indent=1))
    bpy.ops.wm.save_as_mainfile(filepath=str(out / 'PNMeshReview.blend')); sys.exit()
P = np.concatenate(pts); mode, names = part.split(':')
h = P[:, :2] - P[:, :2].mean(0); ax = np.linalg.eigh(h.T @ h)[1][:, 1]                       # body axis on the ground plane
u = h @ ax; z0, z1 = P[:, 2].min(), P[:, 2].max()
if P[u > np.quantile(u, .9), 2].max() < P[u < np.quantile(u, .1), 2].max(): ax, u = -ax, -u        # the head end is the higher one
if any(o.name == 'PNWolf_Body' for o in meshes): ax = np.array([0., -1.]); u = h @ ax                  # finished meshes already face -Y
yaw = math.atan2(ax[1], ax[0]) + math.pi / 2                                                  # view 'Front' looks at the head
L = u.max() - u.min(); H = z1 - z0; mid = lambda k: Vector(((P[k].min(0) + P[k].max(0)) / 2).tolist())
hd = (u > u.max() - .27 * L) & (P[:, 2] > z0 + .6 * H); low = P[:, 2] < z0 + .16 * H; cut = (u[low].min() + u[low].max()) / 2
whole = mid(slice(None)); size = float(max(L, H))
V = {'Front': (0, 6), 'Q1': (45, 10), 'Side': (90, 4), 'Q2': (135, 10), 'Back': (180, 6), 'Q3': (225, 10), 'Far': (270, 4), 'Q4': (315, 10), 'Top': (90, 89.5), 'Below': (90, -65)}
V = {k: (*v, whole, size * 1.12) for k, v in V.items()}
for k, a in (('HeadF', 0), ('HeadQ', 40), ('HeadS', 90), ('HeadFar', 270)): V[k] = (a, 4, mid(hd), L * .36)
tl = (u < u.min() + .2 * L) & (P[:, 2] > z0 + .55 * H); nk = (u > u.max() - .42 * L) & (u < u.max() - .12 * L) & (P[:, 2] > z0 + .55 * H)
V['NeckR'] = (75, 4, mid(nk), L * .36)
for k, a in (('TailL', 250), ('TailR', 110), ('TailB', 180)): V[k] = (a, 4, mid(tl), L * .34)
V['PawsF'] = (30, 14, mid(low & (u > cut)), L * .3); V['PawsH'] = (30, 14, mid(low & (u < cut)), L * .3)
s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 16; s.cycles.use_denoising = True
s.render.threads_mode = 'FIXED'; s.render.threads = threads; s.render.resolution_x = s.render.resolution_y = 720; s.render.image_settings.file_format = 'PNG'
s.view_settings.view_transform = 'Standard'; s.render.use_persistent_data = True; s.cycles.max_bounces = 3
wd = bpy.data.worlds.new('W'); s.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.55, .57, .6, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .5
cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); s.collection.objects.link(cam); s.camera = cam; cam.data.type = 'ORTHO'; cam.data.clip_end = size * 100
rig = bpy.data.objects.new('R', None); s.collection.objects.link(rig); cam.parent = rig
for rot, e in (((math.radians(50), 0, math.radians(-38)), 1.9), ((math.radians(70), 0, math.radians(60)), .5)):    # suns: same exposure at any size
    l = bpy.data.objects.new('L', bpy.data.lights.new('L', 'SUN')); s.collection.objects.link(l); l.parent = rig; l.rotation_euler = rot; l.data.energy = e; l.data.angle = .15
clay = bpy.data.materials.new('Clay'); clay.use_nodes = True; clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.32, .32, .32, 1); clay.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .6
if mode == 'Clay': bpy.context.view_layer.material_override = clay
for k in names.split(','):
    a, e, c, w = V[k]; e = math.radians(e); rig.location = c; rig.rotation_euler = (0, 0, yaw - math.radians(a)); cam.data.ortho_scale = w
    q = Vector((0, -math.cos(e), math.sin(e))) * size * 4; cam.location = q; cam.rotation_euler = (-q).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = str(out / f'{mode}_{k}.png'); bpy.ops.render.render(write_still=True)
