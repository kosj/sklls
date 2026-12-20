"""머리카락 무게 지도: VARCO로 머리카락만 자홍(#FF00FF)으로 칠한 편집본에서 머리카락 자리를 뽑아 스탠딩 격자에 쓸 작은 지도를 만든다.

  python3 make_hairmap.py --orig art/raw/sh.png --paint raw/H_sh.png --matte art/matte/sh.png --out images/ch/sh_hw.webp [--check out.jpg]

출력: <out> (기본 192×256, 흑백) 흰색 = 머리카락. 경계는 부드럽게 흐린다(격자 꼭짓점에서 읽어 섞기 때문).
칠한 편집본은 가림을 얻는 데만 쓴다. 편집본이 원본과 어긋나면(머리 밖 평균 차이 8 넘음) 경고한다.
"""
import argparse, json
import numpy as np, cv2
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('--orig', required=True); ap.add_argument('--paint', required=True); ap.add_argument('--matte', required=True)
ap.add_argument('--out', required=True); ap.add_argument('--size', default='192x256'); ap.add_argument('--check')
ap.add_argument('--tol', type=float, default=110)
a = ap.parse_args()

O = np.asarray(Image.open(a.orig).convert('RGB'), np.float32)
H, W = O.shape[:2]
P = np.asarray(Image.open(a.paint).convert('RGB').resize((W, H), Image.LANCZOS), np.float32)
A = np.asarray(Image.open(a.matte).convert('RGBA').resize((W, H), Image.LANCZOS), np.float32)[..., 3] / 255

d = np.abs(P - np.array([255, 0, 255], np.float32)).max(2)
m = (d < a.tol) & (np.abs(P - O).mean(2) > 25)                      # 자홍에 가깝고 원본과 다른 곳
m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(m)
keep = np.zeros(n, bool); keep[1:] = st[1:, cv2.CC_STAT_AREA] > H * W * 0.0004   # 작은 점은 버린다
m = keep[lab] & (A > 0.3)
off = float(np.abs(P - O).mean(2)[~cv2.dilate(m.astype(np.uint8), np.ones((25, 25), np.uint8)).astype(bool) & (A > .5)].mean())

w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), W / 140)          # 경계를 부드럽게 (1152 폭에서 약 8px)
w = np.maximum(w, m * 0.85)                                           # 가는 가닥도 속은 거의 1
# 옷·팔에 둘러싸인 머리카락(팔 뒤로 지나가는 끝 등)은 덜 움직인다: 둘레에 배경이나 머리카락이 많을수록 자유롭다
k = int(W / 37) | 1
free = cv2.blur(((A < .5) | m).astype(np.float32), (k, k))
w = w * (0.45 + 0.55 * np.clip((free - .35) / .5, 0, 1))
sw, sh = map(int, a.size.split('x'))
small = cv2.resize(w, (sw, sh), interpolation=cv2.INTER_AREA)
Image.fromarray((small.clip(0, 1) * 255).astype(np.uint8)).convert('RGB').save(a.out, quality=90)

if a.check:
    c = O.copy(); c[m] = c[m] * .4 + np.array([255, 0, 255]) * .6
    Image.fromarray(c.clip(0, 255).astype(np.uint8)).resize((W // 3, H // 3)).save(a.check, quality=85)
rep = {'hair_px': int(m.sum()), 'hair_share': round(float(m.sum() / max(1, (A > .5).sum())), 3), 'off_outside_hair': round(off, 2)}
if off > 12: rep['warn'] = '편집본이 원본과 어긋남(머리 밖 평균 차이가 큼)'
print(json.dumps(rep, ensure_ascii=False))
