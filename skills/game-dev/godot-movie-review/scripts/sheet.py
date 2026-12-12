#!/usr/bin/env python3
"""Puts stills side by side with a caption each: before / after, PC / phone, picture / live.

    sheet.py <out.png> <image>[=caption] [<image>[=caption] ...] [--cols 2] [--width 800]

Images of different shapes (a 16:9 PC shot next to a 9:16 phone shot) keep their aspect.
From Rune Bastion (https://github.com/kosj/rune-bastion-defence)."""
import sys
from PIL import Image, ImageDraw

args = sys.argv[1:]
cols, width = 2, 800
if "--cols" in args:
    i = args.index("--cols"); cols = int(args[i + 1]); del args[i:i + 2]
if "--width" in args:
    i = args.index("--width"); width = int(args[i + 1]); del args[i:i + 2]
if len(args) < 2:
    raise SystemExit(__doc__)
out, items = args[0], args[1:]
ims, caps = [], []
for it in items:
    path, _, cap = it.partition("=")
    ims.append(Image.open(path).convert("RGB"))
    caps.append(cap)
hs = [int(im.height * width / im.width) for im in ims]
rows = (len(ims) + cols - 1) // cols
pad = 22
H = sum(max(hs[r * cols:(r + 1) * cols]) + pad for r in range(rows))
o = Image.new("RGB", (width * cols, H), (28, 28, 32))
d = ImageDraw.Draw(o)
y = 0
for r in range(rows):
    rh = max(hs[r * cols:(r + 1) * cols])
    for c in range(cols):
        i = r * cols + c
        if i < len(ims):
            d.text((c * width + 6, y + 4), caps[i], fill=(235, 235, 235))
            o.paste(ims[i].resize((width, hs[i])), (c * width, y + pad))
    y += rh + pad
o.save(out)
print("wrote", out, o.size)
