"""Body shape variant: duplicate a skeletal body mesh and reshape soft regions (e.g. bust volume) on every LOD (Unreal).

    & Docs\\Tools\\PNMageAAA\\PNRunUnrealPythonV001.ps1 -Script SkillPackages\\pn-character-parts\\scripts\\PNBodyShapeVariantV001.py `
        -ScriptArgs '--recipe','Docs/Characters/CHR_002_ElementalMage/AAA/PNMageBodyShapeV001.json' [-ScriptArgs ... '--dry-run'] -LogName body_shape

Recipe:
  { "source": "/Game/.../SK_Body_V002.SK_Body_V002", "dest": "/Game/.../SK_Body_V003.SK_Body_V003",
    "forward": [0, 1, 0], "up": [0, 0, 1],                  # mesh component axes (MetaHuman: +Y front, +Z up, +X left)
    "regions": [ { "name": "bust_l", "kind": "inflate",
                   "apex": { "z_cm": [118, 136], "x_cm": [2, 20] },   # apex = most forward LOD0 vertex in this band
                   "side": "l", "midline_cm": 2.5,            # only +X (left) vertices; fade to 0 within 2.5 cm of the midline
                   "radius_cm": 11.0,        # smooth (cosine) falloff around the apex, 0 at the radius
                   "center_depth_cm": 7.0,   # inflate about a point this far behind the apex
                   "scale": 0.3,             # apex moves forward scale * depth
                   "lift_cm": 0.0 } ],       # optional upward shift at full weight
    "protect": { "above_z_cm": 145.0 },      # region (bust) moves stay below this (neck seam with the face mesh)
    "seam": { "face_old": "<face the body was built with>", "face_new": "<new MetaHuman face, same topology>",
              "match_cm": 0.05, "falloff_cm": 10.0,      # optional: refit the neck opening to a new face (see seam_field)
              "normal_falloff_cm": 4.0,                  # seam normals = the face's boundary normals, faded over 4 cm
              "copy_weights": true,                      # ring skin weights = the face's (bones mapped by name)
              "overlap_cm": 0.15, "tuck_cm": 0.05 },     # ring slid under the face edge (toward axis_bone, then inward)
    "why": "..." }
Every LOD is read, reshaped with the same apexes (found on LOD0) and written back with the original vertex order, bone
weights and UVs (Geometry Script CopyMeshFromSkeletalMesh / CopyMeshToSkeletalMesh). Normals of the reshaped vertices
get only the change the reshape causes (recomputed-after minus recomputed-before, blended by the falloff), so authored
normals elsewhere - and the neck seam - stay untouched. The source is never modified; the destination must not exist.
--dry-run logs apexes and displacement statistics without creating the asset. Writes Saved/PNBodyShape/<dest>-<stamp>.json.
"""
import argparse
import json
import math
import time
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]
AU = unreal.GeometryScript_AssetUtils
Q = unreal.GeometryScript_MeshQueries
N = unreal.GeometryScript_Normals
E = unreal.GeometryScript_MeshEdits


def log(message):
    unreal.log('[PNBodyShape] ' + message)


def pick(result, kind):
    for item in result if isinstance(result, tuple) else (result,):
        if isinstance(item, kind):
            return item
    raise RuntimeError('no %s in %r' % (kind.__name__, result))


def read_lod(asset, lod):
    mesh = unreal.DynamicMesh()
    read = unreal.GeometryScriptMeshReadLOD(lod_type=unreal.GeometryScriptLODType.SOURCE_MODEL, lod_index=lod)
    result = AU.copy_mesh_from_skeletal_mesh(asset, mesh, unreal.GeometryScriptCopyMeshFromAssetOptions(), read)
    outcome = [r for r in (result if isinstance(result, tuple) else ()) if isinstance(r, unreal.GeometryScriptOutcomePins)]
    if outcome and outcome[0] != unreal.GeometryScriptOutcomePins.SUCCESS:
        return None
    return pick(result, unreal.DynamicMesh) if isinstance(result, tuple) else mesh


def positions(mesh):
    return list(pick(Q.get_all_vertex_positions(mesh, False), unreal.GeometryScriptVectorList).convert_vector_list_to_array())


def lod_total(asset):
    """Real LOD count (reading a source LOD past the last one silently returns the last one again)."""
    for getter in (lambda: len(asset.get_editor_property('lod_info')),
                   lambda: unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).get_lod_count(asset),
                   lambda: unreal.EditorSkeletalMeshLibrary.get_lod_count(asset)):
        try:
            count = int(getter())
            if count > 0:
                return count
        except Exception:  # noqa: BLE001
            continue
    raise RuntimeError('cannot read the LOD count')


def vertex_normals(mesh):
    return list(pick(N.get_mesh_per_vertex_normals(mesh, True), unreal.GeometryScriptVectorList).convert_vector_list_to_array())


def to_vector_list(points):
    return pick(unreal.GeometryScript_List.convert_array_to_vector_list(points), unreal.GeometryScriptVectorList)


def vec(values):
    return unreal.Vector(float(values[0]), float(values[1]), float(values[2]))


def find_apex(points, spec, forward):
    lo_z, hi_z = spec['z_cm']
    lo_x, hi_x = spec['x_cm']
    best = None
    for p in points:
        if lo_z <= p.z <= hi_z and lo_x <= p.x <= hi_x:
            score = p.dot(forward)
            if best is None or score > best[0]:
                best = (score, p)
    if best is None:
        raise RuntimeError('no vertex in apex band %s' % spec)
    return best[1]


def weights_and_targets(points, regions, forward, up, protect_z):
    """Per vertex: (new position, falloff weight) for the reshaped ones."""
    moved = {}
    for region in regions:
        apex, radius = region['apex_point'], float(region['radius_cm'])
        centre = apex - forward * float(region['center_depth_cm'])
        scale, lift = float(region['scale']), float(region.get('lift_cm', 0.0))
        side = {'l': 1.0, 'r': -1.0}.get(region.get('side', ''), 0.0)
        midline = float(region.get('midline_cm', 0.0))
        for index, p in enumerate(points):
            if p.z > protect_z:
                continue
            d = (p - apex).length()
            if d >= radius:
                continue
            w = 0.5 * (1.0 + math.cos(math.pi * d / radius))
            if side:
                # Stay on this side and fade to nothing at the midline (keeps the cleavage line).
                lateral = p.x * side
                if lateral <= 0.0:
                    continue
                if midline > 0.0 and lateral < midline:
                    t = lateral / midline
                    w *= t * t * (3.0 - 2.0 * t)
            base, weight = moved.get(index, (p, 0.0))
            target = base + (p - centre) * (scale * w) + up * (lift * w)
            moved[index] = (target, max(weight, w))
    return moved


def bones_info(mesh):
    info = unreal.GeometryScript_BoneWeights.get_all_bones_info(mesh)
    rows = next(item for item in (info if isinstance(info, tuple) else (info,)) if not isinstance(item, unreal.DynamicMesh))
    return list(rows)


def bone_weights(mesh, vertex):
    result = unreal.GeometryScript_BoneWeights.get_vertex_bone_weights(mesh, vertex)
    for item in result if isinstance(result, tuple) else (result,):
        if isinstance(item, (list, unreal.Array)):
            return [(int(w.bone_index), float(w.weight)) for w in item]
    return []


def seam_field(spec, body_points, body_bones):
    """Neck seam with a new MetaHuman face (2026-11-21, Celeste on the mage body).

    The old face's lowest ring coincides with the body's neck opening. The new face (same topology) is posed at runtime by the
    body's bones (ABP_Face CopyPoseFromMesh), so each new-face vertex lands at sum_b w_b * T_body[A(b)] * T_newface[A(b)]^-1 * p,
    with A(b) the nearest ancestor of the face bone that the body skeleton has. Body vertices coincident with old-face vertex i
    move to that runtime position of new-face vertex i; returns [(body index, seam point, delta, face normal)].
    Normals matter as much as positions: a new face's boundary normals differed 8-19 deg from the old body's (old pair
    0.2 deg), which showed as a line around the back of the neck in daylight (2026-11-21)."""
    old_face, new_face = read_lod(unreal.load_asset(spec['face_old']), 0), read_lod(unreal.load_asset(spec['face_new']), 0)
    old_points, new_points = positions(old_face), positions(new_face)
    new_normals = vertex_normals(new_face)
    if len(old_points) != len(new_points):
        raise RuntimeError('face topologies differ: %d vs %d vertices' % (len(old_points), len(new_points)))
    body_by_name = {str(b.name): b.world_transform for b in body_bones}
    body_index = {str(b.name): int(b.index) for b in body_bones}
    face_bones = bones_info(new_face)
    by_index = {int(b.index): b for b in face_bones}
    anchor = {}
    for bone in face_bones:
        walk = bone
        while walk is not None and str(walk.name) not in body_by_name:
            walk = by_index.get(int(walk.parent_index))
        anchor[int(bone.index)] = (walk.world_transform, body_by_name[str(walk.name)], body_index[str(walk.name)]) if walk is not None else None
    cell = float(spec.get('match_cm', 0.05))
    grid = {}
    for index, q in enumerate(body_points):
        grid.setdefault((round(q.x / cell), round(q.y / cell), round(q.z / cell)), []).append(index)
    pairs = []
    for i, q in enumerate(old_points):
        key = (round(q.x / cell), round(q.y / cell), round(q.z / cell))
        hits = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1)
                for j in grid.get((key[0] + dx, key[1] + dy, key[2] + dz), []) if (body_points[j] - q).length() <= cell]
        if not hits:
            continue
        runtime = unreal.Vector(0.0, 0.0, 0.0)
        normal = unreal.Vector(0.0, 0.0, 0.0)
        total = 0.0
        skin = {}
        for bone, weight in bone_weights(new_face, i):
            pair = anchor.get(bone)
            if pair is None or weight <= 0.0:
                continue
            face_ref, body_ref, body_bone = pair
            skin[body_bone] = skin.get(body_bone, 0.0) + weight
            runtime += body_ref.transform_location(face_ref.inverse_transform_location(new_points[i])) * weight
            normal += body_ref.transform_direction(face_ref.inverse_transform_direction(new_normals[i])) * weight
            total += weight
        if total <= 0.0:
            continue
        runtime = runtime * (1.0 / total)
        for j in hits:
            # (body vertex, its position, position delta, the face's runtime normal there)
            pairs.append((j, body_points[j], runtime - body_points[j], normal.normal(), {b: w / total for b, w in skin.items()}))
    if not pairs:
        raise RuntimeError('no body vertex coincides with the old face: is face_old the face this body was built with?')
    return pairs


def seam_axis(bones, name):
    """Reference-pose location of the bone the overlap slides toward (the neck)."""
    for bone in bones:
        if str(bone.name) == name:
            return bone.world_transform.translation
    raise RuntimeError('seam axis bone missing: ' + name)


def seam_normals(points, seam, falloff):
    """Per vertex within 'falloff' cm of the seam: (target normal blended from the nearest seam normals, cosine fade 1 -> 0)."""
    lo = min(row[1].z for row in seam) - falloff
    out = {}
    for index, p in enumerate(points):
        if p.z < lo:
            continue
        nearest, acc, norm = 1e9, unreal.Vector(0.0, 0.0, 0.0), 0.0
        for _j, q, _delta, n, _w in seam:
            d = (p - q).length()
            nearest = min(nearest, d)
            if d < falloff:
                w = 1.0 / (d * d + 1e-6)
                acc += n * w
                norm += w
        if nearest >= falloff or norm <= 0.0:
            continue
        out[index] = (acc.normal(), 0.5 * (1.0 + math.cos(math.pi * nearest / falloff)))
    return out


def seam_displacements(points, seam, falloff):
    """Inverse-distance blend of the seam deltas, faded to 0 at 'falloff' cm from the nearest seam point (cosine)."""
    lo = min(row[1].z for row in seam) - falloff
    moved = {}
    for index, p in enumerate(points):
        if p.z < lo:
            continue
        nearest, acc, norm = 1e9, unreal.Vector(0.0, 0.0, 0.0), 0.0
        for _j, q, delta, _n, _w in seam:
            d = (p - q).length()
            if d < nearest:
                nearest = d
            if d < falloff:
                w = 1.0 / (d * d + 1e-6)   # exact at the seam points, smooth between them
                acc += delta * w
                norm += w
        if nearest >= falloff or norm <= 0.0:
            continue
        fade = 0.5 * (1.0 + math.cos(math.pi * nearest / falloff))
        moved[index] = (acc * (fade / norm), fade)
    return moved


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--recipe', required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    recipe_path = Path(args.recipe) if Path(args.recipe).is_absolute() else ROOT / args.recipe
    recipe = json.loads(recipe_path.read_text(encoding='utf-8'))
    eal = unreal.EditorAssetLibrary
    source = unreal.load_asset(recipe['source'])
    if source is None:
        raise RuntimeError('source missing: ' + recipe['source'])
    forward, up = vec(recipe.get('forward', [0, 1, 0])).normal(), vec(recipe.get('up', [0, 0, 1])).normal()
    protect_z = float(recipe.get('protect', {}).get('above_z_cm', 1e9))
    lod0 = read_lod(source, 0)
    points0 = positions(lod0)
    for region in recipe['regions']:
        region['apex_point'] = find_apex(points0, region['apex'], forward)
        log('%s apex (%.2f, %.2f, %.2f)' % (region['name'], region['apex_point'].x, region['apex_point'].y, region['apex_point'].z))
    seam = None
    if recipe.get('seam'):
        seam = seam_field(recipe['seam'], points0, bones_info(lod0))
        deltas = sorted(row[2].length() for row in seam)
        log('seam: %d body vertices on the old face ring, delta median %.2f max %.2f cm' % (len(seam), deltas[len(deltas) // 2], deltas[-1]))
    receipt = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), recipe=str(recipe_path.relative_to(ROOT) if recipe_path.is_relative_to(ROOT) else recipe_path).replace('\\', '/'),
                   source=recipe['source'], dest=recipe['dest'], dry=args.dry_run,
                   apexes={r['name']: [r['apex_point'].x, r['apex_point'].y, r['apex_point'].z] for r in recipe['regions']}, lods=[])
    target_asset = None
    if not args.dry_run:
        if eal.does_asset_exist(recipe['dest'].split('.')[0]):
            raise RuntimeError('destination exists; a new body shape is a new asset: ' + recipe['dest'])
        if not eal.duplicate_asset(recipe['source'].split('.')[0], recipe['dest'].split('.')[0]):
            raise RuntimeError('duplicate failed')
        target_asset = unreal.load_asset(recipe['dest'])
    lod_count = lod_total(source)
    log('LODs: %d' % lod_count)
    for lod in range(lod_count):
        mesh = read_lod(source, lod)
        if mesh is None or Q.get_vertex_count(mesh) == 0:
            raise RuntimeError('LOD %d unreadable' % lod)
        points = positions(mesh)
        moved = weights_and_targets(points, recipe['regions'], forward, up, protect_z)
        if seam:
            for index, (delta, fade) in seam_displacements(points, seam, float(recipe['seam'].get('falloff_cm', 10.0))).items():
                base, weight = moved.get(index, (points[index], 0.0))
                moved[index] = (base + delta, max(weight, fade))
        # Normals: authored normals + (recomputed after - recomputed before) * weight, only on reshaped vertices.
        authored = vertex_normals(mesh)
        calc = unreal.GeometryScriptCalculateNormalsOptions()
        probe = read_lod(source, lod)
        N.recompute_normals(probe, calc)
        recomputed_before = vertex_normals(probe)
        new_points = list(points)
        for index, (target, _w) in moved.items():
            new_points[index] = target
        if seam and lod == 0:
            overlap = float(recipe['seam'].get('overlap_cm', 0.0))
            tuck = float(recipe['seam'].get('tuck_cm', 0.0))
            axis = seam_axis(bones_info(mesh), recipe['seam'].get('axis_bone', 'neck_01')) if overlap or tuck else None
            for j, q, delta, n, _w in seam:   # exact, also where a region (bust falloff) reached the ring
                target = q + delta
                if axis is not None:
                    # Slide the ring a little under the face (toward the neck along the surface, then inward), so a sub-pixel
                    # opening while posed shows skin instead of the background (2026-11-21: dotted see-through line, base-colour view).
                    up = axis - target
                    up = up - n * up.dot(n)
                    if up.length() > 1e-4:
                        target = target + up.normal() * overlap
                    target = target - n * tuck
                new_points[j] = target
                moved[j] = (target, 1.0)
        position_list = to_vector_list(new_points)
        E.set_all_mesh_vertex_positions(mesh, position_list)
        E.set_all_mesh_vertex_positions(probe, position_list)
        N.recompute_normals(probe, calc)
        recomputed_after = vertex_normals(probe)
        for index, (_target, w) in moved.items():
            delta = recomputed_after[index] - recomputed_before[index]
            normal = (authored[index] + delta * w).normal()
            N.update_vertex_normal(mesh, index, True, normal, False, unreal.Vector(), unreal.Vector(), False, True)
        if seam and lod == 0 and recipe['seam'].get('copy_weights'):
            # The ring skins exactly like the face (bones mapped by name to the body skeleton), so it cannot open when posed.
            for j, _q, _d, _n, weights in seam:
                rows = []
                for bone, weight in sorted(weights.items(), key=lambda kv: -kv[1])[:8]:
                    row = unreal.GeometryScriptBoneWeight()
                    row.set_editor_property('bone_index', int(bone))
                    row.set_editor_property('weight', float(weight))
                    rows.append(row)
                unreal.GeometryScript_BoneWeights.set_vertex_bone_weights(mesh, j, rows)
        if seam and recipe['seam'].get('normal_falloff_cm'):
            # Normals toward the face's boundary normals: exact on the ring, faded out over normal_falloff_cm.
            ring = [(j, q + d, d, n, w) for j, q, d, n, w in seam]
            for index, (target, fade) in seam_normals(new_points, ring, float(recipe['seam']['normal_falloff_cm'])).items():
                current = authored[index] + (recomputed_after[index] - recomputed_before[index]) * moved.get(index, (None, 0.0))[1]
                blended = (current.normal() * (1.0 - fade) + target * fade).normal()
                N.update_vertex_normal(mesh, index, True, blended, False, unreal.Vector(), unreal.Vector(), False, True)
        shifts = [(new_points[i] - points[i]).length() for i in moved]
        stats = dict(lod=lod, vertices=len(points), moved=len(moved), max_shift_cm=round(max(shifts) if shifts else 0.0, 3),
                     protected_max_shift_cm=round(max(((new_points[i] - points[i]).length() for i in range(len(points)) if points[i].z > protect_z), default=0.0), 6)
                     if not seam else None)
        if seam and lod == 0:
            residual = [(new_points[j] - (q + d)).length() for j, q, d, _n, _w in seam]   # = the overlap/tuck when set
            stats['seam_residual_max_cm'] = round(max(residual), 4)
            stats['seam_delta_median_cm'] = round(sorted(row[2].length() for row in seam)[len(seam) // 2], 3)
        receipt['lods'].append(stats)
        log('LOD %d: %d vertices, %d reshaped, max shift %.2f cm, protected max %s cm, seam residual %s' % (
            lod, len(points), len(moved), stats['max_shift_cm'], stats['protected_max_shift_cm'], stats.get('seam_residual_max_cm')))
        if target_asset is not None:
            options = unreal.GeometryScriptCopyMeshToAssetOptions()
            options.set_editor_property('use_original_vertex_order', True)
            options.set_editor_property('enable_recompute_normals', False)
            options.set_editor_property('enable_recompute_tangents', False)
            options.set_editor_property('defer_mesh_post_edit_change', False)
            write = unreal.GeometryScriptMeshWriteLOD(write_hi_res_source=False, lod_index=lod)
            result = AU.copy_mesh_to_skeletal_mesh(mesh, target_asset, options, write)
            outcome = [r for r in (result if isinstance(result, tuple) else ()) if isinstance(r, unreal.GeometryScriptOutcomePins)]
            if outcome and outcome[0] != unreal.GeometryScriptOutcomePins.SUCCESS:
                raise RuntimeError('copy to LOD %d failed' % lod)
    if target_asset is not None:
        if not eal.save_asset(recipe['dest'].split('.')[0], only_if_is_dirty=False):
            raise RuntimeError('save failed')
        check = read_lod(target_asset, 0)
        after = positions(check)
        apex_after = {r['name']: max((p for p in after if (p - r['apex_point']).length() < float(r['radius_cm'])), key=lambda p: p.dot(forward)) for r in recipe['regions']}
        receipt['apex_forward_gain_cm'] = {k: round((v - [r for r in recipe['regions'] if r['name'] == k][0]['apex_point']).dot(forward), 3) for k, v in apex_after.items()}
        receipt['readback_vertices_lod0'] = len(after)
        log('saved %s; apex forward gain %s' % (recipe['dest'], receipt['apex_forward_gain_cm']))
    out = ROOT / 'Saved' / 'PNBodyShape'
    out.mkdir(parents=True, exist_ok=True)
    path = out / ('%s-%s.json' % (recipe['dest'].rsplit('.', 1)[-1], time.strftime('%Y%m%d-%H%M%S')))
    path.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    log('receipt %s' % path)


if __name__ == '__main__':
    main()
