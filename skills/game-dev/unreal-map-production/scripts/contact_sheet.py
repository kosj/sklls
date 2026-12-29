#!/usr/bin/env python3
"""Lays pictures side by side with their names, whole or cut out, so that a defect is judged enlarged and against its other state.

    python contact_sheet.py out.png a.png b.png@x0,y0,x1,y1 "as it was=c.png" [wide=960] [columns=2]       needs Pillow
`@` cuts out a piece (pixels of the picture), `name=` sets the caption."""
import os, re, sys
from PIL import Image, ImageDraw

if len(sys.argv) < 3:
    sys.exit(__doc__)
opt = dict(q.split('=', 1) for q in sys.argv[2:] if re.match(r'^(wide|columns)=\d+$', q)); wide, columns = int(opt.get('wide', 960)), int(opt.get('columns', 2)); tiles = []
for word in (q for q in sys.argv[2:] if not re.match(r'^(wide|columns)=\d+$', q)):
    name, path = word.split('=', 1) if '=' in word and not os.path.exists(word) else ('', word); cut = re.search(r'@(\d+),(\d+),(\d+),(\d+)$', path); path = path[:cut.start()] if cut else path
    image = Image.open(path).convert('RGB'); image = image.crop(tuple(map(int, cut.groups()))) if cut else image
    image = image.resize((wide, round(wide * image.height / image.width)), Image.LANCZOS); draw = ImageDraw.Draw(image); text = name or os.path.basename(path); box = draw.textbbox((8, 6), text); draw.rectangle((box[0] - 4, box[1] - 3, box[2] + 4, box[3] + 3), fill=(0, 0, 0)); draw.text((8, 6), text, fill=(255, 255, 255)); tiles.append(image)
high = max(t.height for t in tiles) + 4; sheet = Image.new('RGB', ((wide + 4) * min(columns, len(tiles)) - 4, high * -(-len(tiles) // columns) - 4))
for i, t in enumerate(tiles):
    sheet.paste(t, (i % columns * (wide + 4), i // columns * high))
sheet.save(sys.argv[1]); print(sys.argv[1], sheet.size, len(tiles), 'pictures')
