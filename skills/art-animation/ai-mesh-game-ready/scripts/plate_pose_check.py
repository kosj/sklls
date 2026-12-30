#!/usr/bin/env python3
"""움직이는 동안 몸이 갑옷·옷을 뚫고 나오는 정도를 클립마다 재고, 가장 나쁜 순간을 알려 준다.

  blender -b -P plate_pose_check.py -- model.glb --body Body --plates Armor,Hip [--step 3] [--max-out 10] [--points 2500]
  python3 plate_pose_check.py -- model.glb ...              (pip bpy)

바인드 포즈에서 갑옷에 덮인 몸의 점을 골라 두고, 클립의 각 순간에 그 점이 갑옷 밖으로 나왔는지 광선으로 본다.
서 있는 자세에서는 멀쩡해도, 다리를 크게 벌리거나 팔을 드는 순간 갑옷이 몸에 묻혀 테두리만 가시처럼 남는 일이 많다.
한 순간이라도 덮인 점의 --max-out(%)보다 많이 나오면 종료 코드 1. 나온 시각을 그대로 확대해서 눈으로도 본다.
이름은 메시 오브젝트 이름이며 앞부분만 맞아도 된다(Blender가 .001을 붙이므로). 키가 1.7m가 아니면 --height를 준다.
게임에서 코드로 더한 동작(IK, 내딛기)은 GLB에 없다. 그런 동작은 엔진에서 뼈 행렬을 뽑아 클립으로 구운 뒤 잰다.
"""
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
opt = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
step, limit, npts, k = opt('--step', 3), opt('--max-out', 10.0), opt('--points', 2500), opt('--height', 1.7) / 1.7
if '--body' not in a or '--plates' not in a:
    sys.exit(__doc__)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
sc = bpy.context.scene
find = lambda n: next((o for o in sc.objects if o.type == 'MESH' and o.name.startswith(n)), None) or sys.exit(f'메시가 없습니다: {n}. 있는 것: {[o.name for o in sc.objects if o.type == "MESH"]}')
body, plates = find(opt('--body', '')), [find(n) for n in opt('--plates', '').split(',')]
arm = next((o for o in sc.objects if o.type == 'ARMATURE'), None) or sys.exit('뼈대가 없습니다')


def shape(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = e.to_mesh()
    n = len(m.vertices)
    co, no = np.empty(n * 3), np.empty(n * 3)
    m.vertices.foreach_get('co', co)
    m.vertex_normals.foreach_get('vector', no)
    M = np.array(e.matrix_world)
    m.calc_loop_triangles()
    t = np.empty(len(m.loop_triangles) * 3, int)
    m.loop_triangles.foreach_get('vertices', t)
    e.to_mesh_clear()
    no = no.reshape(-1, 3) @ np.linalg.inv(M[:3, :3])
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], no / (np.linalg.norm(no, axis=1, keepdims=True) + 1e-12), t.reshape(-1, 3)


tree = lambda V, T: BVHTree.FromPolygons(V.tolist(), T.tolist())


def hit(t, p, d, far):
    r = t.ray_cast(Vector(p), Vector(d), far)
    return r[3] if r[0] is not None else None


arm.data.pose_position = 'REST'
bpy.context.view_layer.update()
P, N, _ = shape(body)
rng, cover = np.random.default_rng(0), {}
for o in plates:
    V, _, T = shape(o)
    t = tree(V, T)
    near = np.flatnonzero(((P > V.min(0) - .05 * k) & (P < V.max(0) + .05 * k)).all(1))
    near = rng.permutation(near)[:npts * 6]
    c = [i for i in near if (h := hit(t, P[i] + N[i] * 5e-4 * k, N[i], .06 * k)) is not None and h > .001 * k][:npts]
    cover[o.name] = np.array(c, int)
    print(f'{o.name}: 덮인 점 {len(c)}개')
    if len(c) < 30:
        sys.exit(f'{o.name} 아래에 몸이 거의 없습니다. --body와 --height를 확인하세요')
arm.data.pose_position = 'POSE'
arm.animation_data or arm.animation_data_create()
for tr in arm.animation_data.nla_tracks:
    tr.mute = True
bad = False
for act in bpy.data.actions:
    arm.animation_data.action = act
    if hasattr(arm.animation_data, 'action_slot') and arm.animation_data.action_slot is None and len(act.slots):
        arm.animation_data.action_slot = act.slots[0]
    worst = {o.name: (0., 0., 0.) for o in plates}
    for f in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1, step):
        sc.frame_set(f)
        P, N, _ = shape(body)
        for o in plates:
            V, _, T = shape(o)
            t, c, out = tree(V, T), cover[o.name], []
            for i in c:
                if hit(t, P[i] + N[i] * 3e-4 * k, N[i], .10 * k) is None:
                    h = hit(t, P[i] - N[i] * 3e-4 * k, -N[i], .04 * k)
                    if h is not None and h > .0015 * k:
                        out.append(h)
            s = 100 * len(out) / len(c)
            if s > worst[o.name][0]:
                worst[o.name] = (s, f / sc.render.fps, max(out))
    for n, (s, t, d) in worst.items():
        ok = s <= limit
        bad |= not ok
        print(f'{"ok  " if ok else "실패"} {act.name} / {n}: 가장 나쁜 순간 {t:.2f}초에 {s:.1f}% 뚫림, 깊이 {d * 100:.1f}cm')
sys.exit(1 if bad else 0)
