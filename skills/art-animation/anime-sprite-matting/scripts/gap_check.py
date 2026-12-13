#!/usr/bin/env python3
"""투명 스프라이트에 원본 배경이 남았는지 검사한다 (팔과 몸통 사이, 머리카락 끝 사이, 겨드랑이, 다리 사이).

사용:
  python3 gap_check.py --raw 원본.png --matte 결과.png --seg 마스크.png [--overlay 표시.png] [--max-px 300] [--max-blob 60]
  python3 gap_check.py --dir art   # art/raw/<이름>.png, art/matte/<이름>.png, art/seg/<이름>.png 를 모두 검사

남은 배경 = 결과에서 불투명(알파 > 0.5)한데, 원본 색이 배경색과 거의 같고(거리 < 15), 분할 모델은 '바탕'(< 0.3)이라 한 픽셀.
덩어리마다 세어, 전체가 --max-px 를 넘거나 한 덩어리가 --max-blob 을 넘으면 실패(종료 코드 1, ok: false).
기본값은 '빛 없는 자' 스프라이트(1152x1536 원본)에서 정한 시작점: 고치기 전 렌 약 7,000px(팔 사이 큰 덩어리),
고친 뒤 0~수십 px. 원본 크기가 다르면 넓이에 비례해 바꾼다.
--overlay 를 주면 남은 곳을 빨갛게 칠한 그림을 만든다(사람이 보는 확인용).
"""
import argparse, glob, json, os, sys
import numpy as np, cv2

ap = argparse.ArgumentParser()
ap.add_argument('--raw'); ap.add_argument('--matte'); ap.add_argument('--seg')
ap.add_argument('--dir', help='raw/·matte/·seg/ 하위 폴더를 가진 폴더(같은 파일 이름끼리 검사)')
ap.add_argument('--overlay')
ap.add_argument('--max-px', type=int, default=300)
ap.add_argument('--max-blob', type=int, default=60)
ap.add_argument('--no-fail', action='store_true', help='재기만 하고 실패로 끝내지 않음')
a = ap.parse_args()


def check(raw_p, matte_p, seg_p, overlay=None):
    I = cv2.imread(raw_p, cv2.IMREAD_COLOR).astype(np.float32)
    M = cv2.imread(matte_p, cv2.IMREAD_UNCHANGED)
    S = cv2.imread(seg_p, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
    if M is None or M.ndim != 3 or M.shape[2] != 4:
        return {'file': matte_p, 'ok': False, 'error': '알파가 있는 PNG가 아님'}
    if M.shape[:2] != I.shape[:2] or S.shape != I.shape[:2]:
        return {'file': matte_p, 'ok': False, 'error': f'크기가 다름 raw{I.shape[:2]} matte{M.shape[:2]} seg{S.shape}'}
    alpha = M[..., 3].astype(np.float32) / 255
    bd = np.concatenate([I[:6].reshape(-1, 3), I[-6:].reshape(-1, 3), I[:, :6].reshape(-1, 3), I[:, -6:].reshape(-1, 3)])
    plate = np.median(bd, 0)
    d = np.sqrt(((I - plate) ** 2).sum(2))
    left = ((alpha > 0.5) & (d < 15) & (S < 0.3)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(left, connectivity=8)
    areas = sorted((int(st[l, cv2.CC_STAT_AREA]) for l in range(1, n)), reverse=True)
    big = [tuple(int(v) for v in st[l, :4]) for l in range(1, n) if st[l, cv2.CC_STAT_AREA] > a.max_blob]
    total = int(left.sum())
    ok = total <= a.max_px and (not areas or areas[0] <= a.max_blob)
    if overlay:
        v = I.astype(np.uint8).copy(); v[left > 0] = (0, 0, 255)
        for (x, y, w, h) in big: cv2.rectangle(v, (x - 6, y - 6), (x + w + 6, y + h + 6), (0, 0, 255), 3)
        cv2.imwrite(overlay, v)
    return {'file': matte_p, 'ok': bool(ok), 'left_px': total, 'largest_blob': areas[0] if areas else 0,
            'blobs_over_limit': big[:10], 'plate': [round(float(v)) for v in plate[::-1]]}


jobs = []
if a.dir:
    for m in sorted(glob.glob(os.path.join(a.dir, 'matte', '*.png'))):
        name = os.path.basename(m)
        r, s = os.path.join(a.dir, 'raw', name), os.path.join(a.dir, 'seg', name)
        if os.path.exists(r) and os.path.exists(s): jobs.append((r, m, s, None))
        else: jobs.append((r, m, s, 'missing'))
elif a.raw and a.matte and a.seg:
    jobs.append((a.raw, a.matte, a.seg, None))
else:
    ap.error('--raw --matte --seg 또는 --dir 를 주세요')

res = []
for r, m, s, miss in jobs:
    res.append({'file': m, 'ok': False, 'error': 'raw 또는 seg 파일 없음'} if miss else check(r, m, s, a.overlay))
ok = all(x['ok'] for x in res) and len(res) > 0
print(json.dumps({'ok': ok, 'results': res}, ensure_ascii=False, indent=1))
sys.exit(0 if ok or a.no_fail else 1)
