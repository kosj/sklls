"""Costume recipe preview in Blender, built only from garment/pn_garment_core.py (the same geometry the engine builder gets).

    & Docs\\Tools\\PNMageAAA\\PNRunBlenderV001.ps1 -Script SkillPackages\\pn-character-parts\\scripts\\blender\\pn_garment_preview.py `
        -ScriptArgs '--reference','Saved/PNCharacterReference/<character>/<stamp>','--recipe','<recipe.json>','--out','<dir>'[,'--label','A']

Renders orthographic full-body views (front, side, back, three-quarter) and upper-body close-ups (front, three-quarter,
back) with flat zone colours, writes <out>/<label>_<view>.png, preview.json (layer reports) and preview.blend.
Shows the reference body/parts minus the recipe's hide_current_parts, plus every recipe layer (skirt, band, fitted,
sleeve). Static reference pose: motion, cloth and texture are judged later on the engine build.
Material slots per layer: 0 = zone, 1 = inner_zone, 2 = trim zone, 3 = panel zone.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'garment'))
import pn_garment_core as core  # noqa: E402


def parse_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument('--reference', required=True)
    parser.add_argument('--recipe', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--label', default='preview')
    parser.add_argument('--res', default='900x1350')
    parser.add_argument('--close-res', default='1100x1100')
    parser.add_argument('--hide', default='', help='comma-separated reference mesh name fragments to leave out (e.g. Staff)')
    return parser.parse_args(argv)


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def material(name, rgb):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (srgb_to_linear(rgb[0]), srgb_to_linear(rgb[1]), srgb_to_linear(rgb[2]), 1.0)
    return mat


def mesh_object(name, verts, faces, mats, face_mats=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
    mesh.update()
    for m in mats:
        mesh.materials.append(m)
    if face_mats is not None:
        mesh.polygons.foreach_set('material_index', [int(m) for m in face_mats])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    for poly in mesh.polygons:
        poly.use_smooth = True
    return obj


def look_at(obj, target):
    from mathutils import Vector
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def render(ref, out, label, views, res, centre_z, ortho):
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    shading = scene.display.shading
    shading.light, shading.color_type, shading.show_cavity = 'STUDIO', 'MATERIAL', True
    shading.cavity_type = 'BOTH'
    shading.background_type, shading.background_color = 'VIEWPORT', (0.86, 0.86, 0.86)
    scene.view_settings.view_transform = 'Standard'
    w, h = (int(x) for x in res.split('x'))
    scene.render.resolution_x, scene.render.resolution_y = w, h
    cam_data = bpy.data.cameras.new('cam')
    cam_data.type, cam_data.ortho_scale = 'ORTHO', ortho
    cam = bpy.data.objects.new('cam', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    centre = (ref.axis[0], ref.axis[1], centre_z)
    files = []
    for view, azimuth in views:
        d = ref.direction(azimuth)
        cam.location = (centre[0] + d[0] * 6.0, centre[1] + d[1] * 6.0, centre[2])
        look_at(cam, centre)
        scene.render.filepath = str(out / ('%s_%s.png' % (label, view)))
        bpy.ops.render.render(write_still=True)
        files.append(scene.render.filepath)
    bpy.data.objects.remove(cam)
    return files


def main():
    args = parse_args()
    # Blender's working directory is not the repository: resolve relative arguments against the repository root.
    rooted = lambda value: Path(value) if Path(value).is_absolute() else ROOT / value
    out = rooted(args.out)
    out.mkdir(parents=True, exist_ok=True)
    recipe = json.loads(rooted(args.recipe).read_text(encoding='utf-8'))
    ref = core.Reference(rooted(args.reference))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    zones = recipe['zones']
    zone_mat = {name: material('zone_' + name, z['rgb'] if isinstance(z, dict) else z) for name, z in zones.items()}
    skin, part = material('skin', (0.78, 0.62, 0.53)), material('current_part', (0.55, 0.55, 0.6))
    hidden = recipe.get('hide_current_parts', [])
    view_hidden = hidden + [h for h in args.hide.split(',') if h]
    for name, m in ref.meshes.items():
        if any(h in name for h in view_hidden):
            continue
        mesh_object(name, m['verts'], m['tris'], [skin if name in ('Body', 'Face') else part])
    occ = core.Occupancy(ref, ref.parts(recipe.get('occupancy_parts', ['Body']), hidden))
    slit_top = ref.height(recipe['slit_top']) if recipe.get('slit_top') else None
    reports = []
    for layer in recipe['layers']:
        points = ref.parts(layer.get('occupancy_parts', ['Body']), hidden) if layer['kind'] == 'sleeve' else None
        surface = core.build_layer(ref, occ, layer, points)
        mesh = core.to_mesh(surface, layer.get('slits', []), slit_top, ref)
        z = layer.get('zone', 'gold_trim')
        trim = (layer.get('trim') or {}).get('zone', 'gold_trim')
        panel = (layer.get('panels') or [{}])[0].get('zone', z)
        mats = [zone_mat[z], zone_mat[layer.get('inner_zone', z)], zone_mat[trim], zone_mat[panel]]
        mesh_object(layer['name'], mesh['verts'], mesh['tris'], mats, mesh['tri_mats'])
        reports.append(surface['report'])
    full = [('front', 0.0), ('side', 90.0), ('back', 180.0), ('threequarter', 35.0)]
    height = ref.top - ref.floor
    files = render(ref, out, args.label, full, args.res, ref.floor + height * 0.5, height * 1.06)
    chest = ref.landmarks['spine_05'][2]
    files += render(ref, out, args.label + '_close', [('front', 0.0), ('threequarter', 35.0), ('back', 180.0)], args.close_res,
                    chest - 0.05, 0.85)
    (out / ('%s_preview.json' % args.label)).write_text(json.dumps(dict(recipe=args.recipe, reference=str(ref.folder), layers=reports,
                                                                      renders=files), indent=1), encoding='utf-8')
    bpy.ops.wm.save_as_mainfile(filepath=str(out / ('%s_preview.blend' % args.label)))
    print('[PNGarmentPreview] _OK %s: %d layers, %d renders' % (out, len(reports), len(files)), flush=True)


if __name__ == '__main__':
    main()
