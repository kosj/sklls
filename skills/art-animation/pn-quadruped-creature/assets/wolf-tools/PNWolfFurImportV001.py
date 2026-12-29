# Brings the wolf's fur (PNWolf_Fur.usda from PNWolfFurV001.py) in as an engine Groom with its material and its binding to the wolf mesh. Headless:
#   UnrealEditor-Cmd ProjectN.uproject -run=pythonscript -script="<this> <PNWolf_Fur.usda> [name]" -EnablePlugins=USDImporter -unattended -nop4 -nosplash
# The USD importer is only switched on for this run: it reads a colour for every point of a strand, which Blender's Alembic export cannot write.
# Receipt: Saved/PNFieldMonsters/PNWolf_FurImport.json
import unreal, sys, os, json, time, traceback
USD = os.path.abspath(sys.argv[1]).replace('\\', '/'); NAME = sys.argv[2] if len(sys.argv) > 2 else 'PNGA_WolfFur'; W = '/Game/Characters/Monsters/PNWolf'; DST = W + '/Fur'; T0 = time.time()
OUT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'PNFieldMonsters/PNWolf_FurImport.json'; REC = dict(status='started', usd=USD, steps=[])
E, TL, ME = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary
def step(n, **k): REC['steps'].append(dict(step=n, at=round(time.time() - T0, 1), **k)); json.dump(REC, open(OUT, 'w'), indent=1, default=str)
def setp(o, **k): [o.set_editor_property(n, v) for n, v in k.items()]
def material():
    p = DST + '/PNM_WolfFur'
    m = unreal.load_asset(p) if E.does_asset_exist(p) else TL.create_asset('PNM_WolfFur', DST, unreal.Material, unreal.MaterialFactoryNew()); ME.delete_all_material_expressions(m); setp(m, shading_model=unreal.MaterialShadingModel.MSM_HAIR, used_with_hair_strands=True, two_sided=True)
    h = ME.create_material_expression(m, unreal.MaterialExpressionHairAttributes, -900, 0)
    def par(n, v, y): q = ME.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -900, y); setp(q, parameter_name=n, default_value=v); return q
    tint = ME.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -900, 300); setp(tint, parameter_name='Tint', default_value=unreal.LinearColor(1, 1, 1, 1)); mul = ME.create_material_expression(m, unreal.MaterialExpressionMultiply, -500, 0)
    # the engine stores the square root of the colour (GroomBuilder.cpp:368) and hands it to the material as it is (UnpackHairColor): multiplied by itself it is the colour of the file again
    sq = ME.create_material_expression(m, unreal.MaterialExpressionMultiply, -780, 0); pw = ME.create_material_expression(m, unreal.MaterialExpressionPower, -680, 0); MP = unreal.MaterialProperty      # Lift below 1 brightens the dark hair more than the pale
    ok = [ME.connect_material_expressions(h, 'BaseColor', sq, 'A'), ME.connect_material_expressions(h, 'BaseColor', sq, 'B'), ME.connect_material_expressions(sq, '', pw, 'Base'), ME.connect_material_expressions(par('Lift', 1., 180), '', pw, 'Exp'), ME.connect_material_expressions(pw, '', mul, 'A'), ME.connect_material_expressions(tint, '', mul, 'B'), ME.connect_material_property(mul, '', MP.MP_BASE_COLOR)]
    for n, v, y, q in (('Roughness', .48, 480, MP.MP_ROUGHNESS), ('Specular', .35, 580, MP.MP_SPECULAR), ('Scatter', .35, 680, MP.MP_METALLIC)): ok.append(ME.connect_material_property(par(n, v, y), '', q))      # a hair material reads "metallic" as the scatter
    ok.append(ME.connect_material_property(h, 'Tangent', MP.MP_NORMAL)); step('material', connected=ok); assert all(ok), 'a connection was refused'; E.save_loaded_asset(m, False); return m
def side(a):      # the wolf is not symmetric: the hairs in the engine must lie in the same box as in the file, or the fur is mirrored
    import struct; p = OUT.replace('.json', '.strands'); n = unreal.PNGroomEditLibrary.export_strands(a, p); d = open(p, 'rb').read(); os.remove(p); at = 4; lo, hi = [1e9] * 3, [-1e9] * 3
    for _ in range(n):
        g, kind, c = struct.unpack_from('<3i', d, at); q = struct.unpack_from('<%df' % (3 * c), d, at + 12); at += 12 + 12 * c
        if kind == 0: lo = [min(lo[i], min(q[i::3])) for i in range(3)]; hi = [max(hi[i], max(q[i::3])) for i in range(3)]
    want = json.load(open(USD.replace('.usda', '.json')))['box']; ok = all(abs(p - q) < .1 for p, q in zip(lo + hi, want[0] + want[1])); step('side', engine=[lo, hi], file=want, same=ok); assert ok, 'the fur does not lie where the file says'
def clear(*paths):      # a deleted asset keeps its name until the editor closes, so the old files go before anything has loaded them
    root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()); files = [root + p.replace('/Game/', '') + '.uasset' for p in paths]; files = [f for f in files if os.path.exists(f)]; [os.remove(f) for f in files]
    unreal.AssetRegistryHelpers.get_asset_registry().scan_modified_asset_files(files); step('old files', removed=files, still=[p for p in paths if E.does_asset_exist(p)])
def main():
    clear(f'{DST}/{NAME}_Binding', f'{DST}/{NAME}'); mat = material(); tmp = DST + '/PNImport'; dst = f'{DST}/{NAME}'
    o = unreal.UsdStageImportOptions(); setp(o, import_actors=False, import_geometry=True, import_skeletal_animations=False, import_level_sequences=False, import_materials=False, import_groom_assets=True, prim_path_folder_structure=False)
    t = unreal.AssetImportTask(); setp(t, filename=USD, destination_path=tmp, automated=True, replace_existing=True, save=False, options=o, factory=unreal.UsdStageAssetImportFactory()); TL.import_asset_tasks([t])
    got = [p for p in E.list_assets(tmp, True, False)]; step('usd', imported=got); g = [unreal.load_asset(p) for p in got]; g = [q for q in g if isinstance(q, unreal.GroomAsset)]; assert g, 'no groom came in'
    assert E.rename_loaded_asset(g[0], dst), 'rename'; a = unreal.load_asset(dst)
    try: a.set_editor_property('asset_user_data', [])
    except Exception as x: step('user data kept', why=str(x))
    L = unreal.PNGroomEditLibrary; step('groom', groups=json.loads(L.describe_groom(a)))
    ren = list(a.get_editor_property('hair_groups_rendering'))
    for q in ren:
        geo = q.get_editor_property('geometry_settings'); setp(geo, hair_width_override=False, hair_root_scale=1., hair_tip_scale=1.); q.set_editor_property('geometry_settings', geo)
        sh = q.get_editor_property('shadow_settings'); setp(sh, hair_shadow_density=1., voxelize=True, use_hair_raytracing_geometry=False); q.set_editor_property('shadow_settings', sh)
        q.import_text('(MaterialSlotName="PNWolfFur")')      # the slot name is not offered to Python as a property
    a.set_editor_property('hair_groups_rendering', ren); ms = unreal.HairGroupsMaterial(); setp(ms, material=mat, slot_name='PNWolfFur'); a.set_editor_property('hair_groups_materials', [ms])
    phy = list(a.get_editor_property('hair_groups_physics'))
    for q in phy: s = q.get_editor_property('solver_settings'); s.set_editor_property('enable_simulation', False); q.set_editor_property('solver_settings', s)
    a.set_editor_property('hair_groups_physics', phy); step('settings', slot=[q.export_text()[:400] for q in a.get_editor_property('hair_groups_rendering')], rebuilt=bool(L.rebuild_groom(a)), lods=[[(round(l.get_editor_property('curve_decimation'), 3), round(l.get_editor_property('screen_size'), 3), str(l.get_editor_property('geometry_type'))) for l in q.get_editor_property('lods')] for q in a.get_editor_property('hair_groups_lod')], saved=E.save_loaded_asset(a, False))
    b = unreal.GroomLibrary.create_new_groom_binding_asset_with_path(dst + '_Binding', a, unreal.load_asset(W + '/PNSK_Wolf'), 100, None, 0); assert b, 'binding'
    if b.get_name() != NAME + '_Binding': assert E.rename_loaded_asset(b, dst + '_Binding'), 'binding name'
    step('binding', valid=str(b), saved=E.save_loaded_asset(b, False))
    side(a)
    [E.delete_asset(p) for p in E.list_assets(tmp, True, False)]; E.delete_directory(tmp); dep = [str(x) for x in unreal.AssetRegistryHelpers.get_asset_registry().get_dependencies(dst, unreal.AssetRegistryDependencyOptions()) or []]; step('end', assets=E.list_assets(DST, True, False), groom_uses=dep)
try: main(); REC['status'] = 'done'
except Exception: REC['status'] = 'failed'; REC['error'] = traceback.format_exc()
json.dump(REC, open(OUT, 'w'), indent=1, default=str)
