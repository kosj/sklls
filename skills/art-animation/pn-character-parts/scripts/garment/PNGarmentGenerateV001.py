"""Costume recipe -> garment meshes (UE cm, ready for PNBuildGarmentClothV001.py). System Python + numpy.

    python SkillPackages/pn-character-parts/scripts/garment/PNGarmentGenerateV001.py --reference <Saved/PNCharacterReference/...> \
        --recipe Docs/Characters/CHR_002_ElementalMage/AAA/PNMageCostumeRecipeV002.json --out Saved/PNMageCostume/P3/garments_<tag>

For every recipe "garments" entry writes <out>/<Garment>.garment.json:
  verts (UE cm), tris (UE winding, outward), tri_mats (recipe slot ids), uv0 (metres: u = arc along hem, v = depth),
  pin (0 = skinned/kinematic .. 1 = free), max_distance_cm, material_slots, report.
Layers are built inner -> outer in recipe order on one occupancy grid, so outer garments clear inner ones.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pn_garment_core as core  # noqa: E402


def to_ue(verts_blender):
    v = np.asarray(verts_blender, dtype=float) * 100.0
    v[:, 1] *= -1.0
    return v


def pin_weights(depth, pin_band, pin_ramp):
    w = np.clip((depth - pin_band) / max(pin_ramp, 1e-6), 0.0, 1.0)
    return w ** 1.25


def orient_outward(verts, tris, axis_points):
    """Flip the layer's winding so most face normals point away from its axis (per-vertex axis points: the body's vertical
    axis for torso layers, the arm chain for sleeves). Returns tris and the share that agreed."""
    a, b, c = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    normals = np.cross(b - a, c - a)
    centroids = (a + b + c) / 3.0
    centres = (axis_points[tris[:, 0]] + axis_points[tris[:, 1]] + axis_points[tris[:, 2]]) / 3.0
    outward = np.einsum('ij,ij->i', normals, centroids - centres) > 0
    if outward.mean() < 0.5:
        tris = tris[:, [0, 2, 1]]
    return tris, float(max(outward.mean(), 1 - outward.mean()))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--reference', required=True)
    parser.add_argument('--recipe', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    recipe_path = Path(args.recipe)
    recipe = json.loads(recipe_path.read_text(encoding='utf-8'))
    ref = core.Reference(args.reference)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    hidden = recipe.get('hide_current_parts', [])
    occ = core.Occupancy(ref, ref.parts(recipe.get('occupancy_parts', ['Body']), hidden))
    slit_top = ref.height(recipe['slit_top']) if recipe.get('slit_top') else None
    built = {}
    for layer in recipe['layers']:
        sleeve_points = ref.parts(layer.get('occupancy_parts', ['Body']), hidden) if layer['kind'] == 'sleeve' else None
        surface = core.build_layer(ref, occ, layer, sleeve_points)
        mesh = core.to_mesh(surface, layer.get('slits', []), slit_top, ref)
        built[layer['name']] = (layer, surface, mesh)
    summary = dict(recipe=str(recipe_path), recipe_sha256=hashlib.sha256(recipe_path.read_bytes()).hexdigest(),
                   reference=str(ref.folder), floor_ue_cm=ref.floor * 100.0, garments={})
    for name, spec in recipe['garments'].items():
        verts, tris, mats, uvs, uv1s, pins = [], [], [], [], [], []
        reports, shares = [], []
        for layer_name in spec['layers']:
            layer, surface, mesh = built[layer_name]
            base = sum(len(v) for v in verts)
            layer_tris, share = orient_outward(to_ue(mesh['verts']), mesh['tris'], to_ue(mesh['axis']))
            shares.append(share)
            verts.append(mesh['verts'])
            tris.append(layer_tris + base)
            mats.append(mesh['tri_mats'])
            uvs.append(mesh['uv'])
            uv1s.append(mesh['uv1'])
            rigid = layer['kind'] == 'band'
            pins.append(np.zeros(len(mesh['verts'])) if rigid else pin_weights(mesh['depth'], spec['pin_band'], spec['pin_ramp']))
            reports.append(surface['report'])
        v = to_ue(np.vstack(verts))
        t, outward_share = np.vstack(tris), float(min(shares))
        w = np.concatenate(pins)
        lo, hi = spec['max_distance_cm']
        data = dict(garment=name, verts=np.round(v, 4).tolist(), tris=t.tolist(), tri_mats=np.concatenate(mats).tolist(),
                    uv0=np.round(np.vstack(uvs), 5).tolist(), uv1=np.round(np.vstack(uv1s), 5).tolist(), pin=np.round(w, 5).tolist(),
                    max_distance_cm=[lo, hi], anim_drive=spec.get('anim_drive'), backstop=spec.get('backstop'), sim=spec.get('sim'),
                    material_slots=spec['material_slots'], zones={k: recipe['zones'][k] for k in set(spec['material_slots'].values())},
                    layers=reports, outward_share=outward_share)
        path = out / (name + '.garment.json')
        path.write_text(json.dumps(data), encoding='utf-8')
        summary['garments'][name] = dict(file=str(path), verts=len(v), tris=len(t), pinned=int((w == 0).sum()),
                                         free=int((w >= 0.999).sum()), bounds_cm=[np.round(v.min(0), 1).tolist(), np.round(v.max(0), 1).tolist()],
                                         outward_share=round(outward_share, 4), layers=reports)
    (out / 'garments.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps({k: {kk: vv for kk, vv in g.items() if kk != 'layers'} for k, g in summary['garments'].items()}, indent=1))


if __name__ == '__main__':
    main()
