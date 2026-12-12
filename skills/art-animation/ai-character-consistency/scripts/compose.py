"""AI로 고친 그림에서 바뀐 부분만 원본에 합성합니다.

편집 모델은 고치라고 한 곳 말고도 얼굴·소품을 미세하게 바꿉니다. 고친 영역만 경계를 부드럽게 해서 원본에 덮으면
나머지는 원본 그대로 남습니다.

  python3 compose.py 원본.jpg 수정본.png 결과.jpg --box 440,300,1110,565
  python3 compose.py 원본.jpg 수정본.png 결과.jpg --diff 18          (차이가 큰 곳을 모두 합성)
  python3 compose.py 원본.png 수정본.png 결과.jpg --focus            (가장 크게 바뀐 한 곳과 그 주변만 합성)
  python3 compose.py 원본.png 수정본.png 결과.jpg --focus --base 지금게임그림.jpg

--box 는 1280x720 기준 x0,y0,x1,y1 입니다. 먼저 상자 바깥의 평균 차이를 출력합니다.
6~8 정도면 두 그림이 잘 맞는 것이고, 훨씬 크면 수정본 전체가 밀린 것이니 합성하지 말고 다시 생성하세요.

--focus 는 한 인물만 고쳤을 때(예: 아빠 머리에 흰머리) 씁니다. 차이가 가장 큰 덩어리와 그 가까이 붙은 덩어리만
남기므로, 옆 사람 얼굴이 미세하게 바뀐 것은 합성되지 않습니다.
--base 를 주면 차이는 '원본'과 '수정본'으로 계산하고, 합성은 --base 그림 위에 합니다.
편집에 넣은 원본(VARCO에 올라간 PNG)과 지금 게임에 들어 있는 그림(이전 수정이 반영된 JPG)이 다를 때 씁니다.
같은 인물이 한 그림에 두 번 나오면(거울·유리창에 비친 모습) --focus 는 하나만 잡습니다.
첫 결과를 --base 로 주고 나머지 하나를 --box 로 한 번 더 합성하세요.
--preview 미리보기.jpg 를 주면 합성 영역을 빨간 선으로 그린 확인용 그림을 함께 저장합니다.
"""
import argparse
import numpy as np
import cv2
from PIL import Image
try:
    import pillow_avif  # noqa: F401  AVIF 원본도 열 수 있게
except Exception:
    pass

ap = argparse.ArgumentParser()
ap.add_argument('original')
ap.add_argument('edited')
ap.add_argument('out')
ap.add_argument('--box', help='x0,y0,x1,y1 (1280x720 기준)')
ap.add_argument('--diff', type=float, help='이 값보다 차이가 큰 곳을 모두 합성 (예: 18)')
ap.add_argument('--focus', action='store_true', help='가장 크게 바뀐 한 곳과 그 주변만 합성')
ap.add_argument('--threshold', type=float, default=14, help='--focus 에서 바뀐 것으로 볼 차이 (기본 14)')
ap.add_argument('--base', help='합성할 바탕 그림 (기본: original)')
ap.add_argument('--feather', type=float, default=None, help='경계를 흐리는 정도 (px, 기본 box·diff 12, focus 8)')
ap.add_argument('--preview', help='합성 영역을 빨간 선으로 표시한 확인용 그림 경로')
ap.add_argument('--size', default='1280x720')
ap.add_argument('--quality', type=int, default=86)
a = ap.parse_args()

W, H = map(int, a.size.split('x'))
load = lambda p: np.asarray(Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS), np.float32)
A = load(a.original)
B = load(a.edited)
BASE = load(a.base) if a.base else A
d = cv2.GaussianBlur(np.abs(A - B).mean(axis=2), (0, 0), 3)
print('전체 평균 차이 %.1f (3~7이면 정렬 양호)' % d.mean())

if a.box:
    x0, y0, x1, y1 = map(int, a.box.split(','))
    m = np.zeros((H, W), np.float32)
    m[y0:y1, x0:x1] = 1
    print('상자 바깥 평균 차이 %.1f (6~8이면 정렬 양호)' % d[m == 0].mean())
elif a.diff is not None:
    m = (d > a.diff).astype(np.float32)
    m = cv2.dilate(m, np.ones((31, 31), np.uint8))
elif a.focus:
    raw = (d > a.threshold).astype(np.uint8)
    raw = cv2.morphologyEx(raw, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    raw = cv2.morphologyEx(raw, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(raw)
    if n < 2:
        ap.error('바뀐 곳을 찾지 못했습니다. --threshold 를 낮춰 보세요')
    sums = [(float(d[lab == i].sum()), i) for i in range(1, n)]
    best = max(sums)[1]
    near = cv2.dilate((lab == best).astype(np.uint8), np.ones((61, 61), np.uint8))
    hull = np.zeros((H, W), np.uint8)
    for _, i in sums:
        comp = (lab == i).astype(np.uint8)
        if i != best and (stats[i, cv2.CC_STAT_AREA] < 150 or not (comp & near).any()):
            continue
        cnts, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(hull, [cv2.convexHull(np.vstack(cnts))], -1, 1, -1)
    m = cv2.dilate(hull, np.ones((25, 25), np.uint8)).astype(np.float32)
else:
    ap.error('--box, --diff, --focus 중 하나가 필요합니다')
print('합성 영역 %.1f%%' % (m.mean() * 100))

feather = a.feather if a.feather is not None else (8 if a.focus else 12)
mf = cv2.GaussianBlur(m, (0, 0), feather)[..., None]
C = BASE * (1 - mf) + B * mf
out = Image.fromarray(np.clip(C, 0, 255).astype(np.uint8))
if a.out.lower().endswith(('.jpg', '.jpeg')):
    out.save(a.out, quality=a.quality, optimize=True, progressive=True)
else:
    out.save(a.out)
print('saved', a.out)
if a.preview:
    pv = np.ascontiguousarray(np.clip(C, 0, 255).astype(np.uint8))
    cnts, _ = cv2.findContours((m > 0.5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(pv, cnts, -1, (255, 40, 40), 3)
    Image.fromarray(pv).save(a.preview, quality=85)
    print('preview', a.preview)
