"""itch.io 페이지용 그림을 장면 그림으로 만듭니다.

  배너 (960x320, 왼쪽 단색 판 + 오른쪽 장면):
    python3 itch_art.py banner 장면.jpg banner_960x320.png --title "My Dad" --subtitle "우리 아빠" --tag "A VISUAL NOVEL  ·  KO / EN / JA"
  플레이 버튼 뒤 배경 (1280x720, 위에 제목, 가운데는 Run game 버튼 자리로 비움):
    python3 itch_art.py embed 장면.jpg embed_bg_1280x720.png --title "My Dad" --subtitle "우리 아빠" --tag "KO · EN · JA   |   브라우저에서 바로 플레이"

색은 itch.io 테마와 맞춥니다: --panel 은 테마의 BG2(본문 판) 색과 같아야 배너 가장자리가 이어집니다.
글꼴은 --fonts 폴더에서 찾습니다(기본 ~/.fonts). Google Fonts 의 Caveat, Nanum Pen Script, Gowun Dodum 을 씁니다.
"""
import argparse
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument('kind', choices=['banner', 'embed'])
ap.add_argument('scene')
ap.add_argument('out')
ap.add_argument('--title', default='My Dad')
ap.add_argument('--subtitle', default='우리 아빠')
ap.add_argument('--tag', default='')
ap.add_argument('--fonts', default=os.path.expanduser('~/.fonts'))
ap.add_argument('--panel', default='#1D2742', help='배너 판 색 = itch 테마 BG2')
ap.add_argument('--night', default='#10162B', help='embed 위아래를 어둡게 덮는 색')
ap.add_argument('--accent', default='#F4B740', help='제목 색')
ap.add_argument('--line', default='#D9634A', help='제목 밑 손글씨 줄 색')
a = ap.parse_args()

hexrgb = lambda h: tuple(int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))
NEED = ['Caveat[wght].ttf', 'NanumPenScript-Regular.ttf', 'GowunDodum-Regular.ttf']
missing = [n for n in NEED if not os.path.exists(os.path.join(a.fonts, n))]
if missing:
    raise SystemExit('글꼴이 없습니다: %s\nGoogle Fonts(github.com/google/fonts의 ofl/caveat, ofl/nanumpenscript, ofl/gowundodum)에서 받아 %s 에 두거나 --fonts 로 폴더를 주세요.' % (', '.join(missing), a.fonts))
font = lambda name, size: ImageFont.truetype(os.path.join(a.fonts, name), size)
S = 2   # 두 배 크기로 그린 뒤 줄여서 글자를 매끈하게 만듭니다


def title_font(size):
    f = font('Caveat[wght].ttf', size)
    try:
        f.set_variation_by_name('Bold')
    except Exception:
        pass
    return f


def wavy(d, x, y, w):
    pts = [(x + i * S, y + math.sin(i / 22) * 3 * S) for i in range(0, int(w / S), 2)]
    d.line(pts, fill=hexrgb(a.line), width=4 * S, joint='curve')


src = Image.open(a.scene).convert('RGB')

if a.kind == 'banner':
    W, H = 960 * S, 320 * S
    canvas = Image.new('RGB', (W, H), hexrgb(a.panel))
    # 제목 뒤 은은한 램프 빛 (가장자리에서는 0이 되게 해서 판 색이 그대로 이어지게)
    glow = Image.new('L', (W, H), 0)
    ImageDraw.Draw(glow).ellipse((0, -50 * S, 340 * S, 290 * S), fill=40)
    ga = np.asarray(glow.filter(ImageFilter.GaussianBlur(90 * S))).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    edge = np.clip(np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)) / (70 * S), 0, 1)
    canvas = Image.composite(Image.new('RGB', (W, H), hexrgb(a.accent)), canvas, Image.fromarray((ga * edge).astype('uint8')))
    # 오른쪽에 장면 전체를 두고 왼쪽 끝을 판 색으로 녹입니다
    ih = H
    iw = round(src.width * ih / src.height)
    sc = src.resize((iw, ih), Image.LANCZOS)
    mask = np.ones((ih, iw), np.float32)
    fw = 160 * S
    mask[:, :fw] = (np.linspace(0, 1, fw) ** 1.4)[None, :]
    canvas.paste(sc, (W - iw, 0), Image.fromarray((mask * 255).astype('uint8')))
    d = ImageDraw.Draw(canvas)
    LX = 54 * S
    d.text((LX, 48 * S), a.title, font=title_font(96 * S), fill=hexrgb(a.accent))
    wavy(d, LX + 4 * S, 158 * S, 232 * S)
    d.text((LX + 2 * S, 170 * S), a.subtitle, font=font('NanumPenScript-Regular.ttf', 62 * S), fill=(0xF1, 0xF3, 0xF6))
    if a.tag:
        d.text((LX + 4 * S, 256 * S), a.tag, font=font('GowunDodum-Regular.ttf', 15 * S), fill=(0xA9, 0xB3, 0xCC))
    canvas.resize((960, 320), Image.LANCZOS).save(a.out, optimize=True)

else:
    W, H = 1280 * S, 720 * S
    A = np.asarray(src.resize((W, H), Image.LANCZOS), np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    top = np.clip(1 - yy / (H * 0.42), 0, 1) ** 1.6 * 0.78
    bot = np.clip((yy - H * 0.70) / (H * 0.30), 0, 1) ** 1.4 * 0.70
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    alpha = np.clip(top + bot + np.clip((r - 0.75) / 0.7, 0, 1) * 0.45, 0, 0.9)[..., None]
    im = Image.fromarray((A * (1 - alpha) + np.array(hexrgb(a.night), np.float32) * alpha).astype(np.uint8))
    d = ImageDraw.Draw(im)

    def center(y, text, f, fill, shadow=True):
        w = d.textlength(text, font=f)
        x = (W - w) / 2
        if shadow:
            d.text((x + 2 * S, y + 3 * S), text, font=f, fill=(8, 10, 20))
        d.text((x, y), text, font=f, fill=fill)
        return x, w

    x, w = center(38 * S, a.title, title_font(112 * S), hexrgb(a.accent))
    wavy(d, x + 8 * S, 168 * S, w - 16 * S)
    center(176 * S, a.subtitle, font('NanumPenScript-Regular.ttf', 74 * S), (0xF1, 0xF3, 0xF6))
    if a.tag:
        center(H - 62 * S, a.tag, font('GowunDodum-Regular.ttf', 21 * S), (0xC8, 0xCF, 0xDD), shadow=False)
    im.resize((1280, 720), Image.LANCZOS).save(a.out, optimize=True)

print('saved', a.out)
