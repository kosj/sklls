"""P0 probe: what the Unreal MCP DataflowAgent toolset can build for cloth / outfit assets in THIS engine + project.

Read-only. Run headless:
    & Docs\\Tools\\PNMageAAA\\PNRunUnrealPythonV001.ps1 -Script SkillPackages\\pn-character-parts\\scripts\\PNDataflowProbeV001.py -LogName dataflow_probe
Writes Saved/PNMageCostume/P0/dataflow_probe.json:
    compatible_asset_types, templates per cloth/outfit class, node types (all + cloth/outfit subset), schemas of key nodes.
The result decides whether the garment builder can drive Dataflow graphs through the toolset (engine-native path)
or must fall back to static-mesh import + manual cloth setup.
"""
import json
import sys
import time
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'Docs' / 'Tools' / 'PNMageAAA'))
import PNToolsetCallV001 as ts  # noqa: E402

DATAFLOW = 'DataflowAgent.DataflowAgentToolset'
OUT = ROOT / 'Saved' / 'PNMageCostume' / 'P0'
KEYWORDS = ('cloth', 'outfit', 'skin', 'weight', 'sim', 'pattern', 'resiz', 'transfer', 'sew', 'import', 'terminal',
            'selection', 'maxdistance', 'collision', 'physics', 'lod', 'skeletalmesh', 'staticmesh', 'usd')


def log(message):
    unreal.log('[PNMage] ' + message)


def decode(value):
    """DataflowAgent tools return JSON text inside returnValue; the shared wrapper unwraps only one level."""
    while isinstance(value, str) and value[:1] in '{[':
        try:
            value = json.loads(value)
        except Exception:  # noqa: BLE001
            break
    return value


def safe(label, fn):
    try:
        return decode(fn())
    except Exception as error:  # noqa: BLE001
        log('%s failed: %s' % (label, error))
        return {'error': str(error)[:800]}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), engine=unreal.SystemLibrary.get_engine_version())
    result['compatible_asset_types'] = safe('types', lambda: ts.call(DATAFLOW, 'ListDataflowCompatibleAssetTypes', {}))
    classes = []
    if isinstance(result['compatible_asset_types'], list):
        classes = [entry.get('className') for entry in result['compatible_asset_types'] if isinstance(entry, dict)]
    result['templates'] = {}
    for name in classes:
        if name and any(key in name.lower() for key in ('cloth', 'outfit')):
            result['templates'][name] = safe('templates ' + name, lambda n=name: ts.call(
                DATAFLOW, 'ListDataflowTemplatesForAssetClass', {'className': n, 'bIncludeBlank': True}))
    common = safe('node types common', lambda: ts.call(DATAFLOW, 'ListNodeTypes', {'bCommonOnly': True}))
    every = safe('node types all', lambda: ts.call(DATAFLOW, 'ListNodeTypes', {'bCommonOnly': False}))
    result['node_types_common_count'] = len(common) if isinstance(common, list) else str(common)[:200]
    result['node_types_all_count'] = len(every) if isinstance(every, list) else str(every)[:200]
    rows = every if isinstance(every, list) else (common if isinstance(common, list) else [])
    rows = [r if isinstance(r, dict) else {'typeName': str(r)} for r in rows]
    picked = [r for r in rows if any(k in json.dumps(r, ensure_ascii=False).lower() for k in KEYWORDS)
              and any(c in str(r.get('category', '')).lower() + str(r.get('typeName', '')).lower() for c in ('cloth', 'outfit', 'mesh', 'skin', 'weight'))]
    result['node_types_cloth_outfit'] = sorted(
        ({'typeName': r.get('typeName'), 'displayName': r.get('displayName'), 'category': r.get('category'),
          'experimental': r.get('isExperimental'), 'deprecated': r.get('isDeprecated')} for r in picked),
        key=lambda r: (str(r['category']), str(r['typeName'])))
    result['categories'] = sorted({str(r.get('category')) for r in rows})
    result['schemas'] = {}
    for name in [r['typeName'] for r in result['node_types_cloth_outfit'] if not r['deprecated']][:160]:
        result['schemas'][name] = safe('schema ' + name, lambda n=name: ts.call(DATAFLOW, 'GetNodeTypeSchema', {'typeName': n}))
    plugins = {}
    for plugin in ('ChaosClothAsset', 'ChaosClothAssetEditor', 'ChaosClothAssetDataflowNodes', 'ChaosOutfitAsset', 'Dataflow'):
        try:
            plugins[plugin] = bool(unreal.PluginBlueprintLibrary.is_plugin_mounted(plugin))
        except Exception as error:  # noqa: BLE001
            plugins[plugin] = 'unknown: %s' % str(error)[:120]
    result['plugins_mounted'] = plugins
    path = OUT / 'dataflow_probe.json'
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding='utf-8')
    log('dataflow probe -> %s (cloth/outfit nodes %d, templates %s)' % (
        path, len(result['node_types_cloth_outfit']), list(result['templates'])))


if __name__ == '__main__':
    main()
