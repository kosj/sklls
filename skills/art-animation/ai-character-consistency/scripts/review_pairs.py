"""수정 전후 그림을 한 장에 모아 검수표를 만듭니다. 고친 인물의 머리처럼 바뀐 곳을 크게 잘라 나란히 놓습니다.

  python3 review_pairs.py 전폴더 후폴더 검수표.jpg
  python3 review_pairs.py before/ after/ sheet.jpg --before-prefix bg_ --names office,store,cafe
  python3 review_pairs.py before/ after/ sheets/r.jpg --per-sheet 24        (24쌍씩 여러 장: r0.jpg, r1.jpg …)

같은 이름(확장자 무시, --before-prefix/--after-prefix 를 뗀 이름)끼리 짝을 짓습니다. AVIF도 엽니다(pillow-avif-plugin).
칸마다 [전 확대 | 후 확대 | 후 전체 축소 + 확대한 곳 빨간 상자]를 놓습니다.
확대할 곳은 전후 차이가 가장 큰 덩어리입니다. 차이가 없으면 '변화 없음'으로 표시합니다.
여러 인물·거울 속 모습처럼 고칠 곳이 둘 이상이면 오른쪽 축소 그림에서 빠진 곳이 없는지 같이 봅니다.
"""
import argparse
import glob
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
try:
    import pillow_avif  # noqa: F401
except Exception:
    pass

ap = argparse.ArgumentParser()
ap.add_argument('before_dir')
ap.add_argument('after_dir')
ap.add_argument('out')
ap.add_argument('--before-prefix', default='')
ap.add_argument('--after-prefix', default='')
ap.add_argument('--names', help='쉼표로 구분한 이름 (기본: 양쪽에 다 있는 모든 이름, 이름순)')
ap.add_argument('--per-sheet', type=int, default=0, help='한 장에 넣을 쌍 수 (0이면 한 장에 모두)')
ap.add_argument('--threshold', type=float, default=10)
ap.add_argument('--tile', type=int, default=230, help='확대 그림 높이 px')
ap.add_argument('--width', type=int, default=1800)
a = ap.parse_args()


def index(d, prefix):
    out = {}
    for p in glob.glob(os.path.join(d, '*')):
        stem, ext = os.path.splitext(os.path.basename(p))
        if ext.lower() not in ('.jpg', '.jpeg', '.png', '.webp', '.avif'):
            continue
        if prefix and stem.startswith(prefix):
            stem = stem[len(prefix):]
        out[stem] = p
    return out


def font(size):
    for f in glob.glob('/usr/share/fonts/**/*.tt[fc]', recursive=True):
        if any(k in f for k in ('NotoSansCJK', 'Nanum', 'Noto Sans CJK', 'DejaVuSans.ttf')):
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                pass
    return ImageFont.load_default()


B, A = index(a.before_dir, a.before_prefix), index(a.after_dir, a.after_prefix)
names = a.names.split(',') if a.names else sorted(set(B) & set(A))
missing = [n for n in names if n not in B or n not in A]
if missing:
    print('짝이 없는 이름:', missing)
names = [n for n in names if n in B and n in A]
F = font(16)


def tile(name):
    after = Image.open(A[name]).convert('RGB')
    W, H = after.size
    before = Image.open(B[name]).convert('RGB').resize((W, H))
    x = np.asarray(before, np.float32)
    y = np.asarray(after, np.float32)
    d = cv2.GaussianBlur(np.abs(x - y).mean(2), (0, 0), 4)
    n, lab, st, _ = cv2.connectedComponentsWithStats((d > a.threshold).astype(np.uint8))
    changed = n > 1
    if changed:
        i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        bx, by, bw, bh = st[i, :4]
    else:
        bx, by, bw, bh = W // 3, H // 4, W // 3, H // 2
    s = max(bw, bh, H // 4) * 1.25
    cx, cy = bx + bw / 2, by + bh / 2
    x0, y0 = int(max(0, cx - s / 2)), int(max(0, cy - s / 2))
    x1, y1 = int(min(W, cx + s / 2)), int(min(H, cy + s / 2))
    th = a.tile
    cb, ca = before.crop((x0, y0, x1, y1)), after.crop((x0, y0, x1, y1))
    sc = th / cb.height
    cb, ca = cb.resize((max(1, int(cb.width * sc)), th)), ca.resize((max(1, int(ca.width * sc)), th))
    tw = 160
    small = after.resize((tw, int(H * tw / W)))
    t = Image.new('RGB', (cb.width + ca.width + tw + 14, th + 24), 'white')
    t.paste(cb, (0, 24))
    t.paste(ca, (cb.width + 4, 24))
    ox = cb.width + ca.width + 10
    t.paste(small, (ox, 24))
    dr = ImageDraw.Draw(t)
    k = tw / W
    dr.rectangle([ox + x0 * k, 24 + y0 * k, ox + x1 * k, 24 + y1 * k], outline='red', width=2)
    dr.text((2, 3), name + ('' if changed else '  (변화 없음)'), fill='black' if changed else 'red', font=F)
    return t


def sheet(tiles, path):
    rows, cur, cw = [], [], 0
    for t in tiles:
        if cw + t.width > a.width and cur:
            rows.append(cur)
            cur, cw = [], 0
        cur.append(t)
        cw += t.width + 8
    if cur:
        rows.append(cur)
    h = sum(max(t.height for t in r) + 8 for r in rows)
    im = Image.new('RGB', (a.width, max(h, 1)), '#cccccc')
    y = 0
    for r in rows:
        x = 0
        for t in r:
            im.paste(t, (x, y))
            x += t.width + 8
        y += max(t.height for t in r) + 8
    im.save(path, quality=82)
    print('saved', path, im.size)


tiles = [tile(n) for n in names]
if a.per_sheet and len(tiles) > a.per_sheet:
    stem, ext = os.path.splitext(a.out)
    for k in range(0, len(tiles), a.per_sheet):
        sheet(tiles[k:k + a.per_sheet], f'{stem}{k // a.per_sheet}{ext}')
else:
    sheet(tiles, a.out)
