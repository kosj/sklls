"""Unreal Editor Python: build the FXKit parametric master materials with MaterialEditingLibrary.

  M_FXKit_ParticleMaster  Translucent / Unlit / two-sided. Niagara sprites, ribbons, mesh particles.
  M_FXKit_MeshFXMaster    Translucent / Unlit / two-sided. Shells, rings, crowns, crystals (UV-flow).
  M_FXKit_DecalMaster     Deferred decal, translucent. Ground scorch / frost / rune reveal.

Usage (editor Python):  py "<path>/unreal_build_fx_master_materials.py" [--apply] [--dest /Game/FXKit/Materials]
                         [--only ParticleMaster,MeshFXMaster,DecalMaster] [--noise /Game/FXKit/Textures/T_x]
Default is DRY RUN (prints the node plan, writes receipt). With --apply each material is created ONLY if
absent, compiled, and only newly created packages are saved. Existing materials are never modified.

Every node/connection is attempted individually and its result recorded in
<Project>/Saved/FXKit/build_master_materials_receipt.json. A failed pin connection is reported, not
silently ignored, so a human can finish the graph with the spec in references/meshes-and-materials.md.

Written offline: NOT yet executed in Unreal. Pin names follow UE5 conventions; the connect helper
tries known alternatives (e.g. "" / "RGB" for a texture sample's first output).
"""
import json
import os
import sys
import time

import unreal

MEL = unreal.MaterialEditingLibrary
WHITE = "/Engine/EngineResources/WhiteSquareTexture"


# ----------------------------------------------------------------------------- helpers
def sampler_for(tex):
    """Match the sampler type to the default texture's compression, otherwise the material fails to compile
    (e.g. a Masks noise texture behind a Color sampler). Instances that swap in a texture of a different
    compression must use the same class of texture."""
    st = unreal.MaterialSamplerType
    try:
        cs = tex.get_editor_property("compression_settings")
        srgb = bool(tex.get_editor_property("srgb"))
    except Exception:  # noqa: BLE001
        return st.SAMPLERTYPE_COLOR
    tc = unreal.TextureCompressionSettings
    if cs == tc.TC_MASKS:
        return st.SAMPLERTYPE_MASKS
    if cs == tc.TC_NORMALMAP:
        return st.SAMPLERTYPE_NORMAL
    if cs == tc.TC_ALPHA:
        return st.SAMPLERTYPE_ALPHA
    if cs == tc.TC_GRAYSCALE:
        return st.SAMPLERTYPE_GRAYSCALE if srgb else st.SAMPLERTYPE_LINEAR_GRAYSCALE
    if cs == tc.TC_HDR:
        return st.SAMPLERTYPE_LINEAR_COLOR
    return st.SAMPLERTYPE_COLOR if srgb else st.SAMPLERTYPE_LINEAR_COLOR


class Graph:
    def __init__(self, mat, log):
        self.m, self.log, self.x = mat, log, 0

    def node(self, cls_name, x, y, **props):
        cls = getattr(unreal, cls_name, None)
        if cls is None:
            self.log.append({"node": cls_name, "ok": False, "error": "class not exposed in this engine"})
            return None
        try:
            n = MEL.create_material_expression(self.m, cls, x, y)
        except Exception as exc:  # noqa: BLE001
            self.log.append({"node": cls_name, "ok": False, "error": repr(exc)})
            return None
        for k, v in props.items():
            try:
                n.set_editor_property(k, v)
            except Exception as exc:  # noqa: BLE001
                self.log.append({"node": cls_name, "prop": k, "ok": False, "error": repr(exc)})
        self.log.append({"node": cls_name, "ok": True, "props": {k: str(v) for k, v in props.items()}})
        return n

    def link(self, a, outs, b, ins):
        if a is None or b is None:
            self.log.append({"link": f"{outs}->{ins}", "ok": False, "error": "missing node"})
            return False
        outs = outs if isinstance(outs, (list, tuple)) else [outs]
        ins = ins if isinstance(ins, (list, tuple)) else [ins]
        for o in outs:
            for i in ins:
                try:
                    if MEL.connect_material_expressions(a, o, b, i):
                        self.log.append({"link": f"{a.get_name()}.{o or '<0>'} -> {b.get_name()}.{i or '<0>'}", "ok": True})
                        return True
                except Exception:  # noqa: BLE001
                    pass
        self.log.append({"link": f"{a.get_name()}.{outs} -> {b.get_name()}.{ins}", "ok": False,
                         "error": "no pin-name combination accepted"})
        return False

    def out(self, a, outs, prop):
        outs = outs if isinstance(outs, (list, tuple)) else [outs]
        for o in outs:
            try:
                if MEL.connect_material_property(a, o, prop):
                    self.log.append({"output": str(prop), "ok": True})
                    return True
            except Exception:  # noqa: BLE001
                pass
        self.log.append({"output": str(prop), "ok": False})
        return False

    def dynp(self, comp, default, x, y, index=0):
        """Read one DynamicParameter channel via HLSL. MaterialExpressionDynamicParameter outputs are
        unnamed, so connect_material_expressions can only reach the first one. Keep a DynamicParameter node
        in the graph (its first output used) so the material declares dynamic-parameter usage."""
        code = f"return GetDynamicParameter(Parameters.Particle, float4({default},{default},{default},{default}), {index}).{comp};"
        return self.node("MaterialExpressionCustom", x, y, code=code,
                         output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                         description=f"FXKit_DynParam_{comp}")

    # small builders -------------------------------------------------------------------------
    def scalar(self, name, default, x, y, group="FXKit"):
        return self.node("MaterialExpressionScalarParameter", x, y, parameter_name=name, default_value=float(default),
                         group=group)

    def vec(self, name, rgba, x, y, group="FXKit"):
        return self.node("MaterialExpressionVectorParameter", x, y, parameter_name=name,
                         default_value=unreal.LinearColor(*rgba), group=group)

    def tex(self, name, path, x, y, group="FXKit", sampler=None):
        t = unreal.load_asset(path) or unreal.load_asset(WHITE)
        props = dict(parameter_name=name, texture=t, group=group,
                     sampler_type=sampler if sampler is not None else sampler_for(t))
        return self.node("MaterialExpressionTextureSampleParameter2D", x, y, **props)

    def texobj(self, name, path, x, y, group="FXKit"):
        t = unreal.load_asset(path) or unreal.load_asset(WHITE)
        return self.node("MaterialExpressionTextureObjectParameter", x, y, parameter_name=name, texture=t, group=group,
                         sampler_type=sampler_for(t))

    def const(self, v, x, y):
        return self.node("MaterialExpressionConstant", x, y, r=float(v))

    def bin(self, cls, a, b, x, y, a_out="", b_out=""):
        n = self.node(cls, x, y)
        self.link(a, a_out, n, "A")
        self.link(b, b_out, n, "B")
        return n

    def mask(self, src, src_out, ch, x, y):
        n = self.node("MaterialExpressionComponentMask", x, y, r=ch == "r", g=ch == "g", b=ch == "b", a=ch == "a")
        self.link(src, src_out, n, "")
        return n

    def switch(self, name, default, t, t_out, f, f_out, x, y):
        n = self.node("MaterialExpressionStaticSwitchParameter", x, y, parameter_name=name, default_value=bool(default),
                      group="FXKit Switches")
        self.link(t, t_out, n, "True")
        self.link(f, f_out, n, "False")
        return n

    def panned_uv(self, uv, tiling, speed, x, y):
        """UV * Tiling(scalar) + Time * Speed(vector param .rg) — explicit math, no Panner pin guessing."""
        mul = self.bin("MaterialExpressionMultiply", uv, tiling, x, y)
        time_n = self.node("MaterialExpressionTime", x, y + 80)
        rg = self.node("MaterialExpressionComponentMask", x + 120, y + 140, r=True, g=True, b=False, a=False)
        self.link(speed, "", rg, "")
        tmul = self.bin("MaterialExpressionMultiply", time_n, rg, x + 240, y + 100)
        return self.bin("MaterialExpressionAdd", mul, tmul, x + 360, y)


FLIPBOOK_HLSL = r"""
// FXKit flipbook motion-vector frame blend (explicit; works with Niagara SubUV via ParticleSubUVProperties).
// MV texture: RG = motion vector encoded 0..1 (0.5 = no motion), in UV units of ONE frame cell.
#if USE_PARTICLE_SUBUVS
float2 UV0 = Parameters.Particle.SubUVCoords[0].xy;
float2 UV1 = Parameters.Particle.SubUVCoords[1].xy;
#else
float2 UV0 = UVIn;
float2 UV1 = UVIn;
#endif
float2 mv0 = (Texture2DSample(MVTex, MVTexSampler, UV0).rg * 2.0 - 1.0) * MVStrength * CellSize;
float2 mv1 = (Texture2DSample(MVTex, MVTexSampler, UV1).rg * 2.0 - 1.0) * MVStrength * CellSize;
float4 a = Texture2DSample(FlipTex, FlipTexSampler, UV0 - mv0 * Blend);
float4 b = Texture2DSample(FlipTex, FlipTexSampler, UV1 + mv1 * (1.0 - Blend));
return lerp(a, b, Blend);
"""


def _set_material_flags(mat, log, domain="surface"):
    def setp(k, v):
        try:
            mat.set_editor_property(k, v)
            log.append({"material_prop": k, "ok": True})
        except Exception as exc:  # noqa: BLE001
            log.append({"material_prop": k, "ok": False, "error": repr(exc)})
    if domain == "decal":
        setp("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
        setp("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        return
    setp("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    setp("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    setp("two_sided", True)
    for k in ("used_with_niagara_sprites", "used_with_niagara_ribbons", "used_with_niagara_mesh_particles"):
        setp(k, True)


# ----------------------------------------------------------------------------- ParticleMaster
def build_particle_master(mat, log, noise_path):
    g = Graph(mat, log)
    uv = g.node("MaterialExpressionTextureCoordinate", -2600, 0)
    # noise A (distortion) and noise B (erosion detail)
    na_til = g.scalar("NoiseA_Tiling", 1.0, -2600, 200)
    na_spd = g.vec("NoiseA_PanSpeed", (0.0, -0.35, 0, 0), -2600, 300)
    na_uv = g.panned_uv(uv, na_til, na_spd, -2400, 200)
    na = g.tex("NoiseTexA", noise_path, -1900, 200)
    g.link(na_uv, "", na, "UVs")
    nb_til = g.scalar("NoiseB_Tiling", 2.0, -2600, 500)
    nb_spd = g.vec("NoiseB_PanSpeed", (0.12, -0.6, 0, 0), -2600, 600)
    nb_uv = g.panned_uv(uv, nb_til, nb_spd, -2400, 500)
    nb = g.tex("NoiseTexB", noise_path, -1900, 500)
    g.link(nb_uv, "", nb, "UVs")
    # UV distortion of the base: uv + (noiseA.r - 0.5) * DistortStrength
    half = g.const(0.5, -1700, 120)
    na_c = g.bin("MaterialExpressionSubtract", na, half, -1650, 200, a_out=["R", "r"])
    dist = g.scalar("DistortStrength", 0.04, -1650, 320)
    dmul = g.bin("MaterialExpressionMultiply", na_c, dist, -1500, 200)
    buv = g.bin("MaterialExpressionAdd", uv, dmul, -1350, 0)
    base = g.tex("BaseTex", WHITE, -1150, -100)
    g.link(buv, "", base, "UVs")
    # flipbook path (SubUV + motion-vector blend, explicit HLSL)
    subuv = g.node("MaterialExpressionParticleSubUVProperties", -1500, -500)
    flip = g.texobj("FlipbookTex", WHITE, -1500, -700)
    mvt = g.texobj("FlipbookMotionVectors", WHITE, -1500, -850)
    mvs = g.scalar("MotionVectorStrength", 1.0, -1500, -350)
    cell = g.vec("FlipbookCellSize", (0.125, 0.125, 0, 0), -1500, -250)
    cell_rg = g.node("MaterialExpressionComponentMask", -1350, -250, r=True, g=True, b=False, a=False)
    g.link(cell, "", cell_rg, "")
    custom = g.node("MaterialExpressionCustom", -1100, -600, code=FLIPBOOK_HLSL,
                    output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT4, description="FXKit_FlipbookMVBlend")
    if custom is not None:
        try:
            ins = []
            for nm in ("FlipTex", "MVTex", "UVIn", "Blend", "MVStrength", "CellSize"):
                ci = unreal.CustomInput()
                ci.set_editor_property("input_name", nm)
                ins.append(ci)
            custom.set_editor_property("inputs", ins)
            log.append({"custom_inputs": "set", "ok": True})
        except Exception as exc:  # noqa: BLE001
            log.append({"custom_inputs": "set", "ok": False, "error": repr(exc)})
        g.link(flip, "", custom, "FlipTex")
        g.link(mvt, "", custom, "MVTex")
        uvin = g.node("MaterialExpressionTextureCoordinate", -1350, -450)
        g.link(uvin, "", custom, "UVIn")
        g.link(subuv, ["Blend", "Blend Alpha"], custom, "Blend")
        g.link(mvs, "", custom, "MVStrength")
        g.link(cell_rg, "", custom, "CellSize")
    src = g.switch("UseFlipbook", False, custom, "", base, ["RGBA", ""], -800, -200)
    density = g.mask(src, "", "a", -650, -100)
    rgb = g.node("MaterialExpressionComponentMask", -650, -250, r=True, g=True, b=True, a=False)
    g.link(src, "", rgb, "")
    # erosion: E from DynamicParameter.Erosion (index 0), softness param
    dyn = g.node("MaterialExpressionDynamicParameter", -1100, 800)
    if dyn is not None:
        try:
            dyn.set_editor_property("param_names", ["Erosion", "EmissiveScale", "Unused2", "Unused3"])
            dyn.set_editor_property("default_value", unreal.LinearColor(0.0, 1.0, 0.0, 0.0))
        except Exception as exc:  # noqa: BLE001
            log.append({"dynamic_param_names": False, "error": repr(exc)})
    soft = g.scalar("ErosionSoftness", 0.15, -1100, 1000)
    ewt = g.scalar("NoiseErosionWeight", 0.6, -1100, 1100)
    one = g.const(1.0, -1100, 650)
    nlerp = g.node("MaterialExpressionLinearInterpolate", -800, 600)
    g.link(one, "", nlerp, "A")
    g.link(nb, ["R", "r"], nlerp, "B")
    g.link(ewt, "", nlerp, "Alpha")
    erode_src = g.bin("MaterialExpressionMultiply", density, nlerp, -600, 450)
    emax = g.bin("MaterialExpressionAdd", dyn, soft, -800, 900, a_out=["Erosion", "Param1", ""])
    sstep = g.node("MaterialExpressionSmoothStep", -450, 600)
    g.link(dyn, ["Erosion", "Param1", ""], sstep, "Min")
    g.link(emax, "", sstep, "Max")
    g.link(erode_src, "", sstep, "Value")
    pcol = g.node("MaterialExpressionParticleColor", -650, 300)
    op = g.bin("MaterialExpressionMultiply", sstep, pcol, -250, 500, b_out=["A", "a"])
    dfd = g.scalar("DepthFadeDistance", 24.0, -250, 700)
    depth = g.node("MaterialExpressionDepthFade", -50, 550)
    g.link(op, "", depth, "Opacity")
    g.link(dfd, "", depth, ["FadeDistance", "Fade Distance"])
    # colour: optional gradient-map LUT (x = eroded density, y = row)
    row = g.scalar("GradientRow", 0.5, -650, -450)
    lut_uv = g.node("MaterialExpressionAppendVector", -450, -450)
    g.link(erode_src, "", lut_uv, "A")
    g.link(row, "", lut_uv, "B")
    lut = g.tex("GradientLUT", WHITE, -300, -450)
    g.link(lut_uv, "", lut, "UVs")
    col = g.switch("UseGradientMap", False, lut, ["RGB", ""], rgb, "", -100, -300)
    tint = g.bin("MaterialExpressionMultiply", col, pcol, 80, -250, b_out=["RGB", ""])
    inten = g.scalar("EmissiveIntensity", 4.0, 80, -100)
    e1 = g.bin("MaterialExpressionMultiply", tint, inten, 250, -250)
    emis_dp = g.dynp("y", 1.0, 250, -150)
    e2 = g.bin("MaterialExpressionMultiply", e1, emis_dp, 400, -250)
    # optional fresnel rim for mesh particles
    fexp = g.scalar("FresnelExponent", 3.0, 250, 0)
    fboost = g.scalar("FresnelBoost", 1.5, 250, 100)
    fres = g.node("MaterialExpressionFresnel", 420, 0)
    g.link(fexp, "", fres, ["ExponentIn", "Exponent"])
    fb = g.bin("MaterialExpressionMultiply", fres, fboost, 560, 0)
    f1 = g.bin("MaterialExpressionAdd", fb, one, 700, 0)
    e3 = g.bin("MaterialExpressionMultiply", e2, f1, 840, -150)
    emissive = g.switch("UseFresnel", False, e3, "", e2, "", 1000, -250)
    g.out(emissive, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    g.out(depth, "", unreal.MaterialProperty.MP_OPACITY)


# ----------------------------------------------------------------------------- MeshFXMaster
def build_mesh_master(mat, log, noise_path):
    g = Graph(mat, log)
    uv = g.node("MaterialExpressionTextureCoordinate", -2200, 0)
    til = g.scalar("Noise_Tiling", 1.0, -2200, 150)
    spd = g.vec("Noise_PanSpeed", (-0.6, 0.0, 0, 0), -2200, 250)  # pan along U = flow direction
    puv = g.panned_uv(uv, til, spd, -2000, 150)
    noise = g.tex("NoiseTex", noise_path, -1500, 150)
    g.link(puv, "", noise, "UVs")
    vcol = g.node("MaterialExpressionVertexColor", -1500, 500)
    dyn = g.node("MaterialExpressionDynamicParameter", -1500, 750)
    if dyn is not None:
        try:
            dyn.set_editor_property("param_names", ["Reveal", "Dissolve", "EmissiveScale", "Unused3"])
            dyn.set_editor_property("default_value", unreal.LinearColor(1.0, 0.0, 1.0, 0.0))
        except Exception as exc:  # noqa: BLE001
            log.append({"dynamic_param_names": False, "error": repr(exc)})
    edge_n = g.scalar("RevealNoiseEdge", 0.25, -1500, 950)
    soft = g.scalar("Softness", 0.12, -1500, 1050)
    half = g.const(0.5, -1300, 300)
    nc = g.bin("MaterialExpressionSubtract", noise, half, -1200, 200, a_out=["R", "r"])
    nce = g.bin("MaterialExpressionMultiply", nc, edge_n, -1050, 300)
    rr = g.bin("MaterialExpressionAdd", vcol, nce, -900, 450, a_out=["R", "r"])
    # reveal: visible where R(+noise) < Reveal  ->  1 - smoothstep(Reveal - soft, Reveal, R)
    rmin = g.bin("MaterialExpressionSubtract", dyn, soft, -900, 750, a_out=["Reveal", "Param1", ""])
    s1 = g.node("MaterialExpressionSmoothStep", -700, 600)
    g.link(rmin, "", s1, "Min")
    g.link(dyn, ["Reveal", "Param1", ""], s1, "Max")
    g.link(rr, "", s1, "Value")
    reveal = g.node("MaterialExpressionOneMinus", -550, 600)
    g.link(s1, "", reveal, "")
    # dissolve: smoothstep(Dissolve, Dissolve + soft, noise)
    diss_dp = g.dynp("y", 0.0, -1100, 950)
    dmax = g.bin("MaterialExpressionAdd", diss_dp, soft, -900, 900)
    s2 = g.node("MaterialExpressionSmoothStep", -700, 850)
    g.link(diss_dp, "", s2, "Min")
    g.link(dmax, "", s2, "Max")
    g.link(noise, ["R", "r"], s2, "Value")
    mask = g.bin("MaterialExpressionMultiply", reveal, s2, -400, 700)
    # V gradient (fade inner/outer edges): sin-like via V*(1-V)*4 with power
    vmask = g.mask(uv, "", "g", -1300, -200)
    onev = g.node("MaterialExpressionOneMinus", -1150, -150)
    g.link(vmask, "", onev, "")
    vv = g.bin("MaterialExpressionMultiply", vmask, onev, -1000, -200)
    four = g.const(4.0, -1000, -80)
    vfade = g.bin("MaterialExpressionMultiply", vv, four, -850, -200)
    useV = g.scalar("EdgeFadeV", 1.0, -850, -60)
    vl = g.node("MaterialExpressionLinearInterpolate", -700, -200)
    one = g.const(1.0, -850, -300)
    g.link(one, "", vl, "A"); g.link(vfade, "", vl, "B"); g.link(useV, "", vl, "Alpha")
    pcol = g.node("MaterialExpressionParticleColor", -400, 300)
    o1 = g.bin("MaterialExpressionMultiply", mask, vl, -250, 600)
    o2 = g.bin("MaterialExpressionMultiply", o1, pcol, -100, 600, b_out=["A", "a"])
    dfd = g.scalar("DepthFadeDistance", 32.0, -100, 800)
    depth = g.node("MaterialExpressionDepthFade", 80, 650)
    g.link(o2, "", depth, "Opacity")
    g.link(dfd, "", depth, ["FadeDistance", "Fade Distance"])
    tint = g.vec("Tint", (0.35, 0.6, 1.0, 1.0), -400, -400)
    inten = g.scalar("EmissiveIntensity", 3.0, -400, -280)
    c1 = g.bin("MaterialExpressionMultiply", tint, pcol, -200, -350, a_out=["RGB", ""], b_out=["RGB", ""])
    c2 = g.bin("MaterialExpressionMultiply", c1, inten, -50, -350)
    emis_dp = g.dynp("z", 1.0, -50, -250)
    c3 = g.bin("MaterialExpressionMultiply", c2, emis_dp, 100, -350)
    fexp = g.scalar("FresnelExponent", 2.5, 100, -150)
    fboost = g.scalar("FresnelBoost", 2.0, 100, -50)
    fres = g.node("MaterialExpressionFresnel", 260, -150)
    g.link(fexp, "", fres, ["ExponentIn", "Exponent"])
    fb = g.bin("MaterialExpressionMultiply", fres, fboost, 400, -150)
    f1 = g.bin("MaterialExpressionAdd", fb, one, 540, -150)
    c4 = g.bin("MaterialExpressionMultiply", c3, f1, 680, -300)
    # erosion edge glow: highlight where mask is between 0 and 1
    eg = g.scalar("ErosionEdgeGlow", 2.0, 400, 200)
    om = g.node("MaterialExpressionOneMinus", 400, 300)
    g.link(mask, "", om, "")
    band = g.bin("MaterialExpressionMultiply", mask, om, 550, 300)
    band4 = g.bin("MaterialExpressionMultiply", band, four, 680, 300)
    glow = g.bin("MaterialExpressionMultiply", band4, eg, 820, 250)
    g1 = g.bin("MaterialExpressionAdd", glow, one, 950, 200)
    emissive = g.bin("MaterialExpressionMultiply", c4, g1, 1100, -200)
    g.out(emissive, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    g.out(depth, "", unreal.MaterialProperty.MP_OPACITY)


# ----------------------------------------------------------------------------- DecalMaster
def build_decal_master(mat, log, noise_path):
    g = Graph(mat, log)
    uv = g.node("MaterialExpressionTextureCoordinate", -1800, 0)
    decal = g.tex("DecalMask", WHITE, -1400, -300)
    g.link(uv, "", decal, "UVs")
    til = g.scalar("Noise_Tiling", 3.0, -1800, 200)
    spd = g.vec("Noise_PanSpeed", (0.0, 0.0, 0, 0), -1800, 300)
    puv = g.panned_uv(uv, til, spd, -1600, 200)
    noise = g.tex("NoiseTex", noise_path, -1200, 200)
    g.link(puv, "", noise, "UVs")
    # radial distance from centre, 0 at centre -> 1 at edge
    c = g.node("MaterialExpressionConstant2Vector", -1600, 500, r=0.5, g=0.5)
    d = g.bin("MaterialExpressionSubtract", uv, c, -1450, 450)
    ln = g.node("MaterialExpressionLength", -1300, 450)
    g.link(d, "", ln, "")
    two = g.const(2.0, -1300, 550)
    r = g.bin("MaterialExpressionMultiply", ln, two, -1150, 450)
    half = g.const(0.5, -1150, 300)
    nc = g.bin("MaterialExpressionSubtract", noise, half, -1000, 250, a_out=["R", "r"])
    edge = g.scalar("RevealNoiseEdge", 0.3, -1000, 350)
    nce = g.bin("MaterialExpressionMultiply", nc, edge, -850, 300)
    rn = g.bin("MaterialExpressionAdd", r, nce, -700, 400)
    reveal = g.scalar("Reveal", 1.0, -700, 550)       # 0 = nothing, 1 = full radius (+noise)
    soft = g.scalar("Softness", 0.1, -700, 650)
    rmin = g.bin("MaterialExpressionSubtract", reveal, soft, -550, 600)
    s = g.node("MaterialExpressionSmoothStep", -400, 450)
    g.link(rmin, "", s, "Min"); g.link(reveal, "", s, "Max"); g.link(rn, "", s, "Value")
    inv = g.node("MaterialExpressionOneMinus", -250, 450)
    g.link(s, "", inv, "")
    fade = g.scalar("Fade", 1.0, -250, 600)
    m1 = g.bin("MaterialExpressionMultiply", inv, decal, -100, 350, b_out=["A", "a"])
    op = g.bin("MaterialExpressionMultiply", m1, fade, 50, 400)
    base = g.vec("BaseTint", (0.05, 0.03, 0.02, 1.0), -400, -400)
    bc = g.bin("MaterialExpressionMultiply", base, decal, -200, -350, a_out=["RGB", ""], b_out=["RGB", ""])
    etint = g.vec("EmissiveTint", (1.0, 0.35, 0.05, 1.0), -400, -150)
    eint = g.scalar("EmissiveIntensity", 2.0, -400, -40)
    # emissive glows on the reveal edge (band) — embers / frost rim
    om = g.node("MaterialExpressionOneMinus", -100, 0)
    g.link(inv, "", om, "")
    band = g.bin("MaterialExpressionMultiply", inv, om, 50, 0)
    e1 = g.bin("MaterialExpressionMultiply", etint, eint, -200, -120, a_out=["RGB", ""])
    e2 = g.bin("MaterialExpressionMultiply", e1, band, 200, -100)
    g.out(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    g.out(e2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    g.out(op, "", unreal.MaterialProperty.MP_OPACITY)


BUILDERS = {
    "ParticleMaster": ("M_FXKit_ParticleMaster", "surface", build_particle_master),
    "MeshFXMaster": ("M_FXKit_MeshFXMaster", "surface", build_mesh_master),
    "DecalMaster": ("M_FXKit_DecalMaster", "decal", build_decal_master),
}


def main(argv):
    replace = False
    apply_, dest, only, noise = False, "/Game/FXKit/Materials", "", "/Game/FXKit/Textures/T_FX_Noise_PerlinFBM"
    it = iter(argv)
    for a in it:
        if a == "--apply":
            apply_ = True
        elif a == "--dest":
            dest = next(it, dest)
        elif a == "--only":
            only = next(it, "")
        elif a == "--noise":
            noise = next(it, noise)
        elif a == "--replace":
            replace = True
    receipt = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "engine": unreal.SystemLibrary.get_engine_version(),
               "apply": apply_, "dest": dest, "noise_texture": noise,
               "noise_texture_found": unreal.EditorAssetLibrary.does_asset_exist(noise), "materials": []}
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    for key, (name, domain, fn) in BUILDERS.items():
        if only and key not in only.split(","):
            continue
        path = f"{dest}/{name}"
        entry = {"material": path, "log": []}
        if unreal.EditorAssetLibrary.does_asset_exist(path) and apply_ and replace:
            # only the FXKit master names in dest are ever deleted; referencers would block the delete
            entry["deleted_existing"] = bool(unreal.EditorAssetLibrary.delete_asset(path))
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            entry["action"] = "exists-untouched"
        elif not apply_:
            entry["action"] = "dry-run (would create)"
        else:
            mat = tools.create_asset(name, dest, unreal.Material, unreal.MaterialFactoryNew())
            _set_material_flags(mat, entry["log"], domain)
            fn(mat, entry["log"], noise)
            try:
                MEL.layout_material_expressions(mat)
            except Exception:  # noqa: BLE001
                pass
            try:
                MEL.recompile_material(mat)
                entry["log"].append({"recompile": True})
            except Exception as exc:  # noqa: BLE001
                entry["log"].append({"recompile": False, "error": repr(exc)})
            entry["saved"] = bool(unreal.EditorAssetLibrary.save_loaded_asset(mat))
            entry["action"] = "created"
        entry["failed_steps"] = sum(1 for s in entry["log"] if s.get("ok") is False)
        receipt["materials"].append(entry)
    out_dir = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "FXKit")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "build_master_materials_receipt.json")
    with open(out, "w", encoding="utf-8") as fp:
        json.dump(receipt, fp, indent=2, ensure_ascii=False, default=str)
    unreal.log(f"[FXKit] master materials apply={apply_}; " +
               ", ".join(f"{m['material'].split('/')[-1]}:{m['action']}:{m['failed_steps']} failed"
                         for m in receipt["materials"]) + f"; receipt {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
