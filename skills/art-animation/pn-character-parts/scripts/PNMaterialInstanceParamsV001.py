"""Dump material instances: parent chain, and every scalar, vector, texture and static switch parameter with its value.

Why: two hair colour attempts failed because the levers did not work as their names suggest (hairRedness barely moves a
low-melanin blonde; hairDye's alpha is not an amount). Reading the instance and its parent defaults showed hairDye is an RGB
multiplier whose default (1,1,1,1) means "no dye". Read the real parameters before tuning a material by name.

  Docs/Tools/PNMageAAA/PNRunUnrealPythonV001.ps1 -Script SkillPackages/pn-character-parts/scripts/PNMaterialInstanceParamsV001.py
      -ScriptArgs '--assets','/Game/.../MI_A;/Game/.../MI_B' [,'--out','Saved/PNMaterialParams/<name>.json']
Also runs inside an open editor (remote Python). Values are the instance's effective values (overrides or inherited).
Out: JSON {asset: {parents, scalar, vector, texture, switch}}, default Saved/PNMaterialParams/<first asset name>.json.
"""
import argparse
import json
import os

import unreal

MEL = unreal.MaterialEditingLibrary


def dump(path):
    mi = unreal.load_asset(path)
    if mi is None:
        raise RuntimeError('Not found: %s' % path)
    chain, m = [], mi
    while isinstance(m, unreal.MaterialInstance):
        chain.append(m.get_path_name())
        m = m.get_editor_property('parent')
    chain.append(m.get_path_name() if m else None)
    row = {'parents': chain[1:], 'scalar': {}, 'vector': {}, 'texture': {}, 'switch': {}}
    if not isinstance(mi, unreal.MaterialInstance):
        return row
    for n in MEL.get_scalar_parameter_names(mi):
        row['scalar'][str(n)] = round(MEL.get_material_instance_scalar_parameter_value(mi, n), 4)
    for n in MEL.get_vector_parameter_names(mi):
        v = MEL.get_material_instance_vector_parameter_value(mi, n)
        row['vector'][str(n)] = [round(v.r, 4), round(v.g, 4), round(v.b, 4), round(v.a, 4)]
    for n in MEL.get_texture_parameter_names(mi):
        t = MEL.get_material_instance_texture_parameter_value(mi, n)
        row['texture'][str(n)] = t.get_path_name() if t else None
    for n in MEL.get_static_switch_parameter_names(mi):
        row['switch'][str(n)] = bool(MEL.get_material_instance_static_switch_parameter_value(mi, n))
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--assets', required=True, help='object paths separated by ;')
    parser.add_argument('--out', default='')
    args = parser.parse_args()
    paths = [p.strip() for p in args.assets.split(';') if p.strip()]
    result = {}
    for path in paths:
        row = dump(path)
        result[path] = row
        unreal.log('[PNMatParams] %s parents %s' % (path.rsplit('/', 1)[-1], row['parents']))
        for kind in ('scalar', 'vector', 'texture', 'switch'):
            for name, value in row[kind].items():
                unreal.log('[PNMatParams]   %s %s = %s' % (kind, name, value))
    out = args.out or os.path.join('Saved', 'PNMaterialParams', paths[0].rsplit('/', 1)[-1].split('.')[0] + '.json')
    if not os.path.isabs(out):
        out = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=1)
    unreal.log('[PNMatParams] wrote %s' % out)


if __name__ == '__main__':
    main()
