"""MON_002 wolf: skeletal mesh, textures, materials, four LODs and all clips -> /Game/Characters/Monsters/PNWolf, checked against the poses Blender wrote.
Run without a window: Docs/Tools/PNMageAAA/PNRunUnrealPythonV001.ps1 -Script <this> [-ScriptArgs '--only','clips']   (no editor of this checkout may be open)
Source: ContentSource/Characters/MON_002_FieldMonsters/Wolf3DV001/{FBXV001, GameV001/Textures}. Receipt: Saved/PNFieldMonsters/PNWolf_Import.json"""
import json, struct, sys, time, traceback, unreal, zlib
from pathlib import Path
T0 = time.time(); ROOT = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())); SRC = ROOT / 'ContentSource/Characters/MON_002_FieldMonsters/Wolf3DV001'; FBX = SRC / 'FBXV001'
OUT = ROOT / 'Saved/PNFieldMonsters'; OUT.mkdir(parents=True, exist_ok=True); DEST = '/Game/Characters/Monsters/PNWolf'; ANIM, TEX, MAT = DEST + '/Animations', DEST + '/Textures', DEST + '/Materials'
only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else ['mesh', 'lods', 'materials', 'clips']; doc = json.loads((FBX / 'PNWolf_Export.json').read_text()); rec = {'status': 'running', 'only': only, 'steps': []}
tools = unreal.AssetToolsHelpers.get_asset_tools(); EAL, MEL, AL, APX = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AnimationLibrary, unreal.AnimPoseExtensions
def step(name, **kw):
    rec['steps'].append(dict(step=name, at=round(time.time() - T0, 1), **kw)); (OUT / 'PNWolf_Import.json').write_text(json.dumps(rec, indent=1, default=str)); unreal.log('[PNWOLF] ' + name + ' ' + json.dumps(kw, default=str)[:700])
def save(a):
    if not EAL.save_loaded_asset(a, only_if_is_dirty=False): raise RuntimeError('save failed ' + a.get_path_name())
def fbx(file, dest, name, mesh, skeleton=None, fps=30):
    o = unreal.FbxImportUI()
    for k, v in {'automated_import_should_detect_type': False, 'mesh_type_to_import': unreal.FBXImportType.FBXIT_SKELETAL_MESH if mesh else unreal.FBXImportType.FBXIT_ANIMATION, 'import_as_skeletal': True, 'import_mesh': mesh,
                 'import_animations': not mesh, 'import_materials': False, 'import_textures': False, 'create_physics_asset': mesh, 'override_full_name': True}.items(): o.set_editor_property(k, v)
    if skeleton: o.set_editor_property('skeleton', skeleton)
    d = o.get_editor_property('skeletal_mesh_import_data' if mesh else 'anim_sequence_import_data'); d.set_editor_property('convert_scene', True); d.set_editor_property('convert_scene_unit', True)
    d.set_editor_property('import_uniform_scale', .01 if mesh else 1.)            # the mesh path puts x100 on the root bone of a centimetre file; .01 takes it back (MON_001)
    if mesh: d.set_editor_property('import_morph_targets', True); d.set_editor_property('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
    else: d.set_editor_property('use_default_sample_rate', False); d.set_editor_property('custom_sample_rate', fps); d.set_editor_property('animation_length', unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    t = unreal.AssetImportTask(); t.filename = str(file); t.destination_path = dest; t.destination_name = name; t.automated = True; t.replace_existing = True; t.replace_existing_settings = True; t.save = False; t.options = o
    tools.import_asset_tasks([t]); a = unreal.load_asset(dest + '/' + name)
    if not a: raise RuntimeError('import gave nothing for ' + name)
    return a
def apart(pose, want):
    """largest distance, cm, between the joints of an Unreal pose and the wanted ones, and the bone"""
    w = (0., '')
    for n, p in want.items():
        q = APX.get_bone_pose(pose, n, unreal.AnimPoseSpaces.WORLD).translation; e = ((q.x - p[0]) ** 2 + (q.y - p[1]) ** 2 + (q.z - p[2]) ** 2) ** .5
        if e > w[0]: w = (e, n)
    return w
unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
if unreal.SystemLibrary.get_console_variable_int_value('Interchange.FeatureFlags.Import.FBX') != 0: raise RuntimeError('the native FBX import is not selected')

def do_mesh():
    mesh = fbx(FBX / 'PNSK_Wolf.fbx', DEST, 'PNSK_Wolf', True); sk = mesh.get_editor_property('skeleton'); b = mesh.get_imported_bounds(); lo, hi = b.origin - b.box_extent, b.origin + b.box_extent; pose = APX.get_reference_pose(sk)
    s = APX.get_bone_pose(pose, 'root', unreal.AnimPoseSpaces.WORLD).scale3d; e = apart(pose, doc['rest'])
    step('mesh', skeleton=sk.get_path_name(), low=[lo.x, lo.y, lo.z], high=[hi.x, hi.y, hi.z], root_scale=[s.x, s.y, s.z], rest_error_cm=e, slots=[str(m.get_editor_property('material_slot_name')) for m in mesh.get_editor_property('materials')], morphs=[str(x) for x in mesh.get_all_morph_target_names()])
    if max(abs(v - 1) for v in (s.x, s.y, s.z)) > .001: raise RuntimeError('root scale is not 1')
    if e[0] > .05: raise RuntimeError('the skeleton is not where Blender put it: %s' % (e,))
    if hi.x < 5 or abs(hi.z - 89.94) > .5: raise RuntimeError('wrong size or front')
    save(mesh); save(sk); pa = mesh.get_editor_property('physics_asset'); pa and save(pa)

def do_lods():
    """four levels by the engine's own reduction: half, a fifth, a sixteenth of the triangles; the screen size says how tall the wolf is in the picture when a level starts"""
    mesh = unreal.load_asset(DEST + '/PNSK_Wolf'); path = DEST + '/PNLOD_Wolf'; f = unreal.DataAssetFactory(); f.set_editor_property('data_asset_class', unreal.SkeletalMeshLODSettings); st = unreal.load_asset(path) if EAL.does_asset_exist(path) else tools.create_asset('PNLOD_Wolf', DEST, unreal.SkeletalMeshLODSettings, f); rows = []
    for size, share in ((1., 1.), (.45, .5), (.2, .2), (.08, .0625)):
        g = unreal.SkeletalMeshLODGroupSettings(); q = unreal.PerPlatformFloat(); q.set_editor_property('default', size); g.set_editor_property('screen_size', q); g.set_editor_property('lod_hysteresis', .02); r = unreal.SkeletalMeshOptimizationSettings()
        for k, v in {'termination_criterion': unreal.SkeletalMeshTerminationCriterion.SMTC_NUM_OF_TRIANGLES, 'num_of_triangles_percentage': share, 'base_lod': 0, 'max_bones_per_vertex': 4, 'skinning_importance': unreal.SkeletalMeshOptimizationImportance.SMOI_HIGH, 'enforce_bone_boundaries': True, 'merge_coincident_vert_bones': True, 'recalc_normals': False}.items(): r.set_editor_property(k, v)
        g.set_editor_property('reduction_settings', r); rows.append(g)
    st.set_editor_property('lod_groups', rows); save(st); mesh.set_editor_property('lod_settings', st); sme = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem) or unreal.SkeletalMeshEditorSubsystem(); sme.regenerate_lod(mesh, 1, True, False); one = sme.get_lod_count(mesh); sme.regenerate_lod(mesh, 4, False, False); mesh.set_editor_property('lod_settings', st); ok = sme.regenerate_lod(mesh, 4, False, False); n = sme.get_lod_count(mesh)      # existing levels keep their old settings, and new ones first take a plain halving: remove, make, make again with ours (PNBellWardenLODs)
    step('lods', ok=ok, after_removal=one, count=n, vertices=[sme.get_num_verts(mesh, i) for i in range(n)]); save(mesh)

def wire(join, *q):      # a wrong pin name is no error in the engine, only False
    if not join(*q): raise RuntimeError('not connected: ' + ' '.join(str(x) for x in q))
def white(f):      # until PNWolfFurGameV001.py has made the shade of the fur on the skin: a white picture, no shade
    c = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d)); f.write_bytes(b'\x89PNG\r\n\x1a\n' + c(b'IHDR', struct.pack('>IIBBBBB', 256, 256, 8, 0, 0, 0, 0)) + c(b'IDAT', zlib.compress((b'\0' + b'\xff' * 256) * 256)) + c(b'IEND', b''))

def do_materials():
    tex = {}
    for f in [SRC / f'GameV001/Textures/T_PNWolf_{q}_FurShade.png' for q in ('Body', 'Head')]: f.exists() or white(f)
    for f in sorted((SRC / 'GameV001/Textures').glob('T_PNWolf_*.png')):
        name = f.stem.replace('T_PNWolf', 'PNT_Wolf')
        if 'materials' not in only and 'FurShade' not in name: tex[name[9:]] = unreal.load_asset(TEX + '/' + name); continue      # --only skin: the materials and the two small pictures of the fur's shade
        t = unreal.AssetImportTask(); t.filename = str(f); t.destination_path = TEX; t.destination_name = name; t.automated = True; t.replace_existing = True; t.save = False; tools.import_asset_tasks([t]); a = unreal.load_asset(TEX + '/' + name); k = name.rsplit('_', 1)[1]
        cs, srgb, grp = {'N': ('TC_NORMALMAP', False, 'TEXTUREGROUP_CHARACTER_NORMAL_MAP'), 'ORM': ('TC_MASKS', False, 'TEXTUREGROUP_CHARACTER_SPECULAR'), 'R': ('TC_MASKS', False, 'TEXTUREGROUP_CHARACTER_SPECULAR'), 'FurShade': ('TC_MASKS', False, 'TEXTUREGROUP_CHARACTER_SPECULAR')}.get(k, ('TC_BC7', True, 'TEXTUREGROUP_CHARACTER'))
        a.set_editor_property('virtual_texture_streaming', False); a.set_editor_property('compression_settings', getattr(unreal.TextureCompressionSettings, cs)); a.set_editor_property('srgb', srgb); a.set_editor_property('lod_group', getattr(unreal.TextureGroup, grp)); save(a); tex[name[9:]] = a
    step('textures', names=sorted(tex), virtual=[k for k, a in tex.items() if a.get_editor_property('virtual_texture_streaming')])      # this project turns large imports into virtual textures; characters do not use them
    P = unreal.MaterialProperty; ST = unreal.MaterialSamplerType
    def master(name, build):
        if EAL.does_asset_exist(MAT + '/' + name): m = unreal.load_asset(MAT + '/' + name); MEL.delete_all_material_expressions(m)
        else: m = tools.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())
        for k in ('used_with_skeletal_mesh', 'used_with_morph_targets'): m.set_editor_property(k, True)
        def T(p, x, y, st, d): e = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, x, y); e.set_editor_property('parameter_name', p); e.set_editor_property('texture', d); e.set_editor_property('sampler_type', st); return e
        def S(p, x, y, v): e = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y); e.set_editor_property('parameter_name', p); e.set_editor_property('default_value', v); return e
        def V(p, x, y, v): e = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, x, y); e.set_editor_property('parameter_name', p); e.set_editor_property('default_value', unreal.LinearColor(*v)); return e
        def X(a, ap, b, bp, x, y): e = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, x, y); wire(MEL.connect_material_expressions, a, ap, e, 'A'); wire(MEL.connect_material_expressions, b, bp, e, 'B'); return e
        build(m, T, S, V, X); MEL.layout_material_expressions(m); m.set_editor_property('two_sided', True); m.set_editor_property('two_sided', False)    # a run without a renderer cannot recompile: the property change refreshes the parameters, shaders are made when the game first needs them
        got = [str(x) for x in list(MEL.get_texture_parameter_names(m)) + list(MEL.get_scalar_parameter_names(m)) + list(MEL.get_vector_parameter_names(m))]; step('master ' + name, parameters=got)
        if len(got) < 5: raise RuntimeError('parameters missing in ' + name)
        save(m); return m
    def skin(m, T, S, V, X):
        bc = T('BaseColor', -900, -300, ST.SAMPLERTYPE_COLOR, tex['Body_BC']); orm = T('ORM', -900, 0, ST.SAMPLERTYPE_MASKS, tex['Body_ORM']); nm = T('Normal', -900, 300, ST.SAMPLERTYPE_NORMAL, tex['Body_N'])
        sh = T('FurShade', -900, 500, ST.SAMPLERTYPE_MASKS, tex['Body_FurShade']); mx = MEL.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -500, 500); mx.set_editor_property('const_a', 1.); wire(MEL.connect_material_expressions, sh, 'R', mx, 'B'); wire(MEL.connect_material_expressions, S('FurShadeAmount', -900, 700, 1.), '', mx, 'Alpha')      # the shadow of the fur on the skin, made beforehand: the fur of the game takes no part in the engine's hair shadows. 0 = no fur
        wire(MEL.connect_material_property, X(X(bc, 'RGB', V('Tint', -900, -500, (1, 1, 1, 1)), '', -500, -300), '', mx, '', -300, -300), '', P.MP_BASE_COLOR); wire(MEL.connect_material_property, X(orm, 'G', S('RoughnessScale', -900, 150, 1.), '', -500, 0), '', P.MP_ROUGHNESS)
        wire(MEL.connect_material_property, orm, 'R', P.MP_AMBIENT_OCCLUSION); wire(MEL.connect_material_property, nm, 'RGB', P.MP_NORMAL); wire(MEL.connect_material_property, S('Specular', -500, 150, .35), '', P.MP_SPECULAR)
    def wet(m, T, S, V, X):
        bc = T('BaseColor', -900, -300, ST.SAMPLERTYPE_COLOR, tex['Detail_BC']); r = T('Roughness', -900, 0, ST.SAMPLERTYPE_MASKS, tex['Detail_R']); mx = MEL.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -500, 0)
        wire(MEL.connect_material_expressions, r, 'R', mx, 'A'); wire(MEL.connect_material_expressions, S('FixedRoughness', -900, 150, .06), '', mx, 'B'); wire(MEL.connect_material_expressions, S('UseFixedRoughness', -900, 250, 0.), '', mx, 'Alpha')
        wire(MEL.connect_material_property, X(bc, 'RGB', V('Tint', -900, -500, (1, 1, 1, 1)), '', -500, -300), '', P.MP_BASE_COLOR); wire(MEL.connect_material_property, mx, '', P.MP_ROUGHNESS); wire(MEL.connect_material_property, S('Specular', -500, 150, .5), '', P.MP_SPECULAR)
    ms, mw = master('PNM_WolfSkin', skin), master('PNM_WolfWet', wet); mi = {}
    for name, parent, tx, sc in (('Body', ms, {'BaseColor': 'Body_BC', 'ORM': 'Body_ORM', 'Normal': 'Body_N', 'FurShade': 'Body_FurShade'}, {}), ('Head', ms, {'BaseColor': 'Head_BC', 'ORM': 'Head_ORM', 'Normal': 'Head_N', 'FurShade': 'Head_FurShade'}, {}), ('HeadBoss', ms, {'BaseColor': 'HeadBoss_BC', 'ORM': 'Head_ORM', 'Normal': 'Head_N', 'FurShade': 'Head_FurShade'}, {}), ('Mouth', mw, {'BaseColor': 'Detail_BC', 'Roughness': 'Detail_R'}, {}), ('Eye', mw, {'BaseColor': 'Eye_BC'}, {'UseFixedRoughness': 1.})):
        if name == 'HeadBoss' and 'HeadBoss_BC' not in tex: continue      # only the wolf has a pack leader (PNWolfBossV001.py)
        p = MAT + '/PNMI_Wolf_' + name; i = unreal.load_asset(p) if EAL.does_asset_exist(p) else tools.create_asset('PNMI_Wolf_' + name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(i, parent)
        for k, v in tx.items(): MEL.set_material_instance_texture_parameter_value(i, k, tex[v])
        for k, v in sc.items(): MEL.set_material_instance_scalar_parameter_value(i, k, v)
        MEL.update_material_instance(i); save(i); mi[name] = i
    mesh = unreal.load_asset(DEST + '/PNSK_Wolf'); mats = mesh.get_editor_property('materials'); got = []
    for k in range(len(mats)):                                                   # structs come out as copies: write each one back by its number
        s = mats[k]; slot = str(s.get_editor_property('material_slot_name')); s.set_editor_property('material_interface', mi[{'PNWolf_BodySkin': 'Body', 'PNWolf_HeadSkin': 'Head', 'PNWolf_Detail': 'Mouth', 'PNWolf_Eye': 'Eye'}[slot]]); mats[k] = s; got.append(slot)
    mesh.set_editor_property('materials', mats); save(mesh); step('materials', slots=got, empty=[str(s.get_editor_property('material_slot_name')) for s in mesh.get_editor_property('materials') if not s.get_editor_property('material_interface')])

def do_clips():
    sk = unreal.load_asset(DEST + '/PNSK_Wolf').get_editor_property('skeleton'); ty = unreal.AnimDataEvalType; rows = {}
    for c, r in doc['clips'].items():
        a = fbx(FBX / f'PNAS_Wolf_{c}.fbx', ANIM, 'PNAS_Wolf_' + c, False, sk, r['fps']); a.set_editor_property('enable_root_motion', False); L = float(a.get_editor_property('sequence_length'))
        if a.get_editor_property('skeleton') != sk or abs(L - r['seconds']) > .001: raise RuntimeError('%s: length %.4f, wanted %.4f' % (c, L, r['seconds']))
        a.set_editor_property('additive_anim_type', unreal.AdditiveAnimationType.AAT_LOCAL_SPACE_BASE if r['additive'] else unreal.AdditiveAnimationType.AAT_NONE)
        if r['additive']: a.set_editor_property('ref_pose_type', unreal.AdditiveBasePoseType.ABPT_LOCAL_ANIM_FRAME); a.set_editor_property('ref_frame_index', 0)
        for e in ('PNBlink_L', 'PNBlink_R') if 'blink' in r else ():
            if AL.does_curve_exist(a, e, unreal.RawCurveTrackTypes.RCT_FLOAT): AL.remove_curve(a, e)
            AL.add_curve(a, e, unreal.RawCurveTrackTypes.RCT_FLOAT, False); AL.add_float_curve_keys(a, e, [k / r['fps'] for k in range(len(r['blink']))], r['blink'])
        save(a); row = {}
        for tag, t in (('source', ty.SOURCE), ('compressed', ty.COMPRESSED)):
            o = unreal.AnimPoseEvaluationOptions(); o.set_editor_property('evaluation_type', t); o.set_editor_property('optional_skeletal_mesh', unreal.load_asset(DEST + '/PNSK_Wolf')); w = (0., '')
            if r['additive']: o.set_editor_property('retrieve_additive_as_full_pose', True)
            for k, p in r['check'].items(): e = apart(APX.get_anim_pose_at_time(a, min(int(k) / r['fps'], L), o), dict(zip(doc['names'], p))); w = max(w, (round(e[0], 4), e[1] + '@' + k))
            row[tag] = w
        rows[c] = dict(seconds=round(L, 4), **row)
    step('clips', count=len(rows), worst_source=max(v['source'] for v in rows.values()), worst_compressed=max(v['compressed'] for v in rows.values()), rows=rows)
try:
    if 'mesh' in only: do_mesh()
    if 'lods' in only: do_lods()
    if 'materials' in only or 'skin' in only: do_materials()
    if 'clips' in only: do_clips()
    rec['status'] = 'done'; step('end')
except Exception as e:
    rec['status'] = 'failed'; step('failed', error=repr(e), trace=traceback.format_exc()); unreal.log_error('[PNWOLF] FAILED ' + repr(e)); raise
