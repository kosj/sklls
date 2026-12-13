#!/usr/bin/env python3
"""웹 게임 한 장면을 시간과 함께 연속 캡처한다(설명 본문 움짤·트레일러 재료). mkgif.py 로 GIF를 만든다.

사용:
  python3 clip_frames.py --url http://127.0.0.1:8000/index.html --out clips/touch --size 960x540 --secs 4 \
      [--setup "JS 식 (게임을 그 장면까지 보내기)"] [--wait 1500] [--hold x,y,초] [--wipe x0,y0,x1,y1] [--click x,y] [--quality 88]

- --setup: 페이지가 뜬 뒤 실행할 JS. 비주얼 노벨이면 시작 버튼을 누르고 원하는 줄까지 advance() 하는 식을 넣는다.
  예: "document.querySelector('#start').click(); for(let i=0;i<40;i++) advance();"
- --hold: 그 자리를 눌러 그 시간만큼 누르고 있는 동안 찍는다(길게 누르기 연출).
- --wipe: 상자 안을 지그재그로 문지르며 찍는다(문질러 지우기 연출). 한 장마다 마우스를 3번 움직인다.
- --click: 녹화 시작 직후 한 번 누른다.
- 출력: <out>/0000.jpg … 와 times.json(찍은 시각, 초). 이어서:
  python3 mkgif.py clips/touch touch.gif --until 4
- 소프트웨어 그래픽(클라우드)에서는 무거운 장면이 1~2장/초밖에 안 나온다. 그때는 mkgif.py --uniform 으로 빨리 감기.
요구: pip install playwright && playwright install chromium (또는 --chrome 경로)
"""
import argparse, json, os, time
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--url', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--size', default='960x540'); ap.add_argument('--secs', type=float, default=4)
ap.add_argument('--setup', default=''); ap.add_argument('--wait', type=int, default=1500)
ap.add_argument('--hold'); ap.add_argument('--wipe'); ap.add_argument('--click')
ap.add_argument('--quality', type=int, default=88)
ap.add_argument('--chrome', help='크롬 실행 파일 경로(없으면 playwright 기본)')
a = ap.parse_args()
W, H = (int(v) for v in a.size.split('x'))
os.makedirs(a.out, exist_ok=True)
for f in os.listdir(a.out):
    if f.endswith('.jpg') or f == 'times.json': os.remove(os.path.join(a.out, f))
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required']
times = []
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=a.chrome, args=ARGS) if a.chrome else pw.chromium.launch(args=ARGS)
    pg = br.new_page(viewport={'width': W, 'height': H})
    pg.goto(a.url); pg.wait_for_timeout(1500)
    if a.setup: pg.evaluate(f'async()=>{{ {a.setup} }}')
    pg.wait_for_timeout(a.wait)
    t0 = time.time()

    def snap():
        pg.screenshot(path=os.path.join(a.out, f'{len(times):04d}.jpg'), type='jpeg', quality=a.quality); times.append(round(time.time() - t0, 3))

    if a.click:
        x, y = (float(v) for v in a.click.split(',')); pg.mouse.click(x, y)
    if a.hold:
        x, y, secs = (float(v) for v in a.hold.split(','))
        snap(); pg.mouse.move(x, y); pg.mouse.down()
        end = time.time() + secs
        while time.time() < end: snap()
        pg.mouse.up()
    if a.wipe:
        x0, y0, x1, y1 = (float(v) for v in a.wipe.split(','))
        k = 0; pg.mouse.move(x0, y0); pg.mouse.down()
        end = time.time() + a.secs
        while time.time() < end:
            for _ in range(3):
                r = (k // 30) % 8; f = (k % 30) / 29
                pg.mouse.move(x0 + (f if r % 2 == 0 else 1 - f) * (x1 - x0), y0 + (r + f * .9) / 8 * (y1 - y0)); k += 1
            snap()
        pg.mouse.up()
    end = time.time() + (a.secs if not (a.hold or a.wipe) else 1.2)
    while time.time() < end: snap()
    br.close()
json.dump(times, open(os.path.join(a.out, 'times.json'), 'w'))
print(json.dumps({'out': a.out, 'frames': len(times), 'secs': times[-1] if times else 0, 'fps': round(len(times) / max(times[-1], 1e-3), 1) if times else 0}))
