#!/usr/bin/env python3
"""배경 그림 → 깊이 지도(2.5D 시차 배경용). Depth Anything V2 Small(Apache-2.0) ONNX, CPU.

모델 받기(약 25MB, 양자화판):
  curl -L -o depth_small_q.onnx https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model_quantized.onnx
사용:
  python3 depth_map.py --model depth_small_q.onnx images/anim/bg_*.jpg        # bg_inn.jpg → bg_inn_d.png
  python3 depth_map.py --model depth_small_q.onnx --size 768x432 a.jpg b.jpg

- 출력: 같은 폴더에 <이름>_d.png (8비트 회색, 흰색 = 가까움). 기본 768x432(1280x720 배경의 0.6배면 시차에 충분하고 가볍다).
- 모델 출력은 상대 역깊이라 장면마다 2~98 백분위로 0~1에 맞추고, 원본 그림을 길잡이로 경계를 맞춘 뒤(guided filter,
  없으면 bilateral) 살짝 흐린다. 경계가 날카로우면 시차 셰이더에서 물체 가장자리가 찢어진다.
- 엔진 쪽 쓰는 법(시차 크기, 말하는 사람 쪽 확대, 설정으로 끄기)은 references/living-stage.md.
- 모델은 게임에 넣지 않는 제작 도구다. 출처 표기 파일의 제작 도구 칸에 적는다.
요구: pip install onnxruntime opencv-python-headless (guided filter는 opencv-contrib-python-headless)
"""
import argparse, os, sys
import numpy as np, cv2

ap = argparse.ArgumentParser()
ap.add_argument('images', nargs='+'); ap.add_argument('--model', required=True); ap.add_argument('--size', default='768x432')
a = ap.parse_args()
if not os.path.exists(a.model): sys.exit(f'모델이 없습니다: {a.model} (위 주소에서 받기)')
import onnxruntime as ort
sess = ort.InferenceSession(a.model, providers=['CPUExecutionProvider'])
inp = sess.get_inputs()[0].name
MEAN = np.array([0.485, 0.456, 0.406], np.float32); STD = np.array([0.229, 0.224, 0.225], np.float32)
OW, OH = (int(v) for v in a.size.split('x'))
for p in a.images:
    if p.endswith('_d.png'): continue
    img = cv2.imread(p, cv2.IMREAD_COLOR)
    if img is None: print('건너뜀(열 수 없음):', p); continue
    h, w = img.shape[:2]
    th = 518; tw = int(round(w * th / h / 14)) * 14       # 짧은 변 518, 14의 배수(ViT 조각 크기)
    x = cv2.resize(img, (tw, th), interpolation=cv2.INTER_CUBIC)[:, :, ::-1].astype(np.float32) / 255
    x = ((x - MEAN) / STD).transpose(2, 0, 1)[None]
    d = sess.run(None, {inp: x})[0][0]
    if d.ndim == 3: d = d[0]
    d = cv2.resize(d, (OW, OH), interpolation=cv2.INTER_CUBIC)
    lo, hi = np.percentile(d, 2), np.percentile(d, 98)
    d = np.clip((d - lo) / max(hi - lo, 1e-6), 0, 1).astype(np.float32)
    guide = cv2.resize(img, (OW, OH), interpolation=cv2.INTER_AREA)
    try: d = cv2.ximgproc.guidedFilter(guide, d, 6, 1e-3)
    except Exception: d = cv2.bilateralFilter(d, 7, 0.1, 5)
    d = cv2.GaussianBlur(d, (0, 0), 1.2)
    out = os.path.splitext(p)[0] + '_d.png'
    cv2.imwrite(out, (np.clip(d, 0, 1) * 255).round().astype(np.uint8))
    print(out, f'{OW}x{OH}')
