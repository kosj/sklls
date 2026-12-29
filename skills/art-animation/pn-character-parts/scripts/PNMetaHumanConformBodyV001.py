r"""Conform a MetaHuman Character's body (and with it the face's neck seam) to an existing body mesh (Unreal 5.8+, local, no cloud).

    & Docs\Tools\PNMageAAA\PNRunUnrealPythonV001.ps1 -Script SkillPackages\pn-character-parts\scripts\PNMetaHumanConformBodyV001.py `
        -ScriptArgs '--character','/Game/.../MHC_Mage_Celeste','--body','/Game/.../SKM_OldBody_BodyMesh' -LogName mh_conform

Why (2026-11-21): a preset face (Celeste) is fitted to its own preset body. Put on another character's body (the mage's
render body keeps its proportions, animations and garments), the face's neck boundary missed the body opening by 1.8-3 cm and
showed a gap. MetaHuman refits the face to the body whenever the body state is committed (UpdateFaceFromBodyInternal), so
conforming the character's body to the existing body mesh makes the rebuilt face fit that body.

Status 2026-11-21: NOT verified. The template vertices must be in MetaHuman DNA LOD0 topology; meshes from an OPTIMIZED build
are a lower LOD (body 23780 vs DNA 30455 vertices), get_mesh_for_body_conforming_from_template then fails (by index:
INVALID_INPUT_DATA with a partly uninitialised array; by UV: UV mismatch) and the script stops. The mage's neck seam was fixed
on the body side instead (PNBodyShapeVariantV001 "seam").

Steps (in order, each commits the body state):
  conform  ConformBodyToTarget with the template's vertices and joint rotations (parametric fit).
  joints   SetBodyJoints with the template's joint translations/rotations (core + helper joints: identical skeleton).
  mesh     SetBodyMesh with the template's vertices (exact neutral body).
Template vertices come from GetMeshForBodyConformingFromTemplate (MetaHuman body topology; the head template is optional and
normally left out so the face keeps its own identity). Rebuild the character afterwards (PNMetaHumanFromPresetV001 --steps build,
full editor). Receipt: Saved/PNMetaHuman/conform-<name>-<stamp>.json with joint offsets before/after.
"""
import argparse
import json
import time
import traceback
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]


def log(message):
    unreal.log('[PNConformBody] ' + message)


def items(result):
    return result if isinstance(result, tuple) else (result,)


def vec3f(values):
    return [unreal.Vector3f(v.x, v.y, v.z) for v in values]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--character', required=True)
    parser.add_argument('--body', required=True, help='skeletal mesh in MetaHuman body topology to conform to')
    parser.add_argument('--head', default='', help='optional head template (changes the face identity; normally empty)')
    parser.add_argument('--steps', default='conform,joints,mesh')
    parser.add_argument('--a-pose', action='store_true')
    parser.add_argument('--match-by-index', action='store_true',
                        help='take template vertices by the DNA vertex map instead of UV correspondence (2026-11-21: on a built MetaHuman body the map '
                             'had out-of-range entries, the call returned INVALID_INPUT_DATA with a partly uninitialised array)')
    args = parser.parse_args()
    sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
    name = args.character.rsplit('/', 1)[-1].split('.')[0]
    character = unreal.load_asset(args.character if '.' in args.character.rsplit('/', 1)[-1] else '%s.%s' % (args.character, name))
    body = unreal.load_asset(args.body)
    head = unreal.load_asset(args.head) if args.head else None
    if character is None or body is None:
        raise RuntimeError('missing character or body template')
    receipt = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), character=character.get_path_name(), body=body.get_path_name(),
                   head=head.get_path_name() if head else None, steps=[], ok=True)
    if not sub.try_add_object_to_edit(character):
        raise RuntimeError('cannot open the character for editing')
    try:
        result = items(sub.get_mesh_for_body_conforming_from_template(character, body, head, not args.match_by_index))
        code = next((r for r in result if isinstance(r, unreal.ImportErrorCode)), None)
        verts = next((r for r in result if isinstance(r, (list, unreal.Array))), None)
        receipt['template_vertices'] = len(verts or [])
        receipt['template_code'] = str(code)
        result = items(sub.get_joints_for_body_conforming_from_template(body))
        arrays = [r for r in result if isinstance(r, (list, unreal.Array))]
        joint_t, joint_r = (arrays + [[], []])[:2]
        receipt['template_joints'] = len(joint_t)
        log('template: %d vertices (%s), %d joints' % (len(verts or []), code, len(joint_t)))
        if not verts or not joint_t:
            raise RuntimeError('template data missing: %s' % (result,))
        if code != unreal.ImportErrorCode.SUCCESS:
            raise RuntimeError('template vertices not usable: %s (arrays from a failed call are partly uninitialised)' % code)
        zs = [v.z for v in verts]
        bad = [v for v in verts if not all(abs(c) < 1000.0 for c in (v.x, v.y, v.z))]
        receipt['template_bounds_z'] = [round(min(zs), 2), round(max(zs), 2)]
        if bad:
            raise RuntimeError('template vertices out of range: %d' % len(bad))
        for step in [s.strip() for s in args.steps.split(',') if s.strip()]:
            started = time.time()
            row = dict(step=step, ok=False)
            try:
                if step == 'conform':
                    row['ok'] = bool(sub.conform_body_to_target(character, vec3f(verts), vec3f(joint_r), args.a_pose, False))
                elif step == 'joints':
                    row['ok'] = bool(sub.set_body_joints(character, vec3f(joint_t), vec3f(joint_r), True))
                elif step == 'mesh':
                    row['ok'] = bool(sub.set_body_mesh(character, vec3f(verts), False))
                else:
                    raise RuntimeError('unknown step ' + step)
            except Exception as error:  # noqa: BLE001
                row['error'] = str(error)[:400]
                row['trace'] = traceback.format_exc()[-600:]
            row['seconds'] = round(time.time() - started, 1)
            receipt['steps'].append(row)
            log('%s ok=%s %.1fs %s' % (step, row['ok'], row['seconds'], row.get('error', '')))
            if not row['ok']:
                receipt['ok'] = False
                break
        if receipt['ok']:
            sub.commit_body_state(character)
            unreal.EditorAssetLibrary.save_loaded_asset(character, False)
    finally:
        if sub.is_object_added_for_editing(character):
            sub.remove_object_to_edit(character)
    out = ROOT / 'Saved' / 'PNMetaHuman'
    out.mkdir(parents=True, exist_ok=True)
    path = out / ('conform-%s-%s.json' % (name, time.strftime('%Y%m%d-%H%M%S')))
    path.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    log('receipt %s ok=%s' % (path, receipt['ok']))


if __name__ == '__main__':
    main()
