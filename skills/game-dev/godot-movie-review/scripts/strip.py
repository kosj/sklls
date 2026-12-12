#!/usr/bin/env python3
"""Contact sheet of recorded frames: a crop of every n-th frame in a grid, each labelled with its
frame number - to see motion frame by frame (a turn, a blow and its reaction, a transition).

    strip.py <frame dir> <first> <last> <step> <out.png> [--box x0,y0,x1,y1] [--scale 0.5]
             [--cols 6] [--bright 1.0]

Frames are <dir>/f%08d.png (record.sh / Godot --write-movie). Crop tight on what moves (the feet
for sliding, the head and shoulders for a turn) and use --bright 1.6 when they are in shadow.
From Rune Bastion (https://github.com/kosj/rune-bastion-defence)."""
import argparse
import os
from PIL import Image, ImageDraw, ImageEnhance

ap = argparse.ArgumentParser()
ap.add_argument("dir"); ap.add_argument("first", type=int); ap.add_argument("last", type=int)
ap.add_argument("step", type=int); ap.add_argument("out")
ap.add_argument("--box"); ap.add_argument("--scale", type=float, default=0.5)
ap.add_argument("--cols", type=int, default=6); ap.add_argument("--bright", type=float, default=1.0)
a = ap.parse_args()
files = [os.path.join(a.dir, "f%08d.png" % i) for i in range(a.first, a.last, a.step)]
files = [f for f in files if os.path.exists(f)]
if not files:
    raise SystemExit("no frames in range")
ims = []
for f in files:
    im = Image.open(f).convert("RGB")
    if a.box:
        im = im.crop(tuple(int(v) for v in a.box.split(",")))
    ims.append(im)
w, h = int(ims[0].width * a.scale), int(ims[0].height * a.scale)
rows = (len(ims) + a.cols - 1) // a.cols
sheet = Image.new("RGB", (w * a.cols, h * rows))
dr = ImageDraw.Draw(sheet)
for i, im in enumerate(ims):
    x, y = (i % a.cols) * w, (i // a.cols) * h
    sheet.paste(im.resize((w, h)), (x, y))
    n = os.path.basename(files[i])[1:9].lstrip("0") or "0"
    dr.text((x + 3, y + 3), n, fill=(255, 255, 0))
if a.bright != 1.0:
    sheet = ImageEnhance.Brightness(sheet).enhance(a.bright)
sheet.save(a.out)
print("wrote", a.out, sheet.size, len(ims), "frames")
