"""Proportion variant of a static-piece equipment item (e.g. a staff), written as a NEW item + NEW catalog (headless).

    & Docs\\Tools\\PNMageAAA\\PNRunUnrealPythonV001.ps1 -Script SkillPackages\\pn-character-parts\\scripts\\PNEquipmentVariantV001.py `
        -ScriptArgs '--recipe','Docs/Characters/CHR_002_ElementalMage/AAA/PNMageStaffVariantV001.json' -LogName equipment_variant

Recipe: source_catalog, target_catalog, slot, item_id, target_item_asset, axis_piece (mesh name whose longest bbox axis
is the item axis, e.g. the shaft), uniform_scale (about the grip = bone origin projected on the axis), head_scale
(applied after, about the axis piece's top end, to every other piece), head_pieces (mesh names; default: all but axis).
Offsets are bone-space transforms: translation' = pivot + s * (translation - pivot), scale3d' = s * scale3d.
The source item and catalog are never modified. Receipt: Saved/PNCharacterProfiles/equipment_<time>.json
"""
import argparse
import json
import time
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]


def log(message):
    unreal.log('[PNMage] ' + message)


def v3(v):
    return [round(v.x, 4), round(v.y, 4), round(v.z, 4)]


def axis_of(piece):
    """Bone-space axis (unit), bottom and top points of the axis piece from its mesh bounds and offset transform."""
    mesh = piece.get_editor_property('mesh')
    box = mesh.get_bounding_box()
    size = box.max - box.min
    extents = [size.x, size.y, size.z]
    i = extents.index(max(extents))
    lo = unreal.Vector(*(box.min.x if i == 0 else (box.min.x + box.max.x) / 2,
                         box.min.y if i == 1 else (box.min.y + box.max.y) / 2,
                         box.min.z if i == 2 else (box.min.z + box.max.z) / 2))
    hi = unreal.Vector(*(box.max.x if i == 0 else (box.min.x + box.max.x) / 2,
                         box.max.y if i == 1 else (box.min.y + box.max.y) / 2,
                         box.max.z if i == 2 else (box.min.z + box.max.z) / 2))
    offset = piece.get_editor_property('offset')
    a, b = offset.transform_location(lo), offset.transform_location(hi)
    return a, b


def scaled(offset, pivot, s):
    t = offset.translation
    out = unreal.Transform(location=unreal.Vector(pivot.x + s * (t.x - pivot.x), pivot.y + s * (t.y - pivot.y), pivot.z + s * (t.z - pivot.z)),
                           rotation=offset.rotation.rotator(), scale=unreal.Vector(offset.scale3d.x * s, offset.scale3d.y * s, offset.scale3d.z * s))
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--recipe', required=True)
    args = parser.parse_args()
    recipe_path = Path(args.recipe) if Path(args.recipe).is_absolute() else ROOT / args.recipe
    r = json.loads(recipe_path.read_text(encoding='utf-8'))
    catalog = unreal.load_asset(r['source_catalog'])
    items = [i for i in catalog.get_editor_property('items') if i]
    source = next(i for i in items if str(i.get_editor_property('slot')) == r['slot'] and str(i.get_editor_property('item_id')) == r['item_id'])
    target_item_path = r['target_item_asset']
    if unreal.EditorAssetLibrary.does_asset_exist(target_item_path):
        # Rebuild in place from the source pieces. Deleting first fails silently while the target catalog references
        # the item (2026-11-20: duplicate_asset then returned None), and in-place keeps that reference valid.
        item = unreal.load_asset(target_item_path)
        item.set_editor_property('pieces', [p.copy() for p in source.get_editor_property('pieces')])
    else:
        item = unreal.EditorAssetLibrary.duplicate_asset(source.get_path_name().split('.')[0], target_item_path)
    if item is None:
        raise RuntimeError('target item not available: ' + target_item_path)
    pieces = list(item.get_editor_property('pieces'))
    axis_piece = next(p for p in pieces if p.get_editor_property('mesh').get_name() == r['axis_piece'])
    bottom, top = axis_of(axis_piece)
    if top.z < bottom.z and r.get('head_is_higher_z', False):
        bottom, top = top, bottom
    # orient so "top" is the end nearer the head pieces
    head_names = set(r.get('head_pieces') or [p.get_editor_property('mesh').get_name() for p in pieces if p is not axis_piece])
    head_center = [p.get_editor_property('offset').translation for p in pieces if p.get_editor_property('mesh').get_name() in head_names]
    if head_center:
        hc = unreal.Vector(sum(c.x for c in head_center) / len(head_center), sum(c.y for c in head_center) / len(head_center), sum(c.z for c in head_center) / len(head_center))
        if (bottom - hc).length() < (top - hc).length():
            bottom, top = top, bottom
    axis = (top - bottom)
    length = axis.length()
    axis_n = axis * (1.0 / length)
    origin = unreal.Vector(0, 0, 0)
    t_grip = (origin - bottom).dot(axis_n)
    grip = bottom + axis_n * t_grip
    s1, s2 = float(r['uniform_scale']), float(r.get('head_scale', 1.0))
    top1 = grip + (top - grip) * s1
    rows = []
    new_pieces = []
    for p in pieces:
        name = p.get_editor_property('mesh').get_name()
        before = p.get_editor_property('offset')
        before_t = v3(before.translation)          # copy now: the struct aliases the piece after set_editor_property
        after = scaled(before, grip, s1)
        if name in head_names and s2 != 1.0:
            after = scaled(after, top1, s2)
        p.set_editor_property('offset', after)
        new_pieces.append(p)
        rows.append(dict(piece=name, before=before_t, after=v3(after.translation), scale=v3(after.scale3d), head=name in head_names))
    item.set_editor_property('pieces', new_pieces)
    unreal.EditorAssetLibrary.save_loaded_asset(item, only_if_is_dirty=False)
    target_catalog_path = r['target_catalog']
    if unreal.EditorAssetLibrary.does_asset_exist(target_catalog_path):
        # In place, like the item: the profile references this catalog, so delete + duplicate fails. Items are taken
        # from the source catalog again; the catalog's other properties stay as the first duplicate made them.
        new_catalog = unreal.load_asset(target_catalog_path)
        source_items = list(catalog.get_editor_property('items'))
    else:
        new_catalog = unreal.EditorAssetLibrary.duplicate_asset(r['source_catalog'].split('.')[0], target_catalog_path)
        source_items = list(new_catalog.get_editor_property('items')) if new_catalog else []
    if new_catalog is None:
        raise RuntimeError('target catalog not available: ' + target_catalog_path)
    new_items = [item if (i and str(i.get_editor_property('slot')) == r['slot'] and str(i.get_editor_property('item_id')) == r['item_id']) else i
                 for i in source_items]
    new_catalog.set_editor_property('items', new_items)
    unreal.EditorAssetLibrary.save_loaded_asset(new_catalog, only_if_is_dirty=False)
    receipt = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), recipe=str(recipe_path), source_item=source.get_path_name(), item=item.get_path_name(),
                   catalog=new_catalog.get_path_name(), axis_length_cm=round(length, 2), grip_along_axis_cm=round(t_grip, 2),
                   new_length_cm=round(length * s1 - (1 - s2) * 0.0, 2), uniform_scale=s1, head_scale=s2, pieces=rows)
    out = ROOT / 'Saved' / 'PNCharacterProfiles'
    out.mkdir(parents=True, exist_ok=True)
    path = out / ('equipment_%s.json' % time.strftime('%Y%m%d-%H%M%S'))
    path.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    log('equipment variant %s -> %s (axis %.1f cm, grip %.1f cm) receipt %s' % (r['item_id'], new_catalog.get_path_name(), length, t_grip, path))


if __name__ == '__main__':
    main()
