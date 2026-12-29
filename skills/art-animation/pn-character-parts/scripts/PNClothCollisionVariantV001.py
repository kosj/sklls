"""Cloth collision physics asset variant: duplicate a source physics asset and edit capsules from a recipe (Unreal).

    & Docs\\Tools\\PNMageAAA\\PNRunUnrealPythonV001.ps1 -Script SkillPackages\\pn-character-parts\\scripts\\PNClothCollisionVariantV001.py `
        -ScriptArgs '--recipe','Docs/Characters/CHR_002_ElementalMage/AAA/PNMageCostumeCollisionV001.json' -LogName collision_variant

Recipe: { "source": "/Game/.../PNPHYS_X.PNPHYS_X", "dest": "/Game/.../PNPHYS_Y.PNPHYS_Y",
          "capsules": [ { "bone": "foot_l", "shape": "PNV037_Sole_l", "radius_cm": 6.0, "length_cm"?, "center_cm"?: [x, y, z] },
                        { "bone": "hand_r", "shape": "PNStaffShaft", "radius_cm": 2.5,
                          "from_equipment": { "catalog": "<PNDA catalog>", "item": "<item_id>", "mesh": "<static mesh name fragment>",
                                              "body": "<skeletal mesh whose ref pose the equipment uses>", "trim_cm"?: [bottom, top] } } ],
          "why": "..." }
A from_equipment capsule is added (or replaced) along the longest local axis of a rigid equipment piece, so cloth collides
with a held prop (staff shaft) the way it collides with the body. --dry-run only logs the computed capsule.
A floor_box entry ({ "bone": "root", "shape": "PNFloor", "floor_box": { "body": "<skeletal mesh>", "size_cm": [400, 400, 100],
"top_cm": 0 } }) adds a thick box on the root bone whose top face is the floor (component space), adding the body if
needed: Chaos Cloth has no floor otherwise, so a long hem sinks below it in fast stops.
Only the listed fields change; every other body and shape stays as in the source. The source is never modified and the
destination must not exist yet (a new version is a new asset). Shapes are edited through the engine's
PhysicsToolsets.PhysicsAssetToolset (GetBodyShapes / SetCapsule): PhysicsAsset.skeletal_body_setups is not exposed to
Python. Writes Saved/PNCharacterCollision/<dest name>-<stamp>.json with the before/after shapes.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'Docs' / 'Tools' / 'PNMageAAA'))
import PNToolsetCallV001 as ts  # noqa: E402

PHYS = 'PhysicsToolsets.PhysicsAssetToolset'


def log(message):
    unreal.log('[PNCollision] ' + message)


def decode(value):
    while isinstance(value, str) and value[:1] in '{[':
        try:
            value = json.loads(value)
        except Exception:  # noqa: BLE001
            break
    return value


def shapes(asset_path, bone):
    return decode(ts.call(PHYS, 'GetBodyShapes', {'physicsAsset': asset_path, 'boneName': bone}))


def mesh_bone_pose(body_path, bone):
    """Component-space reference transform of `bone` on the skeletal mesh's own ref pose (as UPAEquipmentComponent uses)."""
    body = unreal.load_asset(body_path)
    mesh = unreal.DynamicMesh()
    read = unreal.GeometryScriptMeshReadLOD(lod_type=unreal.GeometryScriptLODType.SOURCE_MODEL, lod_index=0)
    unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(body, mesh, unreal.GeometryScriptCopyMeshFromAssetOptions(), read)
    info = unreal.GeometryScript_BoneWeights.get_all_bones_info(mesh)
    bones = next(i for i in (info if isinstance(info, tuple) else (info,)) if not isinstance(i, unreal.DynamicMesh))
    match = [b for b in bones if str(b.name) == bone]
    if not match:
        raise RuntimeError('bone %s not on %s' % (bone, body_path))
    return match[0].world_transform


def shaft_radial_profile(static_mesh, axis_index, scale):
    """Percentiles of the vertices' distance from the piece's long axis (cm, scaled): pick the capsule radius from
    the shaft core (p50-p75), not from the bounding box, which also holds rings, crystals and other ornaments."""
    try:
        mesh = unreal.DynamicMesh()
        options = unreal.GeometryScriptCopyMeshFromAssetOptions()
        read = unreal.GeometryScriptMeshReadLOD(lod_type=unreal.GeometryScriptLODType.SOURCE_MODEL, lod_index=0)
        result = unreal.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(static_mesh, mesh, options, read)
        mesh = next((r for r in (result if isinstance(result, tuple) else (result,)) if isinstance(r, unreal.DynamicMesh)), mesh)
        result = unreal.GeometryScript_MeshQueries.get_all_vertex_positions(mesh, True)
        vectors = next(r for r in (result if isinstance(result, tuple) else (result,)) if isinstance(r, unreal.GeometryScriptVectorList))
        points = list(vectors.convert_vector_list_to_array())
    except Exception as error:  # noqa: BLE001
        return {'error': str(error)[:200]}
    others = [i for i in range(3) if i != axis_index]
    scales = (scale.x, scale.y, scale.z)
    comps = [[(p.x, p.y, p.z)[i] for p in points] for i in others]
    centres = [sorted(c)[len(c) // 2] for c in comps]
    dist = sorted((((p.x, p.y, p.z)[others[0]] - centres[0]) ** 2 * scales[others[0]] ** 2
                   + ((p.x, p.y, p.z)[others[1]] - centres[1]) ** 2 * scales[others[1]] ** 2) ** 0.5 for p in points)
    pick = lambda q: round(dist[min(len(dist) - 1, int(q * len(dist)))], 2)  # noqa: E731
    return {'vertices': len(dist), 'p25': pick(0.25), 'p50': pick(0.5), 'p75': pick(0.75), 'p90': pick(0.9), 'max': round(dist[-1], 2)}


def prop_capsule(spec, bone, radius):
    """Capsule in `bone` space along the longest local axis of an equipment static piece.

    UPAEquipmentComponent attaches a static piece to its bone with RelativeTransform = Offset * RefPose(bone)^-1, so the
    piece in bone space is that transform applied to the mesh's local bounds."""
    catalog = unreal.load_asset(spec['catalog'])
    piece = None
    for item in catalog.get_editor_property('items'):
        if item and str(item.get_editor_property('item_id')) == spec['item']:
            for candidate in item.get_editor_property('pieces'):
                mesh = candidate.get_editor_property('mesh')
                if mesh and spec['mesh'] in mesh.get_name() and str(candidate.get_editor_property('bone')) == bone:
                    piece = candidate
    if piece is None:
        raise RuntimeError('piece %s of %s on %s not found' % (spec['mesh'], spec['item'], bone))
    pose = mesh_bone_pose(spec['body'], bone)
    rel = unreal.MathLibrary.compose_transforms(piece.get_editor_property('offset'), unreal.MathLibrary.invert_transform(pose))
    box = piece.get_editor_property('mesh').get_bounding_box()
    lo, hi = box.min, box.max
    extents = [hi.x - lo.x, hi.y - lo.y, hi.z - lo.z]
    axis_index = extents.index(max(extents))
    axis_local = [unreal.Vector(1, 0, 0), unreal.Vector(0, 1, 0), unreal.Vector(0, 0, 1)][axis_index]
    centre_local = unreal.Vector((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2)
    a = unreal.MathLibrary.transform_location(rel, centre_local - axis_local * (extents[axis_index] / 2))
    b = unreal.MathLibrary.transform_location(rel, centre_local + axis_local * (extents[axis_index] / 2))
    trim = float(spec.get('trim_cm', [0.0, 0.0])[0]), float(spec.get('trim_cm', [0.0, 0.0])[1])
    direction = (b - a).normal()
    a, b = a + direction * trim[0], b - direction * trim[1]
    centre = (a + b) * 0.5
    total = (b - a).length()
    rotation = unreal.MathLibrary.make_rot_from_z(direction)
    radial = shaft_radial_profile(piece.get_editor_property('mesh'), axis_index, rel.scale3d)
    return dict(center={'x': centre.x, 'y': centre.y, 'z': centre.z},
                rotation={'pitch': rotation.pitch, 'yaw': rotation.yaw, 'roll': rotation.roll},
                length=max(0.0, total - 2 * radius), ends=[[a.x, a.y, a.z], [b.x, b.y, b.z]],
                radial_cm=radial, section_cm=[e * s for i, (e, s) in enumerate(zip(extents, (rel.scale3d.x, rel.scale3d.y, rel.scale3d.z))) if i != axis_index])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--recipe', required=True)
    parser.add_argument('--dry-run', action='store_true', help='only compute and log the from_equipment capsules; no asset is created')
    args = parser.parse_args()
    recipe_path = Path(args.recipe) if Path(args.recipe).is_absolute() else ROOT / args.recipe
    recipe = json.loads(recipe_path.read_text(encoding='utf-8'))
    source, dest = recipe['source'], recipe['dest']
    eal = unreal.EditorAssetLibrary
    if args.dry_run:
        for edit in recipe['capsules']:
            if edit.get('from_equipment'):
                log('dry-run %s/%s %s' % (edit['bone'], edit['shape'], json.dumps(prop_capsule(edit['from_equipment'], edit['bone'], float(edit['radius_cm'])))))
                log('dry-run source shapes on %s: %s' % (edit['bone'], json.dumps(shapes(source, edit['bone']))))
        return
    if not eal.does_asset_exist(source):
        raise RuntimeError('source physics asset missing: ' + source)
    if eal.does_asset_exist(dest):
        raise RuntimeError('destination exists; a new collision version is a new asset: ' + dest)
    if not eal.duplicate_asset(source, dest.split('.')[0]):
        raise RuntimeError('duplicate failed: ' + dest)
    receipt = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), recipe=str(recipe_path.relative_to(ROOT) if recipe_path.is_relative_to(ROOT) else recipe_path).replace('\\', '/'),
                   source=source, dest=dest, edits=[])
    for edit in recipe['capsules']:
        bone, name = edit['bone'], edit['shape']
        if edit.get('floor_box'):
            # Ground plane for long skirts: a thick box on the root bone whose top face is the floor, axis-aligned in
            # component space (Chaos Cloth reads physics-asset boxes, ChaosClothingSimulationCollider.cpp "Add boxes").
            spec = edit['floor_box']
            bodies = decode(ts.call(PHYS, 'GetBodyNames', {'physicsAsset': {'refPath': dest}}))
            if isinstance(bodies, dict):
                bodies = next((v for v in bodies.values() if isinstance(v, list)), [])
            added_body = bone not in [str(b) for b in (bodies or [])]
            if added_body:
                ts.call(PHYS, 'AddBody', {'physicsAsset': {'refPath': dest}, 'boneName': bone})
            pose = mesh_bone_pose(spec['body'], bone)
            size = [float(v) for v in spec.get('size_cm', [400.0, 400.0, 100.0])]
            centre = pose.inverse_transform_location(unreal.Vector(0.0, 0.0, float(spec.get('top_cm', 0.0)) - size[2] / 2))
            rotation = unreal.MathLibrary.invert_transform(pose).rotation.rotator()
            values = {'physicsAsset': dest, 'boneName': bone, 'shapeName': name, 'center': {'x': centre.x, 'y': centre.y, 'z': centre.z},
                      'rotation': {'pitch': rotation.pitch, 'yaw': rotation.yaw, 'roll': rotation.roll},
                      'extentX': size[0], 'extentY': size[1], 'extentZ': size[2]}
            ts.call(PHYS, 'SetBox', values)
            after = [s for s in shapes(dest, bone) if s.get('shapeName') == name]
            ok = len(after) == 1 and after[0].get('shapeType') == 'Box' and abs(after[0]['extentZ'] - size[2]) < 1e-2
            receipt['edits'].append(dict(bone=bone, shape=name, added_body=added_body, values=values, after=after, ok=ok))
            log('%s/%s floor box %s top %.1f cm (body added %s) ok=%s' % (bone, name, size, float(spec.get('top_cm', 0.0)), added_body, ok))
            continue
        before = [s for s in shapes(dest, bone) if s.get('shapeName') == name]
        if edit.get('from_equipment'):
            # New capsule along a rigid prop (e.g. the staff shaft) so cloth collides with it.
            prop = prop_capsule(edit['from_equipment'], bone, float(edit['radius_cm']))
            shape = before[0] if before else {'shapeName': name, 'radius': 0.0, 'length': 0.0}
            values = {'physicsAsset': dest, 'boneName': bone, 'shapeName': name, 'center': prop['center'], 'rotation': prop['rotation'],
                      'radius': float(edit['radius_cm']), 'length': prop['length']}
            ts.call(PHYS, 'SetCapsule', values)
            after = [s for s in shapes(dest, bone) if s.get('shapeName') == name]
            ok = len(after) == 1 and abs(after[0]['radius'] - values['radius']) < 1e-3 and abs(after[0]['length'] - values['length']) < 1e-2
            receipt['edits'].append(dict(bone=bone, shape=name, added=not before, prop=prop, after=after, ok=ok))
            log('%s/%s prop capsule r %.1f len %.1f center %s ok=%s' % (bone, name, values['radius'], values['length'], prop['center'], ok))
            continue
        if len(before) != 1 or before[0].get('shapeType') != 'Capsule':
            raise RuntimeError('capsule %s on %s not found in %s' % (name, bone, dest))
        shape = before[0]
        center = edit.get('center_cm') or [shape['center']['x'], shape['center']['y'], shape['center']['z']]
        values = {'physicsAsset': dest, 'boneName': bone, 'shapeName': name,
                  'center': dict(zip(('x', 'y', 'z'), center)), 'rotation': shape['rotation'],
                  'radius': float(edit.get('radius_cm', shape['radius'])), 'length': float(edit.get('length_cm', shape['length']))}
        ts.call(PHYS, 'SetCapsule', values)
        after = [s for s in shapes(dest, bone) if s.get('shapeName') == name][0]
        ok = abs(after['radius'] - values['radius']) < 1e-3 and abs(after['length'] - values['length']) < 1e-3
        receipt['edits'].append(dict(bone=bone, shape=name, before=shape, after=after, ok=ok))
        log('%s/%s radius %.2f -> %.2f length %.2f -> %.2f ok=%s' % (bone, name, shape['radius'], after['radius'], shape['length'], after['length'], ok))
    if not all(e['ok'] for e in receipt['edits']):
        raise RuntimeError('capsule read-back mismatch; not saving')
    if not eal.save_asset(dest.split('.')[0], only_if_is_dirty=False):
        raise RuntimeError('save failed: ' + dest)
    out = ROOT / 'Saved' / 'PNCharacterCollision'
    out.mkdir(parents=True, exist_ok=True)
    path = out / ('%s-%s.json' % (dest.rsplit('.', 1)[-1], time.strftime('%Y%m%d-%H%M%S')))
    path.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    log('saved %s receipt %s' % (dest, path))


if __name__ == '__main__':
    main()
