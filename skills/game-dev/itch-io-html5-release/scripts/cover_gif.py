#!/usr/bin/env python3
"""itch.io 움직이는 표지(630x500 GIF)를 정지 그림 한 장으로 만든다. 모든 움직임이 반복 길이 안에서 정수 번 돌아 끊김 없이 이어진다.

사용(예: '빛 없는 자' 표지 — 불길 속에서 손을 뻗은 주인공):
  python3 cover_gif.py --base cover_art.png --overlay title.png --out cover_630x500_animated.gif \
      --shimmer 0,0,265,500 --protect 150,190,100,90 --protect 270,225,80,42,8 \
      --glow 160,222 --shards 160,222 --embers 5,260,230,500 --twinkle 506,286 --glint 360 \
      --first-png cover_630x500.png

  --base      배경 그림. 630x500이 아니면 가운데를 맞춰 자른 뒤 줄인다(--crop x,y,w,h 로 직접 고를 수 있음).
  --overlay   제목 글자 층(630x500 RGBA, 투명 배경). 브라우저로 글꼴을 써서 만들면 깔끔하다(SKILL.md 참고).
  --shimmer   이 상자 안의 따뜻한 색(불·노을)만 위로 흐르듯 일렁이고 깜박인다. --hue cool 이면 푸른 색(물·빛).
  --protect   cx,cy,rx,ry[,각도] 타원은 일렁이지 않는다(손·얼굴처럼 흔들리면 안 되는 곳). 여러 번 줄 수 있다.
  --glow      x,y[,반지름] 자리에 숨 쉬듯 밝아지는 빛.   --shards x,y 그 자리에서 은빛 조각이 흩어짐(--shard-angle 100,260).
  --embers    상자 안에서 불티가 올라감.   --twinkle x,y 별 모양 반짝임.   --glint y 이 높이 아래 제목 글자 위로 빛이 한 번 지나감.
  --first-png 첫 장면을 PNG로도 저장. itch.io는 목록에서 첫 장면만 보여 주고 마우스를 올리면 움직이므로(hover to play),
              정지 표지로 이 PNG를 쓰면 둘이 같아진다.
  --max-mb    용량 한도(기본 3). 넘으면 종료 코드 1. itch.io 표지 GIF 한도가 3MB로 알려져 있다.
움직임이 화면 일부에만 있으면 GIF가 작다('빛 없는 자': 30장, 80ms, bayer 3 → 1.9MB). 화면 전체가 움직이는 시차(parallax)는 쓰지 않는다.
요구: numpy, opencv-python-headless, pillow, cairocffi, ffmpeg
"""
import argparse, json, math, os, shutil, subprocess, sys, tempfile
import numpy as np, cv2
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('--base', required=True); ap.add_argument('--overlay'); ap.add_argument('--out', required=True)
ap.add_argument('--crop'); ap.add_argument('--frames', type=int, default=30); ap.add_argument('--delay', type=int, default=80, help='ms')
ap.add_argument('--shimmer'); ap.add_argument('--hue', choices=['warm', 'cool'], default='warm')
ap.add_argument('--protect', action='append', default=[]); ap.add_argument('--glow', action='append', default=[])
ap.add_argument('--shards', action='append', default=[]); ap.add_argument('--shard-angle', default='100,260')
ap.add_argument('--embers'); ap.add_argument('--twinkle', action='append', default=[]); ap.add_argument('--glint', type=float)
ap.add_argument('--first-png'); ap.add_argument('--max-mb', type=float, default=3.0); ap.add_argument('--seed', type=int, default=7)
a = ap.parse_args()
try:
    import cairocffi as cairo
except ImportError:
    sys.exit('pip install cairocffi')
W, H = 630, 500
f = lambda s: [float(v) for v in s.split(',')]
im = Image.open(a.base).convert('RGB')
if a.crop:
    x, y, w, h = f(a.crop); im = im.crop((x, y, x + w, y + h))
else:
    r = im.width / im.height
    if r > W / H: nw = int(im.height * W / H); im = im.crop(((im.width - nw) // 2, 0, (im.width - nw) // 2 + nw, im.height))
    else: nh = int(im.width * H / W); im = im.crop((0, (im.height - nh) // 2, im.width, (im.height - nh) // 2 + nh))
base = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32)
ov = np.asarray(Image.open(a.overlay).convert('RGBA').resize((W, H)), np.float32) / 255 if a.overlay else None
rng = np.random.default_rng(a.seed)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

M = np.zeros((H, W), np.float32)
if a.shimmer:
    x0, y0, x1, y1 = f(a.shimmer)
    hsv = cv2.cvtColor(base.astype(np.uint8), cv2.COLOR_RGB2HSV)
    hu, sa, va = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    col = ((hu <= 22) | (hu >= 170)) if a.hue == 'warm' else ((hu >= 90) & (hu <= 130))
    m = (col & (sa > 110) & (va > 140)).astype(np.float32)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    box = np.zeros((H, W), np.float32); box[int(y0):int(y1), int(x0):int(x1)] = 1
    box = cv2.GaussianBlur(box, (0, 0), 20)
    prot = np.zeros((H, W), np.float32)
    for p in a.protect:
        v = f(p); cv2.ellipse(prot, (int(v[0]), int(v[1])), (int(v[2]), int(v[3])), v[4] if len(v) > 4 else 0, 0, 360, 1, -1)
    prot = cv2.GaussianBlur(prot, (0, 0), 10)
    M = np.clip(cv2.GaussianBlur(m, (0, 0), 6) * 1.6, 0, 1) * box * (1 - np.clip(prot * 1.4, 0, 1))
M3 = M[..., None]
a0, a1 = (math.radians(v) for v in f(a.shard_angle))
SH = [[dict(a=rng.uniform(a0, a1), r0=rng.uniform(18, 70), sp=rng.uniform(40, 110), ph=rng.uniform(0, 1),
            cyc=int(rng.choice([1, 1, 2])), size=rng.uniform(0.8, 2.4), up=rng.uniform(-25, -5)) for _ in range(46)] for _ in a.shards]
EM = []
if a.embers:
    ex0, ey0, ex1, ey1 = f(a.embers)
    EM = [dict(x=rng.uniform(ex0, ex1), y0=rng.uniform(ey0, ey1 + 20), rise=rng.uniform(90, 200), sway=rng.uniform(4, 12),
               ph=rng.uniform(0, 1), cyc=int(rng.choice([1, 2])), size=rng.uniform(0.8, 1.8)) for _ in range(26)]


def glint(ctx, x, y, s, al, c):
    ctx.set_source_rgba(*c, al * 0.9); ctx.arc(x, y, s * 0.7, 0, 2 * math.pi); ctx.fill()
    ctx.set_line_width(max(0.6, s * 0.35)); ctx.set_source_rgba(*c, al * 0.55)
    for dx, dy in ((1, 0), (0, 1)):
        ctx.move_to(x - dx * s * 2.6, y - dy * s * 2.6); ctx.line_to(x + dx * s * 2.6, y + dy * s * 2.6); ctx.stroke()


tmp = tempfile.mkdtemp()
for k in range(a.frames):
    t = k / a.frames; T2 = 2 * math.pi * t
    img = base
    if a.shimmer:
        dx = 2.2 * np.sin(2 * math.pi * (yy / 46 + t)) + 1.0 * np.sin(2 * math.pi * (yy / 23 + 2 * t) + xx / 31)
        dy = 2.6 * np.sin(2 * math.pi * (yy / 38 + t) + xx / 55) + 1.2 * np.sin(2 * math.pi * (xx / 40 + 2 * t))
        wp = cv2.remap(base, xx + dx * M, yy + dy * M, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        fl = 1 + 0.09 * np.sin(2 * math.pi * (2 * t + xx / 120 + yy / 95)) + 0.05 * np.sin(2 * math.pi * (3 * t - yy / 60))
        img = wp * (1 - M3) + np.clip(wp * fl[..., None], 0, 255) * M3
    g = 0.5 + 0.5 * math.sin(T2 - math.pi / 2)
    for gp in a.glow:
        v = f(gp); r = v[2] if len(v) > 2 else 22
        rad = np.exp(-(((xx - v[0]) ** 2 + (yy - v[1]) ** 2) / (2 * (r + 6 * g) ** 2)))
        img = img + rad[..., None] * (14 + 34 * g) * np.array([0.86, 0.93, 1.0], np.float32)
    img = np.clip(img, 0, 255)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
    for e, P in zip(a.shards, SH):
        cx, cy = f(e)[:2]
        for p in P:
            u = (t * p['cyc'] + p['ph']) % 1; r = p['r0'] + p['sp'] * u
            glint(ctx, cx + math.cos(p['a']) * r, cy + math.sin(p['a']) * r + p['up'] * u, p['size'], math.sin(math.pi * u) ** 1.5, (0.93, 0.97, 1.0))
    for p in EM:
        u = (t * p['cyc'] + p['ph']) % 1
        ctx.set_source_rgba(1.0, 0.72, 0.30, math.sin(math.pi * u) * 0.9)
        ctx.arc(p['x'] + p['sway'] * math.sin(2 * math.pi * (u * 2 + p['ph'])), p['y0'] - p['rise'] * u, p['size'], 0, 2 * math.pi); ctx.fill()
    tw = 0.5 + 0.5 * math.sin(2 * T2)
    for tp in a.twinkle:
        x, y = f(tp)[:2]; ctx.save(); ctx.translate(x, y); ctx.rotate(T2 * 0.25)
        glint(ctx, 0, 0, 1.6 + 1.6 * tw, 0.35 + 0.55 * tw, (1.0, 1.0, 1.0)); ctx.restore()
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data()).astype(np.float32) / 255
    img = img * (1 - buf[..., 3:4]) + buf[..., [2, 1, 0]] * 255
    if ov is not None:
        oa = ov[..., 3:4]; img = img * (1 - oa) + ov[..., :3] * 255 * oa
        if a.glint is not None:
            s = (t - 0.5) / 0.32
            if 0 <= s <= 1:
                cx = -80 + s * (W + 160)
                band = np.exp(-(((xx + (yy - (a.glint + 40)) * 0.45) - cx) ** 2) / (2 * 22 ** 2))[..., None]
                img = img + band * np.clip((oa - 0.95) / 0.05, 0, 1) * (yy[..., None] > a.glint) * 70
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(os.path.join(tmp, f'{k:03d}.png'))
if a.first_png: shutil.copy(os.path.join(tmp, '000.png'), a.first_png)
fr = 1000 / a.delay
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', f'{fr}', '-i', os.path.join(tmp, '%03d.png'), '-vf',
                'split[x][y];[x]palettegen=max_colors=256:stats_mode=full[p];[y][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle',
                '-loop', '0', a.out], check=True)
shutil.rmtree(tmp)
mb = os.path.getsize(a.out) / 1e6
ok = mb <= a.max_mb
print(json.dumps({'ok': ok, 'out': a.out, 'frames': a.frames, 'seconds': a.frames * a.delay / 1000, 'mb': round(mb, 2), 'max_mb': a.max_mb}, ensure_ascii=False))
sys.exit(0 if ok else 1)
