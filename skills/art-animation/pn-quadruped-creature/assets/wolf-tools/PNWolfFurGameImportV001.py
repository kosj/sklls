# Brings the wolf's game fur in: the accepted strands in two groups (0 coat, 1 mane), three strand levels and one level of hair cards. It stays out of the engine's hair
# voxels (made for a head of hair: for five wolves they alone cost 3 to 5 ms); the shade of the fur on itself comes with the strands instead. Headless:
#   UnrealEditor-Cmd ProjectN.uproject -run=pythonscript -script="<this> <FurV001 folder> [json overrides]" -EnablePlugins=USDImporter -unattended -nop4 -nosplash
# In: PNWolf_FurGame.usda, PNWolf_Cards.json, T_PNWolfCards_*.png from PNWolfFurGameV001.py. The accepted asset PNGA_WolfFur and its material PNM_WolfFur are not changed.
# Receipt: Saved/PNFieldMonsters/PNWolf_FurGameImport.json
import unreal, sys, os, json, time, traceback
SRC = os.path.abspath(sys.argv[1]).replace('\\', '/'); CFG = dict(shade=2.5, voxelize=False, lods=[(1., 1., 1., 1.), (.5, 1., .65, 1.45), (.25, .6, .40, 2.1), (1., 1., .05, 1.)], guides=.05, stiffness=.35, damping=.02, drag=.1, preload=0., substeps=5, iterations=5, size=8, simulate_to=3)      # lods: share of the strands, share of the points, screen size, width; the last level is cards
if len(sys.argv) > 2: CFG.update(json.load(open(sys.argv[2])))
NAME = 'PNGA_WolfFurGame'; W = '/Game/Characters/Monsters/PNWolf'; DST = W + '/Fur'; T0 = time.time(); OUT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'PNFieldMonsters/PNWolf_FurGameImport.json'; REC = dict(status='started', cfg=CFG, steps=[])
E, TL, ME = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary; L = unreal.PNGroomEditLibrary
def step(n, **k): REC['steps'].append(dict(step=n, at=round(time.time() - T0, 1), **k)); json.dump(REC, open(OUT, 'w'), indent=1, default=str)
def setp(o, **k): [o.set_editor_property(n, v) for n, v in k.items()]; return o
def nest(o, path, **k):      # a struct inside a struct: read, change, write back
    if not path: return setp(o, **k)
    q = o.get_editor_property(path[0]); nest(q, path[1:], **k); o.set_editor_property(path[0], q); return o
MINE = [f'{DST}/{n}' for n in (NAME + '_Binding', NAME, 'PNSM_WolfCards_Coat', 'PNSM_WolfCards_Mane', 'T_PNWolfCards_Coverage', 'T_PNWolfCards_Attributes', 'PNM_WolfFurCards', 'PNM_WolfFurGame')]
def clear(paths):      # a deleted asset keeps its name until the editor closes, so the old files go before anything has loaded them
    root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()); files = [root + p.replace('/Game/', '') + '.uasset' for p in paths]; files = [f for f in files if os.path.exists(f)]; [os.remove(f) for f in files]
    unreal.AssetRegistryHelpers.get_asset_registry().scan_modified_asset_files(files); step('old files', removed=len(files), still=[p for p in paths if E.does_asset_exist(p)])
def texture(n, comp, cover=False):
    t = unreal.AssetImportTask(); setp(t, filename=f'{SRC}/{n}.png', destination_path=DST, automated=True, replace_existing=True, save=False); TL.import_asset_tasks([t]); a = unreal.load_asset(f'{DST}/{n}'); setp(a, srgb=False, compression_settings=comp)
    if cover: setp(a, do_scale_mips_for_alpha_coverage=True, alpha_coverage_thresholds=unreal.Vector4(.33, 0, 0, 0))      # far away the strands on the cards must not dissolve
    step('texture', name=n, size=[a.blueprint_get_size_x(), a.blueprint_get_size_y()], saved=E.save_loaded_asset(a, False)); return a
def material():      # as PNM_WolfFur with the card's coverage cut out, and the colour not multiplied by itself: for cards the engine already does that (HairCardsVertexFactory.ush, GetVertexPosition)
    m = TL.create_asset('PNM_WolfFurCards', DST, unreal.Material, unreal.MaterialFactoryNew()); setp(m, shading_model=unreal.MaterialShadingModel.MSM_HAIR, used_with_hair_strands=True, two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED, dither_opacity_mask=True)
    MP = unreal.MaterialProperty; h = ME.create_material_expression(m, unreal.MaterialExpressionHairAttributes, -900, 0); vary = ME.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -600, 150); setp(vary, const_a=.62, const_b=1.38); sq = ME.create_material_expression(m, unreal.MaterialExpressionMultiply, -600, 0); mul = ME.create_material_expression(m, unreal.MaterialExpressionMultiply, -350, 0)
    tint = ME.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -900, 300); setp(tint, parameter_name='Tint', default_value=unreal.LinearColor(1, 1, 1, 1))
    ok = [ME.connect_material_expressions(h, 'BaseColor', sq, 'A'), ME.connect_material_expressions(h, 'Seed', vary, 'Alpha'), ME.connect_material_expressions(vary, '', sq, 'B'), ME.connect_material_expressions(sq, '', mul, 'A'), ME.connect_material_expressions(tint, '', mul, 'B'), ME.connect_material_property(mul, '', MP.MP_BASE_COLOR), ME.connect_material_property(h, 'Tangent', MP.MP_NORMAL), ME.connect_material_property(h, 'Coverage', MP.MP_OPACITY_MASK)]
    for n, v, y, q in (('Roughness', .48, 480, MP.MP_ROUGHNESS), ('Specular', .35, 580, MP.MP_SPECULAR), ('Scatter', .35, 680, MP.MP_METALLIC)): e = ME.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -900, y); setp(e, parameter_name=n, default_value=v); ok.append(ME.connect_material_property(e, '', q))
    step('card material', connected=ok); assert all(ok), 'a connection was refused'; E.save_loaded_asset(m, False); return m      # compiled by the first game that uses it: a headless run has no renderer
def strands():      # as PNM_WolfFur (colour multiplied by itself, see there), darkened by the shade stored with every strand: these strands take no part in the engine's hair voxels
    m = TL.create_asset('PNM_WolfFurGame', DST, unreal.Material, unreal.MaterialFactoryNew()); setp(m, shading_model=unreal.MaterialShadingModel.MSM_HAIR, used_with_hair_strands=True, two_sided=True); MP = unreal.MaterialProperty
    def ex(c, x, y, **k): q = ME.create_material_expression(m, getattr(unreal, 'MaterialExpression' + c), x, y); setp(q, **k); return q
    h = ex('HairAttributes', -1000, 0); sq = ex('Multiply', -800, 0); shade = ex('ScalarParameter', -1000, 200, parameter_name='Shade', default_value=CFG['shade']); pw = ex('Power', -800, 180); dark = ex('Multiply', -600, 60); tint = ex('VectorParameter', -1000, 300, parameter_name='Tint', default_value=unreal.LinearColor(1, 1, 1, 1)); mul = ex('Multiply', -400, 60); J = ME.connect_material_expressions
    ok = [J(h, 'BaseColor', sq, 'A'), J(h, 'BaseColor', sq, 'B'), J(h, 'AO', pw, 'Base'), J(shade, '', pw, 'Exp'), J(sq, '', dark, 'A'), J(pw, '', dark, 'B'), J(dark, '', mul, 'A'), J(tint, '', mul, 'B'), ME.connect_material_property(mul, '', MP.MP_BASE_COLOR), ME.connect_material_property(h, 'Tangent', MP.MP_NORMAL)]
    for n, v, y, q in (('Roughness', .48, 480, MP.MP_ROUGHNESS), ('Specular', .35, 580, MP.MP_SPECULAR), ('Scatter', .35, 680, MP.MP_METALLIC)): ok.append(ME.connect_material_property(ex('ScalarParameter', -1000, y, parameter_name=n, default_value=v), '', q))
    step('strand material', connected=ok); assert all(ok), 'a connection was refused'; E.save_loaded_asset(m, False); return m
def meshes():
    d = json.load(open(SRC + '/PNWolf_Cards.json')); nv, nt = d['per_card']; out = []
    for g, n in enumerate(('PNSM_WolfCards_Coat', 'PNSM_WolfCards_Mane')):
        s = TL.create_asset(n, DST, unreal.StaticMesh, None); md = unreal.StaticMesh.create_static_mesh_description(); pg = md.create_polygon_group(); cards = [i for i, q in enumerate(d['group']) if q == g]
        for c in cards:
            vi = []
            for i in range(c * nv, c * nv + nv): v = md.create_vertex(); md.set_vertex_position(v, unreal.Vector(*d['v'][3 * i:3 * i + 3])); q = md.create_vertex_instance(v); md.set_vertex_instance_uv(q, unreal.Vector2D(*d['uv'][2 * i:2 * i + 2]), 0); vi.append(q)
            for t in range(c * nt, c * nt + nt): md.create_triangle(pg, [vi[q - c * nv] for q in d['tri'][3 * t:3 * t + 3]])
        s.build_from_static_mesh_descriptions([md], False); out.append(s); b = s.get_bounding_box(); step('cards', name=n, cards=len(cards), triangles=s.get_num_triangles(0), box=[[round(q, 1) for q in b.min.to_tuple()], [round(q, 1) for q in b.max.to_tuple()]], saved=E.save_loaded_asset(s, False))
    return out
def main():
    clear(MINE); tx = [texture('T_PNWolfCards_Coverage', unreal.TextureCompressionSettings.TC_ALPHA, True), texture('T_PNWolfCards_Attributes', unreal.TextureCompressionSettings.TC_BC7)]; mat = [strands(), material()]; sm = meshes()
    tmp = DST + '/PNImport'; dst = f'{DST}/{NAME}'; usd = SRC + '/PNWolf_FurGame.usda'
    o = unreal.UsdStageImportOptions(); setp(o, import_actors=False, import_geometry=True, import_skeletal_animations=False, import_level_sequences=False, import_materials=False, import_groom_assets=True, prim_path_folder_structure=False)
    t = unreal.AssetImportTask(); setp(t, filename=usd, destination_path=tmp, automated=True, replace_existing=True, save=False, options=o, factory=unreal.UsdStageAssetImportFactory()); TL.import_asset_tasks([t]); g = [q for q in map(unreal.load_asset, E.list_assets(tmp, True, False)) if isinstance(q, unreal.GroomAsset)]; assert g, 'no groom came in'
    assert E.rename_loaded_asset(g[0], dst), 'rename'; a = unreal.load_asset(dst); step('groom', groups=json.loads(L.describe_groom(a)))
    ren = list(a.get_editor_property('hair_groups_rendering')); assert len(ren) == 2, 'expected the two groups coat and mane, got %d' % len(ren)
    for q in ren: nest(q, ['geometry_settings'], hair_width_override=False, hair_root_scale=1., hair_tip_scale=1.); nest(q, ['shadow_settings'], hair_shadow_density=1., voxelize=CFG['voxelize'], use_hair_raytracing_geometry=False); q.import_text('(MaterialSlotName="PNWolfFur")')
    a.set_editor_property('hair_groups_rendering', ren); a.set_editor_property('hair_groups_materials', [setp(unreal.HairGroupsMaterial(), material=m, slot_name=n) for m, n in zip(mat, ('PNWolfFur', 'PNWolfFurCards'))])
    inter = list(a.get_editor_property('hair_groups_interpolation')); [nest(q, ['interpolation_settings'], guide_type=unreal.GroomGuideType.GENERATED, hair_to_guide_density=CFG['guides'], interpolation_quality=unreal.HairInterpolationQuality.HIGH, interpolation_distance=unreal.HairInterpolationWeight.PARAMETRIC) for q in inter]; a.set_editor_property('hair_groups_interpolation', inter)
    phy = list(a.get_editor_property('hair_groups_physics'))
    for i, q in enumerate(phy):
        nest(q, ['solver_settings'], enable_simulation=i == 1, gravity_preloading=CFG['preload'], sub_steps=CFG['substeps'], iteration_count=CFG['iterations']); nest(q, ['external_forces'], air_drag=CFG['drag'], gravity_vector=unreal.Vector(0, 0, 0)); nest(q, ['strands_parameters'], strands_size=getattr(unreal.GroomStrandsSize, 'SIZE%d' % CFG['size']))
        nest(q, ['material_constraints', 'bend_constraint'], bend_stiffness=CFG['stiffness'], bend_damping=CFG['damping'])
    a.set_editor_property('hair_groups_physics', phy); lod = list(a.get_editor_property('hair_groups_lod')); G, O = unreal.GroomGeometryType, unreal.GroomOverrideType; last = len(CFG['lods']) - 1
    for i, q in enumerate(lod): q.set_editor_property('lods', [setp(unreal.HairLODSettings(), curve_decimation=c, vertex_decimation=v, angular_threshold=1. if k == 0 else 3., screen_size=s, thickness_scale=w, visible=True, geometry_type=G.CARDS if k == last else G.STRANDS, simulation=O.AUTO if k <= CFG['simulate_to'] else O.DISABLE, global_interpolation=O.DISABLE) for k, (c, v, s, w) in enumerate(CFG['lods'])])
    a.set_editor_property('hair_groups_lod', lod); a.set_editor_property('lod_mode', unreal.GroomLODMode.MANUAL); cards = []
    for i in range(2):
        c = unreal.HairGroupsCardsSourceDescription(); tex = unreal.HairGroupCardsTextures(); setp(tex, layout=unreal.HairTextureLayout.LAYOUT0, textures=[None, tx[0], None, tx[1], None, None]); setp(c, guide_type=unreal.HairCardsGuideType.GENERATED, imported_mesh=sm[i], textures=tex, group_index=i, lod_index=last); c.import_text('(MaterialSlotName="PNWolfFurCards")'); cards.append(c)
    a.set_editor_property('hair_groups_cards', cards); ok = bool(L.rebuild_groom(a)); info = [q.get_editor_property('cards_info').export_text() for q in a.get_editor_property('hair_groups_cards')]
    step('settings', rebuilt=ok, cards=info, described=json.loads(L.describe_groom(a)), saved=E.save_loaded_asset(a, False)); assert ok, 'the groom was not built'
    b = unreal.GroomLibrary.create_new_groom_binding_asset_with_path(dst + '_Binding', a, unreal.load_asset(W + '/PNSK_Wolf'), 100, None, 0); assert b, 'binding'
    if b.get_name() != NAME + '_Binding': assert E.rename_loaded_asset(b, dst + '_Binding'), 'binding name'
    step('binding', saved=E.save_loaded_asset(b, False)); [E.delete_asset(p) for p in E.list_assets(tmp, True, False)]; E.delete_directory(tmp); step('end', assets=E.list_assets(DST, True, False))
try: main(); REC['status'] = 'done'
except Exception: REC['status'] = 'failed'; REC['error'] = traceback.format_exc()
json.dump(REC, open(OUT, 'w'), indent=1, default=str)
