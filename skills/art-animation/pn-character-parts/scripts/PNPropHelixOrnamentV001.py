"""Helix ornament for a rod-shaped prop (staff shaft, spear, sceptre): a material, no new geometry (Unreal).

    & Docs\\Tools\\PNMageAAA\\PNRunUnrealPythonV001.ps1 -Script SkillPackages\\pn-character-parts\\scripts\\PNPropHelixOrnamentV001.py `
        -ScriptArgs '--recipe','Docs/Characters/CHR_002_ElementalMage/AAA/PNMageStaffOrnamentV001.json' -LogName staff_ornament

Recipe: { "mesh": "/Game/.../PNEM_StaffShaft_X" (a static mesh this costume owns: every material slot is replaced),
          "master": "/Game/.../M_PNPropHelix_V1" (created or rebuilt), "instance": "/Game/.../MI_...",
          "base_rgb": [r, g, b], "ornament_rgb": [r, g, b], "roughness": 0.3, "ornament_roughness": 0.25,
          "turns": 9 (helix turns over the rod length), "width": 0.14 (band width as a fraction of one turn),
          "crossed": true (second helix the other way: a diamond lattice), "rings": 6 (bands across the rod, 0 = none),
          "ring_width": 0.03 (fraction of the spacing), "relief": 0.6 (normal strength at the band edges) }
The mask is computed in the material from the mesh's local position: angle around the rod's long bounding-box axis plus the
height along it. The axis, centre and half length are read from the mesh bounds and stored on the instance, so the same
master serves any rod. Writes Saved/PNCharacterPipeline/prop_ornament/<instance>-<stamp>.json.
"""
import argparse
import json
import time
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary

CODE = '''float3 q = P - C;
float h = dot(q, Ax);
float3 r = q - h * Ax;
float3 bx = normalize(cross(Ax, abs(Ax.z) < 0.9 ? float3(0, 0, 1) : float3(1, 0, 0)));
float3 by = cross(Ax, bx);
float ang = atan2(dot(r, by), dot(r, bx)) / 6.2831853;
float t = h / (2.0 * HalfLen) + 0.5;
float w = Width * 0.5;
float a = abs(frac(ang + t * Turns) - 0.5);
float b = abs(frac(-ang + t * Turns) - 0.5);
float m = 1.0 - smoothstep(w - 0.012, w + 0.012, a);
m = max(m, Crossed * (1.0 - smoothstep(w - 0.012, w + 0.012, b)));
float rr = abs(frac(t * Rings + 0.5) - 0.5);
m = max(m, step(0.5, Rings) * (1.0 - smoothstep(RingWidth - 0.004, RingWidth + 0.004, rr)));
return m;'''


def split(path):
    folder, name = path.rsplit('/', 1)
    return folder, name.split('.')[0]


def build_master(path):
    folder, name = split(path)
    if eal.does_asset_exist(folder + '/' + name):
        eal.delete_asset(folder + '/' + name)
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())

    def param(cls, pname, x, y, default):
        node = mel.create_material_expression(mat, cls, x, y)
        node.set_editor_property('parameter_name', pname)
        node.set_editor_property('default_value', default)
        return node

    S, V = unreal.MaterialExpressionScalarParameter, unreal.MaterialExpressionVectorParameter
    base = param(V, 'BaseColor', -400, -500, unreal.LinearColor(0.012, 0.012, 0.018, 1))
    gold = param(V, 'OrnamentColor', -400, -350, unreal.LinearColor(0.75, 0.52, 0.16, 1))
    rough = param(S, 'Roughness', -400, 150, 0.3)
    gold_rough = param(S, 'OrnamentRoughness', -400, 230, 0.25)
    relief = param(S, 'Relief', -400, 420, 0.6)
    inputs = dict(C=param(V, 'RodCentre', -1100, -200, unreal.LinearColor(0, 0, 0, 0)),
                  Ax=param(V, 'RodAxis', -1100, -50, unreal.LinearColor(0, 0, 1, 0)),
                  HalfLen=param(S, 'RodHalfLength', -1100, 100, 50.0), Turns=param(S, 'Turns', -1100, 180, 9.0),
                  Width=param(S, 'Width', -1100, 260, 0.14), Crossed=param(S, 'Crossed', -1100, 340, 1.0),
                  Rings=param(S, 'Rings', -1100, 420, 6.0), RingWidth=param(S, 'RingWidth', -1100, 500, 0.03))
    pos = mel.create_material_expression(mat, unreal.MaterialExpressionPreSkinnedPosition, -1300, -350)
    interp = mel.create_material_expression(mat, unreal.MaterialExpressionVertexInterpolator, -1150, -350)
    mel.connect_material_expressions(pos, '', interp, '')
    custom = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, -800, -100)
    custom.set_editor_property('code', CODE)
    custom.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    custom.set_editor_property('description', 'PNHelixMask')
    names = ['P'] + list(inputs)
    pins = []
    for n in names:
        pin = unreal.CustomInput()
        pin.set_editor_property('input_name', n)
        pins.append(pin)
    custom.set_editor_property('inputs', pins)
    mel.connect_material_expressions(interp, '', custom, 'P')
    for n, node in inputs.items():
        mel.connect_material_expressions(node, '', custom, n)

    def lerp(a, b, x, y):
        node = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, x, y)
        mel.connect_material_expressions(a, '', node, 'A')
        mel.connect_material_expressions(b, '', node, 'B')
        mel.connect_material_expressions(custom, '', node, 'Alpha')
        return node

    mel.connect_material_property(lerp(base, gold, -100, -400), '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(lerp(rough, gold_rough, -100, 180), '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(custom, '', unreal.MaterialProperty.MP_METALLIC)
    # Raised bands: the engine's height-to-normal on the mask (screen-space derivatives), scaled by Relief.
    ddx = mel.create_material_expression(mat, unreal.MaterialExpressionDDX, -500, 520)
    ddy = mel.create_material_expression(mat, unreal.MaterialExpressionDDY, -500, 600)
    mel.connect_material_expressions(custom, '', ddx, '')
    mel.connect_material_expressions(custom, '', ddy, '')
    xy = mel.create_material_expression(mat, unreal.MaterialExpressionAppendVector, -360, 560)
    mel.connect_material_expressions(ddx, '', xy, 'A')
    mel.connect_material_expressions(ddy, '', xy, 'B')
    scaled = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -240, 560)
    mel.connect_material_expressions(xy, '', scaled, 'A')
    mel.connect_material_expressions(relief, '', scaled, 'B')
    neg = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -120, 560)
    neg.set_editor_property('const_b', -1.0)
    mel.connect_material_expressions(scaled, '', neg, 'A')
    one = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -120, 660)
    one.set_editor_property('r', 1.0)
    nrm = mel.create_material_expression(mat, unreal.MaterialExpressionAppendVector, 0, 600)
    mel.connect_material_expressions(neg, '', nrm, 'A')
    mel.connect_material_expressions(one, '', nrm, 'B')
    norm = mel.create_material_expression(mat, unreal.MaterialExpressionNormalize, 120, 600)
    mel.connect_material_expressions(nrm, '', norm, 'VectorInput')
    mel.connect_material_property(norm, '', unreal.MaterialProperty.MP_NORMAL)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--recipe', required=True)
    args = parser.parse_args()
    recipe_path = Path(args.recipe) if Path(args.recipe).is_absolute() else ROOT / args.recipe
    spec = json.loads(recipe_path.read_text(encoding='utf-8'))
    mesh = unreal.load_asset(spec['mesh'])
    if not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError('mesh missing or not a static mesh: %s' % spec['mesh'])
    master = build_master(spec['master'])
    folder, name = split(spec['instance'])
    if eal.does_asset_exist(folder + '/' + name):
        eal.delete_asset(folder + '/' + name)
    mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    box = mesh.get_bounding_box()
    size = [box.max.x - box.min.x, box.max.y - box.min.y, box.max.z - box.min.z]
    axis = size.index(max(size))
    centre = [(box.max.x + box.min.x) / 2, (box.max.y + box.min.y) / 2, (box.max.z + box.min.z) / 2]
    # The rod axis is the median of the vertices across the rod, not the bounds centre: ornaments on one side shift the
    # bounds, and an off-axis centre makes the bands wider on one side (r_v002l: uneven lattice near the grip).
    centre_source = 'bounds'
    try:
        dyn = unreal.DynamicMesh()
        unreal.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(mesh, dyn, unreal.GeometryScriptCopyMeshFromAssetOptions(),
                                                                    unreal.GeometryScriptMeshReadLOD())
        positions = unreal.GeometryScript_MeshQueries.get_all_vertex_positions(dyn, skip_gaps=False)
        vector_list = positions[0] if isinstance(positions, tuple) else positions
        points = list(vector_list.get_editor_property('list'))
        coords = [[v.x for v in points], [v.y for v in points], [v.z for v in points]]
        for i in range(3):
            if i != axis and coords[i]:
                ordered = sorted(coords[i])
                centre[i] = ordered[len(ordered) // 2]
        centre_source = 'vertex median (%d vertices)' % len(points)
    except Exception as error:  # noqa: BLE001
        centre_source = 'bounds (vertex read failed: %s)' % str(error)[:120]
    vectors = dict(BaseColor=spec.get('base_rgb', [0.012, 0.012, 0.018]), OrnamentColor=spec.get('ornament_rgb', [0.75, 0.52, 0.16]),
                   RodCentre=centre, RodAxis=[float(i == axis) for i in range(3)])
    scalars = dict(RodHalfLength=size[axis] / 2, Turns=spec.get('turns', 9), Width=spec.get('width', 0.14),
                   Crossed=1.0 if spec.get('crossed', True) else 0.0, Rings=spec.get('rings', 6), RingWidth=spec.get('ring_width', 0.03),
                   Roughness=spec.get('roughness', 0.3), OrnamentRoughness=spec.get('ornament_roughness', 0.25), Relief=spec.get('relief', 0.6))
    for key, value in vectors.items():
        mel.set_material_instance_vector_parameter_value(mi, key, unreal.LinearColor(value[0], value[1], value[2], 1))
    for key, value in scalars.items():
        mel.set_material_instance_scalar_parameter_value(mi, key, float(value))
    eal.save_loaded_asset(mi, only_if_is_dirty=False)
    before = [m.get_editor_property('material_interface').get_name() if m.get_editor_property('material_interface') else None
              for m in mesh.get_editor_property('static_materials')]
    for index in range(len(before)):
        mesh.set_material(index, mi)
    eal.save_loaded_asset(mesh, only_if_is_dirty=False)
    out = ROOT / 'Saved' / 'PNCharacterPipeline' / 'prop_ornament'
    out.mkdir(parents=True, exist_ok=True)
    receipt = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), recipe=str(args.recipe), mesh=spec['mesh'], slots_before=before,
                   bounds_size=size, axis='xyz'[axis], centre_source=centre_source, vectors=vectors, scalars=scalars)
    target = out / ('%s-%s.json' % (name, time.strftime('%Y%m%d-%H%M%S')))
    target.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    unreal.log('[PNPropOrnament] %s axis %s size %s centre %s (%s) -> %s ok=True receipt %s' % (mesh.get_name(), 'xyz'[axis], [round(s, 1) for s in size], [round(c, 2) for c in centre], centre_source, name, target))


main()
