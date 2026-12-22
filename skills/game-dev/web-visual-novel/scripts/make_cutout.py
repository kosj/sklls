"""스탠딩 한 장을 컷아웃(몸 판 + 머리·머리카락 가림)으로 나눈다. 그림을 휘지 않고 부위를 통째로 움직이기 위해서다.

  python3 make_cutout.py --orig art/raw/sh.png --matte art/matte/sh.png --jaw "434,349 478,349 ..." --out images/ch/sh \
          [--plate raw/P_sh.png] [--hair raw/H_sh.png] [--check out.jpg]

  --plate  VARCO 편집본: 귀 아래로 늘어진 머리카락을 모두 걷고 그 밑의 목·옷·배경을 그린 그림(없으면 원본을 그대로 쓴다)
  --hair   VARCO 편집본: 머리카락만 자홍(#FF00FF)으로 칠한 그림(없으면 늘어진 머리카락 없음)
  --jaw    턱선 꺾은선(원본 픽셀, 왼쪽 귓불 → 턱끝 → 오른쪽 귓불). 이 선 위가 머리다. 양끝은 바깥으로 수평 연장한다
출력: <out>_body.webp  머리와 늘어진 머리카락이 없는 몸(목은 턱 밑까지 늘려 둔다)
      <out>_cut.webp   흑백, 가로로 두 칸: 왼쪽 = 몸 앞에 그릴 것(머리 + 옷 위에 놓인 머리카락), 오른쪽 = 몸 뒤에 그릴 머리카락
"""
import argparse, json
import numpy as np, cv2
from PIL import Image
ap = argparse.ArgumentParser()
for k in ('orig', 'matte', 'jaw', 'out'): ap.add_argument('--' + k, required=True)
ap.add_argument('--plate'); ap.add_argument('--hair'); ap.add_argument('--pin', default='', help='움직이지 않고 몸 판에 붙여 둘 머리카락 상자들 x0,y0,x1,y1 (팔과 허리 사이처럼 끼어 있는 곳. 흔들리면 틈이 벌어져 보인다)'); ap.add_argument('--fill', type=float, default=0, help='이 높이(0~1) 아래 옷자락 안쪽의 배경 지우기 구멍을 메운다(긴 옷만)'); ap.add_argument('--check'); ap.add_argument('--soft', type=int, default=1, help='검은 머리면 1(차이로 가는 가닥까지 뽑음), 흰머리면 0')
a = ap.parse_args()
O = np.asarray(Image.open(a.orig).convert('RGB'), np.float32); H, W = O.shape[:2]
rd = lambda f: np.asarray(Image.open(f).convert('RGB').resize((W, H), Image.LANCZOS), np.float32)
A = np.asarray(Image.open(a.matte).convert('RGBA').resize((W, H), Image.LANCZOS), np.float32)
OA = A[..., 3] / 255; OC = A[..., :3]                       # 배경색을 걷은 원본 색
G = lambda m, s: cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)
D = lambda m, k: cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(bool)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
J = np.array([[float(v) for v in p.split(',')] for p in a.jaw.split()]); jy = np.interp(np.arange(W), J[:, 0], J[:, 1])
above = yy < jy[None, :]                                    # 턱선 위
P = rd(a.plate) if a.plate else O.copy()
hair = np.zeros((H, W), bool)
if a.hair:
    h = rd(a.hair); hair = (np.abs(h - np.array([255, 0, 255], np.float32)).max(2) < 120) & (np.abs(h - O).mean(2) > 25)
    hair = cv2.morphologyEx(hair.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool)
    n, lab, st, _ = cv2.connectedComponentsWithStats(hair.astype(np.uint8)); keep = st[:, 4] > 60; keep[0] = False; hair = keep[lab]
for bx in a.pin.split():
    x0, y0, x1, y1 = map(int, bx.split(',')); hair[y0:y1, x0:x1] = False
hw = G(hair, 1.0)                                           # 머리카락 불투명도
if a.hair and a.plate and a.soft:                           # 검은 머리: 원본이 몸 판보다 얼마나 검어졌는지로 가는 가닥까지
    near = D(hair, 21); dark = np.array([34, 32, 33], np.float32); v = P - dark
    t = ((P - O) * v).sum(2) / np.maximum((v * v).sum(2), 1500); lum = P.mean(2) > 90
    sm = np.clip((t - .25) / .45, 0, 1); hw = np.where(near & lum, np.maximum(sm, hw * .0 + G(cv2.erode(hair.astype(np.uint8), np.ones((3, 3))), .8)), hw)
for bx in a.pin.split():
    x0, y0, x1, y1 = map(int, bx.split(',')); hw[y0:y1, x0:x1] = 0
# 몸 판: 머리카락 자리만 편집본, 나머지는 원본. 투명도도 그 자리만 새로 잰다
body = OC.copy(); ba = OA.copy()
if a.plate:
    z = D(hw > .05, 9); zf = G(z, 2)[..., None]
    bg = np.median(np.concatenate([P[20:80, 20:80].reshape(-1, 3), P[20:80, -80:-20].reshape(-1, 3)]), 0)
    dist = np.abs(P - bg).max(2); isbg = (cv2.GaussianBlur(dist, (0, 0), 1.2) < 17)
    n, lab, st, _ = cv2.connectedComponentsWithStats(isbg.astype(np.uint8), connectivity=4); big = st[:, 4] > 500; big[0] = False; isbg = big[lab]
    # 흰 옷의 밝은 회색 그늘이 배경으로 잡히지 않게: 화면 가장자리나 원본 배경과 이어진 덩어리만 배경으로
    # (팔과 허리 사이처럼 둘러싸인 틈은 머리카락이 있던 자리가 대부분인 덩어리만)
    touch = np.unique(lab[(OA < .1) | (yy < 3)]); cnt = np.bincount(lab.ravel(), minlength=n); hc = np.bincount(lab[hair], minlength=n)
    ok = np.isin(lab, touch) | (hc > cnt * .55)[lab]; isbg &= ok
    pa = 1 - G(D(isbg, 7), .8)   # 배경색이 묻은 가장자리 2~3px는 깎는다(머리카락이 비키면 회색 테가 보였다)
    ba = ba * (1 - zf[..., 0]) + pa * zf[..., 0]; body = body * (1 - zf) + P * zf
if a.fill:
    y0 = int(H * a.fill)
    for y in range(y0, H):
        xs = np.flatnonzero(ba[y] > .8)
        if len(xs) > 10: l, r_ = xs[0], xs[-1]; hole = ba[y, l:r_] < .98; body[y, l:r_][hole] = O[y, l:r_][hole]; ba[y, l:r_] = 1
# 목 늘리기: 턱선 바로 밑 색을 위로 올려 채운다(머리가 움직여도 턱 밑이 비지 않게)
up = int(H * .022); rows = np.clip(jy + 9, 0, H - 1).astype(int)
nx = np.arange(W); src = np.stack([np.median(np.stack([(P if a.plate else OC)[np.clip(rows + d, 0, H-1), nx] for d in range(0, 8)]), 0)][0:1])[0]
src = cv2.GaussianBlur(src[None], (0, 0), 3)[0]; sa = ba[np.clip(rows + 4, 0, H-1), nx]
# 목 너비: 턱끝 밑에서 양옆으로 피부색이 이어지는 데까지만(옷깃·머리카락·배경은 늘리지 않는다)
tipx = int(J[np.argmax(J[:, 1]), 0]); ref = np.median(src[tipx-12:tipx+13], 0); good = (np.abs(src - ref).max(1) < 105) & (sa > .9) & (src[:, 0] > src[:, 2] + 6)
l = tipx
good = cv2.morphologyEx(good.astype(np.uint8)[None], cv2.MORPH_CLOSE, np.ones((1, 13), np.uint8))[0].astype(bool)   # 가는 목선·주름은 건너뛴다
while l > 1 and good[l-1]: l -= 1
r_ = tipx
while r_ < W-2 and good[r_+1]: r_ += 1
inx = (xx >= l + 1) & (xx <= r_ - 1)
ext = above & (yy > jy[None, :] - up) & inx
below9 = (~above) & (yy < jy[None, :] + 9) & inx
ba = np.where(above, np.where(ext, sa[None, :], 0), ba); ba = np.where(above | (yy < jy[None, :] + 4), G(ba, .9), ba); body = np.where((ext | below9)[..., None], src[None], body)
ba = np.where(below9, np.maximum(ba, sa[None, :]), ba)
# 앞·뒤 가림
headm = G(above, .8); solid = G(ba > .5, 1.0) > .5
fronthair = D((hair | (hw > .5)) & solid & ~above, 9)       # 옷 위에 놓인 머리카락(몸 가장자리에서 끊기지 않게 조금 넓힌다)
front = np.maximum(headm, hw * G(fronthair, 2)); back = hw * (1 - G(yy < jy[None, :] - 18, 2)) if a.hair else np.zeros((H, W), np.float32)   # 머리 밑으로 18px 더 깐다(이음선이 옅은 줄로 비치지 않게)
if a.hair:                                                  # 어깨선에 점처럼 남은 앞머리 조각은 뺀다(머리와 함께 움직이면 검은 점이 떠다닌다)
    low = front * (yy > jy[None, :] + 3); n, lab, st, _ = cv2.connectedComponentsWithStats((low > .04).astype(np.uint8)); tiny = st[:, 4] < 1500; tiny[0] = False
    front = np.where(tiny[lab], 0, front)
    # 옷깃·목 바로 바깥의 뒤 머리카락은 몸 판에도 깔아 둔다: 뒤 머리카락이 바깥으로 비켜도 배경이 비치지 않게(머리카락 바깥 끝에서는 뺀다)
    el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    uni = cv2.morphologyEx(((hw > .3) | solid | above).astype(np.uint8), cv2.MORPH_CLOSE, el(17)); inner = cv2.erode(uni, el(35)).astype(bool)
    under = G(inner & D(solid & ~above, 45) & (yy > jy[None, :] - 6), 2) * OA
    na = ba + under * (1 - ba); body = np.where((na > .004)[..., None], (body * ba[..., None] + OC * (under * (1 - ba))[..., None]) / np.maximum(na, .004)[..., None], body); ba = na
SZ = (768, 1024); rs = lambda m: cv2.resize(m.astype(np.float32), SZ, interpolation=cv2.INTER_AREA)
bA = rs(ba); bC = cv2.resize(body * ba[..., None], SZ, interpolation=cv2.INTER_AREA) / np.maximum(bA, .004)[..., None]
Bi = Image.fromarray(np.dstack([bC, bA * 255]).clip(0, 255).astype(np.uint8), 'RGBA'); Bi.save(a.out + '_body.webp', quality=88, method=6)
F, K = rs(front), rs(back)
Image.fromarray((np.hstack([F, K]) * 255).clip(0, 255).astype(np.uint8)).convert('RGB').save(a.out + '_cut.webp', quality=90, method=6)
# 다시 합쳐 원본과 비교
bgc = np.array([110, 150, 120], np.float32); oA = rs(OA); oC = cv2.resize(OC * OA[..., None], SZ, interpolation=cv2.INTER_AREA)
over = lambda dst, c, al: dst * (1 - al[..., None]) + c
base = np.ones((1024, 768, 3), np.float32) * bgc; ref = over(base, oC, oA)
r = over(base, oC * K[..., None], oA * K); r = over(r, bC * bA[..., None], bA); bodyonly = over(base, bC * bA[..., None], bA); r = over(r, oC * F[..., None], oA * F)
err = np.abs(r - ref).mean(2); print(json.dumps({'out': a.out, 'hair_px': int(hair.sum()), 'recompose_mean': round(float(err[oA > .5].mean()), 2), 'recompose_p99': round(float(np.percentile(err[oA > .5], 99)), 1)}))
if a.check: Image.fromarray(np.hstack([ref, r, bodyonly, np.repeat((err * 4)[..., None], 3, 2)]).clip(0, 255).astype(np.uint8)).save(a.check, quality=88)
