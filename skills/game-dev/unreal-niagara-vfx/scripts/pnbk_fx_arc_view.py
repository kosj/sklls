"""From which side does a sword cut disappear? A crescent is a flat band in the plane of the cut: when that plane goes through the camera it is a paper seen from its edge, and the material's EdgeOnFade
removes it. 1 second, no engine.

  python pnbk_fx_arc_view.py                          table: share of each cut that is seen, hero turned -40..40 degrees against the camera
  python pnbk_fx_arc_view.py --draw out.jpg Basic2/Cut:0.8 WrathCyclone/Last:-0.8
                                                      picture: flat beside leaned (the number is arc_slash's bowl), for the angles in --angles
Reads Saved/PNBerserker/FX/Source/BladeArc.json (pnbk_fx_blade_arc.py). Found on 2026-12-29: the three light blows had never shown their burning rim from the camera's own place (blind score of the chain 7.0),
and the last cut of the whirl was gone whenever he looked 20 degrees away from where the camera looks."""
import argparse
import json
import math

import numpy as np

EYE = (560.0, 190.0)      # ShoulderView: cm behind him, cm above the ground
norm = lambda x: x / np.linalg.norm(x)


def eye(turned):
    a = math.radians(-turned)
    return np.array([-EYE[0] * math.cos(a), -EYE[0] * math.sin(a), EYE[1]])


def at(e, s):
    c, u, v = (np.array(e[k]) for k in 'cuv')
    th = e['th0'] + (e['th1'] - e['th0']) * s
    return c, math.cos(th) * u + math.sin(th) * v, norm(math.cos(th) * v - math.sin(th) * u)


def seen(e, turned):
    cam, n, hit = eye(turned), np.array(e['n']), 0
    for s in np.linspace(0.05, 0.95, 19):
        c, r, _ = at(e, s)
        hit += abs(np.dot(n, norm(c + 1.4 * r - cam))) > 0.15
    return hit / 19.0


def draw(e, title, turned, bowl, w=420, h=300, tail=0.72, outer=1.45, inner=0.80):
    from PIL import Image, ImageDraw
    cam, n = eye(turned), np.array(e['n'])
    fw = norm(np.array([0, 0, 120.0]) - cam)
    rt = norm(np.cross(np.array([0, 0, 1.0]), fw))
    up, f = np.cross(fw, rt), w / 2 / math.tan(math.radians(40))
    pix = lambda p: (w / 2 + f * np.dot(p - cam, rt) / max(np.dot(p - cam, fw), 30), h / 2 - f * np.dot(p - cam, up) / max(np.dot(p - cam, fw), 30))
    c = np.array(e['c'])
    dot = np.dot(n, norm(np.array([cam[0] - c[0], cam[1] - c[1], 60.0])))
    edge = min(1.0, max(0.0, 1.35 - 3.0 * abs(dot)))      # as layers.edge_on and edge_side
    lean = bowl * (-1.0 if dot < 0 else 1.0) * edge
    im = Image.new('RGB', (w, h), (90, 120, 150))
    q = ImageDraw.Draw(im, 'RGBA')
    q.rectangle([0, h / 2 + f * math.tan(math.asin(fw[2])), w, h], fill=(120, 130, 80, 255))      # the horizon
    b0, b1 = pix(np.array([0, 0, 0.0])), pix(np.array([0, 0, 186.0]))
    half = 0.16 * (b0[1] - b1[1])
    q.ellipse([b0[0] - half, b1[1], b0[0] + half, b0[1]], fill=(90, 30, 30, 255))
    last = None
    for i in range(61):
        s = i / 60.0
        c, r, t = at(e, s)
        side = norm(norm(r) + n * lean)
        wide = (outer - inner) * max(math.sin(math.pi * s ** (math.log(0.5) / math.log(tail))), 0.0) ** 0.55 * np.linalg.norm(r)
        rim = c + r * outer
        low = rim - side * wide
        m = min(1.0, max(0.0, (abs(np.dot(norm(np.cross(t, side)), norm(rim - cam))) - 0.05) / 0.25))
        m = m * m * (3 - 2 * m)
        if last is not None and rim[2] > -5:
            q.polygon([pix(last[0]), pix(rim), pix(low), pix(last[1])], fill=(255, 130, 20, int(190 * m)))
            q.line([pix(last[0]), pix(rim)], fill=(255, 250, 220, int(255 * m)), width=3)
        last = (rim, low)
    q.text((5, 5), '%s turned %d bowl %.1f edge-on %.2f' % (title, turned, bowl, edge), fill=(255, 255, 0, 255))
    return im


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('cuts', nargs='*')
    p.add_argument('--draw')
    p.add_argument('--angles', default='0,-10,-26,20')
    p.add_argument('--data', default='Saved/PNBerserker/FX/Source/BladeArc.json')
    o = p.parse_args()
    data = json.load(open(o.data, encoding='utf-8'))
    cuts = {'%s/%s' % (a, k): e for a, d in data.items() if isinstance(d, dict) for k, e in d.items() if isinstance(e, dict) and 'n' in e}
    if not o.draw:
        turn = range(-40, 41, 10)
        print('%-26s' % 'turned', ' '.join('%5d' % a for a in turn))
        for k, e in cuts.items():
            print('%-26s' % k, ' '.join('%5.2f' % seen(e, a) for a in turn))
    else:
        from PIL import Image
        want, turn = o.cuts or [k + ':0.8' for k in cuts], [int(a) for a in o.angles.split(',')]
        sheet = Image.new('RGB', (840 * len(turn), 300 * len(want)))
        for row, item in enumerate(want):
            k, _, bowl = item.partition(':')
            for col, a in enumerate(turn):
                for j, b in enumerate((0.0, float(bowl or 0.8))):
                    sheet.paste(draw(cuts[k], k, a, b), ((col * 2 + j) * 420, row * 300))
        sheet.save(o.draw, quality=88)
        print('saved', o.draw, sheet.size)
