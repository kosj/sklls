#!/usr/bin/env python3
"""애니풍 캐릭터 마스크 만들기 (matte.py --seg 와 gap_check.py 에 쓰는 '캐릭터 / 바탕' 안내).

모델: SkyTNT anime-seg 의 isnetis.onnx (Apache-2.0, https://huggingface.co/skytnt/anime-seg)
  받기:  curl -L -o isnetis.onnx https://huggingface.co/skytnt/anime-seg/resolve/main/isnetis.onnx   (약 176MB)
  준비:  pip install onnxruntime opencv-python-headless numpy

사용:
  python3 animeseg.py in.png mask.png [--model isnetis.onnx] [--no-tiles]

- 입력은 RGB 그림(배경이 있는 원본). 출력은 같은 크기의 8비트 회색 PNG(255 = 캐릭터).
- 전체를 1024로 줄여 한 번, 768x768 조각을 겹쳐 한 번 더 돌려(조각마다 1024로 키워 봄) 가는 틈을 더 잘 잡는다.
  조각 결과는 캐릭터 둘레(전체 결과 기준 20px 안)에서만 반반 섞는다. 조각은 주변을 덜 보므로 멀리서는 믿지 않는다.
- 1152x1536 한 장에 CPU 2코어로 약 20초('빛 없는 자' 기준).
- 모델은 게임에 넣지 않는 제작 도구다. 출처 표기 파일의 '제작 도구' 칸에 적는다.
"""
import argparse, os, sys
import numpy as np, cv2

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('dst')
ap.add_argument('--model', default=os.environ.get('SEG_MODEL', 'isnetis.onnx'))
ap.add_argument('--no-tiles', action='store_true', help='전체 한 번만 돌림(빠르지만 가는 틈을 덜 잡음)')
a = ap.parse_args()
if not os.path.exists(a.model):
    sys.exit(f'모델이 없습니다: {a.model}\n받기: curl -L -o isnetis.onnx https://huggingface.co/skytnt/anime-seg/resolve/main/isnetis.onnx')
import onnxruntime as ort
sess = ort.InferenceSession(a.model, providers=['CPUExecutionProvider'])


def run(rgb, s=1024):
    """skytnt 추론과 같은 전처리: 0~1로 나누고, 긴 변을 s로 맞춰 정사각형 가운데에 0으로 채워 넣는다."""
    h0, w0 = rgb.shape[:2]
    x = rgb.astype(np.float32) / 255
    h, w = (s, int(s * w0 / h0)) if h0 > w0 else (int(s * h0 / w0), s)
    ph, pw = s - h, s - w
    inp = np.zeros((s, s, 3), np.float32)
    inp[ph // 2:ph // 2 + h, pw // 2:pw // 2 + w] = cv2.resize(x, (w, h), interpolation=cv2.INTER_AREA)
    pred = sess.run(None, {'img': inp.transpose(2, 0, 1)[None]})[0][0, 0]
    pred = pred[ph // 2:ph // 2 + h, pw // 2:pw // 2 + w]
    return cv2.resize(pred, (w0, h0), interpolation=cv2.INTER_LINEAR)


bgr = cv2.imread(a.src, cv2.IMREAD_COLOR)
if bgr is None: sys.exit(f'그림을 열 수 없습니다: {a.src}')
rgb = bgr[..., ::-1].copy(); H, W = rgb.shape[:2]
full = run(rgb)
m = full
if not a.no_tiles and min(H, W) > 800:
    T, step = 768, 512
    ys = list(range(0, max(1, H - T) + 1, step)); xs = list(range(0, max(1, W - T) + 1, step))
    if ys[-1] != H - T: ys.append(H - T)
    if xs[-1] != W - T: xs.append(W - T)
    win = np.outer(np.hanning(T + 2)[1:-1], np.hanning(T + 2)[1:-1]).astype(np.float32) + 1e-3
    acc = np.zeros((H, W), np.float32); wsum = np.zeros((H, W), np.float32)
    for y in ys:
        for x in xs:
            acc[y:y + T, x:x + T] += run(rgb[y:y + T, x:x + T]) * win; wsum[y:y + T, x:x + T] += win
    tiles = acc / np.maximum(wsum, 1e-6)
    near = cv2.dilate((full > 0.5).astype(np.uint8), np.ones((41, 41), np.uint8)) > 0
    m = np.where(near, 0.5 * full + 0.5 * tiles, full)
cv2.imwrite(a.dst, (np.clip(m, 0, 1) * 255).astype(np.uint8))
print(f'{a.dst}: 캐릭터 {float((m > 0.5).mean()) * 100:.1f}%')
