r"""Import WAV files as SoundWaves into one folder and save them (Unreal, headless).

    & Docs\Tools\PNMageAAA\PNRunUnrealPythonV001.ps1 -Script SkillPackages\pn-game-audio\scripts\PNImportSoundsV001.py `
        -ScriptArgs '--dest','/Game/Characters/ElementalMage/Audio/FaceGesture','--files','C:\...\a.wav,C:\...\b.wav' `
        [,'--sound-class-from','/Game/.../ExistingWave'] [,'--cue','CueName=StemA+StemB;Cue2=StemC+StemD'] -LogName sound_import

Each file becomes <dest>/<file stem> (an existing one is reimported in place). The sound class and attenuation are
copied from --sound-class-from so the mixer and distance falloff treat the new waves like the character's other voice
lines. --cue builds <dest>/<CueName> SoundCues with the engine's SoundCue factory (InitialSoundWaves): two or more
waves are wired into a Random node (no replacement by default), so a repeated event does not replay the same clip.
--cue-falloff INNER,FALLOFF (cm) gives each new cue the engine's attenuation override (sphere, spatialized) when no
attenuation asset was copied, so a character's voice fades with distance instead of playing at full volume everywhere.
An existing cue with the same waves is updated in place (sound class, attenuation); one with other waves is
reported as an error, because a headless create_asset refuses an existing package. Receipt: Saved/PNAudio/import-<stamp>.json with path, duration, channels
and sample rate read back from the saved assets, and the cue's first node and children. New cues get VolumeMultiplier
1.0 (engine default 0.75 = -2.5 dB hidden gain).
"""
import argparse
import json
import time
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]


def cue_waves(cue):
    """Wave paths under a cue's first node (one wave player, or a Random node of wave players)."""
    try:
        first = cue.get_editor_property('first_node')
        nodes = first.get_editor_property('child_nodes') if first and not isinstance(first, unreal.SoundNodeWavePlayer) else [first]
        return [n.get_editor_property('sound_wave').get_path_name() for n in nodes if n and n.get_editor_property('sound_wave')]
    except Exception:
        return []


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dest', required=True)
    parser.add_argument('--files', required=True, help='comma-separated WAV paths')
    parser.add_argument('--sound-class-from', default='')
    parser.add_argument('--cue', default='', help='Name=stem+stem[;Name=stem+stem] SoundCues built from the imported waves')
    parser.add_argument('--cue-falloff', default='', help='INNER,FALLOFF cm: attenuation override on the new cues')
    args = parser.parse_args()
    files = [f.strip() for f in args.files.split(',') if f.strip()]
    tasks = []
    for path in files:
        task = unreal.AssetImportTask()
        task.filename = path
        task.destination_path = args.dest
        task.destination_name = Path(path).stem
        task.automated = True
        task.replace_existing = True
        task.save = True
        tasks.append(task)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    ref = unreal.load_asset(args.sound_class_from) if args.sound_class_from else None
    sound_class = ref.get_editor_property('sound_class_object') if ref else None
    attenuation = ref.get_editor_property('attenuation_settings') if ref else None
    rows = []
    for task, path in zip(tasks, files):
        asset_path = '%s/%s' % (args.dest, Path(path).stem)
        wave = unreal.load_asset(asset_path)
        row = dict(file=path, asset=asset_path, ok=bool(wave))
        if wave:
            if sound_class:
                wave.set_editor_property('sound_class_object', sound_class)
            if attenuation:
                wave.set_editor_property('attenuation_settings', attenuation)
            unreal.EditorAssetLibrary.save_loaded_asset(wave, False)
            row.update(duration=round(wave.get_editor_property('duration'), 3), channels=wave.get_editor_property('num_channels'),
                       sample_rate=wave.get_editor_property('sample_rate'),
                       sound_class=sound_class.get_path_name() if sound_class else None,
                       attenuation=attenuation.get_path_name() if attenuation else None)
        rows.append(row)
        unreal.log('[PNSoundImport] %s' % json.dumps(row))
    for spec in [c for c in args.cue.split(';') if c.strip()]:
        name, stems = spec.split('=', 1)
        name = name.strip()
        waves = [unreal.load_asset('%s/%s' % (args.dest, stem.strip())) for stem in stems.split('+') if stem.strip()]
        cue_path = '%s/%s' % (args.dest, name)
        row = dict(cue=cue_path, waves=[w.get_path_name() if w else None for w in waves])
        if not waves or not all(waves):
            row['ok'] = False
            rows.append(row)
            unreal.log_error('[PNSoundImport] cue %s: missing wave' % json.dumps(row))
            continue
        cue = unreal.load_asset(cue_path) if unreal.EditorAssetLibrary.does_asset_exist(cue_path) else None
        if cue and sorted(cue_waves(cue)) != sorted(w.get_path_name() for w in waves):
            # A headless create_asset refuses an existing package even right after delete_asset, so a changed wave
            # list is reported instead of half-rebuilt. Delete the cue in the editor (or rename the cue) and rerun.
            row.update(ok=False, existing_waves=cue_waves(cue))
            rows.append(row)
            unreal.log_error('[PNSoundImport] cue %s: exists with other waves' % json.dumps(row))
            continue
        row['created'] = not cue
        if not cue:
            factory = unreal.SoundCueFactoryNew()
            factory.set_editor_property('initial_sound_waves', waves)
            cue = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, args.dest, unreal.SoundCue, factory)
        if cue:
            # The engine's new-cue default VolumeMultiplier is 0.75 (-2.5 dB); 1.0 leaves the caller's volume as the one gain.
            cue.set_editor_property('volume_multiplier', 1.0)
        if cue and sound_class:
            cue.set_editor_property('sound_class_object', sound_class)
        if cue and attenuation:
            cue.set_editor_property('attenuation_settings', attenuation)
        elif cue and args.cue_falloff:
            inner, falloff = [float(v) for v in args.cue_falloff.split(',')]
            settings = cue.get_editor_property('attenuation_overrides')
            settings.set_editor_property('attenuate', True)
            settings.set_editor_property('spatialize', True)
            settings.set_editor_property('attenuation_shape', unreal.AttenuationShape.SPHERE)
            settings.set_editor_property('attenuation_shape_extents', unreal.Vector(inner, 0, 0))
            settings.set_editor_property('falloff_distance', falloff)
            cue.set_editor_property('attenuation_overrides', settings)
            cue.set_editor_property('override_attenuation', True)
        if cue:
            unreal.EditorAssetLibrary.save_loaded_asset(cue, False)
        row['ok'] = bool(cue)
        if cue:
            row['duration'] = round(cue.get_editor_property('duration'), 3)
            row['volume_multiplier'] = round(cue.get_editor_property('volume_multiplier'), 3)
            if cue.get_editor_property('override_attenuation'):
                settings = cue.get_editor_property('attenuation_overrides')
                row['attenuation_override'] = [settings.get_editor_property('attenuation_shape_extents').x,
                                               settings.get_editor_property('falloff_distance'),
                                               settings.get_editor_property('spatialize')]
            try:
                first = cue.get_editor_property('first_node')
                row['first_node'] = first.get_class().get_name() if first else None
                row['children'] = len(first.get_editor_property('child_nodes')) if first else 0
            except Exception as error:  # FirstNode/ChildNodes are not exposed in every engine build
                row['first_node'] = 'unreadable: %s' % error
        rows.append(row)
        unreal.log('[PNSoundImport] %s' % json.dumps(row))
    out = ROOT / 'Saved' / 'PNAudio'
    out.mkdir(parents=True, exist_ok=True)
    (out / ('import-%s.json' % time.strftime('%Y%m%d-%H%M%S'))).write_text(json.dumps(rows, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
