r"""Graft a short groom onto a long one: a new groom whose strands continue along the long groom's drape (Unreal, editor).

    & Docs\Tools\PNMageAAA\PNRunUnrealPythonV001.ps1 -Script SkillPackages\pn-character-parts\scripts\PNGroomGraftV001.py `
        -ScriptArgs '--source','/Game/.../PNGA_ScalpStraight_V016','--flow','/Game/.../PNGA_LongStraight_V016','--dest','/Game/.../PNGA_ScalpToWaist_V001' -LogName groom_graft

Why (2026-11-21): the mage wore a shoulder-length scalp groom over a separate waist-length underlay, which read as two layers.
The authored Alembic sources were gone. The source is duplicated to dest (a new groom is a new asset) and
UPNGroomEditLibrary.GraftStrandsOntoGroom (engine groom edit API) appends to each strand and imported guide the rest of the
nearest matching flow strand, then the groom rebuilds its derived data. Receipt: Saved/PNGroom/<dest>-<stamp>.json.
"""
import argparse
import json
import time
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[3]


def log(message):
    unreal.log('[PNGroomGraft] ' + message)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', required=True)
    parser.add_argument('--flow', required=True)
    parser.add_argument('--dest', required=True)
    parser.add_argument('--max-distance', type=float, default=4.0)
    parser.add_argument('--min-dot', type=float, default=0.3)
    parser.add_argument('--min-extra', type=float, default=5.0)
    parser.add_argument('--blend', type=float, default=6.0)
    args = parser.parse_args()
    eal = unreal.EditorAssetLibrary
    lib = unreal.PNGroomEditLibrary
    dest = args.dest.split('.')[0]
    if eal.does_asset_exist(dest):
        raise RuntimeError('destination exists; a new graft is a new asset: ' + dest)
    if not eal.duplicate_asset(args.source.split('.')[0], dest):
        raise RuntimeError('duplicate failed')
    target = unreal.load_asset(dest)
    flow = unreal.load_asset(args.flow)
    receipt = dict(time=time.strftime('%Y-%m-%dT%H:%M:%S'), source=args.source, flow=args.flow, dest=dest,
                   params=dict(max_distance=args.max_distance, min_dot=args.min_dot, min_extra=args.min_extra, blend=args.blend),
                   before=json.loads(lib.describe_groom(target)))
    started = time.time()
    result = lib.graft_strands_onto_groom(target, flow, args.max_distance, args.min_dot, args.min_extra, args.blend)
    if result.startswith('ERROR'):
        raise RuntimeError(result)
    receipt['graft'] = json.loads(result)
    receipt['seconds'] = round(time.time() - started, 1)
    receipt['after'] = json.loads(lib.describe_groom(target))
    if not eal.save_asset(dest, only_if_is_dirty=False):
        raise RuntimeError('save failed')
    out = ROOT / 'Saved' / 'PNGroom'
    out.mkdir(parents=True, exist_ok=True)
    path = out / ('%s-%s.json' % (dest.rsplit('/', 1)[-1], time.strftime('%Y%m%d-%H%M%S')))
    path.write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    log('graft %s' % result)
    log('after %s' % json.dumps(receipt['after']))
    log('receipt %s (%.1fs)' % (path, receipt['seconds']))


if __name__ == '__main__':
    main()
