# Wolf form source, second step: clean mouth cavity and eye sockets cut into the closed skin, so that jaw, lids, teeth, tongue and eyes can move.
#  1. mouth: the scanned lace of fused teeth is cut away along the measured lip lines; palate, cheeks and jaw floor become one smooth pocket
#  2. eyes: the scanned eye surface is cut away along the lid line; behind it a ball-shaped socket that fits the separate eyeball
#  3. lip and lid edges rounded, loose crumbs dropped, remaining tunnels listed with their place
#   blender --factory-startup -b -P PNWolfOpeningsV001.py -- <PNWolf_SculptV001.blend> <out.blend>
# Frame: front -Y, left +X, up Z, feet on z = 0, 1 unit = 113.6 cm at a 90 cm tall wolf.
import bpy, sys, time, json, math, numpy as np
from pathlib import Path
a = sys.argv[sys.argv.index('--') + 1:]; src, out = Path(a[0]).resolve(), Path(a[1]).resolve(); T0 = time.time()
bpy.ops.wm.open_mainfile(filepath=str(src)); o = bpy.data.objects['PNWolf_SculptV001']
def get(c, k, n, t): b = np.empty(n, t); c.foreach_get(k, b); return b
def build(name, P, F):                                                         # F: list of index lists or an array
    m = bpy.data.meshes.new(name); m.from_pydata(np.asarray(P).tolist(), [], F if isinstance(F, list) else F.tolist()); m.update(); x = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(x); return x
L = lambda t, xs, ys: np.interp(t, xs, ys)
def curve(t, pts): p = np.array(pts, float); p = p[p[:, 0].argsort()]; return np.interp(t, p[:, 0], p[:, 1])
def soft(v, k=5): v = np.asarray(v, float); q = np.pad(v, (k, k), 'edge'); return np.convolve(q, np.hanning(2 * k + 1) / np.hanning(2 * k + 1).sum(), 'valid')
STEP = .0011
# --- mouth, measured on the depth pictures of the sculpt (side view, y and z)
UP = [(-.075, .5362), (-.045, .5368), (-.035, .5371), (-.03, .5380), (-.025, .5395), (-.02, .5420), (-.015, .5450), (-.01, .5488), (-.005, .5525), (0, .5560), (.005, .5595), (.01, .5630), (.015, .5658), (.018, .5668), (.0212, .5662)]
LO = [(-.075, .5262), (-.030, .5262), (-.0235, .5282), (-.018, .5308), (-.012, .5338), (-.006, .5370), (0, .5410), (.006, .5445), (.012, .5485), (.0165, .5525), (.0195, .5580), (.0212, .5662)]
ys = np.linspace(-.075, .0212, 90); up, lo = curve(ys, UP), curve(ys, LO); ring = [(y, z) for y, z in zip(ys, up)] + [(y, z) for y, z in list(zip(ys, lo))[-2:0:-1]] + [(ys[0], lo[0])]
xs = np.arange(-.075, .0751, .0015); n = len(ring); P = [(x, y, z) for x in xs for y, z in ring]                          # M1: the lip opening, straight through the head
F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(xs) - 1) for j in range(n)] + [list(range(n))[::-1], [(len(xs) - 1) * n + j for j in range(n)]]
gap = build('PNCut_Lips', P, F)
yy = np.arange(-.0465, .0461, STEP)                                                                                    # M2: the pocket behind the lips
wu = soft(curve(yy, [(-.0465, .004), (-.045, .009), (-.04, .0155), (-.03, .0230), (-.02, .0285), (-.01, .0325), (0, .0345), (.01, .0355), (.02, .0350), (.03, .0280), (.04, .0160), (.046, .006)]))
wl = soft(curve(yy, [(-.0465, .003), (-.027, .004), (-.0225, .0085), (-.018, .0118), (-.01, .0148), (0, .0190), (.01, .0240), (.02, .0300), (.03, .0265), (.04, .0155), (.046, .006)]))
roof = soft(curve(yy, [(-.0465, .5400), (-.04, .5480), (-.03, .5550), (-.02, .5615), (0, .5715), (.02, .5795), (.035, .5820), (.046, .5780)]))
flo = soft(curve(yy, [(-.0465, .5350), (-.0275, .5320), (-.0225, .5272), (-.018, .5255), (-.01, .5245), (0, .5270), (.01, .5340), (.02, .5440), (.03, .5530), (.04, .5610), (.046, .5680)]))
mid = np.where(yy < .0212, (curve(yy, UP) + curve(yy, LO)) / 2, .5662 + (yy - .0212) * .25); K = 48; th = np.linspace(0, np.pi, K, endpoint=False); e = .72; P = []
for i, y in enumerate(yy):
    P += [(wu[i] * np.sign(np.cos(t)) * abs(np.cos(t)) ** e, y, mid[i] + (roof[i] - mid[i]) * np.sin(t) ** e) for t in th] + [(-wl[i] * np.sign(np.cos(t)) * abs(np.cos(t)) ** e, y, mid[i] - (mid[i] - flo[i]) * np.sin(t) ** e) for t in th]
n = 2 * K; F = [[i * n + (j + 1) % n, i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n] for i in range(len(yy) - 1) for j in range(n)] + [list(range(n)), [(len(yy) - 1) * n + j for j in range(n)][::-1]]
pocket = build('PNCut_Mouth', P, F)
# --- eyes: outline in the plane that looks at the left eye from 45 degrees, thousandths
C0 = np.array([.036, .0123, .655]); dv = np.array([math.sin(math.radians(45)), -math.cos(math.radians(45)), 0]); rv = np.array([math.cos(math.radians(45)), math.sin(math.radians(45)), 0]); uz = np.array([0, 0, 1.])
LID = np.array([(-5.6, -9.5), (-4.2, -6.2), (-2.2, -3.5), (.4, -2.1), (3.4, -1.7), (6.4, -2.1), (9.4, -3.2), (12.0, -5.2), (10.2, -7.6), (7, -10.1), (3.2, -11.6), (-1.2, -11.8)]) * 1e-3
q = np.concatenate([LID] * 3); tt = np.arange(len(q)); fine = np.arange(len(LID), 2 * len(LID), .1); lid = np.stack([soft(np.interp(np.arange(0, len(q) - 1, .1), tt, q[:, k]), 4)[(np.arange(0, len(q) - 1, .1) >= len(LID)) & (np.arange(0, len(q) - 1, .1) < 2 * len(LID))] for k in (0, 1)], 1)
R_EYE = .0092; EYE = C0 + rv * .0036 + uz * -.0062 + dv * -.0116                                                      # deep enough that the ball stays behind the skin below the lower lid too
cuts = [gap, pocket]
for sgn in (1, -1):
    # the prism ends inside the ball, clear of its widest ring, or lids and socket would touch
    n = len(lid); dep = np.arange(-.0055, .0131, STEP); P = [C0 + rv * u + uz * v + dv * d for d in dep for u, v in lid]; F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(dep) - 1) for j in range(n)] + [list(range(n))[::-1], [(len(dep) - 1) * n + j for j in range(n)]]
    x = build('PNCut_Lid', np.array(P) * [sgn, 1, 1], F); bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=R_EYE + .0003, location=(EYE * [sgn, 1, 1]).tolist()); cuts += [x, bpy.context.object]
import bmesh
for c in cuts:                                                                                                         # outward normals, triangles, applied location
    c.data.transform(c.matrix_world); c.matrix_world.identity(); b = bmesh.new(); b.from_mesh(c.data); bmesh.ops.triangulate(b, faces=b.faces); bmesh.ops.recalc_face_normals(b, faces=b.faces); 
    if b.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
    print(c.name, 'open edges', sum(len(e_.link_faces) != 2 for e_ in b.edges)); b.to_mesh(c.data); b.free()
bpy.context.view_layer.objects.active = o
for c in cuts: md = o.modifiers.new(c.name, 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'MANIFOLD'; md.object = c; bpy.ops.object.modifier_apply(modifier=md.name); print('cut', c.name, len(o.data.polygons), round(time.time() - T0, 1))
for c in cuts: bpy.data.objects.remove(c)
m = o.data; m.calc_loop_triangles(); P = get(m.vertices, 'co', len(m.vertices) * 3, np.float32).reshape(-1, 3).astype(float); F = get(m.loop_triangles, 'vertices', len(m.loop_triangles) * 3, np.int32).reshape(-1, 3).astype(np.int64)
# 3. the largest piece, then rounded edges
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); lab = np.arange(len(P))
while True:
    w = lab.copy(); np.minimum.at(w, E[:, 0], lab[E[:, 1]]); np.minimum.at(w, E[:, 1], lab[E[:, 0]]); w = w[w]
    if (w == lab).all(): break
    lab = w
u, c = np.unique(lab[F[:, 0]], return_counts=True); F = F[lab[F[:, 0]] == u[c.argmax()]]; print('pieces', len(u), 'dropped triangles', int(c.sum() - c.max())); k, F = np.unique(F, return_inverse=True); F = F.reshape(-1, 3); P = P[k]
sm = lambda x, r0, r1: 1 - (lambda t: t * t * (3 - 2 * t))(np.clip((x - r0) / (r1 - r0), 0, 1))
rim = np.array(ring); near = lambda p2, line: np.concatenate([np.linalg.norm(p2[i:i + 20000, None] - line[None], axis=2).min(1) for i in range(0, len(p2), 20000)]) if len(p2) else np.zeros(0)
W = np.zeros(len(P)); s = np.nonzero((P[:, 1] < .026) & (P[:, 2] > .52) & (P[:, 2] < .575) & (np.abs(P[:, 0]) < .055))[0]; W[s] = sm(near(P[s][:, 1:], np.array([r for r in ring if r[0] > -.04])), .0012, .0035)
for sgn in (1, -1): s = np.nonzero(np.linalg.norm(P - EYE * [sgn, 1, 1], axis=1) < .022)[0]; q = P[s] * [sgn, 1, 1] - C0; W[s] = np.maximum(W[s], sm(near(np.stack([q @ rv, q @ uz], 1), lid), .0010, .0030) * ((q @ dv) > -.0075))
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.unique(np.concatenate([E, E[:, ::-1]]), axis=0) if False else np.concatenate([E, E[:, ::-1]]); E = E[W[E[:, 0]] > 0]; k, ei = np.unique(E, return_inverse=True); ei = ei.reshape(-1, 2); R = P[k]; wk = W[k][:, None]; dg = np.maximum(np.bincount(ei[:, 0], minlength=len(k)), 1)[:, None]
for it in range(12): av = np.stack([np.bincount(ei[:, 0], R[ei[:, 1], c_], len(k)) for c_ in range(3)], 1) / dg; R += (av - R) * wk * (.6 if it % 2 == 0 else -.45)
print('edge rounding moved up to', round(float(np.linalg.norm(R - P[k], axis=1).max()), 5)); P[k] = R
e2 = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); _, cnt = np.unique(e2[:, 0] * len(P) + e2[:, 1], return_counts=True); print('triangles', len(F), 'open edges', int((cnt == 1).sum()), 'over two faces', int((cnt > 2).sum()), 'euler', len(P) - len(cnt) + len(F), '(2 = no tunnel)')
x = build('PNWolf_SculptV002', P, F); x.data.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); x.data.materials.append(bpy.data.materials.new('PNWolf_Clay'))
x['eye'] = EYE.tolist(); x['eye_radius'] = R_EYE; x['lid'] = [float(v) for v in (C0 + lid[:, :1] * rv + lid[:, 1:] * uz).ravel()]; x['eye_dir'] = dv.tolist()
x['mouth'] = json.dumps({'y': yy.round(5).tolist(), 'wu': wu.round(5).tolist(), 'wl': wl.round(5).tolist(), 'roof': roof.round(5).tolist(), 'floor': flo.round(5).tolist(), 'mid': mid.round(5).tolist(), 'lip_up': UP, 'lip_low': LO})
bpy.data.objects.remove(o); bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=False); print('done', round(time.time() - T0, 1))
