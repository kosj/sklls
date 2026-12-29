"""CHR_003 berserker: look at the body in a pose of the game, close up, without the engine (2026-12-28).

  blender -b --factory-startup -P pnbk_char_game_pose.py -- --blend W/rig_harness.blend --clip Saved/PNBerserker/Anim/out/CarryIdle.json --frame 60 --bones W/fbx/export.json
          --out pic.png --views "x,y,z,dirx,diry,dirz,size;..." (cm, engine space: X his left, Y forward; dir = from the target to the camera) [--tex W/tex] [--dump posed.npz] [--res 700]

Read-only on the .blend. The points are moved with the same weights the exporter writes (8 heaviest), so tears and skin that comes through a strap show as they do in the game."""
import sys, json, math, numpy as np, bpy
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; arg = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d


def mats(doc, clip, frame):
    """bone name -> 4x4 of rest -> pose in engine component space"""
    names = list(doc['bones']); rest, pose = {}, {}
    def qm(q): x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    def m4(r, t): m = np.eye(4); m[:3, :3] = r; m[:3, 3] = t; return m
    for n in names: rest[n] = m4(np.array(doc['bones'][n]['r']), doc['bones'][n]['t'])
    def world(n):
        if n in pose: return pose[n]
        p = doc['bones'][n]['parent']; loc = np.linalg.inv(rest[p]) @ rest[n] if p else rest[n]; tr = clip['tracks'].get(n)
        if tr: loc = m4(qm(tr['q'][min(frame, len(tr['q']) - 1)]), tr['t'][min(frame, len(tr['t']) - 1)])
        pose[n] = (world(p) if p else np.eye(4)) @ loc; return pose[n]
    return {n: world(n) @ np.linalg.inv(rest[n]) for n in names}


if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=arg('--blend')); ob = bpy.data.objects[arg('--object', 'PNBK_Body')]; me = ob.data; n = len(me.vertices)
    get = lambda c, k, d, t=np.float32: (lambda a: (c.foreach_get(k, a), a.reshape(-1, d) if d > 1 else a)[1])(np.empty(len(c) * d, t))
    P = (get(me.shape_keys.key_blocks[0].data if me.shape_keys else me.vertices, 'co', 3).astype(float)) * [100, -100, 100]
    M = mats(json.load(open(arg('--bones'))), json.load(open(arg('--clip'))), int(arg('--frame', '0'))); gm = [M.get(g.name) for g in ob.vertex_groups]
    W = np.zeros((n, len(gm)), np.float32)
    for v in me.vertices:
        for g in v.groups:
            if gm[g.group] is not None: W[v.index, g.group] = g.weight
    top = np.argsort(-W, 1)[:, :8]; w = np.take_along_axis(W, top, 1); w /= np.maximum(w.sum(1, keepdims=True), 1e-9); A = np.array([m if m is not None else np.eye(4) for m in gm]); Ph = np.c_[P, np.ones(n)]; Q = np.zeros((n, 3))
    for k in range(8): Q += w[:, k:k + 1] * np.einsum('vij,vj->vi', A[top[:, k], :3], Ph)
    if arg('--dump'):
        np.savez(arg('--dump'), P=P, Q=Q, T=get(me.loops, 'vertex_index', 1, np.int32).reshape(-1, 3), mi=get(me.polygons, 'material_index', 1, np.int32), U=get(me.uv_layers[0].data, 'uv', 2).reshape(-1, 3, 2), W=w.astype(np.float32), top=top.astype(np.int16),
                 groups=[g.name for g in ob.vertex_groups], mats=[m.name.split('.')[0] for m in me.materials], A=A)
    if me.shape_keys: ob.shape_key_clear()
    me.vertices.foreach_set('co', (Q / [100, -100, 100]).astype(np.float32).ravel()); me.update()
    for o in bpy.data.objects:
        if o != ob: o.hide_render = True
    for m in ob.modifiers: m.show_render = False
    ob.parent = None; ob.matrix_world = __import__('mathutils').Matrix.Identity(4)
    tex = arg('--tex')
    for m in me.materials:
        nm = m.name.split('.')[0].replace('PNM_Bsk_', ''); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0], o.inputs[0]); b.inputs['Roughness'].default_value = .6; m.use_backface_culling = True
        p = '%s/PNT_Bsk_%s_D.png' % (tex, nm)
        if tex and __import__('os').path.exists(p): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(__import__('os').path.abspath(p)); nt.links.new(t.outputs[0], b.inputs['Base Color'])
        else: b.inputs['Base Color'].default_value = {'Strap': (.25, .12, .06, 1), 'Lion': (.8, .55, .15, 1)}.get(nm, (.6, .4, .3, 1))
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = False; sc.cycles.device = 'CPU'; sc.render.threads_mode = 'FIXED'; sc.render.threads = 8; r = int(arg('--res', '700')); sc.render.resolution_x = sc.render.resolution_y = r; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'Standard'; sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.use_nodes = True; sc.world.node_tree.nodes.clear(); bg = sc.world.node_tree.nodes.new('ShaderNodeBackground'); wo = sc.world.node_tree.nodes.new('ShaderNodeOutputWorld'); sc.world.node_tree.links.new(bg.outputs[0], wo.inputs[0]); bg.inputs[0].default_value = (.5, .6, .8, 1); bg.inputs[1].default_value = .5
    li = bpy.data.lights.new('sun', 'SUN'); li.energy = 3.2; li.angle = .02; lo = bpy.data.objects.new('sun', li); sc.collection.objects.link(lo); lo.rotation_euler = Vector((.5, .8, -1.0)).to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_start = .01
    for i, v in enumerate(arg('--views').split(';')):
        x, y, z, dx, dy, dz, size = map(float, v.split(',')); t = Vector((x / 100, -y / 100, z / 100)); d = Vector((dx, -dy, dz)).normalized(); co.location = t + d * 1.5; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.ortho_scale = size / 100
        sc.render.filepath = arg('--out').replace('.png', '_%d.png' % i); bpy.ops.render.render(write_still=True)
    print('PNBK_GAME_POSE_OK', n)
