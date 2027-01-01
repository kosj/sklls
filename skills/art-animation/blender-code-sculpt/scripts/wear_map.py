#!/usr/bin/env python3
"""돌의 마모 지도를 만든다 (사방으로 이어 붙음).

사용: python3 wear_map.py out/ [--size 1024] [--seed 21] [--cells 58] [--fine 330]
  wear.png        R 갈라진 금, G 금에서 번진 녹물, B 구멍과 떨어진 자리
  wear_slope.png  R,G 높이의 기울기(0.5가 평평). 셰이더가 홈의 요철을 읽는다
만든 뒤 이음매와 비어 있는 채널을 스스로 검사하고, 어긋나면 실패(종료 코드 1)한다.

요철을 셰이더에서 dFdx(높이)로 구하지 않고 기울기를 미리 굽는 이유:
화면 2x2 픽셀 묶음 단위로 계산되어 가는 홈이 계단과 점선으로 부서지기 때문이다.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out"); p.add_argument("--size", type=int, default=1024); p.add_argument("--seed", type=int, default=21)
    p.add_argument("--cells", type=int, default=58); p.add_argument("--fine", type=int, default=330)
    a = p.parse_args()
    S, M, px = a.size, 2.0, 2.0 / a.size

    def pn(f, o, sd):  # 이어 붙는 잡음
        r = np.random.default_rng(a.seed * 1000 + sd)
        out, amp, tot = np.zeros((S, S)), 1.0, 0.0
        for k in range(o):
            n = int(f * 2 ** k)
            g = np.pad(r.normal(0, 1, (n, n)), 3, mode="wrap")
            u = (np.arange(S) + 0.5) / S * n - 0.5 + 3
            out += amp * nd.map_coordinates(g, np.meshgrid(u, u, indexing="ij"), order=3)
            tot, amp = tot + amp, amp * 0.5
        return out / tot / 0.55

    yy, xx = np.mgrid[0:S, 0:S] * px + px / 2

    def cracks(n, warp, sd):  # 보로노이 경계까지의 거리와, 금마다 고른 난수
        r = np.random.default_rng(a.seed * 1000 + sd)
        P, K = r.uniform(0, M, (n * 6, 2)), []
        d0 = M / np.sqrt(n) * 0.62
        for q in P:
            if all(np.hypot((q[0] - k[0] + 1) % 2 - 1, (q[1] - k[1] + 1) % 2 - 1) > d0 for k in K):
                K.append(q)
            if len(K) >= n:
                break
        K = np.array(K)
        T = np.concatenate([K + [i * M, j * M] for i in (-1, 0, 1) for j in (-1, 0, 1)])
        ids = np.tile(np.arange(len(K)), 9)
        wx = xx + warp * (pn(7, 4, sd + 1) * 0.5 + 0.085 * pn(44, 3, sd + 7))
        wy = yy + warp * (pn(7, 4, sd + 2) * 0.5 + 0.085 * pn(44, 3, sd + 8))
        d, i = cKDTree(T).query(np.stack([wx.ravel(), wy.ravel()], 1), k=2)
        L = np.linalg.norm(T[i[:, 1]] - T[i[:, 0]], axis=1)
        e = (d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * np.maximum(L, 1e-6))
        lo, hi = np.minimum(ids[i[:, 0]], ids[i[:, 1]]), np.maximum(ids[i[:, 0]], ids[i[:, 1]])
        return e.reshape(S, S), ((np.sin(lo * 12.9898 + hi * 78.233) * 43758.5453) % 1).reshape(S, S)

    e1, h1 = cracks(a.cells, 0.085, 3)
    e2, h2 = cracks(a.fine, 0.050, 9)
    n5, n22, n60 = pn(5, 3, 40), pn(22, 3, 41), pn(60, 2, 42)
    w1 = (0.0026 + 0.0044 * np.clip(n5 + 0.55 * n22, -0.5, 1.8)) * np.clip(0.75 + 0.9 * pn(4, 2, 43), 0, 1.3)  # 굵기를 들쭉날쭉하게: 고르면 리본처럼 보인다
    c1 = np.clip(1 - e1 / np.maximum(w1, 1e-5), 0, 1) * (h1 > 0.20) * (w1 > 0.0008)
    c2 = np.clip(1 - e2 / np.maximum(0.0022 + 0.0014 * n22, 1e-5), 0, 1) * (h2 > 0.56) * np.clip((pn(3, 3, 44) - 0.05) * 3, 0, 1)
    R = np.clip(np.maximum(c1 ** 0.7, c2 ** 0.8 * 0.85), 0, 1)
    src = np.maximum(c1, c2 * 0.7)
    big = sum(w * nd.gaussian_filter(src, (s * 1.25, s), mode="wrap") for s, w in ((5, 1.0), (14, 1.6), (34, 2.6)))
    big = big / (big + 0.42 * np.percentile(big, 93))
    G = np.clip((big * 1.25 - 0.10) * np.clip(0.80 + 0.42 * pn(4, 3, 45), 0.25, 1.3) * (0.82 + 0.30 * n22), 0, 1)
    rg = np.random.default_rng(a.seed)
    P = rg.uniform(0, M, (2100, 2))
    rr = np.clip(rg.lognormal(np.log(0.0042), 0.55, len(P)), 0.0018, 0.016) * np.clip(pn(4, 2, 46)[(P[:, 1] / px).astype(int) % S, (P[:, 0] / px).astype(int) % S] * 0.6 + 0.6, 0, 1.4)
    T = np.concatenate([P + [i * M, j * M] for i in (-1, 0, 1) for j in (-1, 0, 1)])
    d, i = cKDTree(T).query(np.stack([xx.ravel(), yy.ravel()], 1), k=4)
    hole = np.clip(1.25 - d / np.maximum(rr[i % len(P)] * (1 + 0.35 * n60.ravel()[:, None]), 1e-5), 0, 1).max(1).reshape(S, S)
    chip = np.clip((pn(9, 4, 47) - 0.95 + 2.2 * nd.gaussian_filter(src, 6, mode="wrap")) * 4, 0, 1) * 0.62
    B = np.maximum(hole, chip)
    t = np.clip((R - 0.04) / 0.58, 0, 1)
    H = -np.maximum(t * t * (3 - 2 * t), 0.85 * np.clip((B - 0.62) / 0.33, 0, 1)) - 0.30 * np.clip(B / 0.5, 0, 1) * (B < 0.66)
    H = nd.gaussian_filter(H, 0.75, mode="wrap")
    gx, gy = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * 2.1, (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * 2.1
    o = Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    img = (np.stack([R, G, B], -1) * 255).astype("u1")
    Image.fromarray(img).save(o / "wear.png")
    Image.fromarray((np.stack([np.clip(gx * 0.5 + 0.5, 0, 1), np.clip(gy * 0.5 + 0.5, 0, 1), np.full_like(gx, 0.5)], -1) * 255).round().astype("u1")).save(o / "wear_slope.png")
    f = img.astype(float)
    seam = max(np.abs(f[:, 0] - f[:, -1]).mean() / (np.abs(np.diff(f, axis=1)).mean() + 1e-6), np.abs(f[0] - f[-1]).mean() / (np.abs(np.diff(f, axis=0)).mean() + 1e-6))
    mean = [round(float(v.mean()), 3) for v in (R, G, B)]
    ok = bool(seam < 2.0 and min(mean) > 0.005 and max(mean) < 0.5)
    print(json.dumps({"ok": ok, "seam": round(float(seam), 2), "mean": mean}))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
