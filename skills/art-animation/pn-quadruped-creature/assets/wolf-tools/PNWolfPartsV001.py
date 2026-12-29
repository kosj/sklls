# Wolf eyes, teeth, gums and tongue: separate moving parts made to the measured pocket (custom properties of PNWolf_Body), with their small textures.
#   blender --factory-startup -b -P PNWolfPartsV001.py -- <PNWolf_UnwrapV001.blend> <out.blend> <texture dir>
# Vertex groups name the bones each part will follow: head, jaw, tongue_01..03, eye_l, eye_r.
import bpy, sys, json, math, numpy as np
from pathlib import Path
a = sys.argv[sys.argv.index('--') + 1:]; src, out, tex = (Path(x).resolve() for x in a[:3]); tex.mkdir(parents=True, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=str(src)); body = bpy.data.objects['PNWolf_Body']
for x in [x for x in bpy.data.objects if x is not body]: bpy.data.objects.remove(x)
MO = {k: np.array(v) for k, v in json.loads(body['mouth']).items()}; EYE = np.array(body['eye']); R = body['eye_radius']; rg = np.random.default_rng(3)
at = lambda k, y: np.interp(y, MO['y'], MO[k]); lip = lambda k, y: (lambda p: np.interp(y, p[:, 0], p[:, 1]))(MO[k][MO[k][:, 0].argsort()])
class Part:                                                                    # vertices, quads/triangles, UV per vertex, one group per vertex
    def __init__(s): s.P, s.F, s.U, s.G = [], [], [], []
    def add(s, P, F, U, g): n = sum(map(len, s.P)); s.P.append(np.asarray(P, float)); s.F += [[i + n for i in f] for f in F]; s.U.append(np.asarray(U, float)); s.G += list(g) if isinstance(g, list) else [g] * len(P)
    def make(s, name, mat):
        P, U = np.concatenate(s.P), np.concatenate(s.U); m = bpy.data.meshes.new(name); m.from_pydata(P.tolist(), [], s.F); m.update(); uv = m.uv_layers.new(name='UVMap'); li = np.empty(len(m.loops), np.int32); m.loops.foreach_get('vertex_index', li); uv.data.foreach_set('uv', U[li].astype(np.float32).ravel())
        m.polygons.foreach_set('use_smooth', np.ones(len(m.polygons), bool)); m.materials.append(mat); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
        for g in sorted(set(s.G)): o.vertex_groups.new(name=g).add([i for i, x in enumerate(s.G) if x == g], 1., 'REPLACE')
        import bmesh; b = bmesh.new(); b.from_mesh(m); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(m); b.free(); m.calc_loop_triangles(); print(name, len(m.loop_triangles), 'triangles'); return o
def tube(rings, close_end=True, u=(0, 1), v=(0, 1), flip=False):               # rings: list of (n,3); UV: u around, v along
    n = len(rings[0]); k = len(rings); P = [p for r in rings for p in r] ; U = [(u[0] + (u[1] - u[0]) * j / (n - 1), v[0] + (v[1] - v[0]) * i / (k - 1)) for i in range(k) for j in range(n)]; F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k - 1) for j in range(n)]
    if close_end: F += [[(k - 1) * n + j, (k - 1) * n + (j + 1) % n, len(P)] for j in range(n)]; P.append(np.mean(rings[-1], 0)); U.append(((u[0] + u[1]) / 2, v[1]))
    return P, F, U
# atlas columns of the detail texture: teeth u 0-.40, gums .42-.68, tongue .70-1
T_U, G_U, TG_U = (.01, .39), (.43, .67), (.71, .99)
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def canine(part, base, tip, w, l, curve, g, seg=12, lev=9):                    # curved cone, oval cross-section, root sunk into the gum
    base, tip = np.array(base), np.array(tip); ax = tip - base; H = np.linalg.norm(ax); ax /= H; back = unit(np.cross([1, 0, 0], ax)); back *= np.sign(back[1]) or 1; side = np.cross(ax, back); rings = []
    for i in range(lev):
        t = i / lev; r = (1 - t) ** .62 * (1 - .10 * (1 - t) ** 6); c = base + ax * H * t + back * curve * H * (4 * t * (1 - t)) * -1; rings.append([c + back * l * r * math.cos(q) + side * w * r * math.sin(q) for q in np.linspace(0, 2 * math.pi, seg, endpoint=False)])
    P, F, U = tube(rings, True, T_U, (0, .97)); P[-1] = tip; part.add(P, F, U, g)
def blade(part, c, along, up, L, W, H, g, cusp=(.0, 1.), side=(.55, .5), seg=14, lev=5, chisel=False):      # premolar and molar: main cusp with two small ones, thin across
    c, along, up = np.array(c), unit(along), unit(up); across = unit(np.cross(up, along)); P, U, F = [], [], []
    prof = (lambda s: 1 - .30 * abs(s) ** 2.5) if chisel else lambda s: max(cusp[1] - (abs(s - cusp[0]) * 1.05) ** 1.35, side[0] * max(0, 1 - (abs(abs(s) - .70) * 2.6) ** 1.6), .20)
    for i in range(lev + 1):
        r = 1 - i / lev
        for j in range(seg):
            q = 2 * math.pi * j / seg; s, v = r * math.cos(q), r * math.sin(q); s *= (1 + .10 * abs(math.sin(2 * q))); h = (1 - r ** 3.2) * prof(s) if i else 0; P.append(c + along * L / 2 * s + across * W / 2 * v + up * H * h - up * (.0022 if i == 0 else 0)); U.append((T_U[0] + (T_U[1] - T_U[0]) * j / (seg - 1), .02 + .9 * h))
    F = [[i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j] for i in range(lev - 1) for j in range(seg)] + [[(lev - 1) * seg + j, (lev - 1) * seg + (j + 1) % seg, lev * seg] for j in range(seg)]; P, U = P[:lev * seg + 1], U[:lev * seg + 1]; part.add(P, F, U, g)
# --- arches: centre line of each tooth row, left side, front to back (x, y)
UPA = np.array([(0, -.0425), (.0050, -.0420), (.0098, -.0398), (.0150, -.0335), (.0188, -.0245), (.0222, -.0150), (.0252, -.0050), (.0272, .0050), (.0270, .0150), (.0245, .0220)])
LOA = np.array([(0, -.0242), (.0035, -.0238), (.0068, -.0224), (.0092, -.0190), (.0112, -.0120), (.0140, -.0030), (.0172, .0060), (.0205, .0150), (.0215, .0225), (.0200, .0290)])
def arc(A, n): s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]; t = np.linspace(0, s[-1], n); return np.stack([np.interp(t, s, A[:, 0]), np.interp(t, s, A[:, 1])], 1)
def smooth2(A, k): B = A.copy(); [B.__setitem__(slice(1, -1), (B[:-2] + 2 * B[1:-1] + B[2:]) / 4) for _ in range(k)]; return B
zu = lambda y: lip('lip_up', y) + .0022; zl = lambda y: np.interp(y, [-.0275, -.0235, -.018, -.012, -.006, 0, .006, .012, .0165, .022, .030], [.5262, .5280, .5305, .5335, .5365, .5402, .5440, .5480, .5520, .5565, .5610]) + .0004
def inside(P):                                                                 # keeps gums within the pocket: same section curve as the cut, 0.9 mm clear of the wall
    P = P.copy(); mz, y = at('mid', P[:, 1]), P[:, 1]; up = P[:, 2] > mz; H = np.where(up, at('roof', y) - mz, mz - at('floor', y)); W = np.where(up, at('wu', y), at('wl', y)); d = np.clip((P[:, 2] - mz) / H, -.93, .93); P[:, 2] = mz + d * H
    w = np.maximum(W * (1 - np.abs(d) ** (2 / .72)) ** (.72 / 2) - .0008, .0005); P[:, 0] = np.clip(P[:, 0], -w, w); return P
teeth, gum = Part(), Part()
for A, zf, deep, sgn, g in ((UPA, zu, lambda y: at('roof', y), 1, 'head'), (LOA, zl, lambda y: at('floor', y), -1, 'jaw')):                  # gums: half-round ridge from the pocket wall to the tooth line
    h = smooth2(arc(A, 22), 2); line = np.concatenate([h[::-1] * [-1, 1], h[1:]]); tn = np.gradient(line, axis=0); tn /= np.linalg.norm(tn, axis=1)[:, None]; nr = np.stack([tn[:, 1], -tn[:, 0]], 1); rings = []; wd = np.interp(np.abs(line[:, 0]), [0, .012, .027], [.0022, .0030, .0040])
    for (x, y), (nx, ny), w in zip(line, nr, wd):
        z0, z1 = zf(y), deep(y); z1 = z1 + sgn * .001; hh = z1 - z0; rings.append([(x + nx * w * c_, y + ny * w * c_, z0 + hh * s_) for c_, s_ in ((-1.35, 1), (-1.15, .55), (-.95, .22), (-.55, .04), (0, -.02), (.55, .04), (.95, .22), (1.15, .55), (1.35, 1))])
    n = 9; k = len(rings); P = np.array([p for r in rings for p in r]); P = inside(P); U = [(G_U[0] + (G_U[1] - G_U[0]) * j / 8, i / (k - 1)) for i in range(k) for j in range(9)]; gum.add(P, [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(k - 1) for j in range(n - 1)] + [list(range(n)), [(k - 1) * n + j for j in range(n)][::-1]], U, g)
def on(A, y): h = arc(A, 200); i = np.abs(h[:, 1] - y).argmin(); i = min(max(i, 1), 198); t = h[i + 1] - h[i - 1]; return h[i], np.array([*(t / np.linalg.norm(t)), 0])
for s in (1, -1):
    m = np.array([s, 1, 1]); J = lambda: rg.normal(0, .0002, 3)
    for x, y, w_, hh in ((.0021, -.0424, .0042, .0025), (.0062, -.0415, .0044, .0028), (.0104, -.0391, .0050, .0040)): z = zu(y); t = on(UPA, y)[1] if x > .004 else np.array([1., 0, 0]); blade(teeth, np.array([x, y, z + .0006]) * m + J(), t * m, (0, -.12, -1), w_, w_ * .74, hh, 'head', chisel=True)      # incisors: small chisels
    for x, y, w_, hh in ((.0014, -.0240, .0029, .0030), (.0042, -.0234, .0031, .0033), (.0069, -.0219, .0034, .0040)): z = zl(y); t = on(LOA, y)[1] if x > .003 else np.array([1., 0, 0]); blade(teeth, np.array([x, y, z - .0008]) * m + J(), t * m, (0, -.25, 1), w_, w_ * .74, hh, 'jaw', chisel=True)
    canine(teeth, np.array([.0186, -.0258, zu(-.0258) + .0040]) * m, np.array([.0192, -.0226, zu(-.0258) - .0100]) * m, .0033, .0046, .075, 'head', 14, 11)
    canine(teeth, np.array([.0094, -.0190, zl(-.0190) - .0035]) * m, np.array([.0120, -.0196, zl(-.0190) + .0118]) * m, .0029, .0039, -.075, 'jaw', 14, 11)
    for y, L_, W_, H_, cu in ((-.0165, .0062, .0030, .0032, .0), (-.0098, .0086, .0034, .0042, -.05), (-.0010, .0104, .0040, .0048, -.05), (.0092, .0138, .0054, .0066, -.15), (.0185, .0086, .0074, .0038, -.2)): (x, yy), t = on(UPA, y); blade(teeth, np.array([x, yy, zu(yy) + .0004]) * m, t * m, (0, 0, -1), L_, W_, H_, 'head', (cu, 1.))
    for y, L_, W_, H_, cu in ((-.0138, .0052, .0026, .0028, .0), (-.0078, .0076, .0030, .0040, -.05), (.0000, .0088, .0034, .0046, -.05), (.0086, .0096, .0036, .0050, -.05), (.0190, .0140, .0048, .0064, -.2), (.0275, .0066, .0046, .0030, 0)): (x, yy), t = on(LOA, y); blade(teeth, np.array([x, yy, zl(yy) - .0006]) * m, t * m, (0, 0, 1), L_, W_, H_, 'jaw', (cu, 1.))
tg = Part(); ty = np.linspace(.040, -.0165, 20); rings = []; grp = []                                        # tongue: flat, grooved, tip resting behind the lower incisors
for i, y in enumerate(ty):
    t = i / 19; w = np.interp(y, [-.0165, -.0145, -.010, 0, .012, .025, .040], [.0022, .0052, .0072, .0098, .0135, .0165, .0150]); th = np.interp(t, [0, .5, .85, 1], [.0058, .0048, .0032, .0014]); zc = at('floor', y) + np.interp(t, [0, .4, .8, 1], [.0058, .0066, .0072, .0068]) + .0012 * math.sin(t * 3.0)
    q = np.linspace(0, 2 * math.pi, 14, endpoint=False); rings.append([(w * math.cos(k), y, zc + th * (math.sin(k) if math.sin(k) < 0 else math.sin(k) * .55 - .28 * math.exp(-(math.cos(k) / .22) ** 2)) + .0016 * abs(math.cos(k)) ** 3) for k in q]); grp += ['tongue_01' if t < .38 else 'tongue_02' if t < .7 else 'tongue_03'] * 14
P, F, U = tube(rings, True, TG_U, (0, 1)); tg.add(P, F, U, grp + ['tongue_03'])
eye = Part()                                                                                                  # eyeball: pole looks forward-outward, cornea bulges a little, planar UV
for s, g in ((1, 'eye_l'), (-1, 'eye_r')):
    yaw = math.radians(34); f = np.array([s * math.sin(yaw), -math.cos(yaw), -.03]); f /= np.linalg.norm(f); r_ = unit(np.cross([0, 0, 1], f)) * -1; u_ = np.cross(f, r_) * -1; u_ *= np.sign(u_[2]); P, U, n = [f * R * 1.055 + EYE * [s, 1, 1]], [(.5, .5)], 28; A_ = np.radians([4, 9, 15, 21, 27, 33, 38, 43, 50, 60, 72, 88, 106, 126, 150])
    for t in A_: rad = R * (1 + .055 * max(0, 1 - (math.degrees(t) / 40) ** 2) ** 1); P += [EYE * [s, 1, 1] + rad * (f * math.cos(t) + (r_ * math.cos(k) + u_ * math.sin(k)) * math.sin(t)) for k in np.linspace(0, 2 * math.pi, n, endpoint=False)]; U += [(.5 + .5 * min(t / math.pi * 1.35, 1) * math.cos(k), .5 + .5 * min(t / math.pi * 1.35, 1) * math.sin(k)) for k in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    F = [[0, 1 + j, 1 + (j + 1) % n] for j in range(n)] + [[1 + i * n + j, 1 + (i + 1) * n + j, 1 + (i + 1) * n + (j + 1) % n, 1 + i * n + (j + 1) % n] for i in range(len(A_) - 1) for j in range(n)]; eye.add(P, F, U, g)
# --- textures
def noise(h, w, cells, seed, wrap=True):                                       # smooth value noise
    r = np.random.default_rng(seed); g = r.random((cells[0] + 1, cells[1] + 1)); g[:, -1] = g[:, 0]; y, x = np.meshgrid(np.linspace(0, cells[0], h, endpoint=False), np.linspace(0, cells[1], w, endpoint=False), indexing='ij'); i, j = y.astype(int), x.astype(int); fy, fx = y - i, x - j; fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx); return (g[i, j] * (1 - fx) + g[i, j + 1] * fx) * (1 - fy) + (g[i + 1, j] * (1 - fx) + g[i + 1, j + 1] * fx) * fy
def save(name, A, srgb=True): h, w = A.shape[:2]; im = bpy.data.images.new(name, w, h); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; px = np.ones((h, w, 4), np.float32); px[:, :, :3] = np.clip(A, 0, 1) if A.ndim == 3 else np.clip(A, 0, 1)[:, :, None]; im.pixels.foreach_set(px.ravel()); im.filepath_raw = str(tex / f'{name}.png'); im.file_format = 'PNG'; im.save(); return im
def mix(a_, b_, t): return np.asarray(a_) * (1 - t[..., None]) + np.asarray(b_) * t[..., None]
N_ = 1024; V, Uu = np.meshgrid((np.arange(N_) + .5) / N_, (np.arange(N_) + .5) / N_, indexing='ij'); n1, n2, n3 = noise(N_, N_, (6, 24), 1), noise(N_, N_, (40, 60), 2), noise(N_, N_, (120, 160), 4)
tooth = mix((.86, .80, .66), (.50, .36, .20), np.clip(1.15 - V * 2.6 + (n1 - .5) * .7, 0, 1) ** 1.4); tooth = mix(tooth, (.30, .20, .12), np.clip(.55 - V * 5 + (n2 - .5) * .5, 0, 1)); tooth = tooth * (1 - .10 * n3[..., None]); tooth = mix(tooth, (.93, .89, .79), np.clip((V - .72) * 3, 0, .7))
gumc = mix((.30, .15, .15), (.085, .065, .068), np.clip((n1 * .55 + n2 * .45 - .36) * 4.5, 0, 1)); tong = mix((.52, .25, .25), (.40, .17, .18), np.clip(n2 * 1.2 - .1, 0, 1)) * (.86 + .28 * n3[..., None]); tong = mix(tong, (.30, .13, .15), np.clip(.35 - V, 0, 1) * 1.6)
c = np.where((Uu < .41)[..., None], tooth, np.where((Uu < .69)[..., None], gumc, tong)); rough = np.where(Uu < .41, .30 + .18 * n2, np.where(Uu < .69, .30 + .12 * n2, .34 + .16 * n3)); dbc, dr = save('T_PNWolf_Detail_BC', c), save('T_PNWolf_Detail_R', rough, False)
N_ = 1024; V, Uu = np.meshgrid((np.arange(N_) + .5) / N_ - .5, (np.arange(N_) + .5) / N_ - .5, indexing='ij'); rr = np.hypot(V, Uu) * 2; th = (np.arctan2(V, Uu) / (2 * np.pi)) % 1; dg = rr / 1.35 * 180; n1 = noise(512, 1024, (5, 140), 5); n2 = noise(512, 1024, (9, 46), 6); pi_ = lambda A: A[np.clip((dg / 45 * 511).astype(int), 0, 511), np.clip((th * 1023).astype(int), 0, 1023)]; f1, f2 = pi_(n1), pi_(n2); cl = noise(1024, 1024, (14, 14), 8)
s_ = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1)); IR, PU = 47., 13.5                     # degrees from the pole
ir = mix((.50, .30, .085), (.74, .52, .19), np.clip(f1 * .75 + f2 * .5 - .1, 0, 1)); ir = mix(ir, (.33, .17, .05), 1 - s_(dg + f2 * 6, PU, PU + 9)); ir = mix(ir, (.045, .030, .020), s_(dg + (f2 - .5) * 3, IR - 9, IR - 1)); scl = mix((.40, .30, .24), (.22, .12, .09), np.clip(s_(dg, 50, 80) + (cl - .5) * .6, 0, 1)); eyc = mix(ir, scl, s_(dg, IR - 1, IR + 4)); eyc = mix(eyc, (.004, .004, .005), 1 - s_(dg + (f2 - .5) * 1.0, PU - 1.2, PU + 1.2)); ebc = save('T_PNWolf_Eye_BC', eyc)
def mat(name, bc, r, spec=.5): m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bc; nt.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Specular IOR Level'].default_value = spec; (b.inputs['Roughness'].__setattr__('default_value', r) if isinstance(r, float) else (lambda q: (q.__setattr__('image', r), nt.links.new(q.outputs[0], b.inputs['Roughness'])))(nt.nodes.new('ShaderNodeTexImage'))); return m
md, me = mat('PNWolf_Detail', dbc, dr), mat('PNWolf_Eye', ebc, .06, .6)
teeth.make('PNWolf_Teeth', md); gum.make('PNWolf_Gums', md); tg.make('PNWolf_Tongue', md); eye.make('PNWolf_Eyes', me)
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=False)
