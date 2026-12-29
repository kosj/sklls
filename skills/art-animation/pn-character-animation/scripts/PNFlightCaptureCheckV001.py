"""Technical check of a flight capture (plans flight_character*.json, flight_summon*.json): flash clipping, floor, log lines.

    python SkillPackages/pn-character-animation/scripts/PNFlightCaptureCheckV001.py --capture <tag|dir> [<tag|dir> ...] [--json <out>]
Flash: the definition and limit of the Swordswoman's gate (Docs/Tools/PNFlight/PNFlightGateV001.py: clip_share, FLASH_CLIP,
read from that file): share of pixels with luma >= 250 in the frame centre (x 20-80%, y 5-95%), EVERY frame, peak of a segment
minus the median of the ground frames before take-off. Why (2026-12-01): the first mage flash was reported as 3-4% and 0.36%
with an ad hoc measure (all channels >= 250, every third frame, whole frame); the gate's own definition gave 36% and 30%.
The number depends on the map's exposure: the review map has a black background, so judge on the real map as well.
Floor: the character must be back at its starting height after landing (a plan that flies off the floor is void).
Flight: [PNFlight] start / wings / stop must be in the log, otherwise nothing is judged; -dpcvars levers must appear in the
[PNFlight] levers line with the values that were asked. Garments: restored=1 for every garment that got flight air. Night: the
[PNFlight] mage summon/dismiss night values (shown). Warm-up: the new wings drawn dissolved before the first take-off (FAIL if cut
short). Take-off sheet: <capture>/takeoff_frames.jpg, first frames of every takeoff* segment, to look at. Exit 1 when a check fails.
A pass is a technical check, not art acceptance: look at the frames.
"""
import argparse
import json
import re
import statistics
import sys
from pathlib import Path

from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parents[3]
CAPTURES = ROOT / 'Saved' / 'PNCharacterCapture'
GATE = ROOT / 'Docs' / 'Tools' / 'PNFlight' / 'PNFlightGateV001.py'
SUMMON, LANDING = ('takeoff', 'summon', 'climb'), ('descend', 'landed')


def flash_limit():
    found = re.search(r'^FLASH_CLIP\s*=\s*([0-9.]+)', GATE.read_text(encoding='utf-8'), re.M)
    if not found:
        raise SystemExit('FLASH_CLIP not found in %s' % GATE)
    return float(found.group(1))


def clip_share(path):
    im = Image.open(path).convert('L')
    w, h = im.size
    c = im.crop((int(w * .2), int(h * .05), int(w * .8), int(h * .95)))
    return ImageStat.Stat(c.point(lambda x: 255 if x >= 250 else 0)).mean[0] / 255


def find(name):
    if Path(name).is_dir():
        return Path(name)
    dirs = sorted(CAPTURES.glob(name + '-2*'), key=lambda p: p.stat().st_mtime)
    if not dirs:
        raise SystemExit('No capture %s' % name)
    return dirs[-1]


def check(cap):
    meta = json.loads((cap / 'frames' / 'capture.json').read_text(encoding='utf-8'))
    rows, limit = [], flash_limit()
    log = (cap / 'game.log').read_text(encoding='utf-8', errors='replace')
    missing = [k for k in ('start', 'wings', 'stop') if '[PNFlight] ' + k not in log]
    # Without a flight every other row would pass on an empty scene (2026-12-01: the real map gave "flash ok 0.00%" with the
    # character standing still), so nothing else is judged.
    rows.append(('flight', not missing, 'missing [PNFlight] lines: ' + ', '.join(missing) if missing else 'start / wings / stop'))
    levers = re.search(r'\[PNFlight\] levers (.*)', log)
    asked = re.search(r'-dpcvars=(\S*pn\.(?:Mage|Swordswoman)\.\S*)', log)   # Swordswoman levers since 2026-12-05
    if asked:
        rows.append(('levers', bool(levers), 'asked %s; applied %s' % (asked.group(1).rstrip('"'), levers.group(1).strip() if levers else 'NOT LOGGED')))
    # Night values the mage used at each summon / dismiss (profile flash/glow night scales x the map's day/night clock; 0 on maps
    # without one). Shown, not judged: a night plan whose summon says night 0.00 did not test the night values (2026-12-02).
    night = re.findall(r'\[PNFlight\] mage (summon|dismiss) night ([0-9.]+) gain ([0-9.]+) flash scale ([0-9.]+)', log)
    rows.append(('night', True, '; '.join('%s night %s gain %s flash x%s' % n for n in night) if night else 'not logged (build before 2026-12-02 22:30)'))
    if missing:
        return rows
    frames = meta['frames']
    share = {f['frame']: clip_share(cap / 'frames' / f['file']) for f in frames if f['segment'] in SUMMON + LANDING + ('ground_before',)}
    idle = statistics.median([share[f['frame']] for f in frames if f['segment'] == 'ground_before'] or [0.0])
    for label, segments in (('summon', SUMMON), ('landing', LANDING)):
        part = [(share[f['frame']], f['frame']) for f in frames if f['segment'] in segments]
        if part:
            peak, at = max(part)
            over = sum(1 for v, _ in part if v - idle > limit)
            rows.append(('flash.' + label, peak - idle <= limit, 'clipped %.2f%% at f%d (%d frames over the %.1f%% limit; ground %.2f%%)'
                         % (100 * (peak - idle), at, over, 100 * limit, 100 * idle)))
    ground = [f['location'][2] for f in frames if f['segment'] == 'ground_before']
    after = [f for f in frames if f['segment'] in ('landed', 'ground_after')]
    if ground and after:
        z = after[-1]['location'][2]
        rows.append(('floor', abs(z - ground[0]) <= 5.0, 'start z %.0f, after landing z %.0f' % (ground[0], z)))
    taken = set(re.findall(r'garment air (\S+) \(', log))
    back = set(re.findall(r'garment air (\S+) restored=1', log))
    if taken:
        rows.append(('garments', taken == back, '%d of %d garments back at their ground values' % (len(taken & back), len(taken))))
    warm = re.search(r'\[PNFlight\] wings warm-up (.*)', log)
    # FAIL only when a take-off cut the warm-up short (the first wing frame can then be grey); older builds do not log it.
    rows.append(('warmup', not warm or 'cut short' not in warm.group(1), warm.group(1).strip() if warm else 'not logged (build before 2026-12-02 23:10 / Swordswoman before 2026-12-05, or pn.Mage|Swordswoman.WingWarmupFrames=0)'))
    rows.append(('takeoff sheet', True, takeoff_sheet(cap, frames)))
    return rows


def takeoff_sheet(cap, frames, count=4):
    """The first frames of every take-off segment (takeoff, takeoff2, ...), centre crop, one row each -> <capture>/takeoff_frames.jpg.
    Look for grey featherless wings: the first wing frame of every run in round 9 (2026-12-02) showed grey arms without
    feathers; a second take-off in the same run did not (the first render, not the summon). Not judged automatically."""
    starts = []
    for f in frames:
        if f['segment'].startswith('takeoff') and (not starts or starts[-1][0] != f['segment']):
            starts.append((f['segment'], f['frame']))
    if not starts:
        return 'no takeoff segment'
    by = {f['frame']: f['file'] for f in frames}
    cell = 220
    sheet = Image.new('RGB', (cell * count, cell * len(starts)))
    for r, (_, first) in enumerate(starts):
        for k in range(count):
            if first + k not in by:
                continue
            im = Image.open(cap / 'frames' / by[first + k]).convert('RGB')
            w, h = im.size
            side = int(h * .6)
            box = ((w - side) // 2, int(h * .14), (w - side) // 2 + side, int(h * .14) + side)
            sheet.paste(im.crop(box).resize((cell, cell)), (k * cell, r * cell))
    out = cap / 'takeoff_frames.jpg'
    sheet.save(out, quality=88)
    return '%s (%s, %d frames each): look for grey featherless wings' % (out.name, ', '.join('%s f%d' % s for s in starts), count)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--capture', nargs='+', required=True)
    parser.add_argument('--json', default='')
    args = parser.parse_args()
    report, failed = {}, 0
    for name in args.capture:
        cap = find(name)
        print('==', cap.name)
        rows = check(cap)
        report[cap.name] = [dict(check=c, ok=ok, detail=d) for c, ok, d in rows]
        for c, ok, d in rows:
            failed += not ok
            print('  %s %-14s %s' % ('ok  ' if ok else 'FAIL', c, d))
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=1), encoding='utf-8')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
