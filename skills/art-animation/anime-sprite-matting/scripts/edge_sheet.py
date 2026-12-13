#!/usr/bin/env python3
"""투명 스프라이트 두 벌(고치기 전/후)을 어두운 배경 위에 나란히 놓고, 달라진 곳을 확대한 비교 그림을 만든다.

사용:
  python3 edge_sheet.py --before 전.png --after 후.png --out 비교.jpg [--crops 4] [--box x0,y0,x1,y1 ...] [--bg 60,35,20] [--label 렌]

- --box 를 주지 않으면 알파가 가장 많이 달라진 곳을 --crops 개 골라 자동으로 확대한다.
- 배경은 어두운 갈색(실내 장면)이 기본. 회색 배경 찌꺼기·흰 테는 어두운 배경에서 가장 잘 보인다.
  밝은 장면에 쓸 스프라이트면 --bg 230,220,200 으로 한 번 더 만든다.
- 그림을 고쳤으면 이 비교 그림을 사용자에게 꼭 보여 준다.
"""
import argparse
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('--before', required=True); ap.add_argument('--after', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--crops', type=int, default=4); ap.add_argument('--box', action='append', default=[])
ap.add_argument('--bg', default='60,35,20'); ap.add_argument('--label', default='')
ap.add_argument('--size', type=int, default=220, help='자동 상자 한 변(원본 픽셀)')
a = ap.parse_args()
bg = np.array([float(v) for v in a.bg.split(',')], np.float32)[::-1]


def load(p):
    m = cv2.imread(p, cv2.IMREAD_UNCHANGED).astype(np.float32)
    return m, m[..., 3] / 255


def comp(m):
    al = m[..., 3:] / 255
    return (m[..., :3] * al + bg * (1 - al)).clip(0, 255).astype(np.uint8)


B, ab = load(a.before); A, aa = load(a.after)
if B.shape != A.shape: raise SystemExit(f'크기가 다릅니다: {B.shape} {A.shape}')
H, W = ab.shape
boxes = [tuple(int(v) for v in b.split(',')) for b in a.box]
if not boxes:
    diff = cv2.GaussianBlur(np.abs(ab - aa), (0, 0), 8)
    s = a.size
    for _ in range(a.crops):
        y, x = np.unravel_index(np.argmax(diff), diff.shape)
        if diff[y, x] < 1e-3: break
        x0, y0 = int(np.clip(x - s // 2, 0, W - s)), int(np.clip(y - s // 2, 0, H - s))
        boxes.append((x0, y0, x0 + s, y0 + s)); diff[max(0, y0 - s // 2):y0 + s + s // 2, max(0, x0 - s // 2):x0 + s + s // 2] = 0
cb, ca = comp(B), comp(A)
scale = 360 / H
full = np.hstack([cv2.resize(cb, (int(W * scale), 360)), np.full((360, 8, 3), 255, np.uint8), cv2.resize(ca, (int(W * scale), 360))])
tiles = []
for (x0, y0, x1, y1) in boxes:
    z = 2 if (x1 - x0) <= 260 else 1
    t = np.hstack([cv2.resize(cb[y0:y1, x0:x1], None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST), np.full(((y1 - y0) * z, 6, 3), 255, np.uint8),
                   cv2.resize(ca[y0:y1, x0:x1], None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST)])
    tiles.append(t)
rows = [full] + tiles
Wm = max(r.shape[1] for r in rows)
sheet = np.vstack([np.pad(r, ((0, 10), (0, Wm - r.shape[1]), (0, 0)), constant_values=255) for r in rows])
sheet = np.pad(sheet, ((36, 0), (0, 0), (0, 0)), constant_values=255)
im = Image.fromarray(sheet[..., ::-1]); d = ImageDraw.Draw(im)
try: f = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 22, index=1)
except Exception: f = ImageFont.load_default()
d.text((6, 6), f'{a.label} 수정 전 (왼쪽) / 수정 후 (오른쪽)', fill=(40, 40, 40), font=f)
im.save(a.out, quality=88)
print(a.out, '상자', boxes)
