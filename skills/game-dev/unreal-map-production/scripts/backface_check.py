"""Holes in the game that the preview does not show: Blender draws both sides of a face, the engine only the front. A mirrored part looks right and becomes a black hole.

    blender -b -P backface_check.py -- <folder or fbx> [rays=6000] [min=.01] [two=leaf,cloth]

Rays from all round and from above; the first face each one meets must look at it. Prints the share of rays that meet a back, by material, and the mean direction they came from
(a front that is open behind reads as one clear direction: the wall it stands on). Material names with a word of `two` are two-sided in the game and left out. Exit code 1 when a mesh is over `min`."""
import glob, math, os, random, sys
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

words = sys.argv[sys.argv.index('--') + 1:]; opt = dict(q.split('=', 1) for q in words if '=' in q and not os.path.exists(q)); places = [q for q in words if q not in {f'{k}={v}' for k, v in opt.items()}]
count, limit = int(opt.get('rays', 6000)), float(opt.get('min', .01)); two = tuple(filter(None, opt.get('two', 'leaf,cloth,grass').lower().split(','))); failed = 0; seen = 0
for place in places:
    for path in sorted(glob.glob(place + '/*.fbx')) if os.path.isdir(place) else [place]:
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); points, faces, slots = [], [], []; seen += 1
        for ob in bpy.data.objects:
            if ob.type != 'MESH' or ob.name.startswith(('UCX', 'UBX', 'USP', 'UCP')):
                continue
            mesh = ob.data; k = len(points); points += [ob.matrix_world @ v.co for v in mesh.vertices]; faces += [[k + i for i in q.vertices] for q in mesh.polygons]
            names = [s.name if s else '' for s in mesh.materials] or ['']; slots += [names[min(q.material_index, len(names) - 1)] for q in mesh.polygons]
        if not faces:
            print('EMPTY', os.path.basename(path)); failed += 1; continue
        tree = BVHTree.FromPolygons(points, faces); low = V([min(v[i] for v in points) for i in range(3)]); high = V([max(v[i] for v in points) for i in range(3)]); reach = (high - low).length; dice = random.Random(3); bad, hits, way = {}, 0, V((0, 0, 0))
        for _ in range(count):
            yaw, rise = dice.uniform(0, 6.283), math.asin(dice.uniform(0, .85)); d = V((math.cos(yaw) * math.cos(rise), math.sin(yaw) * math.cos(rise), math.sin(rise)))
            hit = tree.ray_cast(V([dice.uniform(low[i], high[i]) for i in range(3)]) + d * reach * 1.2, -d)
            if hit[0] is None:
                continue
            hits += 1; slot = slots[hit[2]]
            if hit[1].dot(d) < -.02 and not any(w in slot.lower() for w in two):
                bad[slot] = bad.get(slot, 0) + 1; way += d
        n = sum(bad.values()); share = n / max(hits, 1); failed += share >= limit
        print('BACK' if share >= limit else 'fine', os.path.basename(path), f'{share:.3f}', {s: round(q / hits, 3) for s, q in sorted(bad.items(), key=lambda z: -z[1])[:6]}, 'seen from ' + str([round(q, 2) for q in way / n]) if n else '', flush=True)
if not seen:
    print('no fbx found')
sys.stdout.flush(); os._exit(1 if failed or not seen else 0)
