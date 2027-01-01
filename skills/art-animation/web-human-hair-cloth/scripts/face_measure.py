#!/usr/bin/env python3
"""기준 그림과 게임 화면의 얼굴을 특징점으로 맞대어 어느 부위가 몇 mm 다른지 잰다. '안 닮았다'를 '눈썹이 1.7mm 높다'로 바꾸는 도구.
사용: face_measure.py 기준.png 화면.png [--max 3.0] [--eye-mm 62] [--overlay 겹침.jpg]
  같은 각도와 화각으로 찍은 그림이어야 한다. 각도가 다르면 먼저 카메라를 맞춘다 (yaw 차이 6도 초과면 실패).
  눈동자 사이를 --eye-mm로 보고 mm로 바꾼다. 부위 평균이 --max를 넘으면 종료 코드 1.
mediapipe, numpy, Pillow 필요. 한 장의 그림으로 잰 값이라 1mm 아래 차이는 오차로 본다.
앞머리가 눈썹을 덮으면 같은 얼굴도 눈썹이 3mm씩 다르게 나온다. 머리카락을 끄고 잰다."""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageDraw
os.environ.setdefault('GLOG_minloglevel', '3')
PART = {'얼굴 윤곽': [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109],
        '화면 왼쪽 눈': [33, 160, 159, 158, 133, 153, 145, 144], '화면 오른쪽 눈': [263, 387, 386, 385, 362, 380, 374, 373], '화면 왼쪽 눈썹': [70, 63, 105, 66, 107], '화면 오른쪽 눈썹': [300, 293, 334, 296, 336],
        '코': [168, 6, 195, 4, 1, 98, 327, 2], '입': [61, 40, 37, 0, 267, 270, 291, 321, 314, 17, 84, 91]}
def marks(f):
    import mediapipe as mp
    im = Image.open(f).convert('RGB')
    with mp.solutions.face_mesh.FaceMesh(static_image_mode=True, refine_landmarks=True, min_detection_confidence=.15) as m: q = m.process(np.asarray(im))
    if not q.multi_face_landmarks: raise SystemExit(f'얼굴을 찾지 못함: {f} (얼굴이 화면 높이의 1/3 이상이 되게 자르세요)')
    return im, np.array([[p.x * im.width, p.y * im.height, p.z * im.width] for p in q.multi_face_landmarks[0].landmark])
def yaw(p): a, b = p[234], p[454]; return float(np.degrees(np.arctan2(b[2] - a[2], b[0] - a[0])))
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('ref'); p.add_argument('now'); p.add_argument('--max', type=float, default=3.); p.add_argument('--eye-mm', type=float, default=62.); p.add_argument('--overlay'); a = p.parse_args()
    ir, R = marks(a.ref); _, N = marks(a.now); bad = []
    if abs(yaw(R) - yaw(N)) > 6: bad.append(f'고개 각도가 다름: 기준 {yaw(R):.0f}도, 화면 {yaw(N):.0f}도')
    mm = a.eye_mm / np.linalg.norm(R[468, :2] - R[473, :2]); ids = sorted(set(sum(PART.values(), []))); X, Y = N[ids, :2], R[ids, :2]; mx, my = X.mean(0), Y.mean(0); U, S, V = np.linalg.svd((X - mx).T @ (Y - my)); d = np.sign(np.linalg.det(U @ V)); Q = U @ np.diag([1, d]) @ V; s = (S * [1, d]).sum() / ((X - mx) ** 2).sum(); F = (N[:, :2] - mx) @ Q * s + my; D = (F - R[:, :2]) * mm
    for k, i in PART.items():
        e = np.linalg.norm(D[i], axis=1).mean(); dx, dy = D[i].mean(0); w = np.ptp(F[i, 0]) / np.ptp(R[i, 0]); h = np.ptp(F[i, 1]) / np.ptp(R[i, 1]); over = e > a.max; print(f"{'차이' if over else 'ok  '} {k}: 평균 {e:.1f}mm | 가운데가 오른쪽 {dx:+.1f} 아래 {dy:+.1f}mm | 폭 {w * 100 - 100:+.0f}% 높이 {h * 100 - 100:+.0f}%"); over and bad.append(f'{k} {e:.1f}mm')
    if a.overlay:
        g = ImageDraw.Draw(ir)
        for i in ids: x, y = R[i, :2]; u, v = F[i]; g.line([x, y, u, v], fill=(255, 200, 0), width=2); g.ellipse([x - 3, y - 3, x + 3, y + 3], outline=(0, 255, 120)); g.ellipse([u - 3, v - 3, u + 3, v + 3], outline=(255, 60, 60))
        ir.save(a.overlay, quality=92)
    print('문제:', bad or '없음'); sys.exit(bool(bad))
main()
