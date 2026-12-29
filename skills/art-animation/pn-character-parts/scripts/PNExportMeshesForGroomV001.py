"""Export skeletal / static meshes as OBJ (asset space, cm) for offline groom authoring (PNGroomAuthorV001.py in Blender).

Unreal:  PNExportMeshesForGroomV001.py --out <dir> --meshes Name=/Game/Path;Name2=/Game/Path2
Each mesh is written as <dir>/<Name>.obj: LOD 0 positions and triangles only, no axis conversion.
"""
import argparse
import os
import sys

import unreal

AU = unreal.GeometryScript_AssetUtils
Q = unreal.GeometryScript_MeshQueries
L = unreal.GeometryScript_List


def first(result, kind):
    for item in (result if isinstance(result, tuple) else (result,)):
        if isinstance(item, kind):
            return item
    raise RuntimeError('no %s in result' % kind)


def export(name, path, out):
    asset = unreal.load_asset(path)
    if asset is None:
        raise RuntimeError('missing ' + path)
    mesh = unreal.DynamicMesh()
    options = unreal.GeometryScriptCopyMeshFromAssetOptions()
    if isinstance(asset, unreal.SkeletalMesh):
        read = unreal.GeometryScriptMeshReadLOD(lod_type=unreal.GeometryScriptLODType.SOURCE_MODEL, lod_index=0)
        AU.copy_mesh_from_skeletal_mesh(asset, mesh, options, read)
    else:
        read = unreal.GeometryScriptMeshReadLOD(lod_type=unreal.GeometryScriptLODType.SOURCE_MODEL, lod_index=0)
        AU.copy_mesh_from_static_mesh(asset, mesh, options, read)
    unreal.GeometryScript_MeshRepair.compact_mesh(mesh)
    positions = L.convert_vector_list_to_array(first(Q.get_all_vertex_positions(mesh, False), unreal.GeometryScriptVectorList))
    triangles = L.convert_triangle_list_to_array(first(Q.get_all_triangle_i_ds_and_indices(mesh, False) if hasattr(Q, 'get_all_triangle_i_ds_and_indices') else Q.get_all_triangle_indices(mesh, False), unreal.GeometryScriptTriangleList))
    file = os.path.join(out, name + '.obj')
    with open(file, 'w', encoding='ascii') as handle:
        for v in positions:
            handle.write('v %.4f %.4f %.4f\n' % (v.x, v.y, v.z))
        for t in triangles:
            handle.write('f %d %d %d\n' % (t.x + 1, t.y + 1, t.z + 1))
    unreal.log('[PNMeshExport] %s: %d vertices, %d triangles -> %s' % (name, len(positions), len(triangles), file))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    parser.add_argument('--meshes', required=True)
    args, _ = parser.parse_known_args(sys.argv[1:])
    os.makedirs(args.out, exist_ok=True)
    for pair in args.meshes.split(';'):
        if pair.strip():
            name, path = pair.split('=', 1)
            export(name.strip(), path.strip(), args.out)


main()
