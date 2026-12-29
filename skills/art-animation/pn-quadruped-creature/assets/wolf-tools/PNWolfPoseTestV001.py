# Trial before the skeleton: does the mouth open and shut and do the lids close? Writes <out dir>/PNWolf_Test_<pose>.blend for the review renders and prints the numbers.
#   blender --factory-startup -b -P PNWolfPoseTestV001.py -- <PNWolf_GameV001.blend> <out dir>
import bpy, sys, json, math, numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; src, out = Path(a[0]).resolve(), Path(a[1]).resolve(); out.mkdir(parents=True, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=str(src)); o = bpy.data.objects['PNWolf_Body']; m = o.data
co = lambda d: (lambda b: (d.foreach_get('co', b), b.reshape(-1, 3).astype(float))[1])(np.empty(len(d) * 3, np.float32)); ss = lambda x, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((x - lo) / (hi - lo), 0, 1))
MO = {k: np.array(v) for k, v in json.loads(o['mouth']).items()}; EYE, R = np.array(o['eye']), o['eye_radius']; HINGE = np.array([0, .078, .602]); m.calc_loop_triangles(); F = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get('vertices', F); F = F.reshape(-1, 3); reg = np.empty(len(m.polygons), np.int32); m.attributes['PNRegion'].data.foreach_get('value', reg); pocket = np.zeros(len(m.vertices), bool); pocket[F[reg == 10].ravel()] = True
def jaw(P):                                                                   # share of the jaw bone: all below the lip opening, fading out over cheek and throat
    y, z = P[:, 1], P[:, 2]; mid = np.where(y < .0212, np.interp(y, MO['y'], MO['mid']), .5662 + (y - .0212) * (.602 - .5662) / (.078 - .0212)); wd = np.interp(y, [.0, .0212, .06, .10], [.0006, .003, .020, .030]); w = 1 - ss(z - mid, -wd * 1.4, wd * .6); w = w * (1 - ss(y, .055, .125)) * (P[:, 2] > .47); return w
def turn(P, w, deg): t = np.radians(deg) * w; r = P - HINGE; q = P.copy(); q[:, 1] = HINGE[1] + r[:, 1] * np.cos(t) - r[:, 2] * np.sin(t); q[:, 2] = HINGE[2] + r[:, 1] * np.sin(t) + r[:, 2] * np.cos(t); return q
rest = co(m.shape_keys.key_blocks['Basis'].data); keys = {k.name: co(k.data) for k in m.shape_keys.key_blocks}; parts = {x.name: (x, co(x.data.vertices)) for x in bpy.data.objects if x.type == 'MESH' and x is not o}; w = jaw(rest); o.shape_key_clear()
def share(x, g): i = x.vertex_groups[g].index if g in x.vertex_groups else -1; return np.array([float(any(e.group == i for e in v.groups)) for v in x.data.vertices])
for pose, deg, blink in (('Open', 24, 0), ('Shut', -9.5, 0), ('Blink', 0, 1)):
    P = rest + blink * sum(keys[k] - rest for k in keys if k != 'Basis'); P = turn(P, w, deg); m.vertices.foreach_set('co', P.astype(np.float32).ravel()); m.update(); tree = BVHTree.FromPolygons(P.tolist(), F.tolist()); msg = []
    for n, (x, Q) in parts.items():
        g = share(x, 'jaw') if 'jaw' in x.vertex_groups else sum(share(x, t) for t in ('tongue_01', 'tongue_02', 'tongue_03')) if n == 'PNWolf_Tongue' else np.zeros(len(Q)); q = turn(Q, g, deg); x.data.vertices.foreach_set('co', q.astype(np.float32).ravel()); x.data.update()
        if n == 'PNWolf_Eyes': d = np.array([tree.find_nearest(p.tolist())[3] for p in q[::3]]); msg.append(f'eye to skin, smallest gap mm {d.min() * 1136:.2f}')
    if blink: v = np.array([[math.cos(e) * math.sin(t), -math.cos(e) * math.cos(t), math.sin(e)] for t in np.radians(range(-10, 81, 6)) for e in np.radians(range(-30, 31, 6))]); hit = [tree.ray_cast((EYE + d * (R + .0002)).tolist(), d.tolist(), .02)[0] is not None for d in v]; msg.append(f'eyeball directions covered by lids {np.mean(hit):.3f}')
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); e = np.unique(e, axis=0); L0, L1 = (np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1) for p in (rest, P)); st = L1 / np.maximum(L0, 1e-6); msg.append(f'edge stretch p99.9 {np.quantile(st, .999):.2f} max {st.max():.2f}'); print(pose, '|', ' | '.join(msg)); bpy.ops.wm.save_as_mainfile(filepath=str(out / f'PNWolf_Test_{pose}.blend'), copy=True)
