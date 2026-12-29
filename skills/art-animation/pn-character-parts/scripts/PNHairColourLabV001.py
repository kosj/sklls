"""Hair colour of a reference image and of rendered captures in Lab, by lightness percentile (pure Python + PIL).

Why: picking a hair colour by eye ("rich honey gold") missed the reference by 2x in chroma; the hair material's levers are
not what their names suggest (see references/metahuman.md, item 9). Measure the hair pixels only, compare per lightness
band, and read hue targets relative to the skin when the reference is a graded illustration.

  python PNHairColourLabV001.py box <image> x0 y0 x1 y1 label [<image> x0 y0 x1 y1 label ...]
  python PNHairColourLabV001.py spec <spec.json> --hair <capture tag or dir> [--hair ...] [--skin <capture tag or dir>]
                                     [--out <result.json>]

A capture tag resolves to the newest Saved/PNCharacterCapture/<tag>-<stamp> folder (or pass the folder). The spec names the
reference regions and, per capture plan, which frame and box hold the hair (and the skin). Spec example:
  Docs/Characters/CHR_002_ElementalMage/AAA/PNMageHairColourMeasureV001.json
Pixels counted: Lab b > 4, L > 35, a > -2 inside the box (hair and skin; drops sky, shadow and blue cloth).
Each percentile row averages the pixels within +-3 L of that percentile, so rows compare like-lit hair with like-lit hair.
"""
import json
import math
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
PERCENTILES = (10, 50, 90, 97)


def lab(r, g, b):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    R, G, B = lin(r), lin(g), lin(b)
    x = (0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.9505
    y = 0.2126 * R + 0.7152 * G + 0.0722 * B
    z = (0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.089
    f = [v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116 for v in (x, y, z)]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


def measure(path, box, label):
    im = Image.open(path).convert('RGB').crop(tuple(box))
    w, h = im.size
    step = max(1, int(math.sqrt(w * h / 6000)))
    rows = []
    for y in range(0, h, step):
        for x in range(0, w, step):
            p = im.getpixel((x, y))
            L, a, b = lab(*p)
            if b > 4 and L > 35 and a > -2:
                rows.append((L, a, b, p))
    rows.sort()
    result = {'label': label, 'image': str(path), 'box': list(box), 'pixels': len(rows), 'bands': {}}
    if not rows:
        return result
    for q in PERCENTILES:
        mid = rows[int(q / 100 * (len(rows) - 1))][0]
        near = [t for t in rows if abs(t[0] - mid) < 3]
        n = len(near)
        a = sum(t[1] for t in near) / n
        b = sum(t[2] for t in near) / n
        result['bands']['p%d' % q] = {'L': round(mid, 1), 'a': round(a, 2), 'b': round(b, 2), 'chroma': round(math.hypot(a, b), 2),
                                      'hue': round(math.degrees(math.atan2(b, a)), 1),
                                      'srgb': [round(sum(t[3][k] for t in near) / n) for k in range(3)]}
    return result


def show(m):
    print('== %s  px %d  (%s)' % (m['label'], m['pixels'], Path(m['image']).name))
    for q, r in m['bands'].items():
        print('  L %s %3.0f  a %5.1f  b %5.1f  chroma %4.1f  hue %3.0f  sRGB %s' % (q, r['L'], r['a'], r['b'], r['chroma'], r['hue'], r['srgb']))


def capture_dir(tag):
    p = Path(tag)
    if not p.is_absolute():
        p = ROOT / p
    if p.is_dir():
        return p
    found = sorted((ROOT / 'Saved' / 'PNCharacterCapture').glob(tag + '-*'))
    if not found:
        raise SystemExit('No capture for tag %s' % tag)
    return found[-1]


def plan_name(cap):
    """The capture tool records its plan path in run.json (PowerShell writes it with a BOM)."""
    run = cap / 'run.json'
    if run.is_file():
        plan = json.loads(run.read_text(encoding='utf-8-sig')).get('plan')
        if plan:
            return Path(plan).stem
    return None


def regions_for(spec, cap, kind):
    name = plan_name(cap)
    views = spec['captures'].get(name or '', {}).get(kind, [])
    if not views:
        raise SystemExit('%s: plan %s has no %s regions in the spec (plans: %s)' % (cap.name, name, kind, ', '.join(spec['captures'])))
    return [(cap / 'frames' / v['frame'], v['box'], '%s_%s' % (cap.name.rsplit('-', 2)[0], v['label']), v) for v in views]


def run_spec(argv):
    spec_path = Path(argv[0])
    spec = json.loads((spec_path if spec_path.is_absolute() else ROOT / spec_path).read_text(encoding='utf-8'))
    hair, skin, out = [], None, None
    i = 1
    while i < len(argv):
        if argv[i] == '--hair':
            hair.append(argv[i + 1])
        elif argv[i] == '--skin':
            skin = argv[i + 1]
        elif argv[i] == '--out':
            out = Path(argv[i + 1])
        else:
            raise SystemExit('Unknown argument %s' % argv[i])
        i += 2
    ref = spec['reference']
    ref_img = ROOT / ref['image']
    ref_hair = {k: measure(ref_img, box, 'ref_' + k) for k, box in ref['hair'].items()}
    for m in ref_hair.values():
        show(m)
    offset = None
    skin_rows = {}
    if skin and ref.get('skin'):
        skin_rows['reference'] = measure(ref_img, ref['skin'], 'ref_skin')
        cap = capture_dir(skin)
        path, box, label, _ = regions_for(spec, cap, 'skin')[0]
        skin_rows['render'] = measure(path, box, label)
        show(skin_rows['reference'])
        show(skin_rows['render'])
        offset = skin_rows['reference']['bands']['p50']['hue'] - skin_rows['render']['bands']['p50']['hue']
        print('skin hue offset (reference - render) %+.1f deg: hair hue targets below are shifted by %+.1f' % (offset, -offset))
    result = {'spec': str(spec_path), 'reference': ref_hair, 'skin': skin_rows, 'skin_hue_offset': offset, 'renders': []}
    for tag in hair:
        cap = capture_dir(tag)
        for path, box, label, view in regions_for(spec, cap, 'hair'):
            m = measure(path, box, label)
            show(m)
            target = ref_hair[view['compare']]
            delta = {}
            for q, r in m['bands'].items():
                t = target['bands'].get(q)
                if not t:
                    continue
                hue_target = t['hue'] - (offset or 0.0)
                delta[q] = {'a': round(r['a'] - t['a'], 2), 'b': round(r['b'] - t['b'], 2), 'chroma': round(r['chroma'] - t['chroma'], 2),
                            'hue': round(r['hue'] - hue_target, 1)}
                print('    vs %s %s: da %+5.1f  db %+5.1f  dchroma %+5.1f  dhue %+4.0f%s' % (
                    view['compare'], q, delta[q]['a'], delta[q]['b'], delta[q]['chroma'], delta[q]['hue'], ' (skin-relative)' if offset is not None else ''))
            m['compare'] = view['compare']
            m['delta'] = delta
            result['renders'].append(m)
    if out:
        out = out if out.is_absolute() else ROOT / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=1), encoding='utf-8')
        print('Wrote', out)


def main():
    args = sys.argv[1:]
    if not args or args[0] not in ('box', 'spec'):
        raise SystemExit(__doc__)
    if args[0] == 'spec':
        return run_spec(args[1:])
    args = args[1:]
    while args:
        path, box, label, args = args[0], [int(v) for v in args[1:5]], args[5], args[6:]
        show(measure(path, box, label))


if __name__ == '__main__':
    main()
