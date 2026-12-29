"""Contact sheet of a capture run (a folder with capture.json and its pictures). Plain Python + PIL.

    python PNCaptureSheetV001.py <run folder> <out.jpg> [--cols 6] [--width 420] <what> ...
      what = segment:count[:x0,y0,x1,y1]     count pictures spread evenly over a segment
             #frame[:x0,y0,x1,y1]            one picture by its number in capture.json
      nothing                                lists the segments, their pictures and first frame
The crop is in pixels of the picture. Every cell carries its segment and frame number, so a defect can be named.
"""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    p = argparse.ArgumentParser(); p.add_argument('run', type=Path); p.add_argument('out', type=Path, nargs='?'); p.add_argument('--cols', type=int, default=6)
    p.add_argument('--width', type=int, default=420); a, what = p.parse_known_args()
    frames = [f for f in json.loads((a.run / 'capture.json').read_text(encoding='utf-8-sig'))['frames'] if f.get('file')]; by = {}
    for f in frames: by.setdefault(f['segment'], []).append(f)
    if not what:
        for k, v in by.items(): print('%-16s %4d pictures from #%d' % (k, len(v), v[0]['frame']))
        return
    number = {f['frame']: f for f in frames}; cells = []
    for w in what:
        q = w.split(':'); one = w.startswith('#'); box = q[1] if one and len(q) > 1 else q[2] if not one and len(q) > 2 else None
        if one: pick = [number[int(q[0][1:])]]
        else: v = by[q[0]]; n = min(int(q[1]), len(v)); pick = [v[int((i + .5) * len(v) / n)] for i in range(n)]
        for f in pick:
            im = Image.open(a.run / f['file']).convert('RGB'); im = im.crop(tuple(int(x) for x in box.split(','))) if box else im
            im = im.resize((a.width, im.height * a.width // im.width), Image.LANCZOS); ImageDraw.Draw(im).text((4, 3), '%s #%d' % (f['segment'], f['frame']), fill='yellow'); cells.append(im)
    h = max(c.height for c in cells); sheet = Image.new('RGB', (a.cols * a.width, -(-len(cells) // a.cols) * h))
    for i, c in enumerate(cells): sheet.paste(c, ((i % a.cols) * a.width, (i // a.cols) * h))
    a.out.parent.mkdir(parents=True, exist_ok=True); sheet.save(a.out, quality=92); print(a.out, sheet.size, len(cells), 'pictures')


if __name__ == '__main__':
    main()
