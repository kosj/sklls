r"""Make a long layered (optionally wavy) groom from an authored shorter one, ready to bind (Unreal, editor).

    & Docs\Tools\PNMageAAA\PNRunUnrealPythonV001.ps1 -Script SkillPackages\pn-character-parts\scripts\PNGroomLayeredLengthV001.py `
        -ScriptArgs '--recipe','Docs\Characters\CHR_002_ElementalMage\AAA\PNMageHairLayeredV001.json' -LogName groom_layered

Why (2026-11-22): the waist-length look was a shoulder-length groom grafted onto a generated 80k-strand underlay. Many
strands copied the same underlay path, and it read as a rough "horse tail". Here each strand of an authored Epic groom
continues on its own streamline of the underlay's averaged flow (UPNGroomEditLibrary.ExtendStrandsLayered). The target
tip height depends on where the strand sits around the body: front and face-framing strands stay as authored, the sides
graduate, and the back reaches the waist. Optional clump-coherent waves (WaveStrands) follow. The groom then gets
generated guides, strand LODs and a binding to the face.

Recipe JSON: {"source", "flow", "dest" (new groom; refused if it exists), "extend": {ExtendStrandsLayered params},
 "wave": {WaveStrands params} | null, "guides": {"density": 0.03}, "lod_curve_decimation": [1, 1, .5, ...],
 "binding": {"dest", "target" (face mesh), "source" (face the source groom was authored on, optional), "points": 100},
 "export": true (strands to Saved/PNGroom/<dest>.bin for offline checks)}
Receipt: Saved/PNGroom/<dest>-<stamp>.json (describe before/after, each step's result).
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
    unreal.log('[PNGroomLayered] ' + message)


def package(path):
    return path.split('.', 1)[0]


def set_guides(groom, density):
    groups = []
    for group in list(groom.get_editor_property('hair_groups_interpolation')):
        settings = group.get_editor_property('interpolation_settings')
        settings.set_editor_property('guide_type', unreal.GroomGuideType.GENERATED)
        settings.set_editor_property('hair_to_guide_density', density)
        settings.set_editor_property('interpolation_distance', unreal.HairInterpolationWeight.PARAMETRIC)
        group.set_editor_property('interpolation_settings', settings)
        groups.append(group)
    groom.set_editor_property('hair_groups_interpolation', groups)  # struct arrays are copies: set the list back


def static_group(groom, index):
    """Reads back the braid group set up by the C++ pass (no simulation, group 0's material slot and render settings)."""
    physics = list(groom.get_editor_property('hair_groups_physics'))
    solver = physics[index].get_editor_property('solver_settings')
    return dict(index=index, simulate=bool(solver.get_editor_property('enable_simulation')), groups=len(physics))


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
    args = parser.parse_args()
    recipe_path = Path(args.recipe) if Path(args.recipe).is_absolute() else ROOT / args.recipe
    recipe = json.loads(recipe_path.read_text(encoding='utf-8'))
    dest = package(recipe['dest'])
    if EAL.does_asset_exist(dest):
        raise RuntimeError('destination exists; a new groom version is a new asset: ' + dest)
    if not EAL.duplicate_asset(package(recipe['source']), dest):
        raise RuntimeError('duplicate failed')
    groom = unreal.load_asset(dest)
    flow = unreal.load_asset(recipe['flow'])
    receipt = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), recipe=str(recipe_path), dest=dest,
                   before=json.loads(LIB.describe_groom(groom)))
    started = time.time()
    # One edit pass: ConvertFromGroomAsset reads the source description, so a separate wave call after the extension would
    # start again from the unextended strands (2026-11-22). The wave rides inside the extension params.
    params = dict(recipe['extend'])
    if recipe.get('wave'):
        params['wave'] = recipe['wave']
    if recipe.get('braid'):
        params['braid'] = recipe['braid']
    result = LIB.extend_strands_layered(groom, flow, json.dumps(params))
    if result.startswith('ERROR'):
        raise RuntimeError(result)
    receipt['extend'] = json.loads(result)
    log('extend ' + result)
    set_guides(groom, float(recipe.get('guides', {}).get('density', 0.03)))
    braid_group = (receipt['extend'].get('braid') or {}).get('group', -1)
    if braid_group >= 0:
        receipt['braid_group'] = static_group(groom, braid_group)
    set_lods(groom, recipe.get('lod_curve_decimation') or [1.0, 1.0, 0.5, 0.35, 0.25, 0.15, 0.1, 0.06])
    receipt['rebuild'] = bool(LIB.rebuild_groom(groom))
    receipt['after'] = json.loads(LIB.describe_groom(groom))
    if not EAL.save_asset(dest, only_if_is_dirty=False):
        raise RuntimeError('save failed')
    spec = recipe.get('binding')
    if spec:
        bdest = package(spec['dest'])
        if EAL.does_asset_exist(bdest):
            raise RuntimeError('binding exists; use a new versioned dest: ' + bdest)
        source = unreal.load_asset(spec['source']) if spec.get('source') else None
        binding = unreal.GroomLibrary.create_new_groom_binding_asset_with_path(
            bdest, groom, unreal.load_asset(spec['target']), int(spec.get('points', 100)), source, int(spec.get('section', 0)))
        if binding is None:
            raise RuntimeError('binding not created ' + bdest)
        EAL.save_loaded_asset(binding, False)
        receipt['binding'] = binding.get_path_name()
    out = ROOT / 'Saved' / 'PNGroom'
    out.mkdir(parents=True, exist_ok=True)
    stem = dest.rsplit('/', 1)[-1]
    if recipe.get('export', True):
        receipt['export'] = str(out / (stem + '.bin'))
        receipt['exported_curves'] = LIB.export_strands(groom, receipt['export'])
    receipt['seconds'] = round(time.time() - started, 1)
    path = out / ('%s-%s.json' % (stem, time.strftime('%Y%m%d-%H%M%S')))
    path.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    log('after %s' % json.dumps(receipt['after']))
    log('receipt %s (%.1fs)' % (path, receipt['seconds']))


if __name__ == '__main__':
    main()
