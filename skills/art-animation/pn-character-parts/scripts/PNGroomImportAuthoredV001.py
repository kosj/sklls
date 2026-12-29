r"""Import a groom authored in Blender (PNGroomAuthorV001.py, Alembic) and make it ready to bind (Unreal, editor).

    & Docs\Tools\PNMageAAA\PNRunUnrealPythonV001.ps1 -Script SkillPackages\pn-character-parts\scripts\PNGroomImportAuthoredV001.py `
        -ScriptArgs '--recipe','Docs\Characters\CHR_002_ElementalMage\AAA\PNMageHairAuthoredV001.json' -LogName groom_authored

Recipe: {"out": "<Saved path stem>" (reads <out>.abc), "unreal": {"dest" (new groom; refused if it exists),
 "template" (groom whose group 0 physics / rendering / material settings are copied to every group),
 "physics": {"*" | "<group>": {strands_size, gravity_preloading, bend_stiffness, collision_radius, strands_thickness, ...,
             bend_scale / stretch_scale / radius_scale / thickness_scale: [[strand coordinate, value], ...]}} (over the template),
 "static_groups": [1] (groups that do not simulate: the braid group made from <out>_braid_roots.bin), "guides": {"density": 0.03}, "lod_curve_decimation": [...],
 "binding": {"dest", "target", "source", "points", "section"}}}
Blender's Alembic export is Y-up: imported with GroomConversionSettings rotation (-90, 0, 0), scale 1, measured 2026-11-23
(Blender (x, y, z) arrives as (x, z, -y) with rotation 0 and as (x, -y, -z) with +90). The import is refused when the
imported hair is not above the ground (wrong axis).
Receipt: Saved/PNGroom/<dest>-<stamp>.json; strands export Saved/PNGroom/<dest>.bin.
"""
import argparse
import json
import math
import time
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]
EAL = unreal.EditorAssetLibrary
LIB = unreal.PNGroomEditLibrary


def log(message):
    unreal.log('[PNGroomImport] ' + message)


def package(path):
    return path.split('.', 1)[0]


def copy_group_settings(groom, template, static_groups):
    """Every group gets the template's group 0 settings; static groups do not simulate."""
    result = {}
    for key in ('hair_groups_physics', 'hair_groups_rendering'):
        source = list(template.get_editor_property(key))
        count = len(list(groom.get_editor_property(key)))
        groups = []
        for index in range(count):
            item = source[0].copy()
            if key == 'hair_groups_physics':
                solver = item.get_editor_property('solver_settings')
                solver.set_editor_property('enable_simulation', bool(solver.get_editor_property('enable_simulation')) and index not in static_groups)
                item.set_editor_property('solver_settings', solver)
                result.setdefault('simulate', []).append(bool(solver.get_editor_property('enable_simulation')))
            groups.append(item)
        groom.set_editor_property(key, groups)
        result[key] = count
    try:
        groom.set_editor_property('hair_groups_materials', list(template.get_editor_property('hair_groups_materials')))
        result['materials'] = len(list(groom.get_editor_property('hair_groups_materials')))
    except Exception as error:  # noqa: BLE001
        result['materials_error'] = str(error)
    for key in ('enable_simulation_cache', 'hair_interpolation_type'):
        try:
            groom.set_editor_property(key, template.get_editor_property(key))
        except Exception:  # noqa: BLE001
            pass
    return result


PHYSICS_PATHS = {
    'strands_size': ('strands_parameters', None), 'strands_smoothing': ('strands_parameters', None),
    'gravity_preloading': ('solver_settings', None), 'sub_steps': ('solver_settings', None), 'iteration_count': ('solver_settings', None),
    'air_drag': ('external_forces', None),
    'bend_stiffness': ('material_constraints', 'bend_constraint'), 'bend_damping': ('material_constraints', 'bend_constraint'),
    'project_bend': ('material_constraints', 'bend_constraint'),
    'stretch_stiffness': ('material_constraints', 'stretch_constraint'),
    'collision_radius': ('material_constraints', 'collision_constraint'),
    'static_friction': ('material_constraints', 'collision_constraint'), 'kinetic_friction': ('material_constraints', 'collision_constraint'),
    'strands_viscosity': ('material_constraints', 'collision_constraint'),
    'strands_thickness': ('strands_parameters', None), 'strands_density': ('strands_parameters', None),
}
# Curves along the strand (0 root .. 1 tip): [[x, y], ...], set through C++ (Python cannot edit FRuntimeFloatCurve keys).
PHYSICS_CURVES = {'bend_scale': 'BendScale', 'stretch_scale': 'StretchScale', 'radius_scale': 'RadiusScale',
                  'thickness_scale': 'ThicknessScale'}


def apply_physics(groom, overrides):
    """Recipe "physics": {"<group index>" | "*": {name: value}} over the template's settings. Styled hair (swept back over the
    head, then falling) needs more guide points and full gravity preloading than the template's straight hair (2026-11-23:
    16-point guides, preload 0.5 and a 5 cm collision radius collapsed the authored V002 over the face in game)."""
    physics = list(groom.get_editor_property('hair_groups_physics'))
    applied, curves = {}, []
    for index, group in enumerate(physics):
        values = dict(overrides.get('*', {}))
        values.update(overrides.get(str(index), {}))
        for name, value in values.items():
            if name in PHYSICS_CURVES:
                curves.append((index, PHYSICS_CURVES[name], value))
                continue
            outer, inner = PHYSICS_PATHS[name]
            if name == 'strands_size':
                value = getattr(unreal.GroomStrandsSize, 'SIZE%d' % int(value))
            container = group.get_editor_property(outer)
            target = container.get_editor_property(inner) if inner else container
            target.set_editor_property(name, value)
            if inner:
                container.set_editor_property(inner, target)
            group.set_editor_property(outer, container)
        applied[index] = {k: str(v) for k, v in values.items()}
    groom.set_editor_property('hair_groups_physics', physics)
    for index, curve, keys in curves:
        if LIB.set_physics_curve(groom, index, curve, [unreal.Vector2D(float(x), float(y)) for x, y in keys]) != 1:
            raise RuntimeError('curve %s not set on group %d' % (curve, index))
    return applied


def merged_physics(spec, extra_json):
    """Recipe physics with an optional --physics-json overlay (trial values; adopt them into the recipe once chosen)."""
    physics = json.loads(json.dumps(spec.get('physics', {})))
    if extra_json and extra_json.endswith('.json'):   # a file path (command lines mangle inline JSON quotes)
        path = Path(extra_json) if Path(extra_json).is_absolute() else ROOT / extra_json
        extra_json = path.read_text(encoding='utf-8')
    for key, values in (json.loads(extra_json) if extra_json else {}).items():
        physics.setdefault(key, {}).update(values)
    return physics


def set_guides(groom, density):
    groups = []
    for group in list(groom.get_editor_property('hair_groups_interpolation')):
        settings = group.get_editor_property('interpolation_settings')
        settings.set_editor_property('guide_type', unreal.GroomGuideType.GENERATED)
        settings.set_editor_property('hair_to_guide_density', density)
        settings.set_editor_property('interpolation_distance', unreal.HairInterpolationWeight.PARAMETRIC)
        group.set_editor_property('interpolation_settings', settings)
        groups.append(group)
    groom.set_editor_property('hair_groups_interpolation', groups)


def set_lods(groom, schedule):
    groups = []
    for group in list(groom.get_editor_property('hair_groups_lod')):
        lods = []
        for index, lod in enumerate(list(group.get_editor_property('lods'))):
            dec = schedule[min(index, len(schedule) - 1)]
            lod.set_editor_property('geometry_type', unreal.GroomGeometryType.STRANDS)
            lod.set_editor_property('curve_decimation', dec)
            lod.set_editor_property('vertex_decimation', max(0.25, dec))
            lod.set_editor_property('thickness_scale', min(3.0, 1.0 / math.sqrt(dec)))
            lod.set_editor_property('visible', True)
            lods.append(lod)
        group.set_editor_property('lods', lods)
        groups.append(group)
    groom.set_editor_property('hair_groups_lod', groups)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--recipe', required=True)
    parser.add_argument('--physics-only', action='store_true', help='apply the recipe physics to the existing dest and rebuild')
    parser.add_argument('--physics-json', default='', help='with --physics-only: trial overlay {"*"|"<group>": {name: value}} or a .json file of it')
    args = parser.parse_args()
    recipe_path = Path(args.recipe) if Path(args.recipe).is_absolute() else ROOT / args.recipe
    recipe = json.loads(recipe_path.read_text(encoding='utf-8'))
    spec = recipe['unreal']
    dest = package(spec['dest'])
    if args.physics_only:
        groom = unreal.load_asset(dest)
        applied = apply_physics(groom, merged_physics(spec, args.physics_json))
        rebuilt = bool(LIB.rebuild_groom(groom))
        if not EAL.save_asset(dest, only_if_is_dirty=False):
            raise RuntimeError('save failed')
        log('physics-only %s rebuild=%s %s' % (dest, rebuilt, json.dumps(applied)))
        return
    if EAL.does_asset_exist(dest):
        raise RuntimeError('destination exists; a new groom version is a new asset: ' + dest)
    abc = (ROOT / recipe['out']).as_posix() + '.abc'
    started = time.time()
    options = unreal.GroomImportOptions()
    conversion = unreal.GroomConversionSettings()
    conversion.set_editor_property('rotation', unreal.Vector(*spec.get('rotation', [-90, 0, 0])))
    conversion.set_editor_property('scale', unreal.Vector(1, 1, 1))
    options.set_editor_property('conversion_settings', conversion)
    task = unreal.AssetImportTask()
    task.set_editor_property('filename', abc)
    task.set_editor_property('destination_path', dest.rsplit('/', 1)[0])
    task.set_editor_property('destination_name', dest.rsplit('/', 1)[1])
    task.set_editor_property('automated', True)
    task.set_editor_property('replace_existing', False)
    task.set_editor_property('save', False)
    task.set_editor_property('options', options)
    task.set_editor_property('factory', unreal.HairStrandsFactory())
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    if not list(task.get_editor_property('imported_object_paths')):
        raise RuntimeError('import produced no groom: ' + abc)
    groom = unreal.load_asset(dest)
    receipt = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), recipe=str(recipe_path), abc=abc, dest=dest,
                   imported=json.loads(LIB.describe_groom(groom)))
    log('imported %s' % json.dumps(receipt['imported']))
    lowest = min(group['lowest_tip_z'] for group in receipt['imported']['groups'])
    if lowest < 20.0:
        raise RuntimeError('imported hair reaches z %.1f: wrong conversion axis? (asset left unsaved)' % lowest)
    roots_file = (ROOT / recipe['out']).as_posix() + '_braid_roots.bin'
    if Path(roots_file).exists() and Path(roots_file).stat().st_size > 0:
        moved = LIB.move_strands_to_static_group(groom, roots_file, 0.02, 'Braid')
        if moved.startswith('ERROR'):
            raise RuntimeError(moved)
        receipt['braid'] = json.loads(moved)
        log('braid %s' % moved)
    template = unreal.load_asset(spec['template'])
    receipt['settings'] = copy_group_settings(groom, template, set(spec.get('static_groups', [1])))
    receipt['physics'] = apply_physics(groom, spec.get('physics', {}))
    set_guides(groom, float(spec.get('guides', {}).get('density', 0.03)))
    set_lods(groom, spec.get('lod_curve_decimation') or [1.0, 1.0, 0.5, 0.35, 0.25, 0.15, 0.1, 0.06])
    receipt['rebuild'] = bool(LIB.rebuild_groom(groom))
    receipt['after'] = json.loads(LIB.describe_groom(groom))
    if not EAL.save_asset(dest, only_if_is_dirty=False):
        raise RuntimeError('save failed')
    bind = spec.get('binding')
    if bind:
        bdest = package(bind['dest'])
        if EAL.does_asset_exist(bdest):
            raise RuntimeError('binding exists; use a new versioned dest: ' + bdest)
        source = unreal.load_asset(bind['source']) if bind.get('source') else None
        binding = unreal.GroomLibrary.create_new_groom_binding_asset_with_path(
            bdest, groom, unreal.load_asset(bind['target']), int(bind.get('points', 100)), source, int(bind.get('section', 0)))
        if binding is None:
            raise RuntimeError('binding not created ' + bdest)
        EAL.save_loaded_asset(binding, False)
        receipt['binding'] = binding.get_path_name()
    out = ROOT / 'Saved' / 'PNGroom'
    stem = dest.rsplit('/', 1)[-1]
    receipt['export'] = str(out / (stem + '.bin'))
    receipt['exported_curves'] = LIB.export_strands(groom, receipt['export'])
    receipt['seconds'] = round(time.time() - started, 1)
    path = out / ('%s-%s.json' % (stem, time.strftime('%Y%m%d-%H%M%S')))
    path.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    log('after %s' % json.dumps(receipt['after']))
    log('settings %s' % json.dumps(receipt['settings']))
    log('receipt %s (%.1fs)' % (path, receipt['seconds']))


if __name__ == '__main__':
    main()
