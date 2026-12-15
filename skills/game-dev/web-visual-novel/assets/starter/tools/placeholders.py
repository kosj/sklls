"""빠진 그림·소리를 자리표시로 만들어, 진짜 그림이 오기 전에도 게임을 끝까지 돌려 볼 수 있게 합니다.

  python3 tools/build.py          # 먼저 빌드해서 build/assets.json(필요한 파일 목록)을 만든 뒤
  python3 tools/placeholders.py   # 없는 파일만 만듭니다. 이미 있는 파일은 절대 덮어쓰지 않습니다.
  python3 tools/build.py          # 다시 빌드

만드는 것
  - 장면 bg_*.jpg: 1280×720, 장면 키마다 다른 색의 그라데이션 + 키 글자
  - 얼굴 face_<세트>_<표정>.webp: 300×336 투명 배경, 세트마다 다른 색 얼굴, 표정마다 다른 눈·입
  - 앨범 사진 images/photo/*.webp: 640×480
  - 소리 *.wav: 배경음은 8초 화음 반복, 효과음은 짧은 소리. 다른 형식(.mp3 등)은 ffmpeg 가 있으면 변환
pip install pillow
"""
import colorsys
import hashlib
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import wave

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))


def hue(key):
    return int(hashlib.md5(key.encode()).hexdigest()[:4], 16) / 65535


def rgb(h, s, v):
    return tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, s, v))


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def scene(path, key):
    W, H = 1280, 720
    h = hue(key)
    top, bot = rgb(h, .35, .85), rgb((h + .08) % 1, .55, .35)
    im = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - k) + bot[i] * k) for i in range(3)))
    for i in range(14):   # 무늬가 있어야 유리 흐림·켄 번스가 보입니다
        x = (i * 97 + int(h * 900)) % W
        d.ellipse([x - 60, 120 + (i * 53) % 380, x + 60, 240 + (i * 53) % 380], outline=rgb(h, .2, 1), width=3)
    f = font(64)
    d.text((W / 2, H / 2 - 30), key, font=f, fill='white', anchor='mm', stroke_width=3, stroke_fill=(30, 30, 40))
    d.text((W / 2, H / 2 + 40), 'placeholder', font=font(28), fill=(240, 240, 240), anchor='mm')
    im.save(path, quality=86)


EYES = {'sad': 'down', 'cry': 'down', 'tsm': 'down', 'tir': 'flat', 'sur': 'round', 'pan': 'round', 'ang': 'angry',
        'l': 'happy', 's': 'happy', 'smk': 'wink', 'emb': 'happy', 'thk': 'side', 'wor': 'down', 'ser': 'flat', 'pout': 'flat', 'n': 'dot'}
MOUTH = {'l': 'open', 's': 'smile', 'smk': 'smile', 'tsm': 'smile', 'emb': 'small', 'sad': 'frown', 'cry': 'frown', 'wor': 'frown',
         'ang': 'frown', 'sur': 'o', 'pan': 'o', 'pout': 'pout', 'thk': 'flat', 'ser': 'flat', 'tir': 'flat', 'n': 'flat'}


def face(path, fset, expr):
    W, H, S = 300, 336, 3
    im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    h = hue(fset)
    skin, hair, ink = rgb(.08, .25, .98), rgb(h, .55, .45), (40, 36, 50)
    cx, cy, r = W * S // 2, int(H * S * .56), int(W * S * .36)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=skin)
    d.pieslice([cx - r - 6 * S, cy - r - 10 * S, cx + r + 6 * S, cy + r], 180, 360, fill=hair)
    if expr in ('emb', 'tsm'):
        for sx in (-1, 1):
            d.ellipse([cx + sx * 62 * S - 18 * S, cy + 18 * S, cx + sx * 62 * S + 18 * S, cy + 30 * S], fill=(240, 150, 150))
    ey = cy - 8 * S
    for sx in (-1, 1):
        ex = cx + sx * 40 * S
        kind = EYES.get(expr, 'dot')
        if kind == 'dot':
            d.ellipse([ex - 7 * S, ey - 9 * S, ex + 7 * S, ey + 9 * S], fill=ink)
        elif kind == 'round':
            d.ellipse([ex - 11 * S, ey - 13 * S, ex + 11 * S, ey + 13 * S], outline=ink, width=4 * S)
        elif kind == 'happy' or (kind == 'wink' and sx > 0):
            d.arc([ex - 12 * S, ey - 6 * S, ex + 12 * S, ey + 14 * S], 200, 340, fill=ink, width=4 * S)
        elif kind == 'down':
            d.arc([ex - 12 * S, ey - 14 * S, ex + 12 * S, ey + 6 * S], 20, 160, fill=ink, width=4 * S)
        elif kind == 'angry':
            d.line([ex - 14 * S, ey - 14 * S * -sx, ex + 14 * S, ey + 14 * S * -sx], fill=ink, width=4 * S)
            d.ellipse([ex - 6 * S, ey - 2 * S, ex + 6 * S, ey + 10 * S], fill=ink)
        elif kind == 'side':
            d.ellipse([ex - 7 * S + 6 * S, ey - 9 * S, ex + 7 * S + 6 * S, ey + 9 * S], fill=ink)
        else:
            d.line([ex - 12 * S, ey, ex + 12 * S, ey], fill=ink, width=4 * S)
    my = cy + 45 * S
    m = MOUTH.get(expr, 'flat')
    if m == 'open':
        d.chord([cx - 26 * S, my - 16 * S, cx + 26 * S, my + 22 * S], 0, 180, fill=(170, 60, 70))
    elif m == 'smile':
        d.arc([cx - 24 * S, my - 18 * S, cx + 24 * S, my + 10 * S], 20, 160, fill=ink, width=4 * S)
    elif m == 'frown':
        d.arc([cx - 22 * S, my - 2 * S, cx + 22 * S, my + 22 * S], 200, 340, fill=ink, width=4 * S)
    elif m == 'o':
        d.ellipse([cx - 10 * S, my - 12 * S, cx + 10 * S, my + 12 * S], outline=ink, width=4 * S)
    elif m == 'small':
        d.line([cx - 8 * S, my, cx + 8 * S, my], fill=ink, width=4 * S)
    elif m == 'pout':
        d.arc([cx - 10 * S, my - 6 * S, cx + 10 * S, my + 10 * S], 180, 360, fill=ink, width=4 * S)
    else:
        d.line([cx - 18 * S, my, cx + 18 * S, my], fill=ink, width=4 * S)
    if expr == 'cry':
        for sx in (-1, 1):
            d.ellipse([cx + sx * 40 * S - 6 * S, ey + 16 * S, cx + sx * 40 * S + 6 * S, ey + 34 * S], fill=(120, 180, 240))
    im = im.resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.text((W / 2, 18), '%s · %s' % (fset, expr), font=font(18), fill=(255, 255, 255, 255), anchor='mm', stroke_width=2, stroke_fill=(30, 30, 40, 255))
    im.save(path, 'WEBP', quality=90)


def sprite(path, sset, expr):
    """스탠딩 자리표시: 투명 바탕 768×1024, 머리·몸통 실루엣과 이름표 (살아 있는 무대용)."""
    W, H = 768, 1024
    h = hue(sset)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    body, skin = rgb(h, .35, .55) + (255,), rgb((h + .08) % 1, .25, .9) + (255,)
    d.rounded_rectangle([W * .2, H * .3, W * .8, H + 40], radius=120, fill=body)
    d.rectangle([W * .43, H * .24, W * .57, H * .33], fill=skin)
    d.ellipse([W * .34, H * .06, W * .66, H * .28], fill=skin)
    d.text((W / 2, H * .5), '%s\n%s' % (sset, expr), font=font(64), fill=(255, 255, 255, 255), anchor='mm', align='center', stroke_width=3, stroke_fill=(30, 30, 40, 255))
    im.save(path, 'WEBP', quality=85)


def photo(path, key):
    W, H = 640, 480
    h = hue(key)
    im = Image.new('RGB', (W, H), rgb(h, .3, .9))
    d = ImageDraw.Draw(im)
    d.rectangle([40, 40, W - 40, H - 40], outline=rgb(h, .5, .5), width=6)
    d.text((W / 2, H / 2), key, font=font(48), fill=rgb(h, .6, .35), anchor='mm')
    im.save(path, 'WEBP', quality=85)


def wav(path, kind, key):
    rate = 22050
    h = hue(key)
    if kind == 'bgm':
        base = 196 * (1 + h * .5)
        chords = [[1, 1.25, 1.5], [1.122, 1.335, 1.682], [.891, 1.122, 1.335], [1, 1.25, 1.5]]
        n = rate * 8
        frames = []
        for i in range(n):
            t = i / rate
            ch = chords[int(t // 2) % 4]
            env = min(1, (t % 2) * 4, (2 - t % 2) * 4)
            v = sum(math.sin(2 * math.pi * base * f * t) for f in ch) / 3 * env
            frames.append(int(v * 4000))
    else:
        n = int(rate * .35)
        f0 = 440 * (1 + h)
        frames = [int(math.sin(2 * math.pi * f0 * (i / rate) * (1 + i / n * .3)) * (1 - i / n) ** 2 * 9000) for i in range(n)]
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack('<%dh' % len(frames), *frames))


def main():
    p = os.path.join(ROOT, 'build', 'assets.json')
    if not os.path.exists(p):
        sys.exit('먼저 python3 tools/build.py 를 실행하세요 (build/assets.json 이 없습니다)')
    made, skipped = 0, []
    for x in json.load(open(p, encoding='utf-8')):
        path = os.path.join(ROOT, x['path'])
        if os.path.exists(path) or (path.endswith('.jpg') and os.path.exists(path[:-4] + '.avif')):
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        k = x['kind']
        if k == 'scene':
            scene(path, x['key'])
        elif k == 'face':
            face(path, x['set'], x['expr'])
        elif k == 'photo':
            photo(path, x['key'])
        elif k == 'sprite':
            sprite(path, x['set'], x['expr'])
        elif k in ('bgm', 'sfx'):
            if path.lower().endswith('.wav'):
                wav(path, k, x['key'])
            elif shutil.which('ffmpeg'):
                tmp = os.path.join(tempfile.gettempdir(), 'ph_%s.wav' % x['key'])
                wav(tmp, k, x['key'])
                subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, path], check=True)
            else:
                skipped.append(x['path'])
                continue
        made += 1
    print('자리표시 %d개를 만들었습니다' % made)
    if skipped:
        print('ffmpeg 가 없어 만들지 못한 소리(파일 이름을 .wav 로 바꾸거나 진짜 파일을 넣으세요):', skipped)


if __name__ == '__main__':
    main()
