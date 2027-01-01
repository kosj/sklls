#!/usr/bin/env python3
"""장면마다 고르게 뽑은 그림을 한 줄씩 늘어놓는다. 본촬영 전에 구도, 가림, 비슷한 각도의 반복을 사람이 보는 도구.
사용: contact_sheet.py shots/ A,B,C sheet.jpg [--per 9] [--width 300]"""
import argparse, glob
from PIL import Image
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('dir'); p.add_argument('scenes'); p.add_argument('out'); p.add_argument('--per', type=int, default=9); p.add_argument('--width', type=int, default=300); a = p.parse_args()
rows = []
for s in a.scenes.split(','):
    f = sorted(glob.glob(f'{a.dir}/{s}[0-9][0-9][0-9][0-9].jpg'))
    if not f: raise SystemExit(f'{s}: 그림 없음')
    rows.append([f[round(i * (len(f) - 1) / max(1, a.per - 1))] for i in range(a.per)])
w0, h0 = Image.open(rows[0][0]).size; h = a.width * h0 // w0; im = Image.new('RGB', (a.width * a.per, h * len(rows)))
for y, r in enumerate(rows):
    for x, f in enumerate(r): im.paste(Image.open(f).convert('RGB').resize((a.width, h)), (x * a.width, y * h))
im.save(a.out, quality=88); print(a.out, im.size)
