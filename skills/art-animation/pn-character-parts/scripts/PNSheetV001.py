"""Aspect-preserving review sheet (rows of images with captions). System Python + Pillow.

    python SkillPackages/pn-character-parts/scripts/PNSheetV001.py --out sheet.jpg --row "before:a.png,b.png" --row "after:c.png,d.png" [--height 900]
Each --row is "<label>:<comma separated cells>". Cells keep their aspect ratio at a common height. A cell is
  <file>[#x0,y0,x1,y1]                 an image file, optionally cropped (pixels of the source image)
  cap:<tag>@<pick>[#x0,y0,x1,y1]       a frame of the newest capture Saved/PNCharacterCapture/<tag>-<time>, where <pick>
                                       is a plan segment label (its first frame, e.g. turn045) or f<frame number> (f120)
Capture rows (2026-11-26: five rounds of V004/V005/V006/wind comparisons were built by a hand-written script):
    --capture-row "V005=r_h5_turn" --capture-row "V006=r_h6_turn" --picks turn000,turn045,turn315 [--crop 180,0,800,560]
  one row per capture tag, one cell per pick, all with the same crop; they follow the --row rows.
Example, reference next to captures:  --row "ref:Docs/.../Reference/PNMageUserReference_20261122.webp#250,0,720,560,cap:r_h6_face@front,cap:r_h6_turn@turn315"
"""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]


def newest_capture(captures, tag):
    dirs = sorted(captures.glob(tag + '-*'), key=lambda p: p.stat().st_mtime)
    if not dirs:
        raise SystemExit('No capture %s-* in %s' % (tag, captures))
    return dirs[-1]


def capture_frame(captures, tag, pick):
    cap = newest_capture(captures, tag)
    meta = json.loads((cap / 'frames' / 'capture.json').read_text(encoding='utf-8'))
    if pick[:1] == 'f' and pick[1:].isdigit():
        found = next((f for f in meta['frames'] if f['frame'] == int(pick[1:])), None)
    else:
        found = next((f for f in meta['frames'] if f.get('segment') == pick), None)
    if not found:
        raise SystemExit('%s has no frame for %s' % (cap.name, pick))
    return cap / 'frames' / found['file']


def load_cell(cell, base, captures, crop=None):
    """(caption, image) for one cell spec."""
    if '#' in cell:
        cell, box = cell.split('#', 1)
        crop = tuple(int(v) for v in box.split(','))
    if cell.startswith('cap:'):
        tag, pick = cell[4:].split('@', 1)
        path, name = capture_frame(captures, tag, pick), '%s@%s' % (tag, pick)
    else:
        path, name = base / cell, Path(cell).stem
    image = Image.open(path).convert('RGB')
    return name, image.crop(crop) if crop else image


def split_cells(files):
    """Comma-separated cells; the commas inside a #x0,y0,x1,y1 crop belong to that cell."""
    cells, parts = [], files.split(',')
    i = 0
    while i < len(parts):
        cell = parts[i]
        if '#' in cell:
            cell = ','.join(parts[i:i + 4])
            i += 4
        else:
            i += 1
        if cell:
            cells.append(cell)
    return cells


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    parser.add_argument('--row', action='append', default=[])
    parser.add_argument('--capture-row', action='append', default=[], help='"<label>=<capture tag>", cells from --picks')
    parser.add_argument('--picks', default='', help='segment labels or f<frame> for --capture-row')
    parser.add_argument('--crop', default='', help='x0,y0,x1,y1 for every --capture-row cell')
    parser.add_argument('--height', type=int, default=900)
    parser.add_argument('--base', default='')
    parser.add_argument('--captures', default=str(ROOT / 'Saved' / 'PNCharacterCapture'))
    args = parser.parse_args()
    if not args.row and not args.capture_row:
        raise SystemExit('Give --row and/or --capture-row')
    base = Path(args.base) if args.base else Path('.')
    captures = Path(args.captures)
    crop = tuple(int(v) for v in args.crop.split(',')) if args.crop else None
    specs = [(label, [(cell, None) for cell in split_cells(files)]) for label, files in (s.split(':', 1) for s in args.row)]
    for spec in args.capture_row:
        label, tag = spec.split('=', 1)
        specs.append((label, [('cap:%s@%s' % (tag, pick), crop) for pick in args.picks.split(',') if pick]))
    rows = []
    for label, cells in specs:
        images = []
        for cell, cell_crop in cells:
            name, image = load_cell(cell, base, captures, cell_crop)
            width = round(image.width * args.height / image.height)
            images.append((name, image.resize((width, args.height), Image.LANCZOS)))
        rows.append((label, images))
    caption = 28
    font = None
    for name in ('malgun.ttf', 'NotoSansCJK-Regular.ttc', 'arial.ttf'):   # Malgun Gothic covers Hangul on Windows
        try:
            font = ImageFont.truetype(name, 20)
            break
        except OSError:
            continue
    font = font or ImageFont.load_default()
    width = max(sum(img.width for _, img in images) for _, images in rows)
    sheet = Image.new('RGB', (width, len(rows) * (args.height + caption)), (24, 24, 24))
    draw = ImageDraw.Draw(sheet)
    y = 0
    for label, images in rows:
        x = 0
        for name, image in images:
            sheet.paste(image, (x, y + caption))
            draw.text((x + 6, y + 4), '%s  %s' % (label, name), fill=(235, 235, 235), font=font)
            x += image.width
        y += args.height + caption
    sheet.save(args.out, quality=90)
    print('sheet -> %s (%dx%d)' % (args.out, sheet.width, sheet.height))


if __name__ == '__main__':
    main()
