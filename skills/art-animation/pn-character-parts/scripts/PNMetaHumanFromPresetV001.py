r"""New MetaHuman from an engine preset: duplicate -> (auto-rig, textures: Epic cloud) -> build (Unreal 5.8+).

    & Docs\\Tools\\PNMageAAA\\PNRunUnrealPythonV001.ps1 -Script SkillPackages\\pn-character-parts\\scripts\\PNMetaHumanFromPresetV001.py `
        -ScriptArgs '--preset','Celeste','--name','MHC_Mage_Celeste','--folder','/Game/Characters/ElementalMage/MetaHumanV003',
                    '--steps','duplicate,rig,textures,build' -LogName metahuman_preset

Presets: /MetaHumanCharacter/Optional/Presets/<Name>. Steps (duplicate, rig, textures, skin, build) run in the given order; each logs ok / the error and the script
stops at the first failure. "rig" and "textures" call Epic's MetaHuman cloud (Epic sign-in of this machine; needs the
user's approval, 2026-11-21) - everything else is local. "build" writes the assembled character under <folder>/Built and needs a full editor
(PNMetaHumanEditorBuildV001.ps1); commandlets cannot bake its Texture Graphs.
Receipt: Saved/PNMetaHuman/<name>-<stamp>.json
"""
import argparse
import json
import time
import traceback
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]


def log(message):
    unreal.log('[PNMetaHuman] ' + message)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--preset', required=True)
    parser.add_argument('--name', required=True)
    parser.add_argument('--folder', required=True)
    parser.add_argument('--steps', default='duplicate,rig,textures,build')
    parser.add_argument('--quality', default='HIGH')
    parser.add_argument('--show-top-underwear', default='', help="step 'skin': 0 hides the top underwear baked into the body/face skin (2026-11-21: Celeste's "
                        "baked body showed a grey tank top at the shoulders), 1 shows it")
    parser.add_argument('--common', default='', help='existing MetaHuman common folder to reuse (same skeleton assets as the current character); default <folder>/Built/Common')
    args = parser.parse_args()
    eal = unreal.EditorAssetLibrary
    dest = '%s/%s' % (args.folder, args.name)
    receipt = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), preset=args.preset, asset=dest, steps=[])
    sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
    character = None
    row_built = []

    def edit(fn):
        if not sub.try_add_object_to_edit(character):
            raise RuntimeError('cannot open the character for editing')
        try:
            fn()
        finally:
            if sub.is_object_added_for_editing(character):
                sub.remove_object_to_edit(character)

    def rig():
        params = unreal.MetaHumanCharacterAutoRiggingRequestParams()
        params.blocking = True
        params.report_progress = False
        params.rig_type = unreal.MetaHumanRigType.JOINTS_ONLY
        sub.request_auto_rigging(character, params)

    def textures():
        params = unreal.MetaHumanCharacterTextureRequestParams()
        params.blocking = True
        params.report_progress = False
        sub.request_texture_sources(character, params)

    def skin():
        settings = character.get_editor_property('skin_settings')
        props = settings.get_editor_property('skin')
        if args.show_top_underwear != '':
            props.set_editor_property('show_top_underwear', bool(int(args.show_top_underwear)))
        settings.set_editor_property('skin', props)
        sub.commit_skin_settings(character, settings)
        log('skin: show_top_underwear=%s' % props.get_editor_property('show_top_underwear'))

    def build():
        params = unreal.MetaHumanCharacterEditorBuildParameters()
        params.pipeline_type = unreal.MetaHumanDefaultPipelineType.OPTIMIZED
        params.pipeline_quality = getattr(unreal.MetaHumanQualityLevel, args.quality)
        params.absolute_build_path = args.folder + '/Built'
        params.common_folder_path = args.common or (args.folder + '/Built/Common')
        params.enable_wardrobe_item_validation = False
        error = None
        try:
            sub.build_meta_human(character=character, params=params)
        except Exception as caught:  # noqa: BLE001
            # 2026-11-21: the build logged a Control Rig graph error for the copied common rig
            # (CR_MetaHuman_HeadMovement_IK_Proc "Cannot break link") and Python raised it although the assembly finished.
            error = caught
        # The build leaves its packages unsaved; save them, then judge by what exists.
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        built = [a for a in eal.list_assets(args.folder + '/Built', recursive=True) if '/Common/' not in a]
        row_built.extend(built)
        log('built assets: %d (error: %s)' % (len(built), str(error)[:160] if error else 'none'))
        if not built:
            raise error or RuntimeError('build produced no assets')

    for step in [s.strip() for s in args.steps.split(',') if s.strip()]:
        started = time.time()
        row = dict(step=step, ok=False)
        try:
            if step == 'duplicate':
                if not eal.does_asset_exist(dest):
                    # Optional plugin content is not in the asset registry until loaded: does_asset_exist / duplicate_asset
                    # by path fail (2026-11-21), so load the preset and duplicate the object.
                    source = unreal.load_asset('/MetaHumanCharacter/Optional/Presets/%s.%s' % (args.preset, args.preset))
                    if source is None:
                        raise RuntimeError('preset not found: ' + args.preset)
                    copy = unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset(args.name, args.folder, source)
                    if copy is None or not eal.save_loaded_asset(copy, False):
                        raise RuntimeError('duplicate failed: ' + args.preset)
                row['ok'] = True
            else:
                character = character or unreal.load_asset('%s.%s' % (dest, args.name))
                if character is None:
                    raise RuntimeError('character asset missing: ' + dest)
                edit(dict(rig=rig, textures=textures, skin=skin, build=build)[step])
                eal.save_asset(dest, only_if_is_dirty=False)
                row['ok'] = True
        except Exception as error:  # noqa: BLE001
            row['error'] = str(error)[:400]
            row['trace'] = traceback.format_exc()[-600:]
        row['seconds'] = round(time.time() - started, 1)
        receipt['steps'].append(row)
        log('%s ok=%s %.1fs %s' % (step, row['ok'], row['seconds'], row.get('error', '')))
        if not row['ok']:
            break
    receipt['built'] = row_built[:400]
    out = ROOT / 'Saved' / 'PNMetaHuman'
    out.mkdir(parents=True, exist_ok=True)
    path = out / ('%s-%s.json' % (args.name, time.strftime('%Y%m%d-%H%M%S')))
    path.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    log('receipt %s' % path)


if __name__ == '__main__':
    main()
