# Depth pictures of the mouth and one eye with a ruler in scan units: read the lip lines and the lid outline off them and put the numbers into PNWolfOpeningsV001.py (UP, LO, LID, C0).
#   blender --factory-startup -b -P PNWolfHeadRulerV001.py -- <PNWolf_SculptV001.blend> <out dir> [mouth y0,y1,z0,z1,x] [eye x,z]
# Writes Depth_MouthSide.png (seen from +X; right = back of the head), Depth_MouthFront.png (seen from the front) and Depth_Eye45.png (seen from 45 degrees between front and side,
# thousandths, 0 = the surface at the given eye place, as LID is written). Bright = closer to the viewer. A lip line is the dark crease; a lid is the edge where the eyeball begins.
import bpy, sys, math, numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; src, out = Path(a[0]).resolve(), Path(a[1]).resolve(); out.mkdir(parents=True, exist_ok=True); y0, y1, z0, z1, xw = [float(v) for v in (a[2] if len(a) > 2 else '-.07,.05,.50,.62,.05').split(',')]; ex, ez = [float(v) for v in (a[3] if len(a) > 3 else '.036,.655').split(',')]
bpy.ops.wm.open_mainfile(filepath=str(src)); m = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.polygons)).data; m.calc_loop_triangles()
P = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float); F = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get('vertices', F); F = F.reshape(-1, 3)
Q = P[F]; k = (Q[:, :, 1].min(1) < y1 + .1) & (Q[:, :, 2].max(1) > min(z0, ez - .03)); u, i = np.unique(F[k], return_inverse=True); t = BVHTree.FromPolygons(P[u].tolist(), i.reshape(-1, 3).tolist()); print('head part', len(u), 'min', P[u].min(0).round(3), 'max', P[u].max(0).round(3))
def look(org, d): q = t.ray_cast(org, d, 2.); return q[3] if q[0] is not None else np.nan
# five by seven dots per digit, so that no font and no package is needed
G = {'0': '69BD996', '1': '2622227', '2': '691248F', '3': 'E16119E', '4': '99F1111', '5': 'F8E119E', '6': '68E9996', '7': 'F124444', '8': '6969996', '9': '6997116', '-': '000F000', '.': '0000066'}
def text(im, x, y, s, col):
    for c in s:
        for r, h in enumerate(G[c]):
            for b in range(4):
                if int(h, 16) >> (3 - b) & 1: im[max(y + r * 2, 0):y + r * 2 + 2, max(x + b * 2, 0):x + b * 2 + 2] = col
        x += 10
def picture(D, U, V, step, name, fmt, near, far):      # D[row = v upward, column = u]: distance to the viewer
    z = 4; g = np.clip((far - D) / max(far - near, 1e-9), 0, 1); g = np.where(np.isnan(D), 0, .15 + .85 * g); im = np.repeat(np.repeat(g[::-1], z, 0), z, 1)[..., None] * np.ones(3); h, w = im.shape[:2]; du, dv = U[1] - U[0], V[1] - V[0]
    for v in np.arange(math.ceil(U[0] / step - 1e-6), U[-1] / step + 1e-6): x = min(int((v * step - U[0]) / du * z), w - 1); im[:, x] = im[:, x] * .5 + np.array([.45, .1, .1]); text(im, x + 3, 3, fmt(v * step), (1, .85, 0))
    for v in np.arange(math.ceil(V[0] / step - 1e-6), V[-1] / step + 1e-6): y = min(max(h - 1 - int((v * step - V[0]) / dv * z), 0), h - 1); im[y] = im[y] * .5 + np.array([.1, .2, .45]); text(im, 3, y + 3, fmt(v * step), (.4, .85, 1))
    b = bpy.data.images.new(name, w, h); b.pixels.foreach_set(np.concatenate([im[::-1], np.ones((h, w, 1))], 2).astype(np.float32).ravel()); b.filepath_raw = str(out / (name + '.png')); b.file_format = 'PNG'; b.save(); print(name, w, 'x', h)
n = 260; Y, Z, X = np.linspace(y0, y1, n), np.linspace(z0, z1, n), np.linspace(-xw, xw, n); hu = lambda v: f'{v:.2f}'; th = lambda v: f'{v * 1e3:.0f}'
S = np.array([[look((1., y, z), (-1, 0, 0)) for y in Y] for z in Z]); picture(S, Y, Z, .01, 'Depth_MouthSide', hu, *np.nanquantile(S, [.01, .97]))
S = np.array([[look((x, -1., z), (0, 1, 0)) for x in X] for z in Z]); picture(S, X, Z, .01, 'Depth_MouthFront', hu, *np.nanquantile(S, [.01, .9]))
q = t.ray_cast((ex, -1., ez), (0, 1, 0), 2.); assert q[0] is not None, 'nothing at the eye place: look at Depth_MouthFront and the review pictures, then give x,z'; c = np.array(q[0]); r = math.sqrt(.5); d, s = np.array([r, -r, 0]), np.array([r, r, 0]); U = np.linspace(-.02, .02, n)
S = np.array([[look((c + d * .3 + s * u_ + [0, 0, v]).tolist(), (-d).tolist()) for u_ in U] for v in U]) - .3; picture(S, U, U, .005, 'Depth_Eye45', th, *np.nanquantile(S, [.05, .95])); print('eye place on the surface', c.round(4))
