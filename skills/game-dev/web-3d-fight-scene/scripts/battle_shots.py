"""전투 장면을 일정 간격으로 찍어 한 장에 모읍니다(구도·겹침·세로 화면 확인용, 사람이 봅니다).

  python3 battle_shots.py --game <게임 폴더> --index <대본 번호> --out shots.jpg [--size 1280x720] [--frames 16] [--gap 2300] [--fast 1]

대본 번호는 build/S.gen.js 에서 {"act":"battle"} 노드의 위치입니다(battle_check.py 가 같은 방식으로 찾습니다).
SwiftShader 는 느려서 실제 시간보다 장면이 드문드문 찍힙니다. 느리게 보려면 --fast 0.5.
"""
import argparse, io, math, subprocess, sys, time
from playwright.sync_api import sync_playwright
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('--game', required=True); ap.add_argument('--index', type=int, required=True); ap.add_argument('--out', required=True)
ap.add_argument('--size', default='1280x720'); ap.add_argument('--frames', type=int, default=16); ap.add_argument('--gap', type=int, default=2300); ap.add_argument('--fast', type=float, default=1); ap.add_argument('--port', type=int, default=8778)
a = ap.parse_args(); W, H = (int(v) for v in a.size.split('x'))
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(a.port), '-d', a.game], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.7)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = b.new_page(viewport={'width': W, 'height': H}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script('window.__fullBattle=true; window.__bFast=%s;' % a.fast)
        pg.goto('http://localhost:%d/index.html' % a.port); pg.wait_for_timeout(700)
        pg.evaluate("i => { st = fresh(); st.i = i; store(SAVE, st); location.hash = '#play'; }", a.index)
        shots = []
        for k in range(a.frames):
            pg.wait_for_timeout(a.gap); shots.append(Image.open(io.BytesIO(pg.screenshot(type='jpeg', quality=70))))
            if not pg.evaluate('actOn'): break
        print('오류', errs[:5], '· 찍은 장', len(shots))
        b.close()
    sw = 420 if W > H else 220; sh = round(sw * H / W); cols = 4 if W > H else 8; rows = math.ceil(len(shots) / cols)
    sheet = Image.new('RGB', (cols * sw, rows * sh))
    for i, im in enumerate(shots): sheet.paste(im.resize((sw, sh)), ((i % cols) * sw, (i // cols) * sh))
    sheet.save(a.out, quality=80)
finally:
    srv.terminate()
