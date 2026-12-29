r"""Adopt a new MetaHuman face for an existing character: rebind grooms and derive material instances from a JSON recipe.

    & Docs\Tools\PNMageAAA\PNRunUnrealPythonV001.ps1 -Script SkillPackages\pn-character-parts\scripts\PNMetaHumanAdoptFaceV001.py `
        -ScriptArgs '--recipe','Docs/Characters/CHR_002_ElementalMage/AAA/PNMageFaceAdoptV001.json' -LogName face_adopt

Recipe keys (all optional, run in this order):
  "bindings":  [{"groom", "target" (face skeletal mesh), "dest" (binding asset path),
                 "source" (face mesh the groom was authored on; set when the new head shape differs - the binding then
                           transfers the roots from source to target), "points" (RBF points, 100), "section" (0)}]
  "materials": [{"source" (material instance to copy), "dest", "scalars" {name: value}, "vectors" {name: [r,g,b,a]},
                 "textures" {name: texture path}, "overwrite" (default false: update an existing dest in place; true rebuilds it from source)}]
               source == dest edits that material instance in place.
Existing bindings are kept (a changed binding gets a new versioned dest); existing material instances are updated in place. Receipt: Saved/PNMetaHuman/adopt-<stamp>.json
"""
import argparse
import json
import time
import traceback
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary


def log(message):
    unreal.log('[PNAdoptFace] ' + message)


def load(path):
    asset = unreal.load_asset(path)
    if asset is None:
        raise RuntimeError('missing asset ' + path)
    return asset


def package(path):
    return path.split('.', 1)[0]


def bind(spec):
    groom, target = load(spec['groom']), load(spec['target'])
    source = load(spec['source']) if spec.get('source') else None
    dest = package(spec['dest'])
    if EAL.does_asset_exist(dest):
        # A referenced binding cannot be deleted, and creating over an existing path makes a renamed copy (<name>_V002,
        # 2026-11-21). Keep it; a changed binding is a new versioned asset in the recipe.
        existing = load(spec['dest'])
        return dict(dest=existing.get_path_name(), groom=groom.get_name(), target=target.get_name(), kept=True)
    binding = unreal.GroomLibrary.create_new_groom_binding_asset_with_path(
        dest, groom, target, int(spec.get('points', 100)), source, int(spec.get('section', 0)))
    if binding is None:
        raise RuntimeError('binding not created ' + dest)
    EAL.save_loaded_asset(binding, False)
    return dict(dest=binding.get_path_name(), groom=groom.get_name(), target=target.get_name(),
                source=source.get_name() if source else None)


def derive(spec):
    source = load(spec['source'])
    dest = package(spec['dest'])
    folder, name = dest.rsplit('/', 1)
    if package(spec['source']) == dest:
        mi = source   # in place (e.g. a built MetaHuman's own groom material; a rebuild resets it, rerun the recipe)
    elif EAL.does_asset_exist(dest):
        # Default: update the existing instance in place. Deleting an instance that a profile/groom references and
        # duplicating it again fails (pitfall 34); "overwrite": true rebuilds it from the source for unreferenced ones.
        if spec.get('overwrite', False):
            EAL.delete_asset(dest)
            mi = None
        else:
            mi = load(dest)
    else:
        mi = None
    if mi is None:
        mi = unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset(name, folder, source)
        if mi is None:
            raise RuntimeError('duplicate failed ' + dest)
    applied = {}
    for key, value in (spec.get('scalars') or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, key, float(value))
        applied[key] = round(MEL.get_material_instance_scalar_parameter_value(mi, key), 4)
    for key, value in (spec.get('vectors') or {}).items():
        rgba = list(value) + [1.0] * (4 - len(value))
        MEL.set_material_instance_vector_parameter_value(mi, key, unreal.LinearColor(*rgba))
        applied[key] = rgba
    for key, value in (spec.get('textures') or {}).items():
        MEL.set_material_instance_texture_parameter_value(mi, key, load(value))
        applied[key] = value
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi, False)
    return dict(dest=mi.get_path_name(), source=source.get_path_name(), applied=applied)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--recipe', required=True)
    args = parser.parse_args()
    recipe_path = Path(args.recipe)
    if not recipe_path.is_absolute():
        recipe_path = ROOT / recipe_path
    recipe = json.loads(recipe_path.read_text(encoding='utf-8'))
    receipt = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), recipe=str(recipe_path), rows=[], ok=True)
    for kind, fn in (('materials', derive), ('bindings', bind)):
        for spec in recipe.get(kind) or []:
            row = dict(kind=kind, spec=spec.get('dest'))
            try:
                row.update(fn(spec))
                row['ok'] = True
            except Exception as error:  # noqa: BLE001
                row.update(ok=False, error=str(error)[:300], trace=traceback.format_exc()[-500:])
                receipt['ok'] = False
            receipt['rows'].append(row)
            log('%s %s ok=%s %s' % (kind, spec.get('dest'), row['ok'], row.get('error', '')))
    out = ROOT / 'Saved' / 'PNMetaHuman'
    out.mkdir(parents=True, exist_ok=True)
    path = out / ('adopt-%s.json' % time.strftime('%Y%m%d-%H%M%S'))
    path.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    log('receipt %s ok=%s' % (path, receipt['ok']))


if __name__ == '__main__':
    main()
