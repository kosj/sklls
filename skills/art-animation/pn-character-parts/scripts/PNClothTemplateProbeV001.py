"""P3 probe: can a Chaos Cloth Asset be built from the engine's static-mesh cloth template fully headless?

Creates /Game/Characters/ElementalMage/Costume/Scratch/PNCA_TemplateProbe from DF_StaticMeshClothTemplate, dumps the graph
(nodes, pins, properties), points the import node at an engine plane, saves, and reads the evaluated cloth mesh back
with UPNCharacterPartsInspectionLibrary.ReadClothMeshJson. Writes Saved/PNMageCostume/P3/template_probe.json.
The scratch folder is disposable (delete it after reading the result).
"""
import json
import sys
import time
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'Docs' / 'Tools' / 'PNMageAAA'))
import PNToolsetCallV001 as ts  # noqa: E402

DF = 'DataflowAgent.DataflowAgentToolset'
FOLDER = '/Game/Characters/ElementalMage/Costume/Scratch'
NAME = 'PNCA_TemplateProbe'
OUT = ROOT / 'Saved' / 'PNMageCostume' / 'P3'


def decode(value):
    while isinstance(value, str) and value[:1] in '{[':
        try:
            value = json.loads(value)
        except Exception:  # noqa: BLE001
            break
    return value


def call(tool, payload):
    try:
        return decode(ts.call(DF, tool, payload))
    except Exception as error:  # noqa: BLE001
        return {'error': str(error)[:600]}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'))
    path = FOLDER + '/' + NAME
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    result['create'] = call('CreateDataflowCompatibleAssetFromTemplate', {
        'className': 'ChaosClothAsset', 'name': NAME, 'path': FOLDER,
        'templateId': '/ChaosClothAsset/DF_StaticMeshClothTemplate.DF_StaticMeshClothTemplate'})
    asset = unreal.load_asset(path + '.' + NAME)
    result['asset_class'] = type(asset).__name__ if asset else None
    graph_ref = None
    if asset:
        # The template embeds its graph; the object tool exposes it as DataflowInstance.dataflowAsset (same as the
        # 2026-10 mage cloth tools, PNElementalMageCreateClothMcp.py).
        value = decode(ts.call('editor_toolset.toolsets.object.ObjectTools', 'get_properties',
                               {'instance': {'refPath': path + '.' + NAME}, 'properties': ['DataflowInstance']}))
        result['dataflow_instance'] = value
        if isinstance(value, dict) and isinstance(value.get('DataflowInstance'), dict):
            graph_ref = value['DataflowInstance'].get('dataflowAsset')
    result['graph'] = graph_ref
    graph = graph_ref
    if graph:
        structure = call('GetGraphStructure', {'graph': graph_ref})
        result['structure'] = structure
        nodes = []
        if isinstance(structure, dict):
            nodes = structure.get('nodes', [])
        result['node_infos'] = {}
        for node in nodes:
            name = node.get('name') or node.get('nodeName')
            ref = node.get('ref') or node.get('refPath') or (graph_ref['refPath'] + ':' + str(name))
            ref = ref if isinstance(ref, str) else ref.get('refPath')
            result['node_infos'][str(name)] = call('GetNodeInfo', {'node': {'refPath': ref}})
            if 'StaticMeshImport' in str(node.get('type', '')) + str(name):
                result['set_mesh'] = call('UpdateNode', {'node': {'refPath': ref}, 'jsonParams': json.dumps({'StaticMesh': '/Engine/BasicShapes/Plane.Plane'})})
        result['saved'] = bool(unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False))
        try:
            mesh = json.loads(unreal.PNCharacterPartsInspectionLibrary.read_cloth_mesh_json(asset, 0))
            result['cloth_mesh'] = {k: (v if not isinstance(v, list) else 'list[%d]' % len(v)) for k, v in mesh.items()}
        except Exception as error:  # noqa: BLE001
            result['cloth_mesh_error'] = str(error)[:400]
    (OUT / 'template_probe.json').write_text(json.dumps(result, indent=1, ensure_ascii=False, default=str), encoding='utf-8')
    unreal.log('[PNMage] cloth template probe -> %s graph=%s' % (OUT / 'template_probe.json', result['graph']))


if __name__ == '__main__':
    main()
