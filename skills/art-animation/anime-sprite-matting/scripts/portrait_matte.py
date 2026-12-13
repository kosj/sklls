#!/usr/bin/env python3
"""작은 얼굴·상반신 초상(대사창 얼굴처럼 아래가 화면 틀에 잘린 그림)을 한꺼번에 다시 딴다.

matte.py 를 그대로 쓰면 이런 그림에서 세 가지가 틀린다('우리 아빠' 대사창 얼굴 224장, 300x336):
  1. 배경 회색이 위아래로 밝기가 다르면(위 156 → 아래 182) 테두리 중간값 한 색으로는 아래쪽 배경을 못 찾아
     아래 구석에 회색 덩어리가 남는다. → 위쪽·좌우 테두리의 회색만으로 2차식 배경판을 맞춰 고르게 편 뒤 따고, 색을 되돌린다.
  2. 아래가 틀에 잘린 옷이 배경과 비슷한 회색이면(회색 셔츠) 테두리에서 배경으로 번져 구멍이 난다.
     → 지워졌는데 분할 모델이 '캐릭터'(0.6 이상)라고 하고 그림 테두리에 닿는 덩어리는 통째로 되살린다.
  3. 얼굴 상자 안에서는 matte.py 가 작은 틈을 지우지 않아 귀와 목 사이·곱슬머리 사이에 회색 조각이 남는다.
     → 모델이 확실히 바탕(0.15 미만)이라 하고 색이 바탕과 같거나 바탕보다 밝은 회색(림 라이트)인 곳을 지운다.
그 밖에: 작은 그림은 2배로 키워 따고, 알파를 미리 곱한 색으로 줄여 가장자리 색이 번지지 않게 한다.
아래 몇 줄(틀에 잘린 옷)은 --old 의 아래 줄을 그대로 쓰거나(원본 맨 아래에 밝은 줄이 있는 일이 있다), 없으면 바로 위 줄을 내려 쓴다.

사용:
  python3 portrait_matte.py --raw raw/ --out matte/ [--old 지금스프라이트/] [--model isnetis.onnx] [--scale 2]
         [--face 0.28,0.28,0.72,0.79] [--keep-bottom 6] [--work work/] [--names a,b,c]

  --raw   배경이 있는 원본(PNG·WebP·JPG). 이미 딴 스프라이트밖에 없으면 git 기록에서 따기 전 판을 꺼낸다.
  --old   지금 쓰는 스프라이트 폴더(같은 이름 .webp). 아래 줄 알파를 이어받고, 결과의 면적 비율을 함께 출력한다.
  --face  얼굴 상자(그림 크기에 대한 비율). 이 안의 작은 틈은 색만 보고 지우지 않는다(눈썹·흰머리 보호).
결과: --out/<이름>.webp (RGBA). 한 장마다 restored_px(되살린 옷), pocket_px(지운 조각), area_vs_old 를 JSON 한 줄로 출력한다. --work 에 단계별 그림(raw 편 것, seg, matte)을 남겨 gap_check.py --dir 로 검사할 수 있다.
요구: animeseg.py·matte.py(같은 폴더), isnetis.onnx, numpy, opencv-python-headless, pillow, onnxruntime
"""
import argparse, glob, json, os, subprocess, sys
import numpy as np, cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--raw', required=True); ap.add_argument('--out', required=True); ap.add_argument('--old')
ap.add_argument('--model', default=os.environ.get('SEG_MODEL', 'isnetis.onnx')); ap.add_argument('--scale', type=int, default=2)
ap.add_argument('--face', default='0.28,0.28,0.72,0.79'); ap.add_argument('--keep-bottom', type=int, default=6)
ap.add_argument('--thr', type=float, default=0.6, help='되살릴 때 쓰는 모델 확신도')
ap.add_argument('--work', default='work_portrait'); ap.add_argument('--names', help='쉼표로 구분한 이름만')
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
for d in ('raw', 'seg', 'matte'):
    os.makedirs(os.path.join(a.work, d), exist_ok=True)


def bg_plate(img):
    """위쪽 10줄과 좌우 10칸에서 회색(채도 낮은 색)만 골라 x,y 2차식으로 맞춘 배경판."""
    h, w, _ = img.shape
    ys, xs = np.mgrid[0:h, 0:w]
    m = np.zeros((h, w), bool); m[:10, :] = True; m[:, :10] = True; m[:, -10:] = True
    X, Y = xs[m] / w, ys[m] / h
    A = np.stack([np.ones_like(X), X, Y, X * X, Y * Y, X * Y], 1)
    vals = img[m].astype(np.float32)
    keep = (vals.max(1) - vals.min(1)) < 14
    for _ in range(5):
        coef = np.linalg.lstsq(A[keep], vals[keep], rcond=None)[0]
        r = np.linalg.norm(vals - A @ coef, axis=1)
        keep = keep & (r < max(5, np.percentile(r[keep], 80)))
    Xa, Ya = (xs / w).ravel(), (ys / h).ravel()
    Pm = np.stack([np.ones_like(Xa), Xa, Ya, Xa * Xa, Ya * Ya, Xa * Ya], 1)
    return (Pm @ coef).reshape(h, w, 3).astype(np.float32)


def one(path):
    name = os.path.splitext(os.path.basename(path))[0]
    raw = cv2.cvtColor(np.asarray(Image.open(path).convert('RGB')), cv2.COLOR_RGB2BGR)
    h, w = raw.shape[:2]; S_, P = a.scale, 24 * a.scale
    up = cv2.resize(raw, (w * S_, h * S_), interpolation=cv2.INTER_LANCZOS4) if S_ > 1 else raw
    pad = cv2.copyMakeBorder(up, P, P, P, P, cv2.BORDER_REPLICATE)
    plate = bg_plate(pad); off = plate - plate.reshape(-1, 3).mean(0)
    flat = np.clip(pad.astype(np.float32) - off, 0, 255).astype(np.uint8)
    rp, sp, mp = (os.path.join(a.work, d, name + '.png') for d in ('raw', 'seg', 'matte'))
    cv2.imwrite(rp, flat)
    subprocess.run([sys.executable, '-I', os.path.join(HERE, 'animeseg.py'), rp, sp, '--model', a.model], check=True, capture_output=True)
    fr = [float(v) for v in a.face.split(',')]
    box = [int(fr[0] * w * S_ + P), int(fr[1] * h * S_ + P), int(fr[2] * w * S_ + P), int(fr[3] * h * S_ + P)]
    subprocess.run([sys.executable, '-I', os.path.join(HERE, 'matte.py'), rp, mp, '--seg', sp, '--face', ','.join(map(str, box))],
                   check=True, capture_output=True)
    m = cv2.imread(mp, cv2.IMREAD_UNCHANGED).astype(np.float32)
    m[..., :3] = np.clip(m[..., :3] + off, 0, 255)                         # 고르게 편 만큼 색을 되돌림
    S = cv2.imread(sp, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
    cut = lambda x: x[P:P + h * S_, P:P + w * S_]
    m, S, src = cut(m), cut(S), cut(pad.astype(np.float32))
    al = m[..., 3]
    R = ((al < 128) & (S > a.thr)).astype(np.uint8)                       # 지워졌는데 모델은 캐릭터라고 한 곳
    n, lab, st, _ = cv2.connectedComponentsWithStats(R, connectivity=8)
    keep = np.zeros(R.shape, bool); restored = 0
    for l in range(1, n):
        x, y, ww, hh, ar = st[l]
        if ar >= 40 and (x <= 1 or y <= 1 or x + ww >= R.shape[1] - 1 or y + hh >= R.shape[0] - 1):   # 테두리에 닿는 덩어리 = 틀에 잘린 옷
            keep |= lab == l; restored += int(ar)
    keep = cv2.dilate(keep.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & (S > 0.3)
    m[..., 3][keep] = np.maximum(al[keep], np.clip((S[keep] - 0.3) / 0.4, 0, 1) * 255)
    m[..., :3][keep] = src[keep]
    # 얼굴 상자 안이라 matte.py 가 남긴 바탕 조각(귀와 목 사이, 곱슬머리 사이): 모델이 확실히 바탕이라 하고
    # 색이 고르게 편 바탕과 같거나(거리 14 미만) 바탕보다 밝은 회색 번짐(림 라이트)인 곳을 지운다.
    flat = src - cut(off); pmean = plate.reshape(-1, 3).mean(0)
    dist = np.abs(flat - pmean).max(2); sat = flat.max(2) - flat.min(2)
    pocket = ((S < 0.15) & (dist < 14) | (S < 0.05) & (sat < 18) & (flat.mean(2) > pmean.mean() - 10)) & (m[..., 3] > 0)
    m[..., 3][pocket] = 0
    A = m[..., 3:4] / 255
    if S_ > 1:                                                           # 알파를 곱한 색으로 줄여야 가장자리 색이 번지지 않음
        pm = cv2.resize(m[..., :3] * A, (w, h), interpolation=cv2.INTER_AREA)
        aa = cv2.resize(A[..., 0], (w, h), interpolation=cv2.INTER_AREA)
        rgb = np.where(aa[..., None] > 1e-3, pm / np.maximum(aa[..., None], 1e-3), 0)
    else:
        rgb, aa = m[..., :3], A[..., 0]
    out = cv2.cvtColor(np.dstack([rgb, aa * 255]).clip(0, 255).astype(np.uint8), cv2.COLOR_BGRA2RGBA)
    k = a.keep_bottom
    old_p = os.path.join(a.old, name + '.webp') if a.old else None
    ratio = None
    if k and old_p and os.path.exists(old_p):     # 원본 맨 아래 줄에 밝은 줄이 있는 일이 있어 지금 스프라이트의 아래 줄을 그대로 씀
        old = np.asarray(Image.open(old_p).convert('RGBA').resize((w, h)))
        out[-k:] = old[-k:]
        ratio = round(float(out[..., 3].sum()) / max(1.0, float(old[..., 3].sum())), 3)
    elif k:
        out[-k:] = out[-k - 1]
    Image.fromarray(out, 'RGBA').save(os.path.join(a.out, name + '.webp'), 'WEBP', quality=90, alpha_quality=95, method=6)
    return {'name': name, 'restored_px': restored, 'pocket_px': int(pocket.sum()), 'area_vs_old': ratio}


files = sorted(p for p in glob.glob(os.path.join(a.raw, '*')) if p.lower().endswith(('.png', '.webp', '.jpg', '.jpeg')))
if a.names:
    want = set(a.names.split(','))
    files = [p for p in files if os.path.splitext(os.path.basename(p))[0] in want]
res = []
for p in files:
    r = one(p); res.append(r); print(json.dumps(r, ensure_ascii=False), flush=True)
low = [r for r in res if r['area_vs_old'] is not None and r['area_vs_old'] < 0.93]
print(json.dumps({'done': len(res), 'area_drop_over_7pct': [r['name'] for r in low]}, ensure_ascii=False))
