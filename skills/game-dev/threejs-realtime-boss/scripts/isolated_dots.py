#!/usr/bin/env python3
"""외딴 밝은 점 세기: 가는 머리카락·금테의 윤곽광이 흰 점으로 부서지는 것을 잡는다.

사용: python3 isolated_dots.py 이전.png 지금.png --box 700,40,880,170 [--ratio 1.2] [--th 22]
같은 시점의 두 그림에서 상자 안을 비교한다. 지금 그림의 점이 이전의 ratio배를 넘으면 실패(종료 코드 1)한다.
"""
import argparse, json, sys
import numpy as np
from PIL import Image


def dots(path, box, th):
    im = Image.open(path).convert("RGB")
    im = im.crop(box) if box else im
    l = np.asarray(im).astype(float) @ [0.3, 0.59, 0.11]
    c = l[1:-1, 1:-1]
    m = np.max([l[:-2, 1:-1], l[2:, 1:-1], l[1:-1, :-2], l[1:-1, 2:]], axis=0)
    return int((c - m > th).sum())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("before"); p.add_argument("after")
    p.add_argument("--box"); p.add_argument("--ratio", type=float, default=1.2); p.add_argument("--th", type=float, default=22)
    a = p.parse_args()
    box = tuple(int(v) for v in a.box.split(",")) if a.box else None
    if Image.open(a.before).size != Image.open(a.after).size:
        sys.exit("두 그림의 크기가 다르다. 같은 시점·같은 크기로 찍는다.")
    b, n = dots(a.before, box, a.th), dots(a.after, box, a.th)
    ok = n <= b * a.ratio + 5
    print(json.dumps({"ok": ok, "before": b, "after": n}, ensure_ascii=False))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
