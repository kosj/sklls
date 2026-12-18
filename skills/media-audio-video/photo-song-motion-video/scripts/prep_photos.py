#!/usr/bin/env python3
"""사진을 작품 폴더의 img/로 옮긴다. 회전을 바로 세우고, 위치·기기 정보(EXIF)는 남기지 않는다.

  python3 prep_photos.py <작품 폴더> group1=/사진/1.jpg table=/사진/2.jpg --flip table
  python3 prep_photos.py <작품 폴더> --placeholder group1 group2:p table:p   # 시험용 그림(:p = 세로)

--flip: 셀카가 뒤집혀 간판·병 글자가 거꾸로 보이는 사진. 원본은 고치지 않는다.
"""
import argparse
import pathlib

from PIL import Image, ImageDraw, ImageOps

a = argparse.ArgumentParser()
a.add_argument("project")
a.add_argument("photos", nargs="*")
a.add_argument("--flip", nargs="+", default=[])
a.add_argument("--placeholder", nargs="+", default=[])
a.add_argument("--max", type=int, default=2212, help="긴 변. 얼굴을 당겨 쓰면 줄이지 말 것")
o = a.parse_args()
d = pathlib.Path(o.project) / "img"
d.mkdir(parents=True, exist_ok=True)
for p in o.photos:
    n, f = p.split("=", 1)
    im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
    if n in o.flip:
        im = ImageOps.mirror(im)
    im.thumbnail((o.max, o.max), Image.LANCZOS)
    clean = Image.new("RGB", im.size)  # 새 그림에 옮겨 담아 메타데이터를 버린다
    clean.paste(im)
    clean.save(d / f"{n}.jpg", quality=94)
    print(n, clean.size)
for i, p in enumerate(o.placeholder):
    n, _, k = p.partition(":")
    w, h = (1200, 1600) if k == "p" else (1600, 1200)
    im = Image.new("RGB", (w, h), ["#4d6a8f", "#8f5a4d", "#4d8f6b", "#8f844d", "#6d4d8f", "#4d858f"][i % 6])
    g = ImageDraw.Draw(im)
    for k in range(5):  # 사람 자리
        x, y = w * (.15 + k * .175), h * .52
        g.ellipse((x - 70, y - 90, x + 70, y + 70), fill="#f2c79b")
        g.rectangle((x - 110, y + 80, x + 110, y + 380), fill="#22232b")
    g.text((40, 40), n, fill="white", font_size=90)
    im.save(d / f"{n}.jpg", quality=90)
    print(n, im.size, "(시험용)")
