"""Textured garment materials (Unreal Python; imported by PNBuildGarmentClothV001.py --textures <dir>).

Two masters under /Game/Characters/ElementalMage/Costume/Materials (re-created when MASTER_VERSION changes):
  M_PNGarmentCloth_V2  UV0 (metres): twill weave normal (WeaveTiling per m) + tone-on-tone damask (DamaskTiling per m,
                       DamaskStrength, DamaskTint) + grazing sheen; BaseColor/Roughness/Specular/Sheen parameters.
  M_PNGarmentTrim_V2   UV1 (U metres along the edge, V 0..1 across the band): embroidered border normal + mask:
                       R thread -> bright gold, G cord -> bright gold, B bead -> BeadColor; base = darker gold.
Textures (from garment/pn_fabric_textures.py) are imported as non-virtual 2D textures (the project auto-imports large
textures as virtual textures, which script-made samplers then fail to read).
"""
import unreal

FOLDER = '/Game/Characters/ElementalMage/Costume'
MAT_FOLDER = FOLDER + '/Materials'
TEX_FOLDER = FOLDER + '/Textures'
MASTER_VERSION = 'V3'   # V3 (2026-11-22): gold embroidery layer on the cloth master, leather master with leg ornaments
NORMAL_TEXTURES = ('T_PNFabric_Weave_N', 'T_PNFabric_Border_N', 'T_PNFabric_Leather_N')
mel = unreal.MaterialEditingLibrary


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def import_textures(folder):
    tasks = []
    from pathlib import Path
    for png in sorted(Path(folder).glob('*.png')):
        task = unreal.AssetImportTask()
        task.filename = str(png)
        task.destination_path = TEX_FOLDER
        task.destination_name = png.stem
        task.replace_existing = True
        task.automated = True
        task.save = False
        tasks.append(task)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    out = {}
    for task in tasks:
        name = Path(task.filename).stem
        tex = unreal.load_asset(TEX_FOLDER + '/' + name)
        if tex is None:
            raise RuntimeError('texture import failed: ' + task.filename)
        tex.set_editor_property('virtual_texture_streaming', False)
        tex.set_editor_property('srgb', False)
        if name in NORMAL_TEXTURES:
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
        else:
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
        unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
        out[name] = tex
    return out


def _new_material(name):
    path = MAT_FOLDER + '/' + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT_FOLDER, unreal.Material, unreal.MaterialFactoryNew())


def _param(mat, cls, name, x, y, default):
    node = mel.create_material_expression(mat, cls, x, y)
    node.set_editor_property('parameter_name', name)
    node.set_editor_property('default_value', default)
    return node


def _sample(mat, tex, x, y, normal):
    node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, x, y)
    node.set_editor_property('texture', tex)
    # TC_Masks textures need the Masks sampler (LinearColor fails to compile: 'should be Masks', 2026-11-18)
    node.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal else unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    return node


def _uv(mat, index, x, y, tiling_node=None, u_tiling=1.0, v_tiling=1.0):
    coord = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, x, y)
    coord.set_editor_property('coordinate_index', index)
    coord.set_editor_property('u_tiling', u_tiling)
    coord.set_editor_property('v_tiling', v_tiling)
    if tiling_node is None:
        return coord
    mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, x + 160, y)
    mel.connect_material_expressions(coord, '', mul, 'A')
    mel.connect_material_expressions(tiling_node, '', mul, 'B')
    return mul


def _finish(mat):
    for usage in (unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, unreal.MaterialUsage.MATUSAGE_CLOTHING):
        mel.set_material_usage(mat, usage)
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def cloth_master(textures):
    mat = _new_material('M_PNGarmentCloth_' + MASTER_VERSION)
    base = _param(mat, unreal.MaterialExpressionVectorParameter, 'BaseColor', -900, -300, unreal.LinearColor(0.5, 0.5, 0.5, 1))
    tint = _param(mat, unreal.MaterialExpressionVectorParameter, 'DamaskTint', -900, -150, unreal.LinearColor(0.7, 0.7, 0.9, 1))
    strength = _param(mat, unreal.MaterialExpressionScalarParameter, 'DamaskStrength', -900, -60, 0.25)
    damask_tiling = _param(mat, unreal.MaterialExpressionScalarParameter, 'DamaskTiling', -1300, 0, 2.5)
    weave_tiling = _param(mat, unreal.MaterialExpressionScalarParameter, 'WeaveTiling', -1300, 250, 10.0)
    rough = _param(mat, unreal.MaterialExpressionScalarParameter, 'Roughness', -600, 120, 0.7)
    spec = _param(mat, unreal.MaterialExpressionScalarParameter, 'Specular', -600, 200, 0.4)
    sheen = _param(mat, unreal.MaterialExpressionScalarParameter, 'Sheen', -600, -420, 0.25)
    damask = _sample(mat, textures['T_PNFabric_Damask_M'], -700, 0, False)
    mel.connect_material_expressions(_uv(mat, 0, -1150, 0, damask_tiling), '', damask, 'UVs')
    weave = _sample(mat, textures['T_PNFabric_Weave_N'], -700, 250, True)
    mel.connect_material_expressions(_uv(mat, 0, -1150, 250, weave_tiling), '', weave, 'UVs')
    tinted = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -600, -220)
    mel.connect_material_expressions(base, '', tinted, 'A')
    mel.connect_material_expressions(tint, '', tinted, 'B')
    alpha = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -500, -40)
    mel.connect_material_expressions(damask, 'R', alpha, 'A')
    mel.connect_material_expressions(strength, '', alpha, 'B')
    lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -380, -260)
    mel.connect_material_expressions(base, '', lerp, 'A')
    mel.connect_material_expressions(tinted, '', lerp, 'B')
    mel.connect_material_expressions(alpha, '', lerp, 'Alpha')
    fres = mel.create_material_expression(mat, unreal.MaterialExpressionFresnel, -600, -500)
    sheen_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -380, -460)
    mel.connect_material_expressions(fres, '', sheen_mul, 'A')
    mel.connect_material_expressions(sheen, '', sheen_mul, 'B')
    sheen_col = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -250, -400)
    mel.connect_material_expressions(lerp, '', sheen_col, 'A')
    mel.connect_material_expressions(sheen_mul, '', sheen_col, 'B')
    add = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, -120, -300)
    mel.connect_material_expressions(lerp, '', add, 'A')
    mel.connect_material_expressions(sheen_col, '', add, 'B')
    # Gold embroidery (V3): mask texture parameter (R motifs + G dots; stars by default, an instance may use the damask),
    # UV0 metres * EmbroideryTiling; strength 0 = plain cloth.
    emb_color = _param(mat, unreal.MaterialExpressionVectorParameter, 'EmbroideryColor', 100, -520, unreal.LinearColor(0.75, 0.52, 0.16, 1))
    emb_strength = _param(mat, unreal.MaterialExpressionScalarParameter, 'EmbroideryStrength', 100, -420, 0.0)
    emb_tiling = _param(mat, unreal.MaterialExpressionScalarParameter, 'EmbroideryTiling', -200, -700, 1.7)
    emb = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, 100, -700)
    emb.set_editor_property('parameter_name', 'EmbroideryMask')
    emb.set_editor_property('texture', textures['T_PNFabric_Stars_M'])
    emb.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    mel.connect_material_expressions(_uv(mat, 0, -50, -700, emb_tiling), '', emb, 'UVs')
    emb_sum = mel.create_material_expression(mat, unreal.MaterialExpressionMax, 300, -650)
    mel.connect_material_expressions(emb, 'R', emb_sum, 'A')
    mel.connect_material_expressions(emb, 'G', emb_sum, 'B')
    emb_alpha = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 440, -600)
    mel.connect_material_expressions(emb_sum, '', emb_alpha, 'A')
    mel.connect_material_expressions(emb_strength, '', emb_alpha, 'B')
    emb_sat = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, 560, -600)
    mel.connect_material_expressions(emb_alpha, '', emb_sat, '')
    color = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 700, -400)
    mel.connect_material_expressions(add, '', color, 'A')
    mel.connect_material_expressions(emb_color, '', color, 'B')
    mel.connect_material_expressions(emb_sat, '', color, 'Alpha')
    thread_rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, 560, 60)
    thread_rough.set_editor_property('r', 0.32)
    rough_out = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 700, 100)
    mel.connect_material_expressions(rough, '', rough_out, 'A')
    mel.connect_material_expressions(thread_rough, '', rough_out, 'B')
    mel.connect_material_expressions(emb_sat, '', rough_out, 'Alpha')
    mel.connect_material_property(color, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(rough_out, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(emb_sat, '', unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(spec, '', unreal.MaterialProperty.MP_SPECULAR)
    mel.connect_material_property(weave, 'RGB', unreal.MaterialProperty.MP_NORMAL)
    return _finish(mat)


def projected_master(name, textures, detail_name, grain_name, half_width_cm, top_cm, grain_tiling_default):
    """Leather for body-derived wear (trousers, boots): pebble grain normal on UV0 * GrainTiling, and gold leg ornaments
    projected from the front with the pre-skinned position (u = x across both legs +-26 cm, v = height 0..106 cm):
    mask R shows on the front only (lacing, buckles, knee star), G on front and back (small stars, seam stitches)."""
    mat = _new_material(name + '_' + MASTER_VERSION)
    base = _param(mat, unreal.MaterialExpressionVectorParameter, 'BaseColor', -300, -400, unreal.LinearColor(0.012, 0.012, 0.014, 1))
    gold = _param(mat, unreal.MaterialExpressionVectorParameter, 'OrnamentColor', -300, -250, unreal.LinearColor(0.75, 0.52, 0.16, 1))
    strength = _param(mat, unreal.MaterialExpressionScalarParameter, 'OrnamentStrength', -300, -120, 1.0)
    # Mask G: a second colour on both sides (leather: the same gold; blouse: tone-on-tone tucks and seams).
    second = _param(mat, unreal.MaterialExpressionVectorParameter, 'SecondaryColor', -300, -700, unreal.LinearColor(0.75, 0.52, 0.16, 1))
    second_strength = _param(mat, unreal.MaterialExpressionScalarParameter, 'SecondaryStrength', -300, -600, 1.0)
    second_metal = _param(mat, unreal.MaterialExpressionScalarParameter, 'SecondaryMetallic', -300, -520, 1.0)
    rough = _param(mat, unreal.MaterialExpressionScalarParameter, 'Roughness', -300, 200, 0.32)
    grain_tiling = _param(mat, unreal.MaterialExpressionScalarParameter, 'GrainTiling', -1300, 500, grain_tiling_default)
    pos = mel.create_material_expression(mat, unreal.MaterialExpressionPreSkinnedPosition, -1500, -100)

    def channel(src, name, x, y):
        m = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, x, y)
        for c in 'rgba':
            m.set_editor_property(c, c == name)
        mel.connect_material_expressions(src, '', m, '')
        return m

    def affine(src, scale, offset, x, y):
        mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, x, y)
        mul.set_editor_property('const_b', scale)
        mel.connect_material_expressions(src, '', mul, 'A')
        add = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, x + 140, y)
        add.set_editor_property('const_b', offset)
        mel.connect_material_expressions(mul, '', add, 'A')
        return add

    u = affine(channel(pos, 'r', -1350, -160), 0.5 / half_width_cm, 0.5, -1200, -160)
    v = affine(channel(pos, 'b', -1350, -40), -1.0 / top_cm, 1.0, -1200, -40)
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionAppendVector, -900, -100)
    mel.connect_material_expressions(u, '', uv, 'A')
    mel.connect_material_expressions(v, '', uv, 'B')
    # Pre-skinned inputs exist only in the vertex shader: pass them through vertex interpolators (compile error otherwise).
    uv_vs = uv
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionVertexInterpolator, -820, -100)
    mel.connect_material_expressions(uv_vs, '', uv, '')
    detail = _sample(mat, textures[detail_name], -750, -100, False)
    mel.connect_material_expressions(uv, '', detail, 'UVs')
    nrm = mel.create_material_expression(mat, unreal.MaterialExpressionPreSkinnedNormal, -1500, 150)
    ny_vs = channel(nrm, 'g', -1350, 150)
    ny = mel.create_material_expression(mat, unreal.MaterialExpressionVertexInterpolator, -1280, 150)
    mel.connect_material_expressions(ny_vs, '', ny, '')
    facing = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -1200, 150)
    facing.set_editor_property('const_b', 3.0)
    mel.connect_material_expressions(ny, '', facing, 'A')
    front = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, -1050, 120)
    mel.connect_material_expressions(facing, '', front, '')
    absn = mel.create_material_expression(mat, unreal.MaterialExpressionAbs, -1050, 220)
    mel.connect_material_expressions(facing, '', absn, '')
    both = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, -920, 220)
    mel.connect_material_expressions(absn, '', both, '')
    r_front = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -560, -60)
    mel.connect_material_expressions(detail, 'R', r_front, 'A')
    mel.connect_material_expressions(front, '', r_front, 'B')
    g_both = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -560, 60)
    mel.connect_material_expressions(detail, 'G', g_both, 'A')
    mel.connect_material_expressions(both, '', g_both, 'B')
    def scaled_mask(src, amount, x, y):
        mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, x, y)
        mel.connect_material_expressions(src, '', mul, 'A')
        mel.connect_material_expressions(amount, '', mul, 'B')
        sat = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, x + 140, y)
        mel.connect_material_expressions(mul, '', sat, '')
        return sat

    mask_r = scaled_mask(r_front, strength, -420, -60)
    mask_g = scaled_mask(g_both, second_strength, -420, 60)
    under = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -120, -420)
    mel.connect_material_expressions(base, '', under, 'A')
    mel.connect_material_expressions(second, '', under, 'B')
    mel.connect_material_expressions(mask_g, '', under, 'Alpha')
    color = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 0, -300)
    mel.connect_material_expressions(under, '', color, 'A')
    mel.connect_material_expressions(gold, '', color, 'B')
    mel.connect_material_expressions(mask_r, '', color, 'Alpha')
    g_metal = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -120, 80)
    mel.connect_material_expressions(mask_g, '', g_metal, 'A')
    mel.connect_material_expressions(second_metal, '', g_metal, 'B')
    mask = mel.create_material_expression(mat, unreal.MaterialExpressionMax, -20, 40)
    mel.connect_material_expressions(mask_r, '', mask, 'A')
    mel.connect_material_expressions(g_metal, '', mask, 'B')
    gold_rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -160, 260)
    gold_rough.set_editor_property('r', 0.28)
    rough_out = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 0, 200)
    mel.connect_material_expressions(rough, '', rough_out, 'A')
    mel.connect_material_expressions(gold_rough, '', rough_out, 'B')
    mel.connect_material_expressions(mask, '', rough_out, 'Alpha')
    grain = _sample(mat, textures[grain_name], -700, 500, True)
    mel.connect_material_expressions(_uv(mat, 0, -1150, 500, grain_tiling), '', grain, 'UVs')
    mel.connect_material_property(color, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(rough_out, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(mask, '', unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(grain, 'RGB', unreal.MaterialProperty.MP_NORMAL)
    return _finish(mat)


def trim_master(textures):
    mat = _new_material('M_PNGarmentTrim_' + MASTER_VERSION)
    gold = _param(mat, unreal.MaterialExpressionVectorParameter, 'BaseColor', -900, -300, unreal.LinearColor(0.6, 0.4, 0.1, 1))
    dark = _param(mat, unreal.MaterialExpressionScalarParameter, 'GroundDarken', -900, -200, 0.45)
    bead_color = _param(mat, unreal.MaterialExpressionVectorParameter, 'BeadColor', -900, -100, unreal.LinearColor(0.01, 0.06, 0.55, 1))
    length = _param(mat, unreal.MaterialExpressionScalarParameter, 'BorderRepeatPerM', -1400, 100, 4.2)
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1400, 200)
    uv.set_editor_property('coordinate_index', 1)
    mask_u = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1250, 150)
    mask_u.set_editor_property('r', True); mask_u.set_editor_property('g', False)
    mask_v = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1250, 260)
    mask_v.set_editor_property('r', False); mask_v.set_editor_property('g', True)
    mel.connect_material_expressions(uv, '', mask_u, '')
    mel.connect_material_expressions(uv, '', mask_v, '')
    u_scaled = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -1100, 150)
    mel.connect_material_expressions(mask_u, '', u_scaled, 'A')
    mel.connect_material_expressions(length, '', u_scaled, 'B')
    clamp_v = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, -1100, 260)
    mel.connect_material_expressions(mask_v, '', clamp_v, '')
    coords = mel.create_material_expression(mat, unreal.MaterialExpressionAppendVector, -950, 200)
    mel.connect_material_expressions(u_scaled, '', coords, 'A')
    mel.connect_material_expressions(clamp_v, '', coords, 'B')
    normal = _sample(mat, textures['T_PNFabric_Border_N'], -750, 300, True)
    mask = _sample(mat, textures['T_PNFabric_Border_M'], -750, 50, False)
    mel.connect_material_expressions(coords, '', normal, 'UVs')
    mel.connect_material_expressions(coords, '', mask, 'UVs')
    raised = mel.create_material_expression(mat, unreal.MaterialExpressionMax, -560, 0)
    mel.connect_material_expressions(mask, 'R', raised, 'A')
    mel.connect_material_expressions(mask, 'G', raised, 'B')
    ground = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -560, -250)
    mel.connect_material_expressions(gold, '', ground, 'A')
    mel.connect_material_expressions(dark, '', ground, 'B')
    metal_col = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -400, -200)
    mel.connect_material_expressions(ground, '', metal_col, 'A')
    mel.connect_material_expressions(gold, '', metal_col, 'B')
    mel.connect_material_expressions(raised, '', metal_col, 'Alpha')
    with_bead = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -250, -150)
    mel.connect_material_expressions(metal_col, '', with_bead, 'A')
    mel.connect_material_expressions(bead_color, '', with_bead, 'B')
    mel.connect_material_expressions(mask, 'B', with_bead, 'Alpha')
    rough = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -250, 0)
    r_lo = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 40); r_lo.set_editor_property('r', 0.48)
    r_hi = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 90); r_hi.set_editor_property('r', 0.26)
    mel.connect_material_expressions(r_lo, '', rough, 'A')
    mel.connect_material_expressions(r_hi, '', rough, 'B')
    mel.connect_material_expressions(raised, '', rough, 'Alpha')
    metal = mel.create_material_expression(mat, unreal.MaterialExpressionOneMinus, -250, 120)
    mel.connect_material_expressions(mask, 'B', metal, '')
    mel.connect_material_property(with_bead, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(metal, '', unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(normal, 'RGB', unreal.MaterialProperty.MP_NORMAL)
    return _finish(mat)


def leather_master(textures):
    """Trousers / boots / gloves: pebble grain + leg ornaments projected over x +-26 cm, height 0..106 cm."""
    return projected_master('M_PNGarmentLeather', textures, 'T_PNLeg_Detail_M', 'T_PNFabric_Leather_N', 26.0, 106.0, 45.0)


def top_master(textures):
    """Blouse (body-derived): weave + buttons, pintucks and yoke embroidery projected over x +-26 cm, height 0..160 cm."""
    return projected_master('M_PNGarmentTop', textures, 'T_PNTop_Detail_M', 'T_PNFabric_Weave_N', 26.0, 160.0, 140.0)


ZONE_PARAMS = {   # per recipe zone: master kind + scalar overrides (display colours come from the recipe)
    'outer_indigo': ('cloth', dict(Roughness=0.72, Specular=0.35, Sheen=0.35, DamaskStrength=0.35, WeaveTiling=10.0, DamaskTiling=2.2)),
    'lining_violet': ('cloth', dict(Roughness=0.55, Specular=0.45, Sheen=0.25, DamaskStrength=0.0, WeaveTiling=14.0)),
    # V3 (2026-11-22 user: the white top is a flat single colour): stronger tone-on-tone damask + small gold stars.
    'silk_ivory': ('cloth', dict(Roughness=0.42, Specular=0.55, Sheen=0.3, DamaskStrength=0.5, WeaveTiling=16.0, DamaskTiling=5.0,
                                 EmbroideryStrength=0.6, EmbroideryTiling=5.0)),
    'gold_trim': ('trim', dict(GroundDarken=0.4, BorderRepeatPerM=4.2)),
    # Costume V002 (user reference 2026-11-22): navy cloak with gold star embroidery, ivory lining with a gold damask,
    # black leather-like corset.
    'cloak_navy': ('cloth', dict(Roughness=0.7, Specular=0.35, Sheen=0.4, DamaskStrength=0.3, WeaveTiling=10.0, DamaskTiling=2.2,
                                 EmbroideryStrength=1.0, EmbroideryTiling=1.7)),
    'lining_ivory': ('cloth', dict(Roughness=0.5, Specular=0.5, Sheen=0.3, DamaskStrength=0.0, WeaveTiling=16.0,
                                   EmbroideryStrength=0.7, EmbroideryTiling=3.0), dict(EmbroideryMask='T_PNFabric_Damask_M')),
    'corset_laced': ('cloth', dict(Roughness=0.36, Specular=0.5, Sheen=0.15, DamaskStrength=0.0, WeaveTiling=22.0,
                                   EmbroideryStrength=1.0, EmbroideryTiling=16.0), dict(EmbroideryMask='T_PNFabric_Straps_M')),
    'corset_black': ('cloth', dict(Roughness=0.38, Specular=0.5, Sheen=0.15, DamaskStrength=0.0, WeaveTiling=22.0)),
}


def zone_instance(masters, zone, rgb, cache):
    if zone in cache:
        return cache[zone]
    spec = ZONE_PARAMS.get(zone, ('cloth', {}))
    kind, scalars, texture_params = spec[0], spec[1], (spec[2] if len(spec) > 2 else {})
    name = 'MI_PNGarment%s_%s' % (MASTER_VERSION, ''.join(p.title() for p in zone.split('_')))
    path = MAT_FOLDER + '/' + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT_FOLDER, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, masters[kind])
    mel.set_material_instance_vector_parameter_value(mi, 'BaseColor', unreal.LinearColor(*[srgb_to_linear(c) for c in rgb], 1.0))
    for key, value in scalars.items():
        mel.set_material_instance_scalar_parameter_value(mi, key, value)
    for key, name in texture_params.items():
        mel.set_material_instance_texture_parameter_value(mi, key, unreal.load_asset(TEX_FOLDER + '/' + name))
    unreal.EditorAssetLibrary.save_loaded_asset(mi, only_if_is_dirty=False)
    cache[zone] = mi
    return mi
