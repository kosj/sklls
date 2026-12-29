"""Export a character's current runtime body + equipped parts as reference-pose meshes for DCC work (profile driven).

Headless (no editor window):
    & Docs\\Tools\\PNMageAAA\\PNRunUnrealPythonV001.ps1 -Script SkillPackages\\pn-character-parts\\scripts\\PNExportCharacterReferenceV001.py `
        -ScriptArgs '--profile','Docs/Characters/CHR_002_ElementalMage/Pipeline/profiles/ElementalMage.json' -LogName export_reference

Profile JSON (see Docs/Characters/CHR_002_ElementalMage/Pipeline/profiles/ElementalMage.json):
    character, body (SkeletalMesh the game renders), extra_meshes [{name, path}],
    catalog (UPAEquipmentCatalog) + loadout {Slot: ItemId}: skeletal and static pieces are resolved like
    UPAEquipmentComponent::ApplyLoadout, static pieces are placed at bone(body mesh ref pose) * Offset.
Output: Saved/PNCharacterReference/<character>/<stamp>/
    <name>.mesh.json   {verts: [[x,y,z] Blender metres, X fwd, -Y right->left... see below], tris, material_ids}
    manifest.json      asset paths, uasset sha256, landmark bones (Blender metres), static piece placement
Coordinates: UE cm (x, y, z) -> Blender m (x, -y, z) / 100, triangle winding flipped (mirror). Same rule as
PNCuirassV001 (Swordswoman). Geometry Script is used because skeletal FBX export asserts under -run=pythonscript
(NullRHI). Never writes Content.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]
LANDMARKS = ['root', 'pelvis', 'spine_01', 'spine_03', 'spine_05', 'neck_01', 'head', 'clavicle_l', 'upperarm_l',
             'lowerarm_l', 'hand_l', 'clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r', 'thigh_l', 'calf_l', 'foot_l',
             'ball_l', 'thigh_r', 'calf_r', 'foot_r', 'ball_r']


def log(message):
    unreal.log('[PNMage] ' + message)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest() if path and Path(path).exists() else None


def package_file(asset):
    package = asset.get_outermost().get_name()
    return ROOT / 'Content' / (package[len('/Game/'):] + '.uasset') if package.startswith('/Game/') else None


def to_blender(v):
    return [round(v.x / 100., 6), round(-v.y / 100., 6), round(v.z / 100., 6)]


def pick(result, type_fragment):
    for item in (result if isinstance(result, tuple) else (result,)):
        if type_fragment in type(item).__name__:
            return item
    raise RuntimeError('no %s in %r' % (type_fragment, result))


def dump_mesh(asset, transform=None):
    mesh = unreal.DynamicMesh()
    read = unreal.GeometryScriptMeshReadLOD(lod_type=unreal.GeometryScriptLODType.SOURCE_MODEL, lod_index=0)
    options = unreal.GeometryScriptCopyMeshFromAssetOptions()
    if isinstance(asset, unreal.SkeletalMesh):
        result = unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(asset, mesh, options, read)
    else:
        result = unreal.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(asset, mesh, options, read)
    if 'SUCCESS' not in str(result).upper():
        raise RuntimeError('copy failed: %s' % (result,))
    if transform is not None:
        unreal.GeometryScript_MeshTransforms.transform_mesh(mesh, transform)
    queries = unreal.GeometryScript_MeshQueries
    points = unreal.GeometryScript_List.convert_vector_list_to_array(pick(queries.get_all_vertex_positions(mesh, False), 'VectorList'))
    tris = unreal.GeometryScript_List.convert_triangle_list_to_array(pick(queries.get_all_triangle_indices(mesh, False), 'TriangleList'))
    material_ids = []
    try:
        ids = pick(queries.get_all_triangle_material_i_ds(mesh), 'IndexList')
        material_ids = list(unreal.GeometryScript_List.convert_index_list_to_array(ids))
    except Exception as error:  # noqa: BLE001
        log('material ids unavailable for %s: %s' % (asset.get_name(), str(error)[:120]))
    return dict(verts=[to_blender(p) for p in points], tris=[[t.x, t.z, t.y] for t in tris], material_ids=material_ids)


def write_mesh(asset, out_dir, name, transform=None):
    row = dict(name=name, asset=asset.get_path_name(), cls=asset.get_class().get_name(), uasset_sha256=sha256(package_file(asset)))
    try:
        data = dump_mesh(asset, transform)
        path = out_dir / (name + '.mesh.json')
        path.write_text(json.dumps(data), encoding='utf-8')
        row.update(ok=True, file=str(path), verts=len(data['verts']), tris=len(data['tris']),
                   materials=[str(m.get_editor_property('material_slot_name')) for m in asset.materials] if isinstance(asset, unreal.SkeletalMesh)
                   else [str(m.get_editor_property('material_slot_name')) for m in asset.static_materials])
    except Exception as error:  # noqa: BLE001
        row.update(ok=False, error=str(error)[:400])
    log('mesh %s ok=%s' % (name, row.get('ok')))
    return row


def bone_world(pose, bone):
    return unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD)


def mesh_ref_pose(asset):
    """World transforms of the skeletal mesh's OWN reference pose (bone name -> unreal.Transform).

    2026-11-19: the USkeleton reference pose (metahuman_base_skel) is a different body: on the mage it put the shoulders
    ~15 cm below the CompleteBody mesh's, so garments built around those landmarks (sleeves) missed the arms. The mesh
    ref pose is what the mesh is bound to and what animation starts from."""
    mesh = unreal.DynamicMesh()
    read = unreal.GeometryScriptMeshReadLOD(lod_type=unreal.GeometryScriptLODType.SOURCE_MODEL, lod_index=0)
    result = unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(asset, mesh, unreal.GeometryScriptCopyMeshFromAssetOptions(), read)
    if 'SUCCESS' not in str(result).upper():
        raise RuntimeError('copy failed: %s' % (result,))
    info = unreal.GeometryScript_BoneWeights.get_all_bones_info(mesh)   # returns (target mesh, bones info)
    bones = next(item for item in (info if isinstance(info, tuple) else (info,)) if not isinstance(item, unreal.DynamicMesh))
    if not bones:
        raise RuntimeError('no bone data on the copied mesh of ' + asset.get_path_name())
    return {str(b.name): b.world_transform for b in bones}


def resolve_loadout(catalog_path, loadout):
    catalog = unreal.load_asset(catalog_path)
    if catalog is None:
        raise RuntimeError('catalog not found: ' + catalog_path)
    items = [i for i in catalog.get_editor_property('items') if i]
    rows = []
    for slot, item_id in loadout.items():
        match = [i for i in items if str(i.get_editor_property('slot')) == slot and str(i.get_editor_property('item_id')) == item_id]
        if not match:
            raise RuntimeError('item %s/%s not in %s' % (slot, item_id, catalog_path))
        item = match[0]
        for index, piece in enumerate(item.get_editor_property('skeletal_pieces')):
            if piece.get_editor_property('mesh'):
                rows.append(dict(slot=slot, item=item_id, kind='skeletal', index=index, mesh=piece.get_editor_property('mesh')))
        for index, piece in enumerate(item.get_editor_property('pieces')):
            if piece.get_editor_property('mesh'):
                rows.append(dict(slot=slot, item=item_id, kind='static', index=index, mesh=piece.get_editor_property('mesh'),
                                 bone=str(piece.get_editor_property('bone')), offset=piece.get_editor_property('offset')))
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--profile', required=True)
    parser.add_argument('--body', default='', help='body mesh instead of the profile body (e.g. a reshaped body version)')
    args = parser.parse_args()
    profile_path = Path(args.profile) if Path(args.profile).is_absolute() else ROOT / args.profile
    profile = json.loads(profile_path.read_text(encoding='utf-8'))
    if args.body:
        profile['body'] = args.body
    stamp = time.strftime('%Y%m%d-%H%M%S')
    out_dir = ROOT / 'Saved' / 'PNCharacterReference' / profile['character'] / stamp
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = dict(profile=str(profile_path), profile_sha256=sha256(profile_path), time=stamp, body_override=args.body or None,
                    engine=unreal.SystemLibrary.get_engine_version(), coordinates='blender_m = (x, -y, z) / 100 of UE cm',
                    meshes=[])
    body = unreal.load_asset(profile['body'])
    pose = body.skeleton.get_reference_pose()
    skeleton_names = [str(n) for n in pose.get_bone_names()]
    ref_pose = mesh_ref_pose(body)
    names = list(ref_pose)
    manifest['landmarks'] = {b: to_blender(ref_pose[b].translation) for b in LANDMARKS if b in ref_pose}
    manifest['landmark_source'] = 'reference pose of the body mesh ' + body.get_path_name()
    manifest['landmarks_skeleton'] = {b: to_blender(bone_world(pose, b).translation) for b in LANDMARKS if b in skeleton_names}
    manifest['landmarks_skeleton_source'] = 'skeleton reference pose of ' + body.skeleton.get_path_name() + ' (diagnostic only)'
    manifest['meshes'].append(dict(role='body', **write_mesh(body, out_dir, 'Body')))
    for extra in profile.get('extra_meshes', []):
        asset = unreal.load_asset(extra['path'])
        manifest['meshes'].append(dict(role='extra', **(write_mesh(asset, out_dir, extra['name']) if asset
                                                         else dict(name=extra['name'], asset=extra['path'], ok=False, error='not found'))))
    if profile.get('catalog'):
        for row in resolve_loadout(profile['catalog'], profile.get('loadout', {})):
            mesh = row.pop('mesh')
            name = '%s_%s%d_%s' % (row['slot'], row['kind'], row['index'], mesh.get_name())
            transform = None
            if row['kind'] == 'static':
                offset = row.pop('offset')
                bone = ref_pose[row['bone']] if row['bone'] in ref_pose else unreal.Transform()
                transform = offset.multiply(bone)          # UE: Offset relative to bone -> component space
                row['placement'] = dict(bone_found=row['bone'] in names, offset_location=[offset.translation.x, offset.translation.y, offset.translation.z])
            manifest['meshes'].append(dict(role='part', **row, **write_mesh(mesh, out_dir, name, transform)))
    manifest['all_ok'] = all(m.get('ok') for m in manifest['meshes'])
    (out_dir / 'manifest.json').write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding='utf-8')
    log('reference export %s -> %s (all_ok=%s, %d meshes)' % (profile['character'], out_dir, manifest['all_ok'], len(manifest['meshes'])))


if __name__ == '__main__':
    main()
