"""Costume blockout + dimension sheet from a costume recipe (any character exported by PNExportCharacterReferenceV001).

    & Docs\\Tools\\PNMageAAA\\PNRunBlenderV001.ps1 -Script SkillPackages\\pn-character-parts\\scripts\\blender\\pn_costume_blockout.py `
        -ScriptArgs '--reference','<Saved/PNCharacterReference/<char>/<stamp>>','--recipe','<recipe.json>','--out','<dir>'

What it makes (for the user's paintover = gate G1):
  <out>/before_<view>.png   current runtime look (body + equipped parts), flat colours
  <out>/after_<view>.png    recipe layers replace the parts listed in recipe.hide_current_parts
  <out>/dimensions.json/.md landmark heights, per-layer top/hem/slit, staff length/head vs target, clearance checks
  <out>/blockout.blend      the scene, for hand tweaks
Layers are surfaces around the body axis: radius(azimuth, z) = max body/inner-layer radius from the layer top down
to z (so a layer never cuts into hips or an inner layer) + ease + flare * t^1.4. Proportions and colour zones only:
real drape, folds and thickness come from the pattern build (P3).
Azimuth: 0 = character front (toes direction), +90 = character left (thigh_r -> thigh_l).
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

AZ_STEP = 3.0
Z_STEP = 0.01


def parse_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument('--reference', required=True)
    parser.add_argument('--recipe', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--views', default='front,side,back,threequarter')
    parser.add_argument('--res', default='1200x1800')
    return parser.parse_args(argv)


def log(message):
    print('[PNCostume] ' + message, flush=True)


# ---------------------------------------------------------------- scene helpers
def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def material(name, rgb):
    """Recipe colours are display (sRGB) values; Blender material colours are linear."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (srgb_to_linear(rgb[0]), srgb_to_linear(rgb[1]), srgb_to_linear(rgb[2]), 1.0)
    return mat


def mesh_object(name, verts, faces, mats, face_mats=None, collection=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    mesh.update()
    for m in mats:
        mesh.materials.append(m)
    if face_mats is not None:
        mesh.polygons.foreach_set('material_index', list(face_mats))
    obj = bpy.data.objects.new(name, mesh)
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


# ---------------------------------------------------------------- reference
class Reference:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.manifest = json.loads((self.folder / 'manifest.json').read_text(encoding='utf-8'))
        self.meshes = {}
        for row in self.manifest['meshes']:
            if row.get('ok'):
                data = json.loads(Path(row['file']).read_text(encoding='utf-8'))
                self.meshes[row['name']] = dict(row=row, verts=np.array(data['verts'], dtype=float), tris=data['tris'])
        self.landmarks = {k: np.array(v) for k, v in self.manifest['landmarks'].items()}
        body = self.meshes['Body']['verts']
        low = [body[:, 2].min()] + [m['verts'][:, 2].min() for n, m in self.meshes.items() if 'Boots' in n]
        self.floor = float(min(low))
        self.axis = self.landmarks['pelvis'][:2].copy()
        fwd = (self.landmarks['ball_l'] + self.landmarks['ball_r'] - self.landmarks['foot_l'] - self.landmarks['foot_r'])[:2]
        self.fwd = fwd / np.linalg.norm(fwd)
        left = (self.landmarks['thigh_l'] - self.landmarks['thigh_r'])[:2]
        left = left - self.fwd * np.dot(left, self.fwd)
        self.left = left / np.linalg.norm(left)
        self.top = float(max(m['verts'][:, 2].max() for n, m in self.meshes.items() if n in ('Body', 'Face')))

    def height(self, expr):
        """'pelvis+0.08' -> metres above floor; a plain number is already above floor."""
        if isinstance(expr, (int, float)):
            return float(expr)
        expr = str(expr).replace(' ', '')
        for sign in ('+', '-'):
            if sign in expr[1:]:
                name, value = expr.split(sign, 1)
                base = self.landmarks[name][2] - self.floor
                return base + float(value) * (1 if sign == '+' else -1)
        return self.landmarks[expr][2] - self.floor

    def direction(self, azimuth_deg):
        a = math.radians(azimuth_deg)
        return self.fwd * math.cos(a) + self.left * math.sin(a)


class Occupancy:
    """max radius from the body axis per (azimuth bin, z bin), seeded from body + kept parts."""

    def __init__(self, ref, point_sets):
        self.ref = ref
        self.az = np.arange(-180.0, 180.0, AZ_STEP)
        self.nz = int(math.ceil((ref.top - ref.floor) / Z_STEP)) + 2
        self.grid = np.zeros((len(self.az), self.nz))
        pts_all = np.vstack(point_sets)
        self.arm_cutoffs = {}
        keep = np.ones(len(pts_all), dtype=bool)
        radius_all = np.hypot(*(pts_all[:, :2] - ref.axis).T)
        z_bin = ((pts_all[:, 2] - ref.floor) / Z_STEP).astype(int)
        for zi in np.unique(z_bin):
            mask = z_bin == zi
            r = np.sort(radius_all[mask])
            gaps = np.where((np.diff(r) > 0.04) & (r[:-1] > 0.06))[0]
            if len(gaps):                      # arms/sleeves of the reference pose sit beyond the first radial gap
                cutoff = r[gaps[0]] + 1e-4
                keep &= ~(mask & (radius_all > cutoff))
                self.arm_cutoffs[int(zi)] = float(cutoff)
        for pts in [pts_all[keep]]:
            rel = pts[:, :2] - ref.axis
            fwd = rel @ ref.fwd
            left = rel @ ref.left
            az = np.degrees(np.arctan2(left, fwd))
            r = np.hypot(fwd, left)
            ai = np.clip(((az + 180.0) / AZ_STEP).astype(int), 0, len(self.az) - 1)
            zi = np.clip(((pts[:, 2] - ref.floor) / Z_STEP).astype(int), 0, self.nz - 1)
            np.maximum.at(self.grid, (ai, zi), r)
        # spread each sample to neighbouring azimuth bins (body points are sparse on the sides)
        spread = self.grid.copy()
        for shift in (-2, -1, 1, 2):
            spread = np.maximum(spread, np.roll(self.grid, shift, axis=0))
        self.grid = spread

    def column(self, azimuth):
        i = int(((azimuth + 180.0) % 360.0) / AZ_STEP) % len(self.az)
        return self.grid[i]

    def stamp(self, azimuth, z_values, radii):
        i = int(((azimuth + 180.0) % 360.0) / AZ_STEP) % len(self.az)
        for z, r in zip(z_values, radii):
            zi = int(min(max(z / Z_STEP, 0), self.nz - 1))
            self.grid[i, zi] = max(self.grid[i, zi], r)


def interp_hem(keys, azimuth):
    keys = sorted(keys)
    if len(keys) == 1:
        return keys[0][1]
    xs = [k[0] for k in keys]
    ys = [k[1] for k in keys]
    if azimuth <= xs[0]:
        return ys[0]
    if azimuth >= xs[-1]:
        return ys[-1]
    return float(np.interp(azimuth, xs, ys))


def build_skirt(ref, occ, layer, zones, col, rows=36):
    a0, a1 = layer['span']
    full = (a1 - a0) >= 359.0
    step = AZ_STEP
    azimuths = list(np.arange(a0, a1 + (0 if full else 1e-6), step))
    if full:
        azimuths = list(np.arange(-180.0, 180.0, step))
    top = ref.height(layer['top'])
    ease = layer.get('ease_top', 0.02)
    gap = layer.get('offset', 0.008)
    flare_keys = layer.get('flare', 0.3)
    flare_keys = flare_keys if isinstance(flare_keys, list) else [[0, float(flare_keys)]]
    verts, faces, face_mats, stamps = [], [], [], []
    hem_heights = []
    trim = layer.get('trim')
    trim_w = trim['width'] if trim else 0.0
    for azimuth in azimuths:
        key_az = ((azimuth + 180.0) % 360.0) - 180.0 if full else azimuth
        hem = interp_hem(layer['hem'], key_az)
        flare = interp_hem(flare_keys, key_az)
        hem_heights.append(hem)
        column = occ.column(azimuth)
        zs = [top + (hem - top) * t for t in np.linspace(0.0, 1.0, rows + 1)]
        radii, running = [], 0.0
        for k, z in enumerate(zs):
            zi_top, zi = int(top / Z_STEP), int(max(z, 0) / Z_STEP)
            running = max(running, column[min(zi, occ.nz - 1):min(zi_top, occ.nz - 1) + 1].max(initial=0.0))
            t = k / rows
            radii.append(running + (ease if k == 0 else max(ease, gap)) + flare * t ** 1.4)
        d = ref.direction(azimuth)
        for z, r in zip(zs, radii):
            xy = ref.axis + d * r
            verts.append((xy[0], xy[1], ref.floor + z))
        stamps.append((azimuth, zs, radii))
    cols = len(azimuths)
    span_len = [0.0]
    for c in range(1, cols):
        mid_r = 0.5 * (stamps[c][2][-1] + stamps[c - 1][2][-1])
        span_len.append(span_len[-1] + math.radians(step) * mid_r)
    total = span_len[-1]
    edges = trim['edges'] if trim else []
    for c in range(cols - (0 if full else 1)):
        c2 = (c + 1) % cols
        for k in range(rows):
            faces.append((c * (rows + 1) + k, c2 * (rows + 1) + k, c2 * (rows + 1) + k + 1, c * (rows + 1) + k + 1))
            z_mid = 0.5 * (stamps[c][1][k] + stamps[c][1][k + 1])
            hem_mid = 0.5 * (hem_heights[c] + hem_heights[c2])
            is_trim = 'hem' in edges and (z_mid - hem_mid) < trim_w
            if 'sides' in edges and not full:
                s = 0.5 * (span_len[c] + span_len[c2])
                is_trim = is_trim or s < trim_w or (total - s) < trim_w
            face_mats.append(2 if is_trim else 0)
    for azimuth, zs, radii in stamps:
        occ.stamp(azimuth, zs, radii)
    outer = material(layer['zone'], zones[layer['zone']]['rgb'])
    inner_zone = layer.get('inner_zone', layer['zone'])
    inner = material(inner_zone, zones[inner_zone]['rgb'])
    gold_zone = trim['zone'] if trim else layer['zone']
    gold = material(gold_zone, zones[gold_zone]['rgb'])
    obj = mesh_object(layer['name'], verts, faces, [outer, inner, gold, gold], face_mats, col)
    mod = obj.modifiers.new('thickness', 'SOLIDIFY')
    mod.thickness = 0.006
    mod.offset = -1.0
    mod.material_offset = 1
    mod.use_flip_normals = False
    report = dict(name=layer['name'], kind='skirt', zone=layer['zone'], top_m=round(top, 3),
                  hem_min_m=round(min(hem_heights), 3), hem_max_m=round(max(hem_heights), 3),
                  hem_radius_max_m=round(max(s[2][-1] for s in stamps), 3), top_radius_min_m=round(min(s[2][0] for s in stamps), 3),
                  span_deg=layer['span'], motion=layer.get('motion'), why=layer.get('why'))
    return obj, report


def build_band(ref, occ, layer, zones, col):
    z0, z1 = ref.height(layer['bottom']), ref.height(layer['top'])
    azimuths = list(np.arange(-180.0, 180.0, AZ_STEP))
    verts, faces = [], []
    for azimuth in azimuths:
        column = occ.column(azimuth)
        r = column[int(z0 / Z_STEP):int(z1 / Z_STEP) + 1].max(initial=0.0) + layer.get('ease_top', 0.03)
        d = ref.direction(azimuth)
        for z in (z0, z1):
            xy = ref.axis + d * r
            verts.append((xy[0], xy[1], ref.floor + z))
        occ.stamp(azimuth, [z0, z1], [r, r])
    n = len(azimuths)
    for c in range(n):
        c2 = (c + 1) % n
        faces.append((2 * c, 2 * c2, 2 * c2 + 1, 2 * c + 1))
    mat = material(layer['zone'], zones[layer['zone']]['rgb'])
    obj = mesh_object(layer['name'], verts, faces, [mat], None, col)
    mod = obj.modifiers.new('thickness', 'SOLIDIFY')
    mod.thickness = 0.01
    return obj, dict(name=layer['name'], kind='band', top_m=round(z1, 3), bottom_m=round(z0, 3), motion=layer.get('motion'))


# ---------------------------------------------------------------- staff
def staff_measure(points):
    centre = points.mean(axis=0)
    _, _, vt = np.linalg.svd(points - centre, full_matrices=False)
    axis = vt[0]
    proj = (points - centre) @ axis
    length = float(proj.max() - proj.min())
    top_mask = proj > proj.max() - 0.2 * length
    bottom_mask = proj < proj.min() + 0.2 * length
    def width(mask):
        sub = points[mask] - centre
        sub = sub - np.outer(sub @ axis, axis)
        return float(2 * np.linalg.norm(sub, axis=1).max()) if len(sub) else 0.0
    if width(bottom_mask) > width(top_mask):
        axis = -axis
        proj = -proj
        top_mask, bottom_mask = bottom_mask, top_mask
    return dict(centre=centre, axis=axis, length=length, head_diameter=width(top_mask), proj_min=float(proj.min()))


def shrink_staff_head(objs, ref, side_offset, target_head):
    """Scale the head (the wide top section) about its base toward target_head diameter; returns before/after numbers."""
    place = ref.axis - ref.left * side_offset
    pts = np.vstack([np.array([v.co[:] for v in o.data.vertices]) for o in objs])
    radial = np.hypot(pts[:, 0] - place[0], pts[:, 1] - place[1])
    top = pts[:, 2].max()
    bins = np.arange(ref.floor, top + 0.01, 0.01)
    width = np.array([2 * radial[(pts[:, 2] >= z) & (pts[:, 2] < z + 0.01)].max(initial=0.0) for z in bins])
    head_width = width.max()
    base_index = int(np.argmax(width))              # widest slice is inside the head; walk down to where it narrows
    while base_index > 0 and width[base_index - 1] > 0.35 * head_width:
        base_index -= 1
    base_z = bins[base_index]
    factor = min(1.0, target_head / head_width) if head_width > 0 else 1.0
    for obj in objs:
        for v in obj.data.vertices:
            if v.co.z >= base_z:
                v.co.x = place[0] + (v.co.x - place[0]) * factor
                v.co.y = place[1] + (v.co.y - place[1]) * factor
                v.co.z = base_z + (v.co.z - base_z) * factor
        obj.data.update()
    final_top = max(max(v.co.z for v in o.data.vertices) for o in objs)
    return dict(head_width_before_m=round(float(head_width), 3), head_scale=round(float(factor), 3),
                head_base_m=round(float(base_z - ref.floor), 3), final_length_m=round(float(final_top - ref.floor), 3))


def upright_staff(objs, points, info, ref, scale, side_offset):
    """Stand the staff upright on the floor at the character's right, scaled uniformly about its base."""
    from mathutils import Matrix, Vector
    axis = Vector(info['axis'])
    rot = axis.rotation_difference(Vector((0, 0, 1))).to_matrix().to_4x4()
    base = Vector(info['centre']) + axis * info['proj_min']
    place = ref.axis - ref.left * side_offset
    m = (Matrix.Translation(Vector((place[0], place[1], ref.floor))) @ Matrix.Scale(scale, 4) @ rot @ Matrix.Translation(-base))
    for obj in objs:
        obj.data.transform(m)
        obj.data.update()


# ---------------------------------------------------------------- guides, cameras, render
def build_guides(ref, rows, col, view_dir, frame_half_width):
    """Horizontal lines across the frame (perpendicular to the view) + labels at the frame's left edge."""
    for obj in list(col.objects):
        bpy.data.objects.remove(obj)
    mat = material('guide', (0.95, 0.25, 0.25))
    text_mat = material('guide_text', (0.08, 0.08, 0.08))
    right = np.array([-view_dir[1], view_dir[0]])           # camera right = forward(-view_dir) x up
    near = ref.axis + view_dir * 0.9                         # in front of the character, toward the camera
    for index, (label, z) in enumerate(rows):
        p0 = near - right * frame_half_width
        p1 = near + right * frame_half_width
        h = 0.0018
        verts = [(p0[0], p0[1], ref.floor + z - h), (p1[0], p1[1], ref.floor + z - h),
                 (p1[0], p1[1], ref.floor + z + h), (p0[0], p0[1], ref.floor + z + h)]
        mesh_object('guide_%02d' % index, verts, [(0, 1, 2, 3)], [mat], None, col)
        curve = bpy.data.curves.new('label_%02d' % index, 'FONT')
        curve.body = '%s %.2f m' % (label, z)
        curve.size = 0.032
        txt = bpy.data.objects.new('label_%02d' % index, curve)
        txt.data.materials.append(text_mat)
        anchor = near - right * (frame_half_width - 0.02) + view_dir * 0.01
        txt.location = (anchor[0], anchor[1], ref.floor + z + 0.006)
        col.objects.link(txt)


def look_at(obj, target):
    from mathutils import Vector
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()


def render_views(ref, out, prefix, views, res, guides, guide_rows):
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.display.shading.show_cavity = True
    scene.display.shading.background_type = 'VIEWPORT'
    scene.display.shading.background_color = (0.86, 0.86, 0.86)
    scene.view_settings.view_transform = 'Standard'
    w, h = (int(x) for x in res.split('x'))
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.film_transparent = False
    height = ref.top - ref.floor
    centre = (ref.axis[0], ref.axis[1], ref.floor + height * 0.5)
    cam_data = bpy.data.cameras.new('cam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = height * 1.08 * max(1.0, w / h)
    frame_half_width = 0.5 * cam_data.ortho_scale * (w / h if w < h else 1.0)
    cam = bpy.data.objects.new('cam', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    azimuth = {'front': 0.0, 'side': 90.0, 'back': 180.0, 'threequarter': 35.0}
    files = []
    for view in views:
        d = ref.direction(azimuth[view])
        cam.location = (centre[0] + d[0] * 6.0, centre[1] + d[1] * 6.0, centre[2])
        look_at(cam, centre)
        build_guides(ref, guide_rows, guides, d, frame_half_width)
        for obj in guides.objects:
            if obj.type == 'FONT':
                obj.rotation_euler = cam.rotation_euler
        scene.render.filepath = str(out / ('%s_%s.png' % (prefix, view)))
        bpy.ops.render.render(write_still=True)
        files.append(scene.render.filepath)
    bpy.data.objects.remove(cam)
    return files


# ---------------------------------------------------------------- main
def main():
    args = parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    recipe = json.loads(Path(args.recipe).read_text(encoding='utf-8'))
    ref = Reference(args.reference)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    zones = recipe['zones']
    skin = material('skin', (0.78, 0.62, 0.53))
    part_mat = material('current_part', (0.55, 0.55, 0.6))
    staff_mat = material('current_staff', (0.75, 0.6, 0.3))

    body_col = collection('reference')
    hidden_parts = set(recipe.get('hide_current_parts', []))
    current, staff_objs, staff_pts = {}, [], []
    for name, m in ref.meshes.items():
        is_staff = name.startswith('Staff_')
        mat = skin if name in ('Body', 'Face') else (staff_mat if is_staff else part_mat)
        obj = mesh_object(name, m['verts'], m['tris'], [mat], None, body_col)
        current[name] = obj
        if is_staff:
            staff_objs.append(obj)
            staff_pts.append(m['verts'])
    staff_info = staff_measure(np.vstack(staff_pts)) if staff_pts else None

    # --- dimensions: landmarks
    lm = {k: round(float(v[2] - ref.floor), 3) for k, v in ref.landmarks.items()}
    dims = dict(recipe=recipe['recipe'], reference=str(ref.folder), floor_z=ref.floor, character_height_m=round(ref.top - ref.floor, 3),
                landmarks_m=lm, layers=[], staff={}, checks={})

    # --- before renders (staff stood upright beside the character, current size)
    if staff_info:
        upright_staff(staff_objs, None, staff_info, ref, 1.0, 0.55)
    guides = collection('guides')
    guide_rows = [('floor', 0.0), ('knee', lm.get('calf_l', 0)), ('pelvis', lm.get('pelvis', 0)),
                  ('waist', lm.get('spine_01', 0)), ('shoulder', lm.get('upperarm_l', 0)), ('head', lm.get('head', 0)),
                  ('top', round(ref.top - ref.floor, 3))]
    views = [v for v in args.views.split(',') if v]
    before = render_views(ref, out, 'before', views, args.res, guides, guide_rows)

    # --- after: hide listed parts, build layers inside -> out, rescale staff
    for name, obj in current.items():
        if any(h in name for h in hidden_parts):
            obj.hide_render = True
    sources = recipe.get('occupancy_parts', ['Body'])
    kept = [m['verts'] for n, m in ref.meshes.items()
            if any(s in n for s in sources) and not any(h in n for h in hidden_parts)]
    occ = Occupancy(ref, kept)
    dims['occupancy_parts'] = [n for n in ref.meshes if any(s in n for s in sources) and not any(h in n for h in hidden_parts)]
    layer_col = collection('layers')
    for layer in recipe['layers']:
        if layer['kind'] == 'skirt':
            _, report = build_skirt(ref, occ, layer, zones, layer_col)
        elif layer['kind'] == 'band':
            _, report = build_band(ref, occ, layer, zones, layer_col)
        else:
            continue
        dims['layers'].append(report)
    slit_top = ref.height(recipe['slit_top']) if recipe.get('slit_top') else None
    if staff_info:
        target = recipe.get('staff', {})
        scale = target.get('target_total_length', staff_info['length']) / staff_info['length']
        # the staff already stands upright from the before pass: describe that pose and rescale about its base
        upright_staff(staff_objs, None, dict(staff_info, centre=np.array([ref.axis[0] - ref.left[0] * 0.55, ref.axis[1] - ref.left[1] * 0.55, ref.floor + staff_info['length'] / 2]),
                                             axis=np.array([0, 0, 1.0]), proj_min=-staff_info['length'] / 2), ref, scale, 0.55)
        dims['staff'] = dict(current_length_m=round(staff_info['length'], 3), current_head_diameter_m=round(staff_info['head_diameter'], 3),
                             target_length_m=target.get('target_total_length'), target_head_diameter_m=target.get('target_head_diameter'),
                             uniform_scale=round(scale, 3), head_after_uniform_scale_m=round(staff_info['head_diameter'] * scale, 3),
                             head_height_m=round(float(ref.top - ref.floor - lm.get('neck_01', 0)), 3),
                             note='after renders: uniform scale to target length, then the head section scaled about its base toward the target diameter (the part rebuild does this properly)')
        if target.get('target_head_diameter'):
            dims['staff']['head_pass'] = shrink_staff_head(staff_objs, ref, 0.55, target['target_head_diameter'])
    hem_rows = {}
    for l in dims['layers']:
        if l['kind'] == 'skirt':
            hem_rows.setdefault(round(l['hem_min_m'], 2), []).append(l['name'])
    rows = [('floor', 0.0)] + [(' / '.join(names) + ' hem', z) for z, names in sorted(hem_rows.items())]
    rows += [('slit top', round(slit_top, 3))] if slit_top else []
    rows += [('belt', next((l['top_m'] for l in dims['layers'] if l['kind'] == 'band'), 0)), ('shoulder', lm.get('upperarm_l', 0))]
    after = render_views(ref, out, 'after', views, args.res, guides, rows)

    # --- checks
    min_hem = min([l['hem_min_m'] for l in dims['layers'] if l['kind'] == 'skirt'] or [1.0])
    need = recipe.get('checks', {}).get('min_hem_floor_clearance', 0.02)
    dims['checks'] = dict(min_hem_floor_clearance_m=min_hem, required_m=need, hem_clear=min_hem >= need,
                          note='static ref-pose blockout; motion clearance is gated later on the real garment')
    dims['renders'] = dict(before=before, after=after)
    (out / 'dimensions.json').write_text(json.dumps(dims, indent=1, ensure_ascii=False), encoding='utf-8')
    lines = ['# %s dimensions (blockout, ref pose)' % recipe['character'], '',
             'Character height %.2f m. Heights are metres above floor.' % dims['character_height_m'], '',
             '| landmark | height |', '|---|---|']
    lines += ['| %s | %.2f |' % (k, v) for k, v in sorted(lm.items(), key=lambda kv: kv[1])]
    lines += ['', '| layer | kind | top | hem (min-max) | hem radius max | motion |', '|---|---|---|---|---|---|']
    for l in dims['layers']:
        if l['kind'] == 'skirt':
            lines.append('| %s | skirt | %.2f | %.2f-%.2f | %.2f | %s |' % (l['name'], l['top_m'], l['hem_min_m'], l['hem_max_m'], l['hem_radius_max_m'], l.get('motion') or ''))
        else:
            lines.append('| %s | band | %.2f | %.2f (bottom) | - | %s |' % (l['name'], l['top_m'], l['bottom_m'], l.get('motion') or ''))
    if slit_top:
        lines += ['', 'Slit top: %.2f m.' % slit_top]
    if dims['staff']:
        s = dims['staff']
        lines += ['', 'Staff: current %.2f m long, head %.2f m; target %s m / head %s m; uniform scale %.2f -> head %.2f m.' % (
            s['current_length_m'], s['current_head_diameter_m'], s['target_length_m'], s['target_head_diameter_m'], s['uniform_scale'], s['head_after_uniform_scale_m'])]
        if s.get('head_pass'):
            h = s['head_pass']
            lines += ['Staff head pass: head %.2f m scaled x%.2f about its base at %.2f m; final length %.2f m.' % (
                h['head_width_before_m'], h['head_scale'], h['head_base_m'], h['final_length_m'])]
    lines += ['', 'Hem floor clearance: %.3f m (required %.3f) -> %s' % (min_hem, need, 'OK' if dims['checks']['hem_clear'] else 'FAIL')]
    (out / 'dimensions.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    bpy.ops.wm.save_as_mainfile(filepath=str(out / 'blockout.blend'))
    log('_OK blockout -> %s (%d layers, renders %d)' % (out, len(dims['layers']), len(before) + len(after)))


if __name__ == '__main__':
    main()
