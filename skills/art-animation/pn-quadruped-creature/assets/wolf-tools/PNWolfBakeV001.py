# Wolf bakes, one pass per process so that passes can run side by side. Cycles on the CPU only. Raw results as .npy (float16), bottom row first.
#   blender --factory-startup -b -t N -P PNWolfBakeV001.py -- <PNWolf_UnwrapV001.blend> <RepairV001 dir> <out dir> <pass> <body|head> [size]
# passes: normal (sculpt), ao (sculpt), colorA (mirrored scan, toned), colorB (unmirrored scan), pos (position), geo (region and geometric normal of the game mesh)
import bpy, sys, time, numpy as np
from pathlib import Path
a = sys.argv[sys.argv.index('--') + 1:]; low, rep, out = (Path(x).resolve() for x in a[:3]); ps, part = a[3], a[4]; size = int(a[5]) if len(a) > 5 else {'body': 4096, 'head': 2048}[part]; out.mkdir(parents=True, exist_ok=True); T0 = time.time()
bpy.ops.wm.open_mainfile(filepath=str(low)); o = bpy.data.objects['PNWolf_Body']; s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 24 if ps == 'ao' else 1; s.cycles.use_denoising = False
m = o.data; im = bpy.data.images.new('B', size, size, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; dump = bpy.data.images.new('X', 8, 8)
for i, mt in enumerate(m.materials):                                          # the other material bakes into a throw-away image
    mt.use_nodes = True; nt = mt.node_tree; n = nt.nodes.new('ShaderNodeTexImage'); n.image = im if i == (part == 'head') else dump; nt.nodes.active = n; n.select = True
def emit(mat, link):                                                          # material shows the given socket as plain light
    mat.use_nodes = True; nt = mat.node_tree; e = nt.nodes.new('ShaderNodeEmission'); out_ = [x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL'][0]; nt.links.new(link(nt), e.inputs[0]); nt.links.new(e.outputs[0], out_.inputs[0])
hi = None
if ps in ('normal', 'ao'):
    with bpy.data.libraries.load(str(rep / 'PNWolf_SculptV002.blend')) as (f, t): t.objects = ['PNWolf_SculptV002']
    hi = t.objects[0]
elif ps in ('colorA', 'colorB'):
    nm = {'colorA': 'PNWolf_HighV001', 'colorB': 'PNWolf_ScanStraightV001'}[ps]
    with bpy.data.libraries.load(str(rep / 'PNWolf_HighV001.blend')) as (f, t): t.objects = [nm]
    hi = t.objects[0]; mt = hi.data.materials[0]; tx = mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_node; tx.image.colorspace_settings.name = 'Non-Color'; emit(mt, lambda nt: tx.outputs[0])     # stored values, no colour conversion
if hi: s.collection.objects.link(hi); hi.hide_render = False; hi.hide_set(False)
if ps == 'pos':
    for mt in m.materials: emit(mt, lambda nt: nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'])
if ps == 'geo':
    def g(nt): r = nt.nodes.new('ShaderNodeAttribute'); r.attribute_name = 'PNRegion'; r.attribute_type = 'GEOMETRY'; return r.outputs['Fac']
    for mt in m.materials: emit(mt, g)
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
if hi: hi.select_set(True)
b = s.render.bake; b.use_selected_to_active = bool(hi); b.cage_extrusion = .0045; b.max_ray_distance = .014; b.margin = 0; b.use_clear = True; kind = {'normal': 'NORMAL', 'ao': 'AO'}.get(ps, 'EMIT')
if ps == 'ao': s.world = s.world or bpy.data.worlds.new('W'); s.world.light_settings.distance = .12
print(ps, part, size, 'loaded', round(time.time() - T0, 1)); bpy.ops.object.bake(type=kind, use_selected_to_active=bool(hi), cage_extrusion=.0045, max_ray_distance=.014, margin=0, use_clear=True)
px = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(size, size, 4); np.save(out / f'{part}_{ps}.npy', px.astype(np.float32 if ps == 'pos' else np.float16)); print(ps, part, 'covered', round(float((px[:, :, 3] > .5).mean()), 3), 'sec', round(time.time() - T0, 1))
