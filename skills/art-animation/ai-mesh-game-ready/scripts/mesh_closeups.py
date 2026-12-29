#!/usr/bin/env python3
"""GLB를 부위별로 확대해 찍고, 뒤집힌 면을 색으로 표시한다. 깨진 끝단·구멍·속이 비어 보이는 곳을 찾을 때 쓴다.

  blender -b -P mesh_closeups.py -- IN.glb OUT_DIR [--rows 5] [--size 480] [--max-flipped 0.5] [--clay]
  python3 mesh_closeups.py -- IN.glb OUT_DIR                (pip bpy)

빨강 = 면의 뒷면이 보임(구멍으로 속이 보이거나 면이 뒤집힘), 노랑 = 노멀이 면과 어긋남.
갑옷 안쪽처럼 원래 뒷면이 보이는 곳도 빨갛다. 빨강이 바깥에서 띠나 점으로 보이면 고칠 곳이다.
--clay는 색 표시 없이 회색으로만 찍는다. 두 가지를 함께 봐야 음영 문제와 모양 문제를 구분할 수 있다.
세 모서리의 노멀이 모두 면과 반대인 삼각형이 --max-flipped(%)를 넘으면 종료 코드 1. 스키닝된 모델은 바인드 포즈로 찍는다.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
opt = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
src, out = a[0], Path(a[1])
rows, size, limit, clay = opt('--rows', 5), opt('--size', 480), opt('--max-flipped', 0.5), '--clay' in a
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene
for o in sc.objects:
    if o.type == 'ARMATURE':
        o.data.pose_position = 'REST'
bpy.context.view_layer.update()

m = bpy.data.materials.new('diag')
m.use_nodes = True
t = m.node_tree
t.nodes.clear()
N, L = t.nodes.new, t.links.new
end, geo, dif, glo, mix = N('ShaderNodeOutputMaterial'), N('ShaderNodeNewGeometry'), N('ShaderNodeBsdfDiffuse'), N('ShaderNodeBsdfGlossy'), N('ShaderNodeMixShader')
dif.inputs[0].default_value = (.5, .5, .54, 1)
glo.inputs['Roughness'].default_value = .35
mix.inputs[0].default_value = .25
L(dif.outputs[0], mix.inputs[1])
L(glo.outputs[0], mix.inputs[2])
cur = mix.outputs[0]


def paint(cur, fac, col):
    e, x = N('ShaderNodeEmission'), N('ShaderNodeMixShader')
    e.inputs[0].default_value = (*col, 1)
    L(fac, x.inputs[0])
    L(cur, x.inputs[1])
    L(e.outputs[0], x.inputs[2])
    return x.outputs[0]


if not clay:
    dot, lt = N('ShaderNodeVectorMath'), N('ShaderNodeMath')
    dot.operation, lt.operation = 'DOT_PRODUCT', 'LESS_THAN'
    L(geo.outputs['Normal'], dot.inputs[0])
    L(geo.outputs['True Normal'], dot.inputs[1])
    L(dot.outputs['Value'], lt.inputs[0])
    lt.inputs[1].default_value = .15
    cur = paint(cur, lt.outputs[0], (1, .75, 0))
    cur = paint(cur, geo.outputs['Backfacing'], (1, .03, .03))
L(cur, end.inputs[0])

pts, bad, total = [], 0, 0
for o in [x for x in sc.objects if x.type == 'MESH']:
    me = o.data
    me.materials.clear()
    me.materials.append(m)
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    if not n:
        continue
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    vi, li = np.empty(n * 3, int), np.empty(n * 3, int)
    me.loop_triangles.foreach_get('vertices', vi)
    me.loop_triangles.foreach_get('loops', li)
    cn = np.empty(len(me.loops) * 3)
    me.corner_normals.foreach_get('vector', cn)
    p = co[vi.reshape(-1, 3)]
    f = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    d = (cn.reshape(-1, 3)[li.reshape(-1, 3)] * f[:, None]).sum(2)
    flip = int((d < 0).all(1).sum())
    bad, total = bad + flip, total + n
    print(f'{o.name}: 삼각형 {n}, 통째로 뒤집힌 면 {flip}')
    M = np.array(o.matrix_world)
    pts.append(co @ M[:3, :3].T + M[:3, 3])
P = np.vstack(pts)
lo, hi = P.min(0), P.max(0)

sc.render.engine = 'CYCLES'
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 8, False, 1
sc.render.resolution_x = sc.render.resolution_y = size
sc.view_settings.view_transform = 'Standard'
sc.world = bpy.data.worlds.new('w')
sc.world.color = (.05, .05, .06)
for v, e in (((-.5, -.7, .8), 2.6), ((.8, -.5, .2), 1.2), ((.1, 1, .4), 1.6)):
    s = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    s.data.energy = e
    s.rotation_mode, s.rotation_quaternion = 'QUATERNION', Vector(v).to_track_quat('Z', 'Y')
    sc.collection.objects.link(s)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.data.type, cam.data.clip_start, cam.data.clip_end = 'ORTHO', .001, 1000
sc.collection.objects.link(cam)
sc.camera = cam
h = (hi[2] - lo[2]) / rows
far = float(np.linalg.norm(hi - lo)) * 1.5
for r in range(rows):
    z = lo[2] + h * (r + .5)
    band = P[np.abs(P[:, 2] - z) < h * .55]
    if not len(band):
        continue
    for name, az, el in (('front', -90, 0), ('right', 180, 0), ('back', 90, 0), ('left', 0, 0), ('below', -70, -40)):
        d = Vector((math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
        x = Vector((0, 0, 1)).cross(d).normalized()
        u = band @ np.array(x)
        n = max(1, math.ceil((u.max() - u.min()) / (h * 1.25)))    # 넓은 층은 옆으로 나눠 찍는다
        for i in range(n):
            s = u.min() + (u.max() - u.min()) * (i + .5) / n
            c = x * float(s) + d * float((band @ np.array(d)).max()) + Vector((0, 0, 1)) * float(z)
            if el:
                c = x * float(s) + Vector((0, 0, float(z)))
            R = Matrix((x, d.cross(x), d)).transposed().to_4x4()
            cam.matrix_world = Matrix.Translation(c + d * far) @ R
            cam.data.ortho_scale = h * 1.3
            sc.render.filepath = str(out / f'{"clay_" if clay else ""}{r}_{name}_{i}.png')
            bpy.ops.render.render(write_still=True)
share = 100 * bad / max(1, total)
print(f'통째로 뒤집힌 면 {bad}/{total} ({share:.2f}%), 기준 {limit}%: {"ok" if share <= limit else "실패"}')
sys.exit(0 if share <= limit else 1)
