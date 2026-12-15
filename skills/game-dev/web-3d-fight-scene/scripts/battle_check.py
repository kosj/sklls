"""대본의 모든 %battle 장면을 헤드리스 브라우저로 끝까지 돌려, 오류 없이 끝나고 다음 대사로 넘어가는지 확인합니다.

  python3 battle_check.py --game <게임 폴더> [--sizes 1280x720,390x844] [--fast 3] [--timeout 240]

게임은 game-dev/web-visual-novel 시작 키트 엔진(전역 st, fresh, store, SAVE, actOn)과 이 스킬의 battle.js 를 쓴다고 가정합니다.
window.__fullBattle(자동 플레이에서도 전투를 실제로 재생), __bFast(전투 시계 배속)를 켜고 돌립니다.
하나라도 시간 안에 안 끝나거나 페이지 오류·불러오기 실패가 있으면 종료 코드 1.
"""
import argparse, json, os, subprocess, sys, time
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--game', required=True); ap.add_argument('--sizes', default='1280x720,390x844'); ap.add_argument('--fast', type=float, default=3)
ap.add_argument('--timeout', type=int, default=240); ap.add_argument('--port', type=int, default=8779)
a = ap.parse_args()
S = json.loads(open(os.path.join(a.game, 'build', 'S.gen.js'), encoding='utf-8').read().split('=', 1)[1].rsplit(';', 1)[0])
acts = [(i, n.get('a')) for i, n in enumerate(S) if isinstance(n, dict) and n.get('act') == 'battle']
if not acts: sys.exit('대본에 %battle 이 없습니다')
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(a.port), '-d', a.game], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.7)
ok, rows = True, []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        for size in a.sizes.split(','):
            W, H = (int(v) for v in size.split('x'))
            pg = b.new_page(viewport={'width': W, 'height': H}); errs = []
            pg.on('pageerror', lambda e: errs.append('오류 ' + str(e)[:160])); pg.on('console', lambda m: errs.append(m.text[:160]) if m.type == 'error' else None)
            pg.on('requestfailed', lambda r: errs.append('불러오기 실패 ' + r.url))
            pg.add_init_script('window.__fullBattle=true; window.__bFast=%s;' % a.fast)
            pg.goto('http://localhost:%d/index.html' % a.port); pg.wait_for_timeout(600)
            for i, name in acts:
                pg.evaluate("i => { location.hash = '#title'; st = fresh(); st.i = i; store(SAVE, st); }", i); pg.wait_for_timeout(300); pg.evaluate("location.hash = '#play'")
                t0 = time.time(); pg.wait_for_timeout(1500)
                while time.time() - t0 < a.timeout and pg.evaluate('actOn'): pg.wait_for_timeout(1000)
                done = not pg.evaluate('actOn'); moved = pg.evaluate('st.i') > i
                rows.append({'size': size, 'battle': name, 'done': done, 'moved_on': moved, 'seconds': round(time.time() - t0), 'errors': errs[:3]})
                ok = ok and done and moved and not errs; errs.clear()
            pg.close()
        b.close()
finally:
    srv.terminate()
print(json.dumps({'ok': ok, 'battles': rows}, ensure_ascii=False, indent=1))
sys.exit(0 if ok else 1)
