#!/usr/bin/env python3
"""스탠딩 한 장을 Live2D 방식 파츠 셋으로 나눈다. 그림은 모두 VARCO 편집본이고, 이 도구는 잘라 붙이기만 한다.

  python3 make_layers.py --orig art/raw/sh.png --matte art/matte/sh.png --nobangs raw/L_sh_nobangs.png \
      --back raw/L_sh_back.png --bangs raw/M_sh_bangs.png --face raw/M_sh_face.png --facebox 461,233,667,451 \
      --out ../mumyeonggeom/images/ch/sh --size 768x1024

편집 네 장(같은 원본에서)
  nobangs = 앞머리를 걷어 이마·관자놀이를 드러낸 그림        → 얼굴 층의 밑그림(앞머리 밑을 채움)
  back    = 얼굴·귀·앞머리 자리를 뒤에서 본 머리카락으로 채운 그림 → 뒤 몸 층(고개를 돌리면 드러나는 뒷머리)
  bangs   = 앞머리·얼굴 앞 머리카락만 순수 자홍(#FF00FF)으로 칠한 그림 → 앞머리 가림
  face    = nobangs의 얼굴 피부만 순수 초록(#00FF00)으로 칠한 그림   → 얼굴 가림
나오는 것(게임 크기)
  <out>_back.webp : 뒤 몸. 머리 부분만 back에서, 목은 원본 피부를 그대로 살린다(back은 목도 머리카락으로 덮는다).
  <out>_face.webp : rgb = nobangs, 알파 = 얼굴 가림 ∪ 얼굴 옆 피부(귀). 원본에 있던 귀가 사라지지 않게 한다.
  <out>_hair.webp : rgb = 원본, 알파 = 앞머리 가림.
"""
import argparse, json
import numpy as np, cv2
from PIL import Image

ap = argparse.ArgumentParser()
for k in ('orig', 'matte', 'nobangs', 'back', 'bangs', 'face', 'facebox', 'out'): ap.add_argument('--' + k, required=True)
ap.add_argument('--size', default='768x1024')
a = ap.parse_args()
O = np.asarray(Image.open(a.orig).convert('RGB'), np.float32); H, W = O.shape[:2]
L = lambda p: np.asarray(Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS), np.float32)
NB, BK, BG, FC = L(a.nobangs), L(a.back), L(a.bangs), L(a.face)
MA = np.asarray(Image.open(a.matte).convert('RGBA').resize((W, H), Image.LANCZOS))[..., 3].astype(np.float32) / 255
x0, y0, x1, y1 = map(int, a.facebox.split(',')); cx, cy, rx, ry = (x0+x1)/2, (y0+y1)/2, (x1-x0)/2, (y1-y0)/2
yy, xx = np.mgrid[0:H, 0:W]; ell = ((xx-cx)/rx)**2 + ((yy-cy)/ry)**2
feather = lambda m, s: cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)

def flat(img, rgb, tol):   # 순수색으로 칠한 곳: 원본과 다르고 그 색에 가까운 곳
    d = np.abs(img - np.array(rgb, np.float32)).max(2)
    return (d < tol) & (np.abs(img - O).mean(2) > 25)
bang = flat(BG, (255, 0, 255), 110)
bang = cv2.morphologyEx(bang.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
bang = cv2.dilate(bang, np.ones((3, 3), np.uint8)).astype(bool) & (ell < 9)
facem = flat(FC, (0, 255, 0), 120)
n, lab, st, _ = cv2.connectedComponentsWithStats(facem.astype(np.uint8))
facem = lab == (1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])))                    # 가장 큰 덩어리 = 얼굴
facem = cv2.morphologyEx(facem.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
cs, _ = cv2.findContours(facem, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)   # 눈·입처럼 칠하지 않고 남긴 구멍을 메운다
facem = cv2.drawContours(np.zeros_like(facem), cs, -1, 1, -1).astype(bool)
# 피부: 걷은 그림에서 밝고 따뜻한 색
r, g, b = NB[..., 0], NB[..., 1], NB[..., 2]
skin = (r > 175) & (g > 140) & (b > 120) & (r - b > 8) & (r - b < 70) & (r >= g)
fy1 = yy[facem].max(); fy0 = yy[facem].min()
near = cv2.dilate(facem.astype(np.uint8), np.ones((int(rx*.45)*2+1,)*2, np.uint8)).astype(bool)
ears = skin & near & ~facem & (yy < fy1) & (yy > fy0 + (fy1-fy0)*.25) & ~bang
ears = cv2.morphologyEx(ears.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(bool)
face_a = feather(facem | ears, 1.2)
# 목: 턱 아래, 얼굴 폭 안의 원본 피부 → 뒤 몸에 원본 그대로
OR, OG, OB = O[..., 0], O[..., 1], O[..., 2]
oskin = (OR > 170) & (OG > 135) & (OB > 115) & (OR - OB > 8) & (OR - OB < 75) & (OR >= OG)
neck = oskin & (yy > fy1 - ry*.05) & (yy < fy1 + ry*1.6) & (np.abs(xx - cx) < rx*1.1) & ~bang
neck = cv2.morphologyEx(neck.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
neck = cv2.dilate(neck, np.ones((5, 5), np.uint8)).astype(bool)
# 턱 밑 목 늘이기: 얼굴이 옆으로 가면 턱 밑이 드러나므로, 목 맨 위 줄의 피부를 위로 늘여 얼굴 아래쪽 밑에 깔아 둔다(Live2D에서 목을 턱 안까지 그리는 것과 같다)
ext = O.copy(); fill = np.zeros((H, W), bool); top_lim = int(fy1 - ry*.9)
for x in range(W):
    col = np.where(neck[:, x])[0]
    if len(col) < 6: continue
    yt = col.min(); src = O[min(H-1, yt+4), x]
    ys = slice(top_lim, yt + 2); ext[ys, x] = src; fill[ys, x] = True
fill &= cv2.dilate(facem.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool) | neck
ext = cv2.GaussianBlur(ext, (0, 0), 1.5)
neck = neck | fill
head = feather(ell < 2.6, 6)          # 뒤 몸에서 back을 쓸 머리 부분(목 피부는 원본 그대로)
use_back = np.clip(head - feather(cv2.dilate(neck.astype(np.uint8), np.ones((9, 9), np.uint8)), 4), 0, 1)[..., None]
nk = feather(fill, 2)[..., None]
base = O * (1 - nk) + ext * nk
back_rgb = base * (1 - use_back) + BK * use_back
sw, sh = map(int, a.size.split('x'))
def save(name, rgb, alpha):
    al = (alpha * 255).clip(0, 255).astype(np.uint8); px = rgb.clip(0, 255).astype(np.uint8).copy(); px[al < 1] = 0
    Image.fromarray(np.dstack([px, al]), 'RGBA').resize((sw, sh), Image.LANCZOS).save(f'{a.out}_{name}.webp', quality=90, method=6)
save('back', back_rgb, MA)
save('face', NB, face_a * MA)
save('hair', O, feather(bang, .8) * MA)
off = {k: round(float(np.abs(O - v).mean(2)[ell > 6].mean()), 2) for k, v in (('nobangs', NB), ('back', BK), ('bangs', BG), ('face', FC))}
print(json.dumps({'face_px': int(facem.sum()), 'ears_px': int(ears.sum()), 'bangs_px': int(bang.sum()), 'neck_px': int(neck.sum()), 'off_outside_head': off}, ensure_ascii=False))
