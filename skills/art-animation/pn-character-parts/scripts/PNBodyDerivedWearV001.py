r"""Skin-tight wear cut from the character's own body mesh: leggings, boot shafts, sleeves (Unreal, editor; Geometry Script).

    & Docs\Tools\PNMageAAA\PNRunUnrealPythonV001.ps1 -Script SkillPackages\pn-character-parts\scripts\PNBodyDerivedWearV001.py `
        -ScriptArgs '--recipe','Docs\Characters\CHR_002_ElementalMage\AAA\PNMageLegWearV001.json' [,'--inspect'] -LogName body_wear

Why (2026-11-22): the user's reference wears tight leather trousers and thigh-high boots under an open cloak. The engine
MetaHuman library has no trousers. Tight wear is cut from the body itself, so it deforms exactly like the skin:
- Each part is a band of body triangles, chosen by reference-pose height and |x| (to leave out A-pose arms).
- It is offset along the normals and has its own material slot.
- Bands are stacked by offset, the outer one last (for example a boot shaft over the trouser leg).
- An optional rim (wider offset band at the top edge) reads as the leather's thickness.
- Bone weights come from the body (vertices keep their weights; transfer_bone_weights_from_mesh is the fallback).
- The result is written to a new skeletal mesh (a duplicate of the body, so skeleton and reference pose match), LOD0 only.

Recipe JSON: {"body", "dest", "lod": 0, "material_instances": [{"dest", "parent", "vectors", "scalars"}], "parts": [{"name", "z_cm": [lo, hi], "max_abs_x_cm", "min_abs_x_cm" (optional: only the arms, e.g. gloves), "offset_cm", "material",
 "rim": {"height_cm", "extra_offset_cm", "material"} | null}], "item": {"catalog", "slot", "item_id", "target_item_asset"} | null}
"item" adds the new mesh as one more piece of an equipment item (e.g. the Boots), so equip/unequip and the boot coverage
toggle keep working. --inspect only logs the body, item pieces and materials.
Receipt: Saved/PNBodyWear/<dest>-<stamp>.json.
"""
import argparse
import json
import time
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]
EAL = unreal.EditorAssetLibrary
AU = unreal.GeometryScript_AssetUtils
Q = unreal.GeometryScript_MeshQueries
E = unreal.GeometryScript_MeshEdits
M = unreal.GeometryScript_Materials
MOD = unreal.GeometryScript_MeshModeling
BW = unreal.GeometryScript_BoneWeights
REP = unreal.GeometryScript_MeshRepair
N = unreal.GeometryScript_Normals


def log(message):
    unreal.log('[PNBodyWear] ' + message)


def pick(result, kind):
    if isinstance(result, kind):
        return result
    for item in (result if isinstance(result, tuple) else ()):
        if isinstance(item, kind):
            return item
    raise RuntimeError('no %s in %r' % (kind.__name__, result))


def read_lod(asset, lod):
    mesh = unreal.DynamicMesh()
    read = unreal.GeometryScriptMeshReadLOD(lod_type=unreal.GeometryScriptLODType.SOURCE_MODEL, lod_index=lod)
    result = AU.copy_mesh_from_skeletal_mesh(asset, mesh, unreal.GeometryScriptCopyMeshFromAssetOptions(), read)
    return pick(result, unreal.DynamicMesh) if isinstance(result, tuple) else mesh


def triangle_ids_in_band(mesh, z_lo, z_hi, max_abs_x, min_abs_x=0.0, y_range=None):
    """Triangle IDs whose centroid lies in the height band and within |x| (bulk queries; IDs = indices without gaps)."""
    pos = pick(Q.get_all_vertex_positions(mesh, False), unreal.GeometryScriptVectorList)
    pos = unreal.GeometryScript_List.convert_vector_list_to_array(pos)
    tris = pick(Q.get_all_triangle_indices(mesh, False), unreal.GeometryScriptTriangleList)
    tris = unreal.GeometryScript_List.convert_triangle_list_to_array(tris)
    keep, total = [], len(tris)
    for tid, t in enumerate(tris):
        a, b, c = pos[t.x], pos[t.y], pos[t.z]
        cz = (a.z + b.z + c.z) / 3.0
        cx = (abs(a.x) + abs(b.x) + abs(c.x)) / 3.0
        cy = (a.y + b.y + c.y) / 3.0
        if z_lo <= cz <= z_hi and min_abs_x <= cx <= max_abs_x and (y_range is None or y_range[0] <= cy <= y_range[1]):
            keep.append(tid)
    return keep, total


def band_mesh(body, lod, z_lo, z_hi, max_abs_x, offset_cm, material_id, min_abs_x=0.0, y_range=None):
    mesh = read_lod(body, lod)
    keep, total = triangle_ids_in_band(mesh, z_lo, z_hi, max_abs_x, min_abs_x, y_range)
    keep = set(keep)
    drop = [t for t in range(total) if t not in keep]
    sel = unreal.GeometryScript_MeshSelection.convert_index_array_to_mesh_selection(mesh, drop, unreal.GeometryScriptMeshSelectionType.TRIANGLES)
    sel = pick(sel, unreal.GeometryScriptMeshSelection)
    E.delete_selected_triangles_from_mesh(mesh, sel)
    REP.remove_unused_vertices(mesh)
    opts = unreal.GeometryScriptMeshOffsetOptions()
    opts.set_editor_property('offset_distance', offset_cm)
    opts.set_editor_property('fixed_boundary', False)
    MOD.apply_mesh_offset(mesh, opts)
    everything = pick(unreal.GeometryScript_MeshSelection.create_select_all_mesh_selection(mesh, unreal.GeometryScriptMeshSelectionType.TRIANGLES),
                      unreal.GeometryScriptMeshSelection)
    M.set_material_id_for_mesh_selection(mesh, everything, material_id, False)
    return mesh, len(keep)


def inspect(recipe):
    body = unreal.load_asset(recipe['body'])
    log('body %s bounds %s' % (body.get_name(), body.get_bounds()))
    item = recipe.get('item')
    if item:
        catalog = unreal.load_asset(item['catalog'])
        for it in catalog.get_editor_property('items'):
            if it and str(it.get_editor_property('slot')) == item['slot']:
                log('item %s %s pieces:' % (it.get_editor_property('item_id'), it.get_name()))
                for p in it.get_editor_property('skeletal_pieces'):
                    mesh = p.get_editor_property('mesh')
                    log('  skeletal piece mesh %s fields %s' % (mesh.get_path_name() if mesh else None,
                                                               [f for f in dir(p) if not f.startswith('_') and not callable(getattr(p, f, None))][:40]))
                    if mesh and isinstance(mesh, unreal.SkeletalMesh):
                        for m in mesh.get_editor_property('materials'):
                            mi = m.get_editor_property('material_interface')
                            log('    material %s parent %s' % (mi.get_path_name() if mi else None,
                                                             mi.get_editor_property('parent').get_path_name() if mi and hasattr(mi, 'get_editor_property') and isinstance(mi, unreal.MaterialInstance) else ''))


def ensure_material_instances(specs):
    """Material instances the parts use: {"dest", "parent", "vectors": {name: [r,g,b,a]}, "scalars": {name: v}}; kept if they exist."""
    made = []
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    for spec in specs or []:
        dest = spec['dest'].split('.')[0]
        mi = unreal.load_asset(dest) if EAL.does_asset_exist(dest) else None
        if mi is None:
            folder, name = dest.rsplit('/', 1)
            mi = tools.create_asset(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            unreal.MaterialEditingLibrary.set_material_instance_parent(mi, unreal.load_asset(spec['parent']))
        for key, value in (spec.get('vectors') or {}).items():
            unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mi, key, unreal.LinearColor(*value))
        for key, value in (spec.get('scalars') or {}).items():
            unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, key, float(value))
        unreal.MaterialEditingLibrary.update_material_instance(mi)
        EAL.save_loaded_asset(mi, False)
        made.append(mi.get_path_name())
    return made


def attach_to_item(item, target, dest):
    """Adds the wear as one more skeletal piece of a catalog item. The item is copied to item['target_item_asset']
    first (the shared source item stays as it was) and the catalog entry is pointed at the copy."""
    catalog = unreal.load_asset(item['catalog'])
    items = list(catalog.get_editor_property('items'))
    index = next(i for i, it in enumerate(items) if it and str(it.get_editor_property('slot')) == item['slot']
                 and str(it.get_editor_property('item_id')) == item['item_id'])
    source = items[index]
    copy_path = item['target_item_asset'].split('.')[0]
    if source.get_path_name().split('.')[0] != copy_path:
        if not EAL.does_asset_exist(copy_path) and not EAL.duplicate_asset(source.get_path_name().split('.')[0], copy_path):
            raise RuntimeError('item copy failed ' + copy_path)
        copied = unreal.load_asset(copy_path)
        items[index] = copied
        catalog.set_editor_property('items', items)
        EAL.save_loaded_asset(catalog, False)
    it = items[index]
    # an earlier version of the same wear (same name stem) is replaced
    stem = dest.rsplit('/', 1)[-1].rsplit('_V', 1)[0]
    pieces = [p for p in it.get_editor_property('skeletal_pieces')
              if not (p.get_editor_property('mesh') and p.get_editor_property('mesh').get_name().startswith(stem))]
    template = pieces[0].copy()
    template.set_editor_property('mesh', target)
    pieces.append(template)
    it.set_editor_property('skeletal_pieces', pieces)
    EAL.save_loaded_asset(it, False)
    return dict(asset=it.get_path_name(), source_item=source.get_path_name(), catalog=catalog.get_path_name(),
                skeletal_pieces=[p.get_editor_property('mesh').get_name() for p in pieces])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--recipe', required=True)
    parser.add_argument('--inspect', action='store_true')
    args = parser.parse_args()
    recipe_path = Path(args.recipe) if Path(args.recipe).is_absolute() else ROOT / args.recipe
    recipe = json.loads(recipe_path.read_text(encoding='utf-8'))
    if args.inspect:
        inspect(recipe)
        return
    body = unreal.load_asset(recipe['body'])
    lod = int(recipe.get('lod', 0))
    dest = recipe['dest'].split('.')[0]
    if EAL.does_asset_exist(dest):
        raise RuntimeError('destination exists; a new version is a new asset: ' + dest)
    receipt = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), recipe=str(recipe_path), dest=dest, parts=[])
    receipt['material_instances'] = ensure_material_instances(recipe.get('material_instances'))
    combined = unreal.DynamicMesh()
    materials = []
    for part in sorted(recipe['parts'], key=lambda p: p['offset_cm']):
        bands = [(part['name'], part['z_cm'][0], part['z_cm'][1], part['offset_cm'], part['material'])]
        rim = part.get('rim')
        if rim:
            top = part['z_cm'][1]
            bands.append((part['name'] + 'Rim', top - rim['height_cm'], top + 0.4, part['offset_cm'] + rim['extra_offset_cm'],
                          rim.get('material', part['material'])))
        for name, lo, hi, off, mat in bands:
            if mat not in materials:
                materials.append(mat)
            # "source": another skeletal mesh worn on the same skeleton pose (the MetaHuman face mesh owns the upper chest
            # and neck skin). Its own skin weights use another skeleton, so the band takes the body's weights instead.
            source = unreal.load_asset(part['source']) if part.get('source') else body
            if source is None:
                raise RuntimeError('part source missing: %s' % part.get('source'))
            mesh, tris = band_mesh(source, lod, lo, hi, part['max_abs_x_cm'], off, materials.index(mat), float(part.get('min_abs_x_cm', 0.0)),
                                   part.get('y_cm'))   # optional [min, max] depth band (+y = front): leave out what another garment covers
            if source is not body:
                # Compact first: the engine's transfer reports failure when vertex IDs have gaps (it compares the matched
                # count with MaxVertexID; the band has gaps after the cut, 2026-11-22). The band also drops the other
                # skeleton's bones and takes the body's bone list before the closest-point transfer.
                REP.compact_mesh(mesh)
                body_mesh = read_lod(body, lod)
                BW.discard_bones_from_mesh(mesh)
                BW.copy_bones_from_mesh(body_mesh, mesh)
                BW.transfer_bone_weights_from_mesh(body_mesh, mesh, unreal.GeometryScriptTransferBoneWeightsOptions(), unreal.GeometryScriptMeshSelection())
                has = BW.mesh_has_bone_weights(mesh)
                if not (pick(has, bool) if isinstance(has, tuple) else has):
                    raise RuntimeError('weight transfer to %s failed' % name)
                # "bridge_cm": the two meshes do not meet flush (the reshaped bust stands in front of the face mesh's
                # chest plate, which read as a ledge above bra-like cups). The band's lower rows are drawn onto the body
                # surface, fading out over bridge_cm above the band's lower edge, like cloth stretched over the gap.
                bridge = float(part.get('bridge_cm', 0.0))
                if bridge > 0.0 and name == part['name']:
                    SP = unreal.GeometryScript_MeshSpatial
                    built = SP.build_bvh_for_mesh(body_mesh)   # out parameters come back as the return value in Python
                    bvh = pick(built, unreal.GeometryScriptDynamicMeshBVH) if isinstance(built, tuple) else built
                    points = unreal.GeometryScript_List.convert_vector_list_to_array(pick(Q.get_all_vertex_positions(mesh, False), unreal.GeometryScriptVectorList))
                    moved, far = 0, 0.0
                    for vid, point in enumerate(points):
                        t = 1.0 - (point.z - lo) / bridge
                        if t <= 0.0:
                            continue
                        t = min(1.0, t)
                        t = t * t * (3.0 - 2.0 * t)
                        found = SP.find_nearest_point_on_mesh(body_mesh, bvh, point, unreal.GeometryScriptSpatialQueryOptions())
                        hit = pick(found, unreal.GeometryScriptTrianglePoint) if isinstance(found, tuple) else found
                        target = hit.get_editor_property('position')
                        new = unreal.Vector(point.x + (target.x - point.x) * t, point.y + (target.y - point.y) * t, point.z + (target.z - point.z) * t)
                        E.set_vertex_position(mesh, vid, new, True)
                        moved += 1
                        far = max(far, (target - point).length() * t)
                    log('bridge %s: %d vertices drawn onto the body, up to %.1f cm' % (name, moved, far))
            E.append_mesh(combined, mesh, unreal.Transform(), False)
            receipt['parts'].append(dict(name=name, z_cm=[lo, hi], offset_cm=off, material=mat, triangles=tris, source=part.get('source', 'body')))
            log('band %s z %.1f..%.1f offset %.2f cm: %d triangles' % (name, lo, hi, off, tris))
    has_weights = bool(pick(BW.mesh_has_bone_weights(combined), bool)) if isinstance(BW.mesh_has_bone_weights(combined), tuple) else bool(BW.mesh_has_bone_weights(combined))
    receipt['kept_body_weights'] = has_weights
    if not has_weights:
        BW.transfer_bone_weights_from_mesh(read_lod(body, lod), combined, unreal.GeometryScriptTransferBoneWeightsOptions(), unreal.GeometryScriptMeshSelection())
        receipt['transferred_weights'] = True
    if not EAL.duplicate_asset(recipe['body'].split('.')[0], dest):
        raise RuntimeError('duplicate failed')
    target = unreal.load_asset(dest)
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    lods = sub.get_lod_count(target)
    if lods > 1:
        sub.remove_lods(target, list(range(1, lods)))
    options = unreal.GeometryScriptCopyMeshToAssetOptions()
    options.set_editor_property('use_original_vertex_order', False)
    options.set_editor_property('enable_recompute_normals', True)
    options.set_editor_property('enable_recompute_tangents', True)
    write = unreal.GeometryScriptMeshWriteLOD(write_hi_res_source=False, lod_index=0)
    result = AU.copy_mesh_to_skeletal_mesh(combined, target, options, write)
    outcome = [r for r in (result if isinstance(result, tuple) else ()) if isinstance(r, unreal.GeometryScriptOutcomePins)]
    if outcome and outcome[0] != unreal.GeometryScriptOutcomePins.SUCCESS:
        raise RuntimeError('copy to skeletal mesh failed')
    slots = []
    for index, path in enumerate(materials):
        slot = unreal.SkeletalMaterial()
        slot.set_editor_property('material_interface', unreal.load_asset(path))
        slot.set_editor_property('material_slot_name', 'PNWear%d' % index)
        slots.append(slot)
    target.set_editor_property('materials', slots)
    EAL.save_loaded_asset(target, False)
    receipt['lods_after'] = sub.get_lod_count(target)
    receipt['bounds'] = str(target.get_bounds())
    item = recipe.get('item')
    if item:
        receipt['item'] = attach_to_item(item, target, dest)
    out = ROOT / 'Saved' / 'PNBodyWear'
    out.mkdir(parents=True, exist_ok=True)
    path = out / ('%s-%s.json' % (dest.rsplit('/', 1)[-1], time.strftime('%Y%m%d-%H%M%S')))
    path.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    log('receipt %s %s' % (path, json.dumps(receipt)[:600]))


if __name__ == '__main__':
    main()
