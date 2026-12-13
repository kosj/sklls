#!/usr/bin/env python3
"""단색(회색) 배경 위 스탠딩 그림 → 깨끗한 투명 PNG (가장자리 흰 테·회색 띠·갇힌 배경 없이).

사용:
  python3 matte.py in.png out.png [--seg mask.png] [--face x0,y0,x1,y1] [--zone ymax] [--dbg dbg.png]

  --seg   animeseg.py가 만든 캐릭터 마스크(255=캐릭터). 있으면 팔과 몸통 사이, 머리카락 끝 사이처럼
          바탕색과 같은 색인데 모델이 '바탕'이라 한 조각을 위치와 상관없이 지운다. 은발·흰 옷·은색 장갑처럼
          바탕색과 비슷해도 모델이 '캐릭터'라 한 곳은 남긴다. 되도록 항상 준다.
  --face  얼굴 상자(원본 픽셀). 이 안의 조각은 지우지 않는다(눈썹·흰머리·눈 흰자 보호).
  --zone  --seg 없이 쓸 때만 의미: 이 높이보다 아래에서는 색만 보고 갇힌 조각을 찾지 않는다(머리 둘레만).

1) 배경판: 테두리와 이어진 배경에서 배경색을 넓게 번져 '자리마다의 배경색'을 만든다(그라데이션 대응).
2) 배경: 테두리에서 배경색과 가까운 곳을 따라 채우고, 갇힌 배경 조각(색 검사 + 모델 검사)도 지운다.
3) 경계 띠에서만 알파를 계산: 픽셀 = 알파*전경색 + (1-알파)*배경색 으로 보고 전경색 쪽으로 투영.
4) 가장자리 색은 안쪽 전경색으로 채워(색 번짐 제거) 어떤 배경 위에서도 테가 보이지 않게 한다.
출처: '빛 없는 자(The Lightless)' 6인 스프라이트(1152x1536, 배경 RGB 약 210의 회색)에서 만든 값."""
import sys, numpy as np, cv2

src, dst = sys.argv[1], sys.argv[2]
dbg = sys.argv[sys.argv.index('--dbg') + 1] if '--dbg' in sys.argv else None
# --zone ymax : 이 높이(원본 픽셀)보다 아래에서는 갇힌 배경 조각을 찾지 않는다(머리 둘레만)
# --face x0,y0,x1,y1 : 얼굴 상자 안의 조각은 지우지 않는다(눈썹·흰머리 보호)
ZONE = [float(sys.argv[sys.argv.index('--zone') + 1])] if '--zone' in sys.argv else None
FACE = [float(v) for v in sys.argv[sys.argv.index('--face') + 1].split(',')] if '--face' in sys.argv else None
# --seg mask.png : 애니 캐릭터 분할 모델의 마스크(255=캐릭터). 바탕색과 같은 색인데 모델이 '바탕'이라 한 곳을 지운다
SEG = sys.argv[sys.argv.index('--seg') + 1] if '--seg' in sys.argv else None
I = cv2.imread(src, cv2.IMREAD_COLOR).astype(np.float32)
h, w = I.shape[:2]
gray = cv2.cvtColor(I.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)


def normconv(img, mask, sigmas):
    """mask가 1인 곳의 색을 번져 채운다. 작은 반경부터, 빈 곳은 큰 반경으로."""
    out = np.zeros_like(img); filled = np.zeros(mask.shape, np.float32)
    for s in sigmas:
        num = cv2.GaussianBlur(img * mask[..., None], (0, 0), s)
        den = cv2.GaussianBlur(mask, (0, 0), s)
        ok = (den > 0.02) & (filled == 0)
        out[ok] = num[ok] / den[ok][..., None]; filled[ok] = 1
    rest = filled == 0
    if rest.any(): out[rest] = (img * mask[..., None]).sum((0, 1)) / max(mask.sum(), 1)
    return out


# 1) 배경 씨앗과 배경판
bd = np.concatenate([I[:6].reshape(-1, 3), I[-6:].reshape(-1, 3), I[:, :6].reshape(-1, 3), I[:, -6:].reshape(-1, 3)])
bg0 = np.median(bd, 0)
d0 = np.sqrt(((I - bg0) ** 2).sum(2))
seed = (d0 < 18).astype(np.uint8)
n, lab = cv2.connectedComponents(seed, connectivity=4)
edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
seedm = np.isin(lab, list(edge)).astype(np.float32)
seedm = cv2.erode(seedm, np.ones((5, 5), np.uint8))          # 가장자리 섞인 색은 배경판에서 뺀다
P = normconv(I, seedm, [12, 40, 140])                       # 자리마다의 배경색
d = np.sqrt(((I - P) ** 2).sum(2))

# 2) 배경 영역: 테두리에서 d가 작은 곳을 따라
near = (d < 11).astype(np.uint8)
n, lab = cv2.connectedComponents(near, connectivity=4)
edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
bgm = np.isin(lab, list(edge))
# 머리카락 사이에 갇힌 배경 조각: 배경색과 아주 가깝고, 색이 고르며, 바깥 배경 가까이에 있는 것
# (좁은 틈은 주변 선 때문에 '평평함' 검사를 통과하지 못하므로 색의 고름으로 판단)
cand = ((d < 15) & ~bgm).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(cand, connectivity=4)
reach = cv2.dilate(bgm.astype(np.uint8), np.ones((101, 101), np.uint8)) > 0   # 바깥 배경에서 50px 안
pockets = 0; pocketm = np.zeros((h, w), bool)
for l in range(1, n):
    a = st[l, cv2.CC_STAT_AREA]
    if a < 4: continue
    x, y, ww, hh = st[l, :4]
    sub = lab[y:y + hh, x:x + ww] == l
    if not reach[y:y + hh, x:x + ww][sub].any(): continue
    dv = d[y:y + hh, x:x + ww][sub]
    iv = I[y:y + hh, x:x + ww][sub]
    if dv.mean() > 9.5 or iv.std(0).max() > 7: continue
    # 둘레 검사: 진짜 틈은 머리카락 선(배경과 확연히 다른 색)으로 둘러싸여 있다.
    # 은발·금속처럼 배경색과 비슷한 전경 안의 밝은 부분은 둘레도 배경색에 가까워 걸러진다.
    y0r, x0r = max(0, y - 3), max(0, x - 3); y1r, x1r = min(h, y + hh + 3), min(w, x + ww + 3)
    m = lab[y0r:y1r, x0r:x1r] == l
    ring = (cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & ~m & ~bgm[y0r:y1r, x0r:x1r]
    rd = d[y0r:y1r, x0r:x1r][ring]
    if len(rd) == 0 or (rd > 40).mean() < 0.6: continue
    if ZONE is not None:
        cy_, cx_ = y + hh / 2, x + ww / 2
        if cy_ > ZONE[0]: continue
        if FACE is not None and FACE[0] < cx_ < FACE[2] and FACE[1] < cy_ < FACE[3]: continue
    pocketm[y:y + hh, x:x + ww] |= sub; pockets += 1
# 분할 모델이 '바탕'이라 한 갇힌 바탕 조각: 팔과 몸통 사이, 머리끝 가닥 사이의 작은 틈까지.
# 바탕색과 가까운 곳(d<15 덩어리, 또는 d<30이면서 바탕보다 밝지 않은 작은 틈)만 대상이라 은발·은색 장갑처럼
# 모델이 '캐릭터'라고 한 밝은 부분은 건드리지 않는다.
segp = np.zeros((h, w), bool)
if SEG:
    S = cv2.imread(SEG, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
    cand = ((d < 15) & ~bgm & ~pocketm).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cand, connectivity=8)
    for l in range(1, n):
        x, y, ww, hh, a = st[l]
        if a < 2: continue
        sub = lab[y:y + hh, x:x + ww] == l
        if S[y:y + hh, x:x + ww][sub].mean() < 0.35: segp[y:y + hh, x:x + ww] |= sub
    segc = segp.copy()   # 덩어리 규칙(모델이 확실히 '바탕')은 얼굴 상자 안에서도 지운다: 턱과 머리카락 사이 틈
    lumP = P.mean(2); lum = I.mean(2)
    near = cv2.dilate(bgm.astype(np.uint8), np.ones((61, 61), np.uint8)) > 0
    segp |= (d < 30) & (lum <= lumP + 6) & (S < 0.2) & near & ~bgm
    # 가닥 끝 사이의 아주 작은 틈: 바탕색과 거의 같은(d<8) 점들. 흰 옷·은발·흰 브리지 안에도 이런 점이 있지만
    # 모델이 그곳은 '캐릭터'(0.8 이상)로 보므로, 모델 값이 낮은 덩어리만 지운다.
    dext = cv2.distanceTransform((~bgm).astype(np.uint8), cv2.DIST_L2, 3)
    core = ((d < 8) & ~bgm & (dext < 40)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(core, np.ones((3, 3), np.uint8)), connectivity=8)
    for l in range(1, n):
        x, y, ww, hh, a = st[l]
        if a > 2500: continue
        sub = (lab[y:y + hh, x:x + ww] == l) & (core[y:y + hh, x:x + ww] > 0)
        if sub.any() and S[y:y + hh, x:x + ww][sub].mean() < 0.8: segp[y:y + hh, x:x + ww] |= sub
    if FACE is not None:
        fy0, fy1, fx0, fx1 = int(FACE[1]), int(FACE[3]), int(FACE[0]), int(FACE[2])
        segp[max(0, fy0):fy1, max(0, fx0):fx1] = False
    segp |= segc
pocketm |= segp
bgm |= pocketm
# 배경 조각과 맞닿은 섞인 픽셀도 같은 방식으로 한 번 더 넓힘(4-이웃으로 d<11)
fg0 = ~bgm
fg0u = fg0.astype(np.uint8)
# 전경 정리: 아주 작은 전경 부스러기 제거(가장 큰 덩어리의 0.3% 미만)
n, lab, st, _ = cv2.connectedComponentsWithStats(fg0u, connectivity=8)
big = st[1:, cv2.CC_STAT_AREA].max()
keep = np.zeros_like(fg0)
for l in range(1, n):
    if st[l, cv2.CC_STAT_AREA] >= big * 0.003: keep |= lab == l
fg0 = keep
# 전경 안의 작은 구멍(배경으로 잘못 잡힌 5px 이하)은 메움
holes = (~fg0).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(holes, connectivity=4)
for l in range(1, n):
    if st[l, cv2.CC_STAT_AREA] <= 5 and not (segp & (lab == l)).any(): fg0[lab == l] = True

# 3) 삼분 지도: 확실한 전경 / 확실한 배경 / 경계 띠
k3 = np.ones((3, 3), np.uint8)
defF = cv2.erode(fg0.astype(np.uint8), k3, iterations=2) > 0
defB = cv2.erode((~fg0).astype(np.uint8), k3, iterations=1) > 0
band = ~defF & ~defB
F = normconv(I, defF.astype(np.float32), [2.0, 5, 14, 40])   # 가까운 안쪽 전경색
FB = F - P
den = (FB ** 2).sum(2)
ap = np.clip(((I - P) * FB).sum(2) / np.maximum(den, 1), 0, 1)
# 전경색과 배경색이 비슷하면(회색 머리 등) 투영이 불안정 → 모양(fg0)을 부드럽게 한 값을 쓴다
geo = cv2.GaussianBlur(fg0.astype(np.float32), (0, 0), 0.8)
wgt = np.clip((np.sqrt(den) - 18) / 30, 0, 1)
alpha = np.where(defF, 1.0, np.where(defB, 0.0, wgt * ap + (1 - wgt) * geo)).astype(np.float32)
# 띠 안에서만 아주 살짝 고르게, 희미한 잔여(배경 잡티)는 잘라 낸다
sm = cv2.GaussianBlur(alpha, (0, 0), 0.6)
alpha = np.where(band, sm, alpha)
alpha = np.clip((alpha - 0.06) / 0.90, 0, 1)
alpha[defF] = 1.0

# 4) 색: 경계 띠는 배경을 걷어 낸 색과 안쪽 전경색을 섞고, 투명한 곳까지 전경색으로 채운다
a3 = np.clip(alpha, 1e-3, 1)[..., None]
decon = np.clip((I - (1 - a3) * P) / a3, 0, 255)
kmix = np.clip((alpha - 0.55) / 0.4, 0, 1)[..., None]
col = np.where(band[..., None], F * (1 - kmix) + decon * kmix, I)
col = np.where((alpha <= 0)[..., None], F, col)
out = np.dstack([col, alpha * 255]).round().clip(0, 255).astype(np.uint8)
cv2.imwrite(dst, out)
ys, xs = np.where(alpha > 0.5)
print(f'{dst}: 배경 {bg0.round()} 갇힌 배경 조각 {pockets}개 · 모델 틈 {int(segp.sum())}px · 전경 {alpha.mean()*100:.1f}% · x{xs.min()}-{xs.max()} y{ys.min()}-{ys.max()}')
if dbg:
    v = np.zeros((h, w, 3), np.uint8); v[defF] = (60, 160, 60); v[band] = (0, 200, 255); v[defB] = (60, 30, 30); v[pocketm] = (0, 0, 255)
    cv2.imwrite(dbg, v)
