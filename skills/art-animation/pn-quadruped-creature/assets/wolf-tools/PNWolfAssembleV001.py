# Wolf game mesh, last step in Blender before the skeleton: textures on, tired half-closed lids as the rest shape, blink shape keys, one saved file.
#   blender --factory-startup -b -P PNWolfAssembleV001.py -- <PNWolf_PartsV001.blend> <Textures dir> <out.blend>
import bpy, sys, math, numpy as np
from pathlib import Path
a = sys.argv[sys.argv.index('--') + 1:]; src, tex, out = (Path(x).resolve() for x in a[:3]); bpy.ops.wm.open_mainfile(filepath=str(src)); o = bpy.data.objects['PNWolf_Body']; m = o.data
P = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float); EYE, R = np.array(o['eye']), o['eye_radius']
ss = lambda x, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((x - lo) / (hi - lo), 0, 1)); s45 = math.sqrt(.5); rv, dv = np.array([s45, s45, 0]), np.array([s45, -s45, 0])
lid = np.array(o['lid']).reshape(-1, 3); lu, lz = (lid - EYE) @ rv, lid[:, 2] - EYE[2]; i0, i1 = lu.argmin(), lu.argmax()
from mathutils.bvhtree import BVHTree
m.calc_loop_triangles(); T_ = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get('vertices', T_); tree = BVHTree.FromPolygons(P.tolist(), T_.reshape(-1, 3).tolist()); mid_ = lid.mean(0); dep = []
for p in lid:                                                                 # first skin met just outside the opening; a ray that falls into the socket does not count
    for k in np.arange(1.04, 1.6, .04):
        h = tree.ray_cast((mid_ + (p - mid_) * k + dv * .05).tolist(), (-dv).tolist(), .1); d_ = float((np.array(h[0]) - EYE) @ dv) if h[0] is not None else -1
        if d_ > .003: dep.append(d_); break
    else: dep.append(np.nan)
dep = np.array(dep); dep = np.where(np.isnan(dep), np.nanmedian(dep), dep); ang = np.degrees(np.arctan2(lz, np.maximum(dep, .002)))                 # real height of the rim seen from the ball's axis: the inner corner lies deep
up = lz > np.interp(lu, [lu[i0], lu[i1]], [lz[i0], lz[i1]]); grid = np.linspace(lu.min(), lu.max(), 60); curve = lambda k: np.interp(grid, lu[k][lu[k].argsort()], ang[k][lu[k].argsort()]); aU, aL = curve(up), curve(~up)
def close(P, side, upper, lower):                                             # lids slide round the eyeball: a turn about its sideways axis, so their distance to the ball never changes
    q = (P * [side, 1, 1]) - EYE; u, d, z = q @ rv, q @ dv, q[:, 2]; rho = np.hypot(d, z); fi = np.degrees(np.arctan2(z, d)); hu, hl = np.interp(u, grid, aU), np.interp(u, grid, aL); gap = np.maximum(hu - hl, 0) * (1 - ss(np.abs(u - (lu.min() + lu.max()) / 2), (lu.max() - lu.min()) * .47, (lu.max() - lu.min()) * .56)); mid = (hu + hl) / 2
    near = (rho < .024) & (d > -.002) & (np.abs(u) < .0125); reach = 1 - ss(rho, .0125, .0215); wu = (1 - ss(fi - hu, 4, 52)) * (fi >= mid) * near * reach; wl = (1 - ss(hl - fi, 4, 45)) * (fi < mid) * near * reach; t = np.radians(fi - gap * upper * wu + gap * lower * wl); q2 = rv * u[:, None] + dv * (rho * np.cos(t))[:, None] + np.array([0, 0, 1.]) * (rho * np.sin(t))[:, None]; return np.where(((wu + wl) > 0)[:, None], (q2 + EYE) * [side, 1, 1], P)
F_ = T_.reshape(-1, 3); E_ = np.concatenate([F_[:, [0, 1]], F_[:, [1, 2]], F_[:, [2, 0]]]); E_ = np.concatenate([E_, E_[:, ::-1]]); dg = np.bincount(E_[:, 0], minlength=len(P))[:, None]; raw = close
def close(P, side, upper, lower):                                             # the same with the movement evened out over neighbours, so the skin at the inner corner does not crease
    D = raw(P, side, upper, lower) - P
    for _ in range(5): D = D * .5 + np.stack([np.bincount(E_[:, 0], D[E_[:, 1], c], len(P)) for c in range(3)], 1) / dg * .5
    return P + D
base = close(close(P, 1, .33, .06), -1, .33, .06); m.vertices.foreach_set('co', base.astype(np.float32).ravel()); m.update(); o.shape_key_add(name='Basis')
for n, s in (('PNBlink_L', 1), ('PNBlink_R', -1)): k = o.shape_key_add(name=n); k.data.foreach_set('co', close(np.where((P[:, :1] * s) > 0, P, base), s, .98, .18).astype(np.float32).ravel()); k.value = 0
def image(n, srgb): im = bpy.data.images.load(str(tex / f'{n}.png')); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return im
for mt, part in ((m.materials[0], 'Body'), (m.materials[1], 'Head')):
    mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); ou, b = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0], ou.inputs[0]); t = {}
    for k in ('BC', 'N', 'ORM'): t[k] = nt.nodes.new('ShaderNodeTexImage'); t[k].image = image(f'T_PNWolf_{part}_{k}', k == 'BC')
    nt.links.new(t['BC'].outputs[0], b.inputs['Base Color']); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t['ORM'].outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[1], b.inputs['Roughness']); s2, inv, cm, nm = (nt.nodes.new(x) for x in ('ShaderNodeSeparateColor', 'ShaderNodeInvert', 'ShaderNodeCombineColor', 'ShaderNodeNormalMap'))
    nt.links.new(t['N'].outputs[0], s2.inputs[0]); nt.links.new(s2.outputs[0], cm.inputs[0]); nt.links.new(s2.outputs[1], inv.inputs[1]); nt.links.new(inv.outputs[0], cm.inputs[1]); nt.links.new(s2.outputs[2], cm.inputs[2]); nt.links.new(cm.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal']); b.inputs['Specular IOR Level'].default_value = .35      # stored DirectX style, turned for Blender
tot = 0
for x in bpy.data.objects:
    if x.type == 'MESH': x.data.calc_loop_triangles(); tot += len(x.data.loop_triangles)
print('triangles, all parts', tot, 'lid opening degrees at the middle', round(float((aU - aL)[30]), 1)); bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=False)
