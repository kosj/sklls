"""Build (or rebuild) a UPNCharacterVisualProfile asset from its JSON source of truth. Headless:

    & Docs\\Tools\\PNMageAAA\\PNRunUnrealPythonV001.ps1 -Script SkillPackages\\pn-character-parts\\scripts\\PNBuildCharacterProfileV001.py `
        -ScriptArgs '--profile','Docs/Characters/CHR_002_ElementalMage/Pipeline/profiles/ElementalMage.json'[,'--asset','/Game/.../PNCVP_X_V002'][,'--dry'] -LogName build_profile

- Every path in the JSON must load, otherwise nothing is written (all-or-nothing).
- The asset records the JSON path + SHA-256 (SourceRecipe/SourceRecipeSha256), then is saved and re-read; the receipt
  compares every field with the JSON and runs the profile's own Validate().
- --asset writes a candidate profile elsewhere (e.g. a costume V002 for pn.Mage.Profile review) from the same JSON.
Receipt: Saved/PNCharacterProfiles/<character>/<stamp>.json
"""
import argparse
import hashlib
import json
import time
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]


def log(message):
    unreal.log('[PNMage] ' + message)


def need(path, cls=None):
    if not path:
        return None
    obj = unreal.load_class(None, path) if path.endswith('_C') else unreal.load_asset(path)
    if obj is None:
        raise RuntimeError('cannot load ' + path)
    if cls is not None and not path.endswith('_C') and not isinstance(obj, cls):
        raise RuntimeError('%s is %s, expected %s' % (path, type(obj).__name__, cls.__name__))
    return obj


def object_path(obj):
    return obj.get_path_name() if obj else None


def build_values(spec):
    values = dict(
        character_id=spec['character'],
        render_body=need(spec['body'], unreal.SkeletalMesh),
        assembled_actor_class=need(spec['assembled_actor_class']),
        body_mesh_in_actor=need(spec['body_mesh_in_actor'], unreal.SkeletalMesh),
        body_material=need(spec['body_material'], unreal.MaterialInterface),
        coverage_parameter=spec.get('coverage_parameter', 'PNBootFootCoverage'),
        coverage_slot=spec.get('coverage_slot', 'Boots'),
        equipment_catalog=need(spec['catalog']),
        default_loadout={unreal.Name(k): unreal.Name(v) for k, v in spec.get('loadout', {}).items()},
        cloth_armor_slot=spec.get('cloth_armor_slot', 'Armor'),
        groom_physics=need(spec.get('groom_physics'), unreal.PhysicsAsset),
        idle=need(spec['idle'], unreal.AnimSequence),
        walk=need(spec['walk'], unreal.AnimSequence),
        run=need(spec['run'], unreal.AnimSequence),
        airborne_retargeter=need(spec.get('airborne_retargeter')),
        revision_clip_pattern=spec.get('revision_clip_pattern', ''),
        motion_matching_by_default=bool(spec.get('motion_matching_by_default', False)),
        motion_matching_upper_body_alpha=float(spec.get('motion_matching_upper_body_alpha', 1.0)),
        motion_matching_upper_body_mesh_space=bool(spec.get('motion_matching_upper_body_mesh_space', False)),
        motion_matching_upper_body_excluded_branches=[unreal.Name(n) for n in spec.get('motion_matching_upper_body_excluded_branches', [])],
        motion_matching_upper_body_run_weight=float(spec.get('motion_matching_upper_body_run_weight', 1.0)),
        arm_abduction_left_deg=float(spec.get('arm_abduction_left_deg', 0.0)),
        arm_abduction_right_deg=float(spec.get('arm_abduction_right_deg', 0.0)),
        arm_abduction_run_extra_deg=float(spec.get('arm_abduction_run_extra_deg', 0.0)),
        arm_twist_left_deg=float(spec.get('arm_twist_left_deg', 0.0)),
        arm_twist_right_deg=float(spec.get('arm_twist_right_deg', 0.0)),
        hand_tilt_left_deg=float(spec.get('hand_tilt_left_deg', 0.0)),
        hand_tilt_right_deg=float(spec.get('hand_tilt_right_deg', 0.0)),
        staff_carry=staff_carry(spec.get('staff_carry')),
        flight=flight(spec.get('flight')),
        hand_tilt_montage_left_deg=float(spec.get('hand_tilt_montage_left_deg', 0.0)),
        hand_tilt_montage_right_deg=float(spec.get('hand_tilt_montage_right_deg', 0.0)),
        arm_abduction_montage_left_deg=float(spec.get('arm_abduction_montage_left_deg', 0.0)),
        arm_abduction_montage_right_deg=float(spec.get('arm_abduction_montage_right_deg', 0.0)),
        motion_matching_analog_walk_input=float(spec.get('motion_matching_analog_walk_input', 0.0)),
        motion_matching_play_rate=unreal.Vector2D(*[float(v) for v in spec.get('motion_matching_play_rate', [0.0, 0.0])]),
        foot_lock_while_moving=bool(spec.get('foot_lock_while_moving', False)),
        foot_lock_max_speed=float(spec.get('foot_lock_max_speed', 250.0)),
        foot_lock_pin_ball=bool(spec.get('foot_lock_pin_ball', False)),
        foot_lock_max_drift_cm=float(spec.get('foot_lock_max_drift_cm', 12.0)),
    )
    # Face rig expression (MetaHuman CTRL_expressions_* curves). Shorthand: names without CTRL_ get CTRL_expressions_,
    # a trailing LR sets the L and R curve (same rule as the pn.Mage.Face review CVar).
    face = {}
    for name, value in (spec.get('face_expression_curves') or {}).items():
        full = name if name.startswith('CTRL_') else 'CTRL_expressions_' + name
        for curve in ([full[:-2] + 'L', full[:-2] + 'R'] if full.endswith('LR') else [full]):
            face[unreal.Name(curve)] = max(0.0, min(1.0, float(value)))
    values['face_expression_curves'] = face
    values['face_blink_interval_seconds'] = float(spec.get('face_blink_interval_seconds', 0.0))
    gestures = []
    for row in spec.get('face_gestures') or []:
        gesture = unreal.PNCharacterFaceGesture()
        gesture.set_editor_property('name', row['name'])
        curves = {}
        for name, value in (row.get('curves') or {}).items():
            full = name if name.startswith('CTRL_') else 'CTRL_expressions_' + name
            for curve in ([full[:-2] + 'L', full[:-2] + 'R'] if full.endswith('LR') else [full]):
                curves[unreal.Name(curve)] = max(0.0, min(1.0, float(value)))
        gesture.set_editor_property('curves', curves)
        for key, default in (('duration', 1.5), ('blend_in', 0.2), ('blend_out', 0.35), ('sound_delay', 0.0), ('sound_volume', 1.0)):
            gesture.set_editor_property(key, float(row.get(key, default)))
        gesture.set_editor_property('idle', bool(row.get('idle', True)))
        if row.get('sound'):
            gesture.set_editor_property('sound', need(row['sound']))
        gestures.append(gesture)
    values['face_gestures'] = gestures
    values['face_gesture_idle_interval'] = unreal.Vector2D(*[float(v) for v in spec.get('face_gesture_idle_interval', [0.0, 0.0])])
    values['forced_lod'] = int(spec.get('forced_lod', -1))
    if spec.get('motion_matching_source_class'):
        values['motion_matching_source_class'] = need(spec['motion_matching_source_class'])
    parts = []
    for row in spec.get('spinning_parts', []):
        part = unreal.PNCharacterSpinningPart()
        part.set_editor_property('mesh', need(row['mesh'], unreal.StaticMesh))
        part.set_editor_property('yaw_degrees_per_second', float(row.get('yaw_degrees_per_second', 0.0)))
        part.set_editor_property('spell_focus', bool(row.get('spell_focus', False)))
        parts.append(part)
    values['spinning_parts'] = parts
    garments = []
    for row in spec.get('cloth_garments') or []:
        garment = unreal.PNCharacterClothGarment()
        garment.set_editor_property('cloth', need(row['cloth']))
        if row.get('collision'):
            garment.set_editor_property('collision', need(row['collision'], unreal.PhysicsAsset))
        garment.set_editor_property('hidden_parts', [need(m, unreal.SkeletalMesh) for m in row.get('hidden_parts', [])])
        garment.set_editor_property('requires_opt_in', bool(row.get('requires_opt_in', False)))
        # Solver cost per garment (2026-12-19, PNMageClothPerfV001.md); missing keys keep the C++ defaults (cap 4, as built).
        for key, conv in (('max_solver_iterations', int), ('continuous_collision', bool)):
            if key in row:
                garment.set_editor_property(key, conv(row[key]))
        garments.append(garment)
    values['cloth_garments'] = garments
    grooms = []
    for row in spec.get('grooms', []):
        entry = unreal.PNCharacterGroomEntry()
        entry.set_editor_property('existing_component', row.get('existing_component', 'None'))
        entry.set_editor_property('new_component_name', row.get('new_component', 'None'))
        entry.set_editor_property('attach_to', row.get('attach_to', 'Face'))
        entry.set_editor_property('groom', need(row['groom']))
        entry.set_editor_property('binding', need(row['binding']))
        entry.set_editor_property('materials', [need(m, unreal.MaterialInterface) for m in row.get('materials', [])])
        entry.set_editor_property('enable_simulation', bool(row.get('simulate', False)))
        # Simulated grooms: local bone and inertia share (engine SimulationSetup); strand width share of the asset width.
        entry.set_editor_property('simulation_local_bone', row.get('simulation_local_bone', ''))
        entry.set_editor_property('simulation_linear_velocity_scale', float(row.get('simulation_linear_velocity_scale', 1.0)))
        entry.set_editor_property('simulation_angular_velocity_scale', float(row.get('simulation_angular_velocity_scale', 1.0)))
        entry.set_editor_property('hair_width_scale', float(row.get('hair_width_scale', 1.0)))
        entry.set_editor_property('hair_shadow_density', float(row.get('hair_shadow_density', 0.0)))
        entry.set_editor_property('hair_tip_scale', float(row.get('hair_tip_scale', 0.0)))
        entry.set_editor_property('forced_lod', int(row.get('forced_lod', -1)))
        # Wind on simulated grooms (cm/s; gusts as a share of the speed, period, heading swing).
        wind = row.get('wind', {})
        entry.set_editor_property('wind_velocity', unreal.Vector(*[float(v) for v in wind.get('velocity_cm_s', [0.0, 0.0, 0.0])]))
        entry.set_editor_property('wind_gust', float(wind.get('gust', 0.0)))
        entry.set_editor_property('wind_gust_period_seconds', float(wind.get('period_s', 3.0)))
        entry.set_editor_property('wind_gust_turn_deg', float(wind.get('turn_deg', 0.0)))
        grooms.append(entry)
    values['grooms'] = grooms
    motions = []
    for row in spec['motions']:
        entry = unreal.PNCharacterMotionEntry()
        entry.set_editor_property('motion', row['motion'])
        entry.set_editor_property('clip', need(row['clip'], unreal.AnimSequence))
        entry.set_editor_property('source_contact_seconds', float(row.get('source_contact_seconds', 0.0)))
        entry.set_editor_property('allow_revision_override', bool(row.get('allow_revision_override', False)))
        motions.append(entry)
    values['motions'] = motions
    return values


def describe(asset):
    """Flat, comparable view of the saved asset (paths and scalars)."""
    out = {}
    for key in ('character_id', 'coverage_parameter', 'coverage_slot', 'cloth_armor_slot', 'revision_clip_pattern',
                'source_recipe', 'source_recipe_sha256'):
        out[key] = str(asset.get_editor_property(key))
    for key in ('render_body', 'body_mesh_in_actor', 'body_material', 'equipment_catalog', 'groom_physics', 'idle', 'walk',
                'run', 'airborne_retargeter', 'assembled_actor_class'):
        out[key] = object_path(asset.get_editor_property(key))
    out['motion_matching'] = [str(asset.get_editor_property('motion_matching_source_class')), bool(asset.get_editor_property('motion_matching_by_default')),
                              round(asset.get_editor_property('motion_matching_upper_body_alpha'), 4),
                              bool(asset.get_editor_property('motion_matching_upper_body_mesh_space')),
                              [str(n) for n in asset.get_editor_property('motion_matching_upper_body_excluded_branches')],
                              round(asset.get_editor_property('motion_matching_upper_body_run_weight'), 4),
                              round(asset.get_editor_property('arm_abduction_left_deg'), 4), round(asset.get_editor_property('arm_abduction_right_deg'), 4),
                              round(asset.get_editor_property('arm_abduction_run_extra_deg'), 4),
                              round(asset.get_editor_property('arm_twist_left_deg'), 4), round(asset.get_editor_property('arm_twist_right_deg'), 4),
                              round(asset.get_editor_property('hand_tilt_left_deg'), 4), round(asset.get_editor_property('hand_tilt_right_deg'), 4),
                              round(asset.get_editor_property('hand_tilt_montage_left_deg'), 4), round(asset.get_editor_property('hand_tilt_montage_right_deg'), 4),
                              round(asset.get_editor_property('arm_abduction_montage_left_deg'), 4),
                              round(asset.get_editor_property('arm_abduction_montage_right_deg'), 4),
                              round(asset.get_editor_property('motion_matching_analog_walk_input'), 4),
                              [round(asset.get_editor_property('motion_matching_play_rate').x, 4), round(asset.get_editor_property('motion_matching_play_rate').y, 4)],
                              bool(asset.get_editor_property('foot_lock_while_moving')), round(asset.get_editor_property('foot_lock_max_speed'), 3),
                              bool(asset.get_editor_property('foot_lock_pin_ball')), round(asset.get_editor_property('foot_lock_max_drift_cm'), 3)]
    out['default_loadout'] = {str(k): str(v) for k, v in asset.get_editor_property('default_loadout').items()}
    out['face_gestures'] = [[str(g.get_editor_property('name')), round(g.get_editor_property('duration'), 3), bool(g.get_editor_property('idle')),
                             object_path(g.get_editor_property('sound')), len(g.get_editor_property('curves'))] for g in asset.get_editor_property('face_gestures')]
    out['forced_lod'] = int(asset.get_editor_property('forced_lod'))
    out['face'] = [round(asset.get_editor_property('face_blink_interval_seconds'), 3),
                   {str(k): round(v, 4) for k, v in sorted(asset.get_editor_property('face_expression_curves').items(), key=lambda kv: str(kv[0]))}]
    out['spinning_parts'] = [[object_path(p.get_editor_property('mesh')), round(p.get_editor_property('yaw_degrees_per_second'), 4),
                              bool(p.get_editor_property('spell_focus'))] for p in asset.get_editor_property('spinning_parts')]
    out['cloth_garments'] = [[object_path(g.get_editor_property('cloth')), object_path(g.get_editor_property('collision')),
                              [object_path(m) for m in g.get_editor_property('hidden_parts')], bool(g.get_editor_property('requires_opt_in')),
                              int(g.get_editor_property('max_solver_iterations')), bool(g.get_editor_property('continuous_collision'))]
                             for g in asset.get_editor_property('cloth_garments')]
    out['grooms'] = [[str(g.get_editor_property('existing_component')), str(g.get_editor_property('new_component_name')),
                      str(g.get_editor_property('attach_to')), object_path(g.get_editor_property('groom')),
                      object_path(g.get_editor_property('binding')), [object_path(m) for m in g.get_editor_property('materials')],
                      bool(g.get_editor_property('enable_simulation')), str(g.get_editor_property('simulation_local_bone')),
                      round(g.get_editor_property('simulation_linear_velocity_scale'), 4), round(g.get_editor_property('simulation_angular_velocity_scale'), 4),
                      round(g.get_editor_property('hair_width_scale'), 4), round(g.get_editor_property('hair_shadow_density'), 4), round(g.get_editor_property('hair_tip_scale'), 4),
                      int(g.get_editor_property('forced_lod')),
                      [round(v, 3) for v in (g.get_editor_property('wind_velocity').x, g.get_editor_property('wind_velocity').y, g.get_editor_property('wind_velocity').z)],
                      round(g.get_editor_property('wind_gust'), 4), round(g.get_editor_property('wind_gust_period_seconds'), 4),
                      round(g.get_editor_property('wind_gust_turn_deg'), 4)] for g in asset.get_editor_property('grooms')]
    out['motions'] = [[str(m.get_editor_property('motion')), object_path(m.get_editor_property('clip')),
                       round(m.get_editor_property('source_contact_seconds'), 6), bool(m.get_editor_property('allow_revision_override'))]
                      for m in asset.get_editor_property('motions')]
    return out


def expected(spec, values):
    """What describe() must return for this JSON."""
    loaded = {k: object_path(v) if hasattr(v, 'get_path_name') else v for k, v in values.items()}
    return dict(
        character_id=spec['character'], coverage_parameter=values['coverage_parameter'], coverage_slot=values['coverage_slot'],
        cloth_armor_slot=values['cloth_armor_slot'], revision_clip_pattern=values['revision_clip_pattern'],
        render_body=loaded['render_body'], body_mesh_in_actor=loaded['body_mesh_in_actor'], body_material=loaded['body_material'],
        equipment_catalog=loaded['equipment_catalog'], groom_physics=loaded['groom_physics'], idle=loaded['idle'],
        walk=loaded['walk'], run=loaded['run'], airborne_retargeter=loaded['airborne_retargeter'],
        assembled_actor_class=loaded['assembled_actor_class'], default_loadout=spec.get('loadout', {}),
        motions=[[r['motion'], object_path(need(r['clip'])), round(float(r.get('source_contact_seconds', 0.0)), 6),
                  bool(r.get('allow_revision_override', False))] for r in spec['motions']])


def staff_carry(spec):
    """Profile StaffCarry struct from the JSON block (missing keys keep the C++ defaults)."""
    carry = unreal.PNCharacterStaffCarry()
    if not spec:
        return carry
    v3 = lambda v: unreal.Vector(*[float(x) for x in v])
    keys = dict(enabled=('enabled', bool), hand_forward_cm=('hand_forward_cm', v3), hand_side_cm=('hand_side_cm', float),
                bottom_clearance_cm=('bottom_clearance_cm', v3), tilt_forward_deg=('tilt_forward_deg', v3),
                tilt_out_deg=('tilt_out_deg', v3), keep_animated=('keep_animated', float), swing_stiffness=('swing_stiffness', float),
                swing_damping=('swing_damping', float), swing_accel_gain=('swing_accel_gain', float), swing_max_deg=('swing_max_deg', float),
                shaft_mesh=('shaft_mesh', str), top_mesh=('top_mesh', str))
    for prop, (key, conv) in keys.items():
        if key in spec:
            carry.set_editor_property(prop, conv(spec[key]))
    if 'hand_height_range_cm' in spec:
        carry.set_editor_property('hand_height_range_cm', unreal.Vector2D(*[float(x) for x in spec['hand_height_range_cm']]))
    return carry


def flight(spec):
    """Profile Flight struct from the JSON "flight" block (2026-11-27: wings + flight presentation; missing keys keep the
    C++ defaults). Clips: wing_clips {folded, hover, forward, glide, unfold, fold}, body_clips {hover, forward}."""
    block = unreal.PNCharacterFlight()
    if not spec:
        return block
    v3 = lambda v: unreal.Vector(*[float(x) for x in v])
    block.set_editor_property('enabled', bool(spec.get('enabled', False)))
    if 'wing_mesh' in spec:
        block.set_editor_property('wing_mesh', need(spec['wing_mesh'], unreal.SkeletalMesh))
    for key, prop in (('folded', 'wing_folded'), ('hover', 'wing_hover'), ('forward', 'wing_forward'), ('glide', 'wing_glide'),
                      ('unfold', 'wing_unfold'), ('fold', 'wing_fold')):
        if key in spec.get('wing_clips', {}):
            block.set_editor_property(prop, need(spec['wing_clips'][key], unreal.AnimSequence))
    for key, prop in (('hover', 'body_fly_hover'), ('forward', 'body_fly_forward')):
        if key in spec.get('body_clips', {}):
            block.set_editor_property(prop, need(spec['body_clips'][key], unreal.AnimSequence))
    if 'reference_body' in spec:
        block.set_editor_property('wing_reference_body', need(spec['reference_body'], unreal.SkeletalMesh))
    if 'attach_bone' in spec:
        block.set_editor_property('attach_bone', spec['attach_bone'])
    if 'wing_offset_cm' in spec:
        block.set_editor_property('wing_offset_cm', v3(spec['wing_offset_cm']))
    if 'flash_location_cm' in spec:
        block.set_editor_property('flash_location', v3(spec['flash_location_cm']))
    if 'flash_color' in spec:
        block.set_editor_property('flash_color', unreal.LinearColor(*[float(x) for x in spec['flash_color']], 1.0))
    for key, prop in (('flash_lumens', 'flash_lumens'), ('dissolve_seconds', 'dissolve_seconds'), ('hair_air', 'hair_air'),
                      ('glow_gain', 'glow_gain'),
                      ('hair_air_vertical', 'hair_air_vertical'), ('flash_night_scale', 'flash_night_scale'),
                      ('glow_night_scale', 'glow_night_scale')):
        if key in spec:
            block.set_editor_property(prop, float(spec[key]))
    for key, prop in (('wind', 'cloth_wind'), ('gravity', 'cloth_gravity'), ('damping', 'cloth_damping')):
        if key in spec.get('cloth_air', {}):
            block.set_editor_property(prop, float(spec['cloth_air'][key]))
    return block


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--profile', required=True)
    parser.add_argument('--asset', default='')
    parser.add_argument('--dry', action='store_true')
    args = parser.parse_args()
    spec_path = Path(args.profile) if Path(args.profile).is_absolute() else ROOT / args.profile
    spec = json.loads(spec_path.read_text(encoding='utf-8'))
    spec_sha = hashlib.sha256(spec_path.read_bytes()).hexdigest()
    package = args.asset or spec['profile_asset']
    folder, name = package.rsplit('/', 1)
    values = build_values(spec)                      # raises before any write when a path does not load
    receipt = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), profile=str(spec_path.relative_to(ROOT) if spec_path.is_relative_to(ROOT) else spec_path).replace('\\', '/'),
                   profile_sha256=spec_sha, asset=package, dry=args.dry)
    if args.dry:
        receipt['loaded'] = {k: (object_path(v) if hasattr(v, 'get_path_name') else str(v)) for k, v in values.items()
                             if not isinstance(v, list)}
    else:
        asset = unreal.load_asset(package + '.' + name) if unreal.EditorAssetLibrary.does_asset_exist(package) else None
        receipt['created'] = asset is None
        if asset is None:
            factory = unreal.DataAssetFactory()
            factory.set_editor_property('data_asset_class', unreal.PNCharacterVisualProfile)
            asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.PNCharacterVisualProfile, factory)
        if asset is None:
            raise RuntimeError('could not create ' + package)
        asset.modify()
        for key, value in values.items():
            asset.set_editor_property(key, value)
        asset.set_editor_property('source_recipe', receipt['profile'])
        asset.set_editor_property('source_recipe_sha256', spec_sha)
        if not unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False):
            raise RuntimeError('save failed for ' + package)
        reread = unreal.load_asset(package + '.' + name)
        got = describe(reread)
        want = expected(spec, values)
        receipt['mismatches'] = {k: dict(want=v, got=got.get(k)) for k, v in want.items() if got.get(k) != v}
        receipt['validate'] = reread.validate()
        receipt['saved'] = got
        receipt['uasset_sha256'] = hashlib.sha256((ROOT / 'Content' / (package[len('/Game/'):] + '.uasset')).read_bytes()).hexdigest()
        receipt['ok'] = not receipt['mismatches'] and receipt['validate'] == ''
    out = ROOT / 'Saved' / 'PNCharacterProfiles' / spec['character']
    out.mkdir(parents=True, exist_ok=True)
    path = out / (time.strftime('%Y%m%d-%H%M%S') + ('-dry' if args.dry else '') + '.json')
    path.write_text(json.dumps(receipt, indent=1, ensure_ascii=False), encoding='utf-8')
    log('profile %s -> %s ok=%s receipt %s' % (spec['character'], package, receipt.get('ok', 'dry'), path))


if __name__ == '__main__':
    main()
