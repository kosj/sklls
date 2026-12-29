"""Garment JSON (PNGarmentGenerateV001.py) -> engine meshes, materials and a Chaos Cloth Asset, fully headless.

    & Docs\\Tools\\PNMageAAA\\PNRunUnrealPythonV001.ps1 -Script SkillPackages\\pn-character-parts\\scripts\\PNBuildGarmentClothV001.py `
        -ScriptArgs '--garments','<Saved/PNMageCostume/P3/garments_v001>','--folder','/Game/Characters/ElementalMage/Costume/V001', `
                    '--body','<RenderBody path>','--collision','<PhysicsAsset path>' -LogName build_garments

Per garment:
  1. Geometry Script: SM_<G>_Sim (single welded layer, the simulation mesh) and SM_<G>_Render (same surface + inward
     shell for real edge thickness; inside faces use the lining slot). Material slots: 0 outer, 1 lining, 2 trim, 3+ recipe extras
    (e.g. 3 = a bodice's front panel); every slot named in the garment's material_slots gets its zone material in order.
  2. Materials: one master M_PNGarment (Default Lit, skeletal + clothing usage) and an instance per recipe zone.
  3. Cloth asset PNCA_<G> from the engine template DF_StaticMeshClothTemplate (Unreal MCP DataflowAgent tools):
     sim/render meshes, skin weights transferred from the body, physics asset, then the graph is evaluated
     (DataflowBlueprintLibrary.EvaluateTerminalNodeByName), the simulated vertices are read back and the MaxDistance
     weight map is written from the garment's pin weights (nearest generated vertex), evaluated again and saved.
Only assets under --folder are written (and re-created on every run). Receipt: Saved/PNMageCostume/P3/build_<time>.json
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'Docs' / 'Tools' / 'PNMageAAA'))
import PNToolsetCallV001 as ts  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pn_garment_materials as gm  # noqa: E402

DF = 'DataflowAgent.DataflowAgentToolset'
TEMPLATE = '/ChaosClothAsset/DF_StaticMeshClothTemplate.DF_StaticMeshClothTemplate'
MATERIAL_FOLDER = '/Game/Characters/ElementalMage/Costume/Materials'
ZONE_SURFACE = {   # roughness, metallic, specular per recipe zone (display colours come from the recipe)
    'silk_ivory': (0.42, 0.0, 0.55), 'outer_indigo': (0.72, 0.0, 0.35), 'lining_violet': (0.55, 0.0, 0.45),
    'gold_trim': (0.32, 1.0, 0.5), 'sapphire': (0.15, 0.0, 0.6)}


def log(message):
    unreal.log('[PNMage] ' + message)


def decode(value):
    while isinstance(value, str) and value[:1] in '{[':
        try:
            value = json.loads(value)
        except Exception:  # noqa: BLE001
            break
    return value


def df(tool, payload):
    return decode(ts.call(DF, tool, payload))


def pick(result, fragment):
    for item in (result if isinstance(result, tuple) else (result,)):
        if fragment in type(item).__name__:
            return item
    return None


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def ensure_deleted(path):
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)


# ------------------------------------------------------------------ materials
def master_material():
    path = MATERIAL_FOLDER + '/M_PNGarment'
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = tools.create_asset('M_PNGarment', MATERIAL_FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    mel = unreal.MaterialEditingLibrary
    def param(cls, name, x, y, default):
        node = mel.create_material_expression(mat, cls, x, y)
        node.set_editor_property('parameter_name', name)
        node.set_editor_property('default_value', default)
        return node
    base = param(unreal.MaterialExpressionVectorParameter, 'BaseColor', -600, -200, unreal.LinearColor(0.5, 0.5, 0.5, 1))
    rough = param(unreal.MaterialExpressionScalarParameter, 'Roughness', -600, 0, 0.6)
    metal = param(unreal.MaterialExpressionScalarParameter, 'Metallic', -600, 100, 0.0)
    spec = param(unreal.MaterialExpressionScalarParameter, 'Specular', -600, 200, 0.5)
    # fabric sheen: brighten grazing angles a little (velvet/silk read) without a texture dependency
    fres = mel.create_material_expression(mat, unreal.MaterialExpressionFresnel, -600, -400)
    sheen = param(unreal.MaterialExpressionScalarParameter, 'Sheen', -600, -320, 0.25)
    mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -380, -360)
    add = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, -200, -260)
    mul2 = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -300, -260)
    mel.connect_material_expressions(fres, '', mul, 'A')
    mel.connect_material_expressions(sheen, '', mul, 'B')
    mel.connect_material_expressions(base, '', mul2, 'A')
    mel.connect_material_expressions(mul, '', mul2, 'B')
    mel.connect_material_expressions(base, '', add, 'A')
    mel.connect_material_expressions(mul2, '', add, 'B')
    mel.connect_material_property(add, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(metal, '', unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(spec, '', unreal.MaterialProperty.MP_SPECULAR)
    for usage in (unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, unreal.MaterialUsage.MATUSAGE_CLOTHING):
        mel.set_material_usage(mat, usage)
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


_ZONE_CACHE = {}


def zone_material(master, zone, rgb):
    """One instance per zone per run (re-creating it would invalidate instances already assigned this run)."""
    if zone in _ZONE_CACHE:
        return _ZONE_CACHE[zone]
    name = 'MI_PNGarment_' + ''.join(part.title() for part in zone.split('_'))
    path = MATERIAL_FOLDER + '/' + name
    ensure_deleted(path)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    factory = unreal.MaterialInstanceConstantFactoryNew()
    mi = tools.create_asset(name, MATERIAL_FOLDER, unreal.MaterialInstanceConstant, factory)
    mel = unreal.MaterialEditingLibrary
    mel.set_material_instance_parent(mi, master)
    rough, metal, spec = ZONE_SURFACE.get(zone, (0.6, 0.0, 0.5))
    mel.set_material_instance_vector_parameter_value(mi, 'BaseColor', unreal.LinearColor(*[srgb_to_linear(c) for c in rgb], 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, 'Roughness', rough)
    mel.set_material_instance_scalar_parameter_value(mi, 'Metallic', metal)
    mel.set_material_instance_scalar_parameter_value(mi, 'Specular', spec)
    mel.set_material_instance_scalar_parameter_value(mi, 'Sheen', 0.0 if metal > 0.5 else 0.25)
    unreal.EditorAssetLibrary.save_loaded_asset(mi, only_if_is_dirty=False)
    _ZONE_CACHE[zone] = mi
    return mi


# ------------------------------------------------------------------ meshes
def dynamic_mesh(data, uv_tiles_per_m=1.0, flip=False):
    mesh = unreal.DynamicMesh()
    buffers = unreal.GeometryScriptSimpleMeshBuffers()
    buffers.vertices = [unreal.Vector(*v) for v in data['verts']]
    buffers.uv0 = [unreal.Vector2D(u * uv_tiles_per_m, v * uv_tiles_per_m) for u, v in data['uv0']]
    if data.get('uv1'):
        buffers.uv1 = [unreal.Vector2D(u, v) for u, v in data['uv1']]
    buffers.triangles = [unreal.IntVector(t[0], t[2], t[1]) if flip else unreal.IntVector(*t) for t in data['tris']]
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(mesh, buffers, 0)
    for tri, mat in enumerate(data['tri_mats']):
        if mat:
            unreal.GeometryScript_Materials.set_triangle_material_id(mesh, tri, int(mat), True)
    options = unreal.GeometryScriptCalculateNormalsOptions()
    unreal.GeometryScript_Normals.recompute_normals(mesh, options)
    return mesh


def thicken(mesh, original_tris, thickness_cm):
    options = unreal.GeometryScriptMeshOffsetOptions()
    options.offset_distance = -abs(thickness_cm)        # inward: the lining sits inside the outer surface
    unreal.GeometryScript_MeshModeling.apply_mesh_shell(mesh, options)
    count = mesh.get_triangle_count() if hasattr(mesh, 'get_triangle_count') else None
    ids = pick(unreal.GeometryScript_Materials.get_all_triangle_material_i_ds(mesh), 'IndexList')
    values = list(unreal.GeometryScript_List.convert_index_list_to_array(ids)) if ids else []
    lined = 0
    for tri in range(original_tris, len(values)):
        if values[tri] == 0:
            unreal.GeometryScript_Materials.set_triangle_material_id(mesh, tri, 1, True)
            lined += 1
    options = unreal.GeometryScriptCalculateNormalsOptions()
    unreal.GeometryScript_Normals.recompute_normals(mesh, options)
    return dict(triangles_after_shell=len(values), lining_triangles=lined, reported_count=count)


def static_mesh(mesh, path, materials):
    ensure_deleted(path)
    options = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.enable_recompute_normals = False
    options.enable_collision = False
    options.use_original_vertex_order = True
    result = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh, path, options)
    asset = pick(result, 'StaticMesh') or unreal.load_asset(path)
    if asset is None:
        raise RuntimeError('static mesh not created: %s (%s)' % (path, result))
    for index, mat in enumerate(materials):
        if index < len(asset.static_materials):
            asset.set_material(index, mat)
    unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
    return asset


# ------------------------------------------------------------------ cloth
def cloth_asset(name, folder, sim_mesh, render_mesh, body, collision, data, receipt, materials=()):
    path = folder + '/' + name
    ensure_deleted(path)
    df('CreateDataflowCompatibleAssetFromTemplate', {'className': 'ChaosClothAsset', 'name': name, 'path': folder, 'templateId': TEMPLATE})
    asset = unreal.load_asset(path + '.' + name)
    inst = decode(ts.call('editor_toolset.toolsets.object.ObjectTools', 'get_properties',
                          {'instance': {'refPath': path + '.' + name}, 'properties': ['DataflowInstance']}))
    graph_ref = inst['DataflowInstance']['dataflowAsset']
    node = lambda n: {'refPath': graph_ref['refPath'] + ':' + n}
    def update(n, values):
        return df('UpdateNode', {'node': node(n), 'jsonParams': json.dumps(values)})
    receipt['updates'] = {
        'StaticMesh_SIM': update('StaticMesh_SIM', {'StaticMesh': sim_mesh.get_path_name()}),
        'StaticMesh_Render': update('StaticMesh_Render', {'StaticMesh': render_mesh.get_path_name()}),
        'TransferSkinWeights': update('TransferSkinWeights', {'SkeletalMesh': body.get_path_name()}),
        'SetPhysicsAsset': update('SetPhysicsAsset', {'PhysicsAsset': collision.get_path_name()}),
        'MaxDistance_pinned': update('SimulationMaxDistanceConfig', {'MaxDistance': {'Low': 0, 'High': 0, 'WeightMap': ''}}),
    }
    # Optional constraint nodes the template lacks, inserted between MaxDistance and LongRangeAttachment.
    def insert(type_name, node_name, params):
        created = df('AddNode', {'graph': graph_ref, 'typeName': type_name, 'nodeName': node_name, 'jsonParams': json.dumps(params), 'x': 0, 'y': 0})
        ref = created if isinstance(created, dict) and created.get('refPath') else node(node_name)
        before = node('SimulationLongRangeAttachmentConfig')
        prev = receipt.setdefault('_chain_tail', node('SimulationMaxDistanceConfig'))
        df('DisconnectNodePins', {'fromNode': prev, 'fromPin': 'Collection', 'toNode': before, 'toPin': 'Collection'})
        ok1 = df('ConnectNodePins', {'fromNode': prev, 'fromPin': 'Collection', 'toNode': ref, 'toPin': 'Collection'})
        ok2 = df('ConnectNodePins', {'fromNode': ref, 'fromPin': 'Collection', 'toNode': before, 'toPin': 'Collection'})
        receipt['_chain_tail'] = ref
        receipt.setdefault('inserted', []).append(dict(node=node_name, ref=ref, connected=[ok1, ok2]))
    backstop = data.get('backstop')
    if backstop:
        insert('FChaosClothAssetSimulationBackstopConfigNode', 'PNBackstop', {
            'BackstopDistance': {'Low': backstop['distance_cm'], 'High': backstop['distance_cm'], 'WeightMap': ''},
            'BackstopRadius': {'Low': backstop['radius_cm'], 'High': backstop['radius_cm'], 'WeightMap': ''}})
    drive = data.get('anim_drive') or {}
    if drive.get('stiffness') and max(drive['stiffness']) > 0:
        insert('FChaosClothAssetSimulationAnimDriveConfigNode', 'PNAnimDrive', {
            'AnimDriveStiffness': {'Low': drive['stiffness'][0], 'High': drive['stiffness'][1], 'WeightMap': ''},
            'AnimDriveDamping': {'Low': drive['damping'][0], 'High': drive['damping'][1], 'WeightMap': ''}})
    vel = (data.get('sim') or {}).get('velocity_scale')
    if vel:
        lin = float(vel.get('linear', 0.75))
        params = {'LinearVelocityScale': {'X': lin, 'Y': lin, 'Z': lin}, 'AngularVelocityScale': float(vel.get('angular', 0.75)),
                  'FictitiousAngularScale': float(vel.get('fictitious_angular', 1.0))}
        try:
            receipt['updates']['VelocityScale'] = update('SimulationVelocityScaleConfig', params)
        except Exception as error:  # noqa: BLE001  the template has no such node: insert one
            receipt['updates']['VelocityScale'] = 'inserted (%s)' % str(error)[:80]
            insert('FChaosClothAssetSimulationVelocityScaleConfigNode', 'PNVelocityScale', params)
    receipt.pop('_chain_tail', None)
    graph = unreal.load_object(None, graph_ref['refPath'])
    unreal.DataflowBlueprintLibrary.evaluate_terminal_node_by_name(graph, 'ClothAssetTerminal', asset)
    native = json.loads(unreal.PNCharacterPartsInspectionLibrary.read_cloth_mesh_json(asset, 0))
    sim = native.get('positions_cm', [])
    receipt['sim_vertices'] = len(sim)
    if not sim:
        raise RuntimeError('cloth graph produced no simulation vertices for ' + name)
    # nearest generated vertex -> pin weight (bucketed grid; meshes are a few thousand vertices)
    cell = 3.0
    buckets = {}
    for i, v in enumerate(data['verts']):
        buckets.setdefault((int(v[0] // cell), int(v[1] // cell), int(v[2] // cell)), []).append(i)
    weights, worst = [], 0.0
    for p in sim:
        key = (int(p[0] // cell), int(p[1] // cell), int(p[2] // cell))
        best, best_d = None, 1e18
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for i in buckets.get((key[0] + dx, key[1] + dy, key[2] + dz), ()):
                        v = data['verts'][i]
                        d = (v[0] - p[0]) ** 2 + (v[1] - p[1]) ** 2 + (v[2] - p[2]) ** 2
                        if d < best_d:
                            best, best_d = i, d
        if best is None:
            best = min(range(len(data['verts'])), key=lambda i: sum((data['verts'][i][k] - p[k]) ** 2 for k in range(3)))
            best_d = sum((data['verts'][best][k] - p[k]) ** 2 for k in range(3))
        worst = max(worst, math.sqrt(best_d))
        weights.append(float(data['pin'][best]))
    receipt['weight_match_worst_cm'] = round(worst, 4)
    receipt['pinned'] = sum(1 for w in weights if w <= 0.0)
    lo, hi = data['max_distance_cm']
    receipt['updates']['WeightMap_MaxDistance'] = update('WeightMap_MaxDistance', {
        'OutputName': {'StringValue': 'PNGarmentDrape'}, 'MapOverrideType': 'ReplaceAll', 'VertexWeights': weights})
    receipt['updates']['MaxDistance'] = update('SimulationMaxDistanceConfig', {'MaxDistance': {'Low': lo, 'High': hi, 'WeightMap': 'PNGarmentDrape'}})
    receipt['updates']['Collision'] = update('SimulationCollisionConfig', {
        'CollisionThicknessImported': {'ImportedValue': 0.8, 'bUseImportedValue': False},
        'FrictionCoefficientWeighted': {'Low': 0.2, 'High': 0.2, 'WeightMap': ''}, 'bUseCCD': True})
    # Garment "sim" (recipe): damping {global, local_linear, local_angular} and velocity_scale {linear, angular,
    # fictitious_angular}. Defaults = the values every garment had before 2026-11-21 (no velocity scale node touched).
    sim_opts = data.get('sim') or {}
    damp = sim_opts.get('damping') or {}
    receipt['updates']['Damping'] = update('SimulationDampingConfig', {
        'DampingCoefficientWeighted': {'Low': float(damp.get('global', 0.05)), 'High': float(damp.get('global', 0.05)), 'WeightMap': ''},
        'LocalDampingLinearCoefficient': float(damp.get('local_linear', 0.1)), 'LocalDampingAngularCoefficient': float(damp.get('local_angular', 0.0))})
    # In the game the character profile overrides two of these per garment (FPNCharacterClothGarment; 2026-12-19,
    # Docs/Characters/CHR_002_ElementalMage/AAA/PNMageClothPerfV001.md): MaxSolverIterations 4, and bContinuousCollision off for the
    # mage's sleeves, mantle and bodice. bUseCCD above has no vectorised path in Chaos and is more than half of the solve time;
    # only her cloak needs it (its front trim folds over the arm without it). Try a new garment without it and look at it at rest.
    receipt['updates']['Solver'] = update('SimulationSolverConfig LOD0', {
        'NumIterations': 4, 'MaxNumIterations': 8, 'NumSubstepsImported': {'ImportedValue': 2, 'bUseImportedValue': False}})
    unreal.DataflowBlueprintLibrary.evaluate_terminal_node_by_name(graph, 'ClothAssetTerminal', asset)
    # The static-mesh import resolves render materials by imported slot name, which Geometry Script meshes do not
    # carry (slots come back None). Build() fills the list only during evaluation, so assign the render patterns'
    # materials in section order after the last evaluation (section i = material id i = slot i).
    slots = list(asset.get_editor_property('materials'))
    assigned = []
    for index, slot in enumerate(slots):
        if index < len(materials) and slot.get_editor_property('material_interface') is None:
            slot.set_editor_property('material_interface', materials[index])
            slot.set_editor_property('material_slot_name', materials[index].get_fname())
            assigned.append(index)
    asset.set_editor_property('materials', slots)
    receipt['materials_assigned_after_evaluation'] = assigned
    unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
    reread = json.loads(unreal.PNCharacterPartsInspectionLibrary.read_cloth_mesh_json(unreal.load_asset(path + '.' + name), 0))
    receipt['saved_sim_vertices'] = len(reread.get('positions_cm', []))
    receipt['saved_materials'] = [str(m.get_editor_property('material_interface').get_name() if m.get_editor_property('material_interface') else None)
                                  for m in unreal.load_asset(path + '.' + name).get_editor_property('materials')]
    receipt['asset'] = path
    receipt['graph'] = graph_ref['refPath']
    return asset


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--garments', required=True)
    parser.add_argument('--folder', required=True)
    parser.add_argument('--body', required=True)
    parser.add_argument('--collision', required=True)
    parser.add_argument('--collision-overrides', default='', help='per-garment collision assets: Cloak=/Game/...;Mantle=/Game/... (others use --collision)')
    parser.add_argument('--thickness-cm', type=float, default=0.45)
    parser.add_argument('--only', default='')
    parser.add_argument('--textures', default='', help='folder from garment/pn_fabric_textures.py: textured V2 masters instead of the flat M_PNGarment')
    # Default reverses the simulation mesh winding: Chaos computes face normals as (p2-p0)x(p1-p0) (TriangleMesh.cpp),
    # opposite to Geometry Script, and the backstop sphere sits at anim - (radius+distance)*normal. Unreversed, the
    # backstop pushed the robe inward (2026-11-18 A/B: idle max radius 39.5 cm vs 59.9 cm reversed, design 60 cm).
    parser.add_argument('--keep-sim-winding', action='store_true', help='do not reverse the simulation mesh winding')
    args = parser.parse_args()
    folder_in = Path(args.garments) if Path(args.garments).is_absolute() else ROOT / args.garments
    body = unreal.load_asset(args.body)
    collision = unreal.load_asset(args.collision)
    if body is None or collision is None:
        raise RuntimeError('body or collision asset missing')
    receipt = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), garments_dir=str(folder_in), folder=args.folder, body=args.body,
                   collision=args.collision, collision_bodies=None, garments={})
    try:
        receipt['collision_bodies'] = decode(ts.call('PhysicsToolsets.PhysicsAssetToolset', 'GetBodyNames', {'physicsAsset': {'refPath': collision.get_path_name()}}))
    except Exception as error:  # noqa: BLE001
        receipt['collision_bodies'] = 'unavailable: %s' % str(error)[:200]
    overrides = {}
    for pair in filter(None, args.collision_overrides.split(';')):
        garment_name, asset_path = pair.split('=', 1)
        overrides[garment_name] = unreal.load_asset(asset_path)
        if overrides[garment_name] is None:
            raise RuntimeError('collision override missing: %s' % asset_path)
    master = master_material()
    masters, zone_cache = None, {}
    if args.textures:
        tex_dir = Path(args.textures) if Path(args.textures).is_absolute() else ROOT / args.textures
        textures = gm.import_textures(tex_dir)
        masters = dict(cloth=gm.cloth_master(textures), trim=gm.trim_master(textures))
        gm.top_master(textures)   # blouse master for body-derived wear
        leather = gm.leather_master(textures)   # for body-derived wear (PNBodyDerivedWearV001 recipes parent their instances to it)
        receipt['materials'] = dict(textures=sorted(textures), masters={k: v.get_path_name() for k, v in masters.items()}, leather=leather.get_path_name())
    for path in sorted(folder_in.glob('*.garment.json')):
        data = json.loads(path.read_text(encoding='utf-8'))
        name = data['garment']
        if args.only and name not in args.only.split(','):
            continue
        row = dict(source=str(path), verts=len(data['verts']), tris=len(data['tris']))
        try:
            slots, zones = data['material_slots'], data['zones']
            keys = [str(k) for k in range(max(int(k) for k in slots) + 1)]
            missing = [k for k in keys if k not in slots]
            if missing:
                raise RuntimeError('material_slots must be contiguous from 0; missing %s' % missing)
            if masters:
                mats = [gm.zone_instance(masters, slots[k], zones[slots[k]]['rgb'], zone_cache) for k in keys]
            else:
                mats = [zone_material(master, slots[k], zones[slots[k]]['rgb']) for k in keys]
            sim = dynamic_mesh(data, flip=not args.keep_sim_winding)
            row['flip_sim'] = not args.keep_sim_winding
            sim_asset = static_mesh(sim, '%s/SM_%s_Sim' % (args.folder, name), mats)
            render = dynamic_mesh(data)
            row['shell'] = thicken(render, len(data['tris']), args.thickness_cm)
            render_asset = static_mesh(render, '%s/SM_%s_Render' % (args.folder, name), mats)
            row['cloth'] = {}
            own = overrides.get(name)
            if own:
                row['collision'] = own.get_path_name()
            cloth_asset('PNCA_%s' % name, args.folder, sim_asset, render_asset, body, own or collision, data, row['cloth'], mats)
            row['ok'] = row['cloth'].get('saved_sim_vertices', 0) > 0
        except Exception as error:  # noqa: BLE001
            row['ok'] = False
            row['error'] = str(error)[:800]
        receipt['garments'][name] = row
        log('garment %s ok=%s' % (name, row.get('ok')))
    out = ROOT / 'Saved' / 'PNMageCostume' / 'P3'
    out.mkdir(parents=True, exist_ok=True)
    target = out / ('build_%s.json' % time.strftime('%Y%m%d-%H%M%S'))
    target.write_text(json.dumps(receipt, indent=1, ensure_ascii=False, default=str), encoding='utf-8')
    log('garment build -> %s' % target)


if __name__ == '__main__':
    main()
