"""Strand data health of a groom: stacked points, folds, lengths, root/tip heights, and how close the hair hangs to the neck.

Why: an authored groom blew up in simulation (a mop over the face) and four physics sweeps could not fix it. The cause was
in the data: 45% of strands (and the guides generated from them) had ~10 points stacked within 0.03 cm, where a scalp
projection caught a mesh ridge. Check the data before tuning physics (references/metahuman.md, runtime item 7).

  <python with numpy> PNGroomStrandHealthV001.py <file> [<file> ...] [--nape <Body.obj>] [--max-tiny 0.001] [--max-fold 0.03]
                                                [--json <out.json>] [--same <other file>]
                                                [--select "root_x>4,tip_y>4" [--heights 150,145,140]]

<file>: a strands .bin from UPNGroomEditLibrary.ExportStrands (Saved/PNGroom/<groom>.bin: strands and the guides the asset
really simulates) or an author dump .npz from PNGroomAuthorV001.py --dump (points, counts, braid; braid strands skipped).
--nape: body OBJ from PNExportMeshesForGroomV001.py; prints body width and the hair's distance from the neck axis by height
(the V003 failure: hair median 6.8 cm from the axis = glued to the neck; V004 curtain 8.4-9.0 cm).
--max-tiny / --max-fold: exit 1 when the share of tiny segments (< 0.01 cm) or folds (> 90 deg turns) of the strands exceeds
the limit. Reference values: Epic-derived grooms tiny 0.006%, folds ~2.9%; authored V004 tiny 0.004%, folds 1.5%.
--same <other file>: exit 1 unless the first file holds exactly the same strands (all points, braid included). After a change
to PNGroomAuthorV001.py, re-author an older recipe with --dump and compare it with that version's dump (2026-11-26: V004
reproduced point for point after the face_waves / drape sections were added).
--select "root_x>4,tip_y>4" --heights 150,145,140: where the selected strands first pass below each height (x / y percentiles
10/50/90, asset space: +X = the character's left, +Y forward). Keys root_/tip_ x/y/z with > or <. 2026-11-26: showed that the
V005 shoulder lock ran down the outer edge of the mantle (x 24-30 cm at z 145) although the preview looked right.
System Python here has no numpy: use Blender's bundled python.exe -I.
"""
import json
import struct
import sys

import numpy as np

TINY_CM = 0.01
TURN_BINS = [0, 15, 30, 60, 90, 135, 180]


def read_bin(path):
    raw = open(path, 'rb').read()
    total = struct.unpack_from('<i', raw, 0)[0]
    off = 4
    sets = {'strands': [], 'guides': []}
    groups = {}
    for _ in range(total):
        g, kind, n = struct.unpack_from('<iii', raw, off)
        off += 12
        pts = np.frombuffer(raw, dtype='<f4', count=n * 3, offset=off).reshape(n, 3).astype(np.float64)
        off += n * 12
        sets['guides' if kind else 'strands'].append(pts)
        groups['%d/%s' % (g, 'guide' if kind else 'strand')] = groups.get('%d/%s' % (g, 'guide' if kind else 'strand'), 0) + 1
    return sets, groups


def read_dump(path):
    d = np.load(path)
    pts, counts, braid = d['points'], d['counts'], d['braid']
    offs = np.concatenate([[0], np.cumsum(counts)])
    strands = [pts[offs[i]:offs[i + 1]].astype(np.float64) for i in range(len(counts)) if not braid[i]]
    return {'strands': strands}, {'hair': len(strands), 'braid (skipped)': int(np.sum(braid != 0))}


def health(strands):
    seg_all, tiny_pos, fold_pos = [], [], []
    turn = np.zeros(len(TURN_BINS) - 1, dtype=np.int64)
    with_tiny = 0
    for s in strands:
        d = np.diff(s, axis=0)
        L = np.linalg.norm(d, axis=1)
        seg_all.append(L)
        idx = np.nonzero(L < TINY_CM)[0]
        with_tiny += len(idx) > 0
        tiny_pos.extend((idx / max(1, len(L) - 1)).tolist())
        ok = L > 1e-4
        u = d[ok] / L[ok, None]
        if len(u) > 1:
            ang = np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i', u[:-1], u[1:]), -1, 1)))
            turn += np.histogram(ang, bins=TURN_BINS)[0]
            f = np.nonzero(ang > 90)[0]
            fold_pos.extend((f / max(1, len(ang) - 1)).tolist())
    seg = np.concatenate(seg_all)
    roots = np.array([s[0] for s in strands])
    tips = np.array([s[-1] for s in strands])
    lengths = np.array([x.sum() for x in seg_all])
    return {
        'count': len(strands),
        'points_per_strand_pct_0_50_100': np.percentile([len(s) for s in strands], [0, 50, 100]).round(0).tolist(),
        'segment_cm_pct_0_1_50_99_100': np.percentile(seg, [0, 1, 50, 99, 100]).round(4).tolist(),
        'tiny_share': float(np.mean(seg < TINY_CM)),
        'strands_with_tiny_share': with_tiny / max(1, len(strands)),
        'tiny_position_hist_root_to_tip': np.histogram(tiny_pos, bins=10, range=(0, 1))[0].tolist(),
        'turn_hist_deg_0_15_30_60_90_135_180': turn.tolist(),
        'fold_share': float(turn[4:].sum() / max(1, turn.sum())),
        'fold_position_hist_root_to_tip': np.histogram(fold_pos, bins=10, range=(0, 1))[0].tolist(),
        'length_cm_pct_0_50_100': np.percentile(lengths, [0, 50, 100]).round(1).tolist(),
        'root_z_pct_0_50_100': np.percentile(roots[:, 2], [0, 50, 100]).round(1).tolist(),
        'tip_z_pct_0_5_50_100': np.percentile(tips[:, 2], [0, 5, 50, 100]).round(1).tolist(),
        'tip_above_root_share': float(np.mean(tips[:, 2] > roots[:, 2])),
    }


def nape(strands, body_obj, axis=(0.0, -2.0)):
    v = np.array([[float(x) for x in line.split()[1:4]] for line in open(body_obj) if line.startswith('v ')])
    hp = np.concatenate(strands)
    axis = np.array(axis)
    rows = []
    for z in range(170, 134, -3):
        b = v[(v[:, 2] > z - 1.5) & (v[:, 2] < z + 1.5)]
        h = hp[(hp[:, 2] > z - 1.5) & (hp[:, 2] < z + 1.5) & (hp[:, 1] < axis[1])]
        r = np.linalg.norm(h[:, :2] - axis, axis=1) if len(h) else np.array([0.0])
        rows.append({'z': z, 'body_max_abs_x': round(float(np.abs(b[:, 0]).max()), 1) if len(b) else None,
                     'body_min_y': round(float(b[:, 1].min()), 1) if len(b) else None,
                     'hair_back_r_p10': round(float(np.percentile(r, 10)), 1), 'hair_back_r_p50': round(float(np.percentile(r, 50)), 1),
                     'hair_back_share_r_lt_7': round(float(np.mean(r < 7)), 2)})
    return rows


def raw_strands(path):
    """Every strand of the file as one flat point array plus per-strand counts (for exact comparison)."""
    if path.endswith('.npz'):
        d = np.load(path)
        return d['points'].astype(np.float64), d['counts']
    sets, _ = read_bin(path)
    flat = sets['strands'] + sets['guides']
    return np.concatenate(flat), np.array([len(s) for s in flat])


def same(path, other):
    a, ca = raw_strands(path)
    b, cb = raw_strands(other)
    if not np.array_equal(ca, cb):
        changed = int(np.sum(ca != cb)) if len(ca) == len(cb) else -1
        return False, '%d vs %d strands, %d vs %d points%s' % (len(ca), len(cb), len(a), len(b),
                                                               ', %d strands with another point count' % changed if changed >= 0 else '')
    diff = float(np.abs(a - b).max()) if len(a) else 0.0
    return diff == 0.0, 'max point difference %.6g cm over %d strands' % (diff, len(ca))


def select(strands, spec):
    keep = []
    rules = []
    for rule in [r.strip() for r in spec.split(',') if r.strip()]:
        op = '>' if '>' in rule else '<'
        key, value = rule.split(op)
        end, axis = key.strip().split('_')
        rules.append((0 if end == 'root' else -1, 'xyz'.index(axis), op, float(value)))
    for s in strands:
        if all((s[end, axis] > v) if op == '>' else (s[end, axis] < v) for end, axis, op, v in rules):
            keep.append(s)
    return keep


def heights_report(strands, heights):
    rows = []
    for z in heights:
        first = np.array([s[np.nonzero(s[:, 2] < z)[0][0]] for s in strands if (s[:, 2] < z).any()])
        if not len(first):
            rows.append({'z': z, 'count': 0})
            continue
        rows.append({'z': z, 'count': len(first), 'x_pct_10_50_90': np.percentile(first[:, 0], [10, 50, 90]).round(1).tolist(),
                     'y_pct_10_50_90': np.percentile(first[:, 1], [10, 50, 90]).round(1).tolist()})
    return rows


def main():
    args, files, opts = sys.argv[1:], [], {}
    i = 0
    while i < len(args):
        if args[i] in ('--nape', '--max-tiny', '--max-fold', '--json', '--same', '--select', '--heights'):
            opts[args[i]] = args[i + 1]
            i += 2
        else:
            files.append(args[i])
            i += 1
    if not files:
        raise SystemExit(__doc__)
    report, failed = {}, []
    for path in files:
        sets, groups = read_dump(path) if path.endswith('.npz') else read_bin(path)
        print('==', path)
        print('  groups', groups)
        report[path] = {'groups': groups}
        for kind, strands in sets.items():
            if not strands:
                continue
            h = health(strands)
            report[path][kind] = h
            print('  %s %d  points %s  segment cm %s' % (kind, h['count'], h['points_per_strand_pct_0_50_100'], h['segment_cm_pct_0_1_50_99_100']))
            print('    tiny(<%.2f cm) %.4f%%  strands with one %.1f%%  where (root..tip) %s' % (
                TINY_CM, 100 * h['tiny_share'], 100 * h['strands_with_tiny_share'], h['tiny_position_hist_root_to_tip']))
            print('    folds(>90 deg) %.2f%%  turns %s  where %s' % (100 * h['fold_share'], h['turn_hist_deg_0_15_30_60_90_135_180'], h['fold_position_hist_root_to_tip']))
            print('    length cm %s  root z %s  tip z %s  tip above root %.3f' % (
                h['length_cm_pct_0_50_100'], h['root_z_pct_0_50_100'], h['tip_z_pct_0_5_50_100'], h['tip_above_root_share']))
            if kind == 'strands':
                if '--max-tiny' in opts and h['tiny_share'] > float(opts['--max-tiny']):
                    failed.append('%s tiny %.4f%% > %s' % (path, 100 * h['tiny_share'], opts['--max-tiny']))
                if '--max-fold' in opts and h['fold_share'] > float(opts['--max-fold']):
                    failed.append('%s folds %.2f%% > %s' % (path, 100 * h['fold_share'], opts['--max-fold']))
        if '--select' in opts:
            chosen = select(sets['strands'], opts['--select'])
            heights = [float(h) for h in opts.get('--heights', '150,145,140,135,130').split(',')]
            rows = heights_report(chosen, heights)
            report[path]['select'] = {'rule': opts['--select'], 'count': len(chosen), 'heights': rows}
            print('  selected %d strands (%s): first point below each height' % (len(chosen), opts['--select']))
            for r in rows:
                print('    z<%g  n %d  x %s  y %s' % (r['z'], r['count'], r.get('x_pct_10_50_90', '-'), r.get('y_pct_10_50_90', '-')))
        if '--nape' in opts:
            rows = nape(sets['strands'], opts['--nape'])
            report[path]['nape'] = rows
            print('  z    body max|x|  min y  | hair behind neck: r p10  p50  share r<7')
            for r in rows:
                print('  %d   %6s  %6s   |  %5.1f %5.1f   %.2f' % (r['z'], r['body_max_abs_x'], r['body_min_y'], r['hair_back_r_p10'], r['hair_back_r_p50'], r['hair_back_share_r_lt_7']))
    if '--same' in opts:
        ok, detail = same(files[0], opts['--same'])
        report['same'] = {'other': opts['--same'], 'identical': ok, 'detail': detail}
        print('same as %s: %s (%s)' % (opts['--same'], 'yes' if ok else 'NO', detail))
        if not ok:
            failed.append('%s differs from %s' % (files[0], opts['--same']))
    if '--json' in opts:
        with open(opts['--json'], 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=1)
        print('Wrote', opts['--json'])
    if failed:
        print('FAIL:', '; '.join(failed))
        sys.exit(1)


if __name__ == '__main__':
    main()
