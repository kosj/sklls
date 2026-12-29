"""CHR_003 berserker: what lies under the skin stays under it in every face shape. Runs on the rig, before pnbk_char_stage5_fbx.py.

  blender -b --factory-startup -P pnbk_char_face_fit.py -- --blend W/body_v001/rig_harness_raw.blend --out W/body_v001/rig_harness.blend [--picture <png>]

1 lips   Points of the upper and the lower lip that lie on each other are one point for the engine's importer (it welds within .05 mm). One such point pulled a
         red spike of 38 mm across the teeth in every shout. Points that part when the mouth opens are set .2 mm apart.
2 teeth  The new head has a deeper fold over the chin than the head the teeth were made for, and the chin turns further than they did: in a shout the lower gum
         stood outside the skin, like a second mouth. The lower set now goes the way the skin in front of it goes, and sits SET further back.
3 lids   A shape that narrows the eye slid the lower lid through the eyeball (grey spots). Every point of the skin in front of the ball keeps GAP to it.
"""
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index('--') + 1:]
arg = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d
GAP, SET, APART = .0006, float(arg('--set', .0033)), .0002
bpy.ops.wm.open_mainfile(filepath=arg('--blend'))
ob = next(o for o in bpy.data.objects if o.type == 'MESH' and o.data.shape_keys and any(m and m.name.startswith('PNM_Bsk_Eye') for m in o.data.materials))
me = ob.data; n = len(me.vertices); me.calc_loop_triangles(); T = len(me.loop_triangles)
tri = np.empty(T * 3, np.int32); me.loop_triangles.foreach_get('vertices', tri); tri = tri.reshape(-1, 3); tm = np.empty(T, np.int32); me.loop_triangles.foreach_get('material_index', tm)
slot = {m.name.replace('PNM_Bsk_', ''): i for i, m in enumerate(me.materials) if m}; K = me.shape_keys.key_blocks
def co(k): a = np.empty(n * 3, np.float32); k.data.foreach_get('co', a); return a.reshape(-1, 3).astype(float)
rest = co(K[0]); D = {k.name: co(k) - rest for k in list(K)[1:]}; head_t = tri[tm == slot['Head']]; head = np.unique(head_t); mouth_t = tri[tm == slot['Mouth']]
mouth = np.unique(mouth_t); mouth = mouth[(rest[mouth, 2] > 1.69) & (rest[mouth, 2] < 1.76)]                                  # without fingernails and lid rims
mix = lambda **w: rest + sum(D[k] * v for k, v in w.items())
bvh = lambda P, t: BVHTree.FromPolygons([Vector(v) for v in P], [tuple(x) for x in t.tolist()], all_triangles=True)
MIXES = (dict(), dict(PNJawOpen=.35), dict(PNJawOpen=.7), dict(PNJawOpen=1), dict(PNJawOpen=1, PNSnarl=1), dict(PNJawOpen=.5, PNSnarl=1), dict(PNSnarl=1))
face_t = head_t[(rest[head_t].mean(1)[:, 1] < -.04) & (rest[head_t].mean(1)[:, 2] > 1.66) & (rest[head_t].mean(1)[:, 2] < 1.77)]
def bare():                                                                # lower gum points with no skin in front of them, per mix
    g = mouth[(rest[mouth, 2] < 1.7185) & (rest[mouth, 1] < -.070) & (np.abs(rest[mouth, 0]) < .021)]; out = []
    for w in MIXES:
        P = mix(**w); B = bvh(P, face_t); out.append(sum(B.ray_cast(Vector(P[v]), Vector((0, -1, 0)), .05)[0] is None for v in g))
    return len(g), out

# ---- 1 lips
lip = head[(np.abs(rest[head, 0]) < .035) & (rest[head, 1] < -.06) & (rest[head, 2] > 1.71) & (rest[head, 2] < 1.745)]; way = D['PNJawOpen'] + D['PNSnarl']; parted = 0
for it in range(12):
    kd = KDTree(len(lip)); [kd.insert(Vector(rest[v]), int(v)) for v in lip]; kd.balance(); mv = np.zeros((n, 3)); hits = 0
    for v in lip:
        for q, u, d in kd.find_range(Vector(rest[v]), APART):
            if u <= v: continue
            g = way[v] - way[u]; L = np.linalg.norm(g)
            if L > .003: mv[v] += g / L * (APART - d + 2e-5) / 2; mv[u] -= g / L * (APART - d + 2e-5) / 2; hits += 1
    if not hits: break
    parted = max(parted, hits); L = np.linalg.norm(mv, axis=1); mv *= np.minimum(1, 1.5e-4 / np.maximum(L, 1e-9))[:, None]; rest += mv
print('PNBK_FIT lips', dict(pairs=parted, rounds=it, left=hits))

# ---- 2 teeth
def rigid(P, Q):
    a, b = P.mean(0), Q.mean(0); U, _, V = np.linalg.svd((P - a).T @ (Q - b)); R = V.T @ np.diag([1, 1, np.sign(np.linalg.det(V.T @ U.T))]) @ U.T; return R, b - R @ a
before = bare(); J = D['PNJawOpen']; gum = mouth[(rest[mouth, 2] < 1.7225) & (rest[mouth, 1] < -.055) & (np.linalg.norm(J[mouth], axis=1) > .024)]
R0, t0 = rigid(rest[gum], rest[gum] + J[gum]); old = rest @ R0.T + t0 - rest; w = np.zeros(n); w[mouth] = np.clip((J[mouth] * old[mouth]).sum(1) / (old[mouth] ** 2).sum(1), 0, 1); w[w > .97] = 1
front = head[(np.abs(rest[head, 0]) < .018) & (rest[head, 2] > 1.704) & (rest[head, 2] < 1.7265) & (rest[head, 1] < -.078)]; front = front[J[front, 2] < -.01]
R1, t1 = rigid(rest[front], rest[front] + J[front]); new = rest @ R1.T + t1 - rest; J[mouth] = w[mouth, None] * new[mouth]; rest[mouth, 1] += SET * w[mouth]
ang = lambda R: round(float(np.degrees(np.arccos((np.trace(R) - 1) / 2))), 1)
print('PNBK_FIT teeth', dict(gum=len(gum), old_turn=ang(R0), skin_turn=ang(R1), skin_points=len(front), skin_error_mm=round(float(np.linalg.norm(rest[front] @ R1.T + t1 - rest[front] - J[front], axis=1).max() * 1e3), 2), gum_points=before[0], bare_before=before[1], bare_after=bare()[1]))

# ---- 3 lids
eye = tri[tm == slot['Eye']]; e = np.unique(np.concatenate([head_t[:, [0, 1]], head_t[:, [1, 2]], head_t[:, [2, 0]]]), axis=0); lids = {}
for side, sign in (('l', 1), ('r', -1)):
    ball = eye[(rest[eye].mean(1)[:, 0] * sign) > 0]; ev = np.unique(ball); q = rest[ev]
    for _ in range(6):                                                     # the ball from its own surface: the mesh is only its front part, with a cornea and an iris
        so = np.linalg.lstsq(np.c_[2 * q, np.ones(len(q))], (q ** 2).sum(1), rcond=None)[0]; c = so[:3]; r = float(np.sqrt(so[3] + (c ** 2).sum())); d = np.abs(np.linalg.norm(rest[ev] - c, axis=1) - r); q = rest[ev][d < max(np.quantile(d, .6), 1e-4)]
    B = bvh(rest, ball); near = head[(np.linalg.norm(rest[head] - c, axis=1) < r * 1.9) & (rest[head][:, 1] < c[1] + .1 * r)]
    def gap(p):                                                            # signed: how far in front of the ball along the line from its centre
        d = p - c; L = np.linalg.norm(d); d = d / L; h = B.ray_cast(Vector(c + d * r * 3), Vector(-d)); return (L - np.linalg.norm(np.array(h[0]) - c) if h[0] is not None else 9.), d
    g0 = {int(v): gap(rest[v])[0] for v in near}
    for name in D:
        P = rest + D[name]; push = np.zeros(n); dirs = np.zeros((n, 3))
        for v in near:
            if np.abs(D[name][v]).max() < 1e-6: continue
            g1, d = gap(P[v]); dirs[v] = d; need = min(g0[int(v)], GAP)
            if g0[int(v)] > 0 and g1 < need: push[v] = need - g1
        if not (push > 0).any(): continue
        lids[side + ' ' + name] = (int((push > 0).sum()), round(float(push.max()) * 1000, 2))
        for _ in range(2):                                                 # the skin round it goes along, no dent
            q = push.copy(); k = np.ones(n); np.add.at(q, e[:, 0], push[e[:, 1]]); np.add.at(q, e[:, 1], push[e[:, 0]]); np.add.at(k, e[:, 0], 1); np.add.at(k, e[:, 1], 1); push = np.maximum(push, q / k)
        dd = P - c; dd /= np.linalg.norm(dd, axis=1)[:, None]; D[name] += dd * push[:, None]
print('PNBK_FIT lids', lids)

me.vertices.foreach_set('co', rest.astype(np.float32).reshape(-1)); K[0].data.foreach_set('co', rest.astype(np.float32).reshape(-1))
for k in list(K)[1:]: k.data.foreach_set('co', (rest + D[k.name]).astype(np.float32).reshape(-1))
me.update()

if arg('--picture'):                                                       # both eyes and the mouth of four faces from the front, by ray casting: ball green, gum and teeth blue
    rows = []; COL = {slot['Head']: (.85, .6, .47), slot['Mouth']: (.45, .6, 1), slot['Eye']: (.1, .9, .2)}
    for w_ in (dict(), dict(PNSnarl=1), dict(PNJawOpen=1), dict(PNJawOpen=1, PNSnarl=1)):
        P = mix(**w_); row = []
        for cx, cz, ww, hh in ((0, 1.7965, .096, .030), (0, 1.708, .080, .075)):
            N = 260; M = int(N * hh / ww); t = np.nonzero((np.abs(P[tri].mean(1) - np.array([cx, -.07, cz])) < np.array([ww / 2 + .01, .06, hh / 2 + .01])).all(1))[0]; B = bvh(P, tri[t]); pic = np.zeros((M, N, 3))
            for j in range(M):
                for i in range(N):
                    q, no, f, _ = B.ray_cast(Vector((cx + (i / N - .5) * ww, -.25, cz + (.5 - j / M) * hh)), Vector((0, 1, 0)))
                    if q is not None: pic[j, i] = np.array(COL.get(tm[t[f]], (.6, .6, .6))) * (.3 + .7 * abs(no[1]))
            row.append(pic)
        rows.append(np.concatenate(row, 0))
    a = np.concatenate(rows, 1); H, Wd = a.shape[:2]; o = bpy.data.images.new('o', Wd, H); o.pixels.foreach_set(np.concatenate([a[::-1], np.ones((H, Wd, 1))], 2).astype(np.float32).ravel()); o.filepath_raw = arg('--picture'); o.file_format = 'PNG'; o.save()
if arg('--out'): bpy.ops.wm.save_as_mainfile(filepath=arg('--out'), compress=False); print('PNBK_FIT_OK', arg('--out'))
