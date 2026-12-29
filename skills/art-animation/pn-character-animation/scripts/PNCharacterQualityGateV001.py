"""Numeric gate over a PNCharacterMotionCaptureV001 run (system Python, no extra packages).

    python SkillPackages/pn-character-animation/scripts/PNCharacterQualityGateV001.py --capture Saved/PNCharacterCapture/<run>
        [--gate <gate.json>] [--reference Saved/PNCharacterCapture/<natural mocap run>]

Reads <run>/frames/capture.json (per frame: segment, speed, yaw, garments[min_height_cm, below_floor, max_radius_cm],
posture{torso_pitch_deg, neck_pitch_deg, head_ahead_cm, elbow_<s>_deg, wrist_<s>_deg}) and writes <run>/gate.json + gate.md:
  - per segment: frames, speed max, garment lowest height, frames with any vertex below the floor, max radius,
    torso/neck pitch p50/p95/max (deg, + = leaning toward the facing), elbow/wrist bend p95 (deg, 0 = straight)
  - cloth checks: no garment vertex below the floor, lowest garment point >= min_height_cm, max radius <= max_radius_cm.
  - posture checks (added 2026-11-18 after a hunched motion-matching walk passed the cloth-only gate):
    every row has posture; torso pitch p95 <= max_torso_pitch_deg[class] (class = idle/walk/run/stop/turn from the
    segment label); with --reference, torso pitch p95 <= the reference run's same segment + posture_tolerance_deg;
    wrist bend p95 <= max_wrist_deg.
Numbers are a gate, not art approval: a pass means "no floor penetration, no blow-up, no hunch beyond the limits".
"""
import argparse
import json
import math
from collections import OrderedDict
from pathlib import Path

DEFAULT_GATE = {'min_height_cm': -0.5, 'max_below_floor_frames': 0, 'max_radius_cm': 160.0, 'min_frames': 1,
                'require_posture': True, 'max_torso_pitch_deg': {}, 'posture_tolerance_deg': 5.0, 'max_wrist_deg': None}
POSTURE_KEYS = ('torso_pitch_deg', 'neck_pitch_deg', 'head_ahead_cm', 'elbow_l_deg', 'elbow_r_deg', 'wrist_l_deg', 'wrist_r_deg')


def segment_class(label):
    """idle / walk / run / stop / turn from a capture segment label (e.g. run_turn_right -> turn, walk_stop -> stop)."""
    for key in ('stop', 'turn', 'reverse', 'run', 'walk'):
        if key in label:
            return 'turn' if key == 'reverse' else key
    return 'idle'


def percentile(values, q):
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round(q * (len(ordered) - 1)))))
    return ordered[index]


def posture_summary(frames):
    """segment -> {rows, with_posture, stats: {key: {p50, p95, max, min}}} over the rows that carry posture."""
    out = OrderedDict()
    for frame in frames:
        posture = frame.get('posture')
        seg = out.setdefault(frame['segment'], {'rows': 0, 'with_posture': 0, 'values': {k: [] for k in POSTURE_KEYS}})
        seg['rows'] += 1
        if not posture:
            continue
        seg['with_posture'] += 1
        for key in POSTURE_KEYS:
            if key in posture:
                seg['values'][key].append(float(posture[key]))
    for seg in out.values():
        values = seg.pop('values')
        seg['stats'] = {k: dict(p50=percentile(v, .5), p95=percentile(v, .95), max=max(v), min=min(v)) for k, v in values.items() if v}
    return out


def _qangle(a, b):
    dot = min(1.0, abs(sum(x * y for x, y in zip(a, b))))
    return math.degrees(2.0 * math.acos(dot))


def motion_summary(frames, fps, window=15, step=5):
    """Per segment (2026-11-19):
    - plant: per forefoot, the minimum horizontal speed inside each 0.5 s window (cm/s); a planted foot reaches ~0 once
      per step, a skating / gliding foot never does. Reports the median and worst window. It only sees the end of each
      stance, so a foot that skates for most of the stance and stops briefly still scores well.
    - stance (2026-11-20): forefoot horizontal speed on the frames where the ball is down (within 2 cm of its 10th
      percentile height in the segment, both frames of the pair) and slower than max(100, 0.75 x body speed) cm/s (a foot
      sweeping low through a turn is a swing, not a stance), p50 / p75 cm/s over both feet. The skating measure.
    - pop: per bone, the largest frame-to-frame change of angular speed (deg/frame) - snaps and blend pops.
    - props: per garment and prop metric, the frames that hit it (capture plan "props"); `min_cm` is instead the closest
      garment vertex to the prop's core axis in the segment (cm, gated by min_prop_clearance_cm when set): `inside` = vertices in the
      prop's shrunken bounding box (coarse screen: ornaments and nearby drape count too), `core` = vertices within the
      shaft's core radius, `cross` = the prop's axis passes through the cloth surface (the verdict for a held staff)."""
    segs = OrderedDict()
    for frame in frames:
        segs.setdefault(frame['segment'], []).append(frame)
    out = OrderedDict()
    for name, rows in segs.items():
        row = dict(plant={}, stance={}, pop=[], props={})
        posture = [r.get('posture') or {} for r in rows]
        for side in ('l', 'r'):
            key = 'ball_%s_w' % side
            if not all(key in p for p in posture) or len(posture) < window + 1:
                continue
            speeds = [math.hypot(b[key][0] - a[key][0], b[key][1] - a[key][1]) * fps for a, b in zip(posture, posture[1:])]
            mins = sorted(min(speeds[i:i + window]) for i in range(0, len(speeds) - window + 1, step))
            row['plant'][side] = dict(median=round(mins[len(mins) // 2], 1), worst=round(mins[-1], 1))
        down = []
        for side in ('l', 'r'):
            key = 'ball_%s_w' % side
            if not all(key in p for p in posture) or len(posture) < 3:
                continue
            low = percentile([p[key][2] for p in posture], 0.1)
            for (ra, a), (rb, b) in zip(zip(rows, posture), zip(rows[1:], posture[1:])):
                if a[key][2] - low >= 2.0 or b[key][2] - low >= 2.0:
                    continue
                v = math.hypot(b[key][0] - a[key][0], b[key][1] - a[key][1]) * fps
                # A foot sweeping low through a turn moves faster than the body; a skating stance foot moves slower.
                if v < max(100.0, 0.75 * float(rb.get('speed', 0.0))):
                    down.append(v)
        if down:
            row['stance'] = dict(frames=len(down), p50=round(percentile(down, 0.5), 1), p75=round(percentile(down, 0.75), 1))
        bones = posture[0].get('rot', {}) if posture else {}
        pops = []
        for bone in bones:
            if not all(bone in p.get('rot', {}) for p in posture):
                continue
            w = [_qangle(a['rot'][bone], b['rot'][bone]) for a, b in zip(posture, posture[1:])]
            jumps = [abs(y - x) for x, y in zip(w, w[1:])]
            if jumps:
                pops.append((bone, (round(max(w), 1), round(max(jumps), 1))))
        row['pop'] = sorted(pops, key=lambda kv: -kv[1][1])[:3]
        props = {}
        for r in rows:
            for g in r.get('garments', []):
                for key, value in g.items():
                    if key.startswith('prop_') and key.endswith(('_min_t', '_core_t', '_core_z')):
                        continue  # where the closest approach / core hits are on the prop (capture detail, not a count)
                    if key.startswith('prop_') and key.endswith('_min_cm'):
                        # clearance: the segment's smallest distance from any garment vertex to the prop's core axis
                        near = g['asset'] + ':' + key
                        props[near] = round(min(props.get(near, float('inf')), float(value)), 2)
                    elif key.startswith('prop_') and not key.endswith('_depth_cm') and value:
                        props[g['asset'] + ':' + key] = props.get(g['asset'] + ':' + key, 0) + 1
                    elif key.startswith('prop_') and key.endswith('_depth_cm'):
                        deep = g['asset'] + ':' + key
                        props[deep] = round(max(props.get(deep, 0.0), float(value)), 2)
        row['props'] = props
        out[name] = row
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--capture', required=True)
    parser.add_argument('--gate', default='')
    parser.add_argument('--reference', default='', help='capture run whose posture per segment is the natural reference')
    args = parser.parse_args()
    run = Path(args.capture)
    data = json.loads((run / 'frames' / 'capture.json').read_text(encoding='utf-8'))
    gate = dict(DEFAULT_GATE)
    if args.gate:
        gate.update(json.loads(Path(args.gate).read_text(encoding='utf-8')))
    segments = OrderedDict()
    garments_seen = set()
    for frame in data['frames']:
        seg = segments.setdefault(frame['segment'], dict(frames=0, speed_max=0.0, garments={}))
        seg['frames'] += 1
        seg['speed_max'] = max(seg['speed_max'], frame.get('speed', 0.0))
        for g in frame.get('garments', []):
            garments_seen.add(g['asset'])
            row = seg['garments'].setdefault(g['asset'], dict(min_height_cm=1e9, below_floor_frames=0, max_below=0, max_radius_cm=0.0, empty_frames=0,
                                                              hand_cross_frames={}, hand_depth_cm={}))
            if g.get('vertices', 0) <= 0:
                row['empty_frames'] += 1
                continue
            row['min_height_cm'] = min(row['min_height_cm'], g['min_height_cm'])
            row['below_floor_frames'] += 1 if g['below_floor'] > 0 else 0
            row['max_below'] = max(row['max_below'], g['below_floor'])
            row['max_radius_cm'] = max(row['max_radius_cm'], g['max_radius_cm'])
            for key, value in g.items():
                if key.startswith('hand_') and key.endswith('_cross'):
                    side = key[len('hand_'):-len('_cross')]
                    row['hand_cross_frames'][side] = row['hand_cross_frames'].get(side, 0) + (1 if value else 0)
                    if value:
                        row['hand_depth_cm'][side] = max(row['hand_depth_cm'].get(side, 0.0), g.get('hand_%s_depth_cm' % side, 0.0))
    checks = []
    def check(name, ok, detail):
        checks.append(dict(check=name, ok=bool(ok), detail=detail))
    check('frames_captured', len(data['frames']) >= gate['min_frames'], '%d frames' % len(data['frames']))
    # A segment with movement input must actually move (2026-11-18: the "run" segment had run into a pillar and stood
    # still for most of its frames, so its posture and cloth numbers described pushing against a wall, not running).
    plan_file = run / 'plan.json'
    if plan_file.is_file():
        plan = json.loads(plan_file.read_text(encoding='utf-8-sig'))
        fps = float(plan.get('fps', 30))
        for spec in plan.get('segments', []):
            if not any(abs(float(v)) > 1e-6 for v in spec.get('input', [0, 0])):
                continue
            rows = [f for f in data['frames'] if f['segment'] == spec['label']][int(fps * gate.get('moving_skip_s', 0.5)):]
            moving = sum(1 for f in rows if f.get('speed', 0.0) > gate.get('moving_speed_cm_s', 30.0))
            ratio = moving / len(rows) if rows else 0.0
            check('%s moving' % spec['label'], ratio >= gate.get('min_moving_ratio', 0.9),
                  '%.0f%% of frames above %.0f cm/s after %.1f s' % (100 * ratio, gate.get('moving_speed_cm_s', 30.0), gate.get('moving_skip_s', 0.5)))
    if data.get('free_distance_cm'):
        print('free distance from start (world yaw: cm):', data['free_distance_cm'])
    check('garments_present', bool(garments_seen) or gate.get('allow_no_garments', False), sorted(garments_seen))
    for name, seg in segments.items():
        for asset, row in seg['garments'].items():
            check('%s/%s data' % (name, asset), row['empty_frames'] == 0, '%d frames without simulation data' % row['empty_frames'])
            check('%s/%s floor' % (name, asset), row['below_floor_frames'] <= gate['max_below_floor_frames'],
                  '%d frames below floor (max %d vertices)' % (row['below_floor_frames'], row['max_below']))
            check('%s/%s lowest' % (name, asset), row['min_height_cm'] >= gate['min_height_cm'], 'lowest %.2f cm' % row['min_height_cm'])
            check('%s/%s radius' % (name, asset), row['max_radius_cm'] <= gate['max_radius_cm'], 'max %.1f cm' % row['max_radius_cm'])
            # The crossing test measures the cloth radius around the body axis, so it only means something for garments
            # hanging around the body (skirts, robes); a sleeve is a tube around the arm. Gate config: hand_cross_garments.
            only = gate.get('hand_cross_garments')
            for side, frames in (sorted(row['hand_cross_frames'].items()) if not only or asset in only else []):
                # A hand with contact points both inside and outside the cloth surface pokes through it (capture subsystem).
                check('%s/%s hand %s' % (name, asset, side), frames <= gate.get('max_hand_cross_frames', 0),
                      '%d frames crossing the cloth (deepest %.1f cm inside)' % (frames, row['hand_depth_cm'].get(side, 0.0)))
    posture = posture_summary(data['frames'])
    reference = {}
    if args.reference:
        reference = posture_summary(json.loads((Path(args.reference) / 'frames' / 'capture.json').read_text(encoding='utf-8'))['frames'])
    limits = gate.get('max_torso_pitch_deg') or {}
    for name, seg in posture.items():
        if gate.get('require_posture'):
            check('%s posture data' % name, seg['with_posture'] == seg['rows'], '%d/%d rows with posture' % (seg['with_posture'], seg['rows']))
        torso = seg['stats'].get('torso_pitch_deg')
        if not torso:
            continue
        limit = limits.get(segment_class(name))
        if limit is not None:
            check('%s torso lean' % name, torso['p95'] <= limit, 'p95 %.1f deg (max %.1f), limit %.1f (%s)' % (
                torso['p95'], torso['max'], limit, segment_class(name)))
        for key, label in (('torso_pitch_deg', 'torso lean'), ('neck_pitch_deg', 'head jut')):
            ref = reference.get(name, {}).get('stats', {}).get(key)
            mine = seg['stats'].get(key)
            if ref and mine:
                bound = ref['p95'] + gate['posture_tolerance_deg']
                check('%s %s vs reference' % (name, label), mine['p95'] <= bound, 'p95 %.1f deg, reference p95 %.1f + %.1f' % (
                    mine['p95'], ref['p95'], gate['posture_tolerance_deg']))
        if gate.get('max_wrist_deg') is not None:
            for side in ('l', 'r'):
                wrist = seg['stats'].get('wrist_%s_deg' % side)
                if wrist:
                    check('%s wrist %s' % (name, side), wrist['p95'] <= gate['max_wrist_deg'], 'p95 %.1f deg, limit %.1f' % (
                        wrist['p95'], gate['max_wrist_deg']))
    motion = motion_summary(data['frames'], float(data.get('fps') or 30))
    plant_limits = gate.get('max_foot_plant_cm_s') or {}
    for name, row in motion.items():
        for side, value in row['plant'].items():
            limit = plant_limits.get(segment_class(name))
            if value is not None and limit is not None:
                check('%s foot plant %s' % (name, side), value['median'] <= limit,
                      'median windowed minimum %.1f cm/s (worst %.1f), limit %.1f' % (value['median'], value['worst'], limit))
        stance_limit = (gate.get('max_stance_slide_p75_cm_s') or {}).get(segment_class(name))
        if stance_limit is not None and row['stance']:
            check('%s stance slide' % name, row['stance']['p75'] <= stance_limit,
                  'forefoot speed while down p75 %.1f cm/s (p50 %.1f, %d frames), limit %.1f' % (
                      row['stance']['p75'], row['stance']['p50'], row['stance']['frames'], stance_limit))
        if gate.get('max_pop_deg_per_frame') is not None and row['pop']:
            bone, (speed, jump) = row['pop'][0]
            check('%s pops' % name, jump <= gate['max_pop_deg_per_frame'],
                  'largest frame-to-frame angular speed change %.1f deg/frame (%s, peak %.1f deg/frame), limit %.1f' % (
                      jump, bone, speed, gate['max_pop_deg_per_frame']))
        # Gate config prop_metrics (default ["cross"]): which prop metrics fail the gate; the others are reported only.
        metrics = gate.get('prop_metrics') or ['cross']
        for key, frames in sorted(row['props'].items()):
            asset, metric = key.split(':')[0], key.rsplit('_', 1)[-1]
            if key.endswith('_min_cm'):
                # Gate config min_prop_clearance_cm (optional): margin that a near miss of the binary core count does not show.
                if asset in (gate.get('prop_garments') or [asset]) and gate.get('min_prop_clearance_cm') is not None:
                    check('%s %s' % (name, key), frames >= gate['min_prop_clearance_cm'], 'closest %.1f cm from the axis, limit %.1f' % (
                        frames, gate['min_prop_clearance_cm']))
                continue
            if asset in (gate.get('prop_garments') or [asset]) and metric in metrics:
                check('%s %s' % (name, key), frames <= gate.get('max_prop_frames', 0), '%d frames (%s)' % (frames, metric))
    result = dict(capture=str(run), gate=gate, reference=args.reference, passed=all(c['ok'] for c in checks), segments=segments,
                  posture=posture, motion=motion, checks=checks, notes=data.get('notes', []), fps=data.get('fps'))
    (run / 'gate.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    lines = ['# Quality gate: %s' % run.name, '', 'Result: **%s** (%d checks, %d failed)' % (
        'PASS' if result['passed'] else 'FAIL', len(checks), sum(1 for c in checks if not c['ok'])), '',
        '| segment | frames | speed max cm/s | garment | lowest cm | frames below floor | max radius cm |', '|---|---|---|---|---|---|---|']
    for name, seg in segments.items():
        if not seg['garments']:
            lines.append('| %s | %d | %.0f | - | - | - | - |' % (name, seg['frames'], seg['speed_max']))
        for asset, row in seg['garments'].items():
            lines.append('| %s | %d | %.0f | %s | %.2f | %d | %.1f |' % (name, seg['frames'], seg['speed_max'], asset,
                                                                    row['min_height_cm'], row['below_floor_frames'], row['max_radius_cm']))
    if any(seg['stats'] for seg in posture.values()):
        lines += ['', '| segment | torso p50 / p95 / max deg | neck p95 deg | head ahead p95 cm | elbow L / R p95 | wrist L / R p95 |',
                  '|---|---|---|---|---|---|']

        def fmt(stats, key, field='p95'):
            value = stats.get(key, {}).get(field)
            return '-' if value is None else '%.1f' % value
        for name, seg in posture.items():
            st = seg['stats']
            lines.append('| %s | %s / %s / %s | %s | %s | %s / %s | %s / %s |' % (
                name, fmt(st, 'torso_pitch_deg', 'p50'), fmt(st, 'torso_pitch_deg'), fmt(st, 'torso_pitch_deg', 'max'),
                fmt(st, 'neck_pitch_deg'), fmt(st, 'head_ahead_cm'), fmt(st, 'elbow_l_deg'), fmt(st, 'elbow_r_deg'),
                fmt(st, 'wrist_l_deg'), fmt(st, 'wrist_r_deg')))
    clearance = {name: {k: v for k, v in row['props'].items() if k.endswith('_min_cm')} for name, row in motion.items()}
    if any(clearance.values()):
        lines += ['', '| segment | prop clearance: closest garment vertex to the core axis, cm |', '|---|---|']
        for name, near in clearance.items():
            lines.append('| %s | %s |' % (name, ', '.join('%s %.1f' % (k.replace('_min_cm', ''), v) for k, v in sorted(near.items())) or '-'))
    failed = [c for c in checks if not c['ok']]
    if failed:
        lines += ['', 'Failed:'] + ['- %s: %s' % (c['check'], c['detail']) for c in failed]
    (run / 'gate.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
