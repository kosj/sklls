# Close-up views of a work .blend (read-only: never saves the file).
#   PNRunBlenderV001.ps1 -Script <this> -ScriptArgs '--blend','<file.blend>','--out','<dir>','--object','PNBK_High','--views','face,face34,...'
# Workbench, textured + cavity. A view = target box centre, size (m), camera direction, optional clip plane (section).
# Character faces -Y, Z up, metres; character's own right is -X.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


blend = arg('--blend')
out = arg('--out')
name = arg('--object', 'PNBK_High')
color = arg('--color', 'TEXTURE')
prefix = arg('--prefix', 'view')
wanted = arg('--views', 'all')
os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=blend)
scene = bpy.context.scene
obj = bpy.data.objects[name]
for o in scene.objects:
    o.hide_render = o is not obj
me = obj.data
co = np.empty(len(me.vertices) * 3, dtype=np.float32)
me.vertices.foreach_get('co', co)
co = co.reshape(-1, 3)
top = float(co[:, 2].max())
hand_l = co[co[:, 0] > co[:, 0].max() - 0.20]
hand_r = co[co[:, 0] < co[:, 0].min() + 0.20]
cl = hand_l.mean(axis=0)
cr = hand_r.mean(axis=0)
head = co[co[:, 2] > top - 0.32]
ch = np.array([0.0, float(np.median(head[:, 1])), top - 0.20])

# name: (centre, size, camera direction from target, section or None)
views = {
    'full_left': ((0, 0.1, 1.0), 2.1, (1, 0, 0), None),
    'full_right': ((0, 0.1, 1.0), 2.1, (-1, 0, 0), None),
    'full_top': ((0, 0.1, 1.0), 2.1, (0, 0, 1), None),
    'face': (ch, 0.36, (0, -1, 0), None),
    'face34': (ch, 0.36, (0.7, -0.75, 0.05), None),
    'head_side': (ch, 0.40, (1, 0, 0), None),
    'head_back': (ch, 0.40, (0, 1, 0.2), None),
    'handl_top': (cl, 0.26, (0, 0, 1), None),
    'handl_palm': (cl, 0.26, (0, 0, -1), None),
    'handl_front': (cl, 0.26, (0, -1, 0), None),
    'handl_back': (cl, 0.26, (0, 1, 0), None),
    'handl_top_front': (cl, 0.22, (0.2, -0.7, 0.7), None),
    'handl_top_back': (cl, 0.22, (0.2, 0.7, 0.7), None),
    'handr_top': (cr, 0.26, (0, 0, 1), None),
    'handr_front': (cr, 0.26, (0, -1, 0), None),
    'chest': ((0, 0, 1.42), 0.62, (0, -1, 0), None),
    'pauldron': ((-0.27, 0, 1.55), 0.50, (-0.6, -0.8, 0.2), None),
    'back': ((0, 0, 1.40), 0.70, (0, 1, 0), None),
    'skirt_front': ((0, 0, 0.88), 0.62, (0, -1, 0), None),
    'skirt_back': ((0, 0, 0.88), 0.62, (0, 1, 0), None),
    'skirt_below': ((0, 0, 0.75), 0.75, (0, 0, -1), ('z', 0.55, 'above')),
    'section_hip': ((0, 0, 0.80), 0.75, (0, 0, 1), ('z', 0.90, 'below')),
    'section_thigh': ((0, 0, 0.70), 0.75, (0, 0, 1), ('z', 0.74, 'below')),
    'boots': ((0, 0, 0.22), 0.85, (0.4, -1, 0.2), None),
}
if wanted != 'all':
    views = {k: v for k, v in views.items() if k in wanted.split(',')}

scene.render.engine = 'BLENDER_WORKBENCH'
sh = scene.display.shading
sh.light = 'STUDIO'
sh.color_type = color
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.show_backface_culling = False
scene.world = scene.world or bpy.data.worlds.new('w')
scene.world.color = (0.35, 0.35, 0.36)
scene.render.resolution_x = scene.render.resolution_y = int(arg('--res', '1200'))
cam_data = bpy.data.cameras.new('cam')
cam_data.type = 'ORTHO'
cam = bpy.data.objects.new('cam', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
FAR = 6.0
for key, (centre, size, d, section) in views.items():
    centre = Vector([float(x) for x in centre])
    d = Vector(d).normalized()
    cam_data.ortho_scale = size
    cam.location = centre + d * FAR
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam_data.clip_start = 0.01
    cam_data.clip_end = 20
    if section:
        # near clip plane as the cutting plane (camera looks along the section axis)
        axis, value, side = section
        cam_data.clip_start = abs(cam.location['xyz'.index(axis)] - value)
    scene.render.filepath = os.path.join(out, '%s_%s.png' % (prefix, key))
    bpy.ops.render.render(write_still=True)

# numeric section: outline spans per height, to know where the skirt closes and how thick the fused cloth is
info = {}
for z in [0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 1.00, 1.05, 1.10, 1.15]:
    s = co[np.abs(co[:, 2] - z) < 0.004]
    core = s[np.abs(s[:, 0]) < 0.45]
    if len(core):
        near0 = core[np.abs(core[:, 0]) < 0.02]
        info['%.2f' % z] = dict(n=int(len(core)), x=[round(float(core[:, 0].min()), 3), round(float(core[:, 0].max()), 3)],
                                y=[round(float(core[:, 1].min()), 3), round(float(core[:, 1].max()), 3)],
                                y_at_mid=sorted(set(round(float(v), 2) for v in near0[:, 1])))
with open(os.path.join(out, '%s_sections.json' % prefix), 'w', encoding='utf8') as f:
    json.dump(dict(sections=info, head=ch.tolist(), hand_l=cl.tolist(), hand_r=cr.tolist()), f, indent=1)
print('PNBK_VIEW_OK', len(views))
