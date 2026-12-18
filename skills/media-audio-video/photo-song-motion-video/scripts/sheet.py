#!/usr/bin/env python3
"""렌더링 전에 장면을 한 장으로 모아 본다. 페이지 오류가 있으면 실패한다.

  python3 sheet.py <작품 폴더> out.jpg                 # 장면마다 전환 중·가운데·끝
  python3 sheet.py <작품 폴더> out.jpg --at 12.3 40    # 고른 시각만
  python3 sheet.py <작품 폴더> out.jpg --at 12.3 --cols 1   # 실제 크기 한 장
"""
import argparse
import base64
import io

from PIL import Image, ImageDraw

from filmkit import film_page

a = argparse.ArgumentParser()
a.add_argument("project")
a.add_argument("out")
a.add_argument("--at", type=float, nargs="+")
a.add_argument("--cols", type=int, default=3)
o = a.parse_args()
with film_page(o.project) as (pg, info, errors):
    s = [x["start"] for x in info["scenes"]] + [info["dur"]]
    ts = o.at or [x for p, q in zip(s, s[1:]) for x in (p + min(.22, (q - p) * .2), (p + q) / 2, q - .12)]
    ims = []
    for t in ts:
        d = pg.evaluate("t=>snap(t,.92)", t)
        ims.append(Image.open(io.BytesIO(base64.b64decode(d.split(",")[1]))))
w = 1920 // o.cols
h = w * ims[0].height // ims[0].width
S = Image.new("RGB", (w * o.cols, h * -(-len(ims) // o.cols)))
for i, im in enumerate(ims):
    x, y = i % o.cols * w, i // o.cols * h
    S.paste(im.resize((w, h), Image.LANCZOS), (x, y))
    if o.cols > 1:
        ImageDraw.Draw(S).text((x + 6, y + 4), f"{ts[i]:.2f}s", fill="white", stroke_width=2, stroke_fill="black")
S.save(o.out, quality=88)
print(f"{o.out}: {len(ims)}장, 장면 {len(info['scenes'])}개, 길이 {info['dur']:.2f}초")
if errors:
    raise SystemExit("페이지 오류:\n" + "\n".join(errors))
