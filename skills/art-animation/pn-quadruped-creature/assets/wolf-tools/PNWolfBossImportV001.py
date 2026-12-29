# The pack leader's head: texture PNT_Wolf_HeadBoss_BC and material PNMI_Wolf_HeadBoss, a copy of PNMI_Wolf_Head with only the colour changed. Headless:
#   UnrealEditor-Cmd ProjectN.uproject -run=pythonscript -script="<this> <Wolf3DV001 dir>" -unattended -nop4 -nosplash
# Receipt: Saved/PNFieldMonsters/PNWolf_BossImport.json
import unreal, sys, json, traceback
W = '/Game/Characters/Monsters/PNWolf/'; E, TL, M = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary; R = dict(status='failed'); OUT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'PNFieldMonsters/PNWolf_BossImport.json'
try:
    n = 'PNT_Wolf_HeadBoss_BC'; t = unreal.AssetImportTask(); [t.set_editor_property(k, v) for k, v in dict(filename=sys.argv[1] + '/GameV001/Textures/T_PNWolf_HeadBoss_BC.png', destination_path=W + 'Textures', destination_name=n, automated=True, replace_existing=True, save=False).items()]; TL.import_asset_tasks([t]); a = unreal.load_asset(W + 'Textures/' + n); o = unreal.load_asset(W + 'Textures/PNT_Wolf_Head_BC')
    [a.set_editor_property(k, o.get_editor_property(k)) for k in ('compression_settings', 'srgb', 'lod_group', 'virtual_texture_streaming')]; s1 = E.save_loaded_asset(a, False)
    src, p = unreal.load_asset(W + 'Materials/PNMI_Wolf_Head'), W + 'Materials/PNMI_Wolf_HeadBoss'; i = unreal.load_asset(p) if E.does_asset_exist(p) else TL.duplicate_asset('PNMI_Wolf_HeadBoss', W + 'Materials', src); par = [str(q) for q in M.get_texture_parameter_names(src) if M.get_material_instance_texture_parameter_value(src, q) == o]; assert par, 'no parameter uses the head colour'
    ok = [M.set_material_instance_texture_parameter_value(i, q, a) for q in par]; R = dict(status='done', size=[a.blueprint_get_size_x(), a.blueprint_get_size_y()], saved=[s1, E.save_loaded_asset(i, False)], swapped=par, now=[M.get_material_instance_texture_parameter_value(i, q).get_name() for q in par], slots=[str(q.material_slot_name) for q in unreal.load_asset(W + 'PNSK_Wolf').materials])
except Exception: R['error'] = traceback.format_exc()
json.dump(R, open(OUT, 'w'), indent=1)
