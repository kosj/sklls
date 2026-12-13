#!/usr/bin/env python3
"""itch.io처럼 게임 zip을 '다른 출처의 iframe 안'에서 돌려 본다(일반 HTML5 게임용). 문제가 있으면 실패한다.

사용:
  python3 embed_test.py --zip dist/game-itch.zip [--start '#start'] [--clicks 12] [--size 1280x720] [--out qa/embed]
      [--chrome /usr/bin/google-chrome]

하는 일 (itch.io와 같은 조건):
  1. zip을 풀어 127.0.0.1 에서, 감싸는 페이지는 localhost 에서 연다(서로 다른 출처). iframe allow 목록은 itch.io와 같게.
  2. 첫 클릭(--start 가 있으면 그 요소, 없으면 화면 가운데) 뒤 AudioContext가 running 인지(소리가 켜지는지).
  3. iframe 안에서 localStorage 쓰기·읽기가 되는지, 새로 고침 뒤에도 남는지(저장·이어하기).
  4. --clicks 번 화면을 눌러 진행하는 동안 페이지 오류·불러오지 못한 파일(favicon 제외)이 없는지.
  5. 전체 화면 버튼처럼 iframe을 1920x1080으로 키우고, 휴대폰(390x844, 터치)으로도 열어 오류가 없는지.
결과는 JSON과 --out 폴더의 화면 캡처. 하나라도 어기면 종료 코드 1.
Godot 청크 빌드처럼 itch CDN의 gzip 처리까지 흉내 내야 하면 game-dev/godot-web-performance 의 itch_frame_test.py 를 쓴다.
요구: pip install playwright && playwright install chromium
"""
import argparse, json, os, shutil, socket, subprocess, sys, tempfile, time, zipfile
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--zip', required=True); ap.add_argument('--start'); ap.add_argument('--clicks', type=int, default=12)
ap.add_argument('--size', default='1280x720'); ap.add_argument('--out', default='qa/embed'); ap.add_argument('--chrome')
a = ap.parse_args()
W, H = (int(v) for v in a.size.split('x'))
os.makedirs(a.out, exist_ok=True)
root = tempfile.mkdtemp(); game = os.path.join(root, 'game'); host = os.path.join(root, 'host'); os.makedirs(host)
zipfile.ZipFile(a.zip).extractall(game)
if not os.path.exists(os.path.join(game, 'index.html')): sys.exit(json.dumps({'ok': False, 'error': 'zip 맨 위에 index.html 이 없음'}))


def port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


PG, PH = port(), port()
ALLOW = 'autoplay; fullscreen *; geolocation; microphone; camera; midi; monetization; xr-spatial-tracking; gamepad; gyroscope; accelerometer; xr; cross-origin-isolated; web-share'
open(os.path.join(host, 'index.html'), 'w').write(f'<!doctype html><html><head><link rel="icon" href="data:,"></head><body style="margin:0;background:#111">'
    f'<div id=wrap style="width:{W}px;height:{H}px"><iframe id=gf src="http://127.0.0.1:{PG}/index.html" allow="{ALLOW}" allowfullscreen '
    f'scrolling="no" frameborder="0" style="width:100%;height:100%;border:0"></iframe></div></body></html>')
srv = [subprocess.Popen([sys.executable, '-m', 'http.server', str(p), '--bind', '127.0.0.1', '--directory', d], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
       for p, d in ((PG, game), (PH, host))]
time.sleep(.8)
HOST = f'http://localhost:{PH}/index.html'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
AC = "(()=>{const A=window.AudioContext||window.webkitAudioContext;if(!A)return;window.__acs=[];const W=function(...x){const c=new A(...x);window.__acs.push(c);return c};W.prototype=A.prototype;window.AudioContext=W;window.webkitAudioContext=W})()"
R = {'checks': {}, 'errors': [], 'bad': []}
fail = []


def frame(pg):
    for _ in range(100):
        for f in pg.frames:
            if f.url.startswith(f'http://127.0.0.1:{PG}'): return f
        pg.wait_for_timeout(100)
    raise RuntimeError('iframe을 찾지 못함')


def watch(pg):
    pg.on('pageerror', lambda e: R['errors'].append(str(e)[:300]))
    pg.on('response', lambda r: R['bad'].append(f'{r.status} {r.url}') if r.status >= 400 and 'favicon' not in r.url else None)
    pg.on('requestfailed', lambda r: R['bad'].append(f'FAIL {r.url}') if 'favicon' not in r.url else None)


try:
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=a.chrome, args=ARGS) if a.chrome else pw.chromium.launch(args=ARGS)
        ctx = br.new_context(viewport={'width': W, 'height': H}); ctx.add_init_script(AC)
        pg = ctx.new_page(); watch(pg); pg.goto(HOST); pg.wait_for_timeout(2500)
        f = frame(pg)
        R['checks']['cross_origin'] = f.evaluate("(()=>{try{return !!parent.document}catch(e){return 'blocked'}})()") == 'blocked'
        pg.screenshot(path=os.path.join(a.out, '1_loaded.jpg'), type='jpeg', quality=75)
        if a.start: pg.frame_locator('#gf').locator(a.start).first.click()
        else: pg.mouse.click(W / 2, H / 2)
        pg.wait_for_timeout(1200)
        acs = f.evaluate('(window.__acs||[]).map(c=>c.state)')
        R['checks']['audio'] = acs
        if acs and 'running' not in acs: fail.append('첫 클릭 뒤에도 소리(AudioContext)가 꺼져 있음')
        for _ in range(a.clicks):
            pg.mouse.click(W / 2, H * 0.4); pg.wait_for_timeout(250)
        pg.screenshot(path=os.path.join(a.out, '2_played.jpg'), type='jpeg', quality=75)
        st = f.evaluate("(()=>{try{localStorage.setItem('__embed_probe','1');return localStorage.getItem('__embed_probe')==='1'}catch(e){return 'ERR '+e}})()")
        R['checks']['storage'] = st
        if st is not True: fail.append(f'iframe 안에서 저장이 안 됨: {st}')
        pg.reload(); pg.wait_for_timeout(2500); f = frame(pg)
        kept = f.evaluate("(()=>{try{return localStorage.getItem('__embed_probe')==='1'}catch(e){return false}})()")
        R['checks']['storage_after_reload'] = kept
        if kept is not True: fail.append('새로 고침 뒤 저장이 사라짐')
        pg.set_viewport_size({'width': 1920, 'height': 1080})
        pg.evaluate("document.querySelector('#wrap').style.cssText='width:100vw;height:100vh'"); pg.wait_for_timeout(1200)
        R['checks']['fullscreen_size'] = f.evaluate('[innerWidth,innerHeight]')
        R['checks']['fullscreen_api'] = f.evaluate('document.fullscreenEnabled')
        pg.screenshot(path=os.path.join(a.out, '3_full.jpg'), type='jpeg', quality=70)
        ctx.close()
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, device_scale_factor=2)
        pg = ctx.new_page(); watch(pg); pg.goto(HOST)
        pg.evaluate("document.querySelector('#wrap').style.cssText='width:100vw;height:100vh'"); pg.wait_for_timeout(2500)
        for _ in range(6):
            pg.touchscreen.tap(195, 330); pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(a.out, '4_phone.jpg'), type='jpeg', quality=75)
        ctx.close(); br.close()
finally:
    for s in srv: s.terminate()
    shutil.rmtree(root, ignore_errors=True)
if not R['checks'].get('cross_origin'): fail.append('다른 출처로 열리지 않음(시험 설정 문제)')
if R['errors']: fail.append(f"페이지 오류 {len(R['errors'])}개")
if R['bad']: fail.append(f"불러오지 못한 파일 {len(R['bad'])}개")
R['ok'] = not fail; R['fail'] = fail
print(json.dumps(R, ensure_ascii=False, indent=1))
sys.exit(0 if R['ok'] else 1)
