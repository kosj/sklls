#!/usr/bin/env python3
"""출시 페이지 스크린샷을 마지막 빌드에서 자동으로 찍는다. 장면이 바뀌는 중(겹쳐 보이는 화면)은 피한다.

사용:
  python3 store_shots.py --url http://127.0.0.1:8000/index.html --out store --size 1280x720 \
      --init-js "localStorage.setItem('mygame.cfg', JSON.stringify({lang:'en',speed:5,sound:false}))" \
      --start '#tMenu button' \
      --at "광장 전체가 금빛:1_gold:700" --at "하늘의 금이 보이는구나:6_oren:1500"

  --at "대본 원문 일부:파일 이름[:기다릴 ms]"  그 글귀가 든 대사(cur().x)에 도착하면 기다렸다가 찍는다. 여러 번 줄 수 있다.
  --pick  선택지에서 고를 번호를 돌려주는 JS 식(c = 지금 선택지 배열). 기본 0.
  --frames 한 장면에서 연달아 찍을 장 수(기본 6). 그중 바로 다음 장과 가장 비슷한(움직임이 끝난) 장을 고른다.
           장면 전환·색 바뀜 연출 중간에 찍혀 인물이 겹쳐 보이는 실수를 막는다('빛 없는 자'의 흑백 전환 장면).
  --hold-js  찍기 직전에 실행할 JS(연출을 켜 두는 조작이 필요하면).
- 엔진은 테스트용으로 cur(), advance() 를 전역에 내놓아야 한다(시작 키트 엔진과 같음). 선택지는 '#choices button'.
- 스크린샷은 기본 언어로, 새 연출·차별점이 보이는 장면을 절반 이상. 찍은 뒤 itch-io-html5-release 의 kit_check.py 로 묶음을 검사한다.
요구: pip install playwright numpy pillow && playwright install chromium
"""
import argparse, io, json, os, sys
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--url', required=True); ap.add_argument('--out', default='store'); ap.add_argument('--size', default='1280x720')
ap.add_argument('--init-js', default=''); ap.add_argument('--start'); ap.add_argument('--at', action='append', default=[])
ap.add_argument('--pick', default='0'); ap.add_argument('--frames', type=int, default=6); ap.add_argument('--gap', type=int, default=120)
ap.add_argument('--hold-js', default=''); ap.add_argument('--max-steps', type=int, default=6000); ap.add_argument('--chrome')
a = ap.parse_args()
if not a.at: ap.error('--at 를 하나 이상 주세요')
W, H = (int(v) for v in a.size.split('x'))
os.makedirs(a.out, exist_ok=True)
want = []
for s in a.at:
    parts = s.split(':')
    want.append((parts[0], parts[1], int(parts[2]) if len(parts) > 2 else 1200))
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
done, errs = [], []
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=a.chrome, args=ARGS) if a.chrome else pw.chromium.launch(args=ARGS)
    pg = br.new_page(viewport={'width': W, 'height': H}); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.goto(a.url)
    if a.init_js: pg.evaluate(a.init_js); pg.reload()
    pg.wait_for_timeout(2500)
    if a.start: pg.locator(a.start).first.click(); pg.wait_for_timeout(600)

    def best_frame():
        shots = []
        for _ in range(a.frames):
            shots.append(pg.screenshot()); pg.wait_for_timeout(a.gap)
        arr = [np.asarray(Image.open(io.BytesIO(b)).convert('L').resize((320, 180)), np.float32) for b in shots]
        diffs = [float(np.abs(arr[i] - arr[i + 1]).mean()) for i in range(len(arr) - 1)]
        k = min(range(len(diffs)), key=lambda i: (round(diffs[i], 1), -i))   # 가장 멈춘 장, 같으면 뒤쪽
        return shots[k], diffs

    for step in range(a.max_steps):
        if not want: break
        if pg.evaluate("!!document.querySelector('#choices button') && getComputedStyle(document.querySelector('#choices')).display!=='none' && document.querySelector('#choices').offsetParent!==null"):
            n = pg.evaluate(f"(()=>{{const c=(cur()&&cur().o)||[];return {a.pick}}})()")
            pg.evaluate(f"document.querySelectorAll('#choices button')[{int(n)}].click()"); pg.wait_for_timeout(300); continue
        x = pg.evaluate("(()=>{const o=cur();return o&&o.x?o.x:''})()")
        hit = next((w for w in want if w[0] in x), None)
        if hit:
            pg.wait_for_timeout(hit[2])
            if a.hold_js: pg.evaluate(a.hold_js)
            png, diffs = best_frame()
            open(os.path.join(a.out, hit[1] + '.png'), 'wb').write(png)
            done.append({'name': hit[1], 'step': step, 'motion': [round(d, 2) for d in diffs]}); want.remove(hit)
        pg.evaluate('advance()'); pg.wait_for_timeout(25)
    br.close()
ok = not want and not errs
print(json.dumps({'ok': ok, 'shots': done, 'missed': [w[0] for w in want], 'page_errors': errs}, ensure_ascii=False, indent=1))
sys.exit(0 if ok else 1)
