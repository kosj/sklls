#!/usr/bin/env python3
"""성능 측정: 내려받는 용량, 첫 화면까지 걸리는 시간, 대화 장면·3D 전투의 프레임 시간과 메모리.

  python3 tools/perf.py --game . --out perf.json [--label 기준] [--battle final] [--scene hut]

휴대폰을 흉내 낸다: 390×844, 화면 배율 3, CPU 4배 감속, 4G(9 Mbps, 왕복 60ms).
헤드리스 크롬은 GPU 대신 CPU(SwiftShader)로 그리므로 '프레임 시간'은 실제 휴대폰보다 길게 나온다.
절댓값보다 고치기 전후 비교에 쓴다. 'JS'는 우리 코드가 프레임마다 쓴 시간, '프레임'은 화면이 한 번 바뀌는 간격이다.
"""
import argparse, gzip, json, os, statistics, subprocess, sys, time
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--game', default='.'); ap.add_argument('--out', default='perf.json'); ap.add_argument('--label', default='')
ap.add_argument('--battle', default='final'); ap.add_argument('--scene', default='hut'); ap.add_argument('--port', type=int, default=8791)
ap.add_argument('--cpu', type=float, default=4); ap.add_argument('--secs', type=float, default=6)
a = ap.parse_args()

def gz(path):
    try: return len(gzip.compress(open(path, 'rb').read(), 6))
    except Exception: return None

# 프레임마다 걸린 시간: rAF 콜백 안에서 쓴 시간(JS)과 rAF 사이 간격(프레임)
HOOK = r'''(() => {
  const raf = window.requestAnimationFrame.bind(window); window.__perf = { js: [], gap: [], last: 0, on: false };
  window.requestAnimationFrame = cb => raf(t => { const P = window.__perf, s = performance.now(); try { cb(t); } finally { if (P.on) { P.js.push(performance.now() - s); } } });
  const tick = t => { const P = window.__perf; if (P.on && P.last) P.gap.push(t - P.last); P.last = t; raf(tick); }; raf(tick);
  window.__lcp = 0; try { new PerformanceObserver(l => { for (const e of l.getEntries()) window.__lcp = e.startTime; }).observe({ type: 'largest-contentful-paint', buffered: true }); } catch (e) {}
})();'''

def frames(pg, secs):
    pg.evaluate("() => { const P = window.__perf; P.js = []; P.gap = []; P.last = 0; P.on = true; }")
    m0 = metrics(pg); pg.wait_for_timeout(int(secs * 1000)); m1 = metrics(pg)
    P = pg.evaluate("() => { const P = window.__perf; P.on = false; return { js: P.js, gap: P.gap }; }")
    gap = sorted(P['gap']) or [0]
    # rAF 콜백 여러 개(무대·먹·전투)가 한 프레임에 돈다: 프레임 수로 나눈 JS 합
    n = max(1, len(P['gap']))
    return {
        'fps': round(1000 / statistics.mean(gap), 1) if gap[0] else 0,
        'frame_ms_p50': round(statistics.median(gap), 1), 'frame_ms_p95': round(gap[int(len(gap) * 0.95) - 1], 1),
        'long_frames_over_50ms': sum(1 for g in gap if g > 50),
        'js_ms_per_frame': round(sum(P['js']) / n, 2),
        'script_s': round(m1['ScriptDuration'] - m0['ScriptDuration'], 2), 'task_s': round(m1['TaskDuration'] - m0['TaskDuration'], 2),
        'heap_mb': round(m1['JSHeapUsedSize'] / 1e6, 1),
    }

def metrics(pg):
    return {m['name']: m['value'] for m in pg.context.cdp.send('Performance.getMetrics')['metrics']}

res = {'label': a.label, 'when': time.strftime('%Y-%m-%d %H:%M'), 'device': '390x844 @3x, CPU x%g, 4G 9Mbps/60ms, SwiftShader' % a.cpu}
# 1. 파일 용량(서버가 gzip 하면 글자 파일은 '압축' 크기로 오간다)
files = {}
for root, _, fs in os.walk(a.game):
    if any(x in root for x in ('.git', 'node_modules', 'battle-src', 'tools', 'build', 'script')): continue
    for f in fs:
        p = os.path.join(root, f); k = os.path.relpath(p, a.game); files[k] = os.path.getsize(p)
# 같은 그림의 JPG와 AVIF가 함께 있으면 AVIF를 여는 브라우저는 AVIF만 받는다: JPG는 빼고 센다
files = {k: v for k, v in files.items() if not (k.endswith('.jpg') and k[:-4] + '.avif' in files)}
grp = lambda pre: sum(v for k, v in files.items() if k.startswith(pre))
res['download_mb'] = {k: round(v / 1e6, 2) for k, v in {'index.html': files.get('index.html', 0), 'battle.js': files.get('battle.js', 0), 'images': grp('images/'), 'audio': grp('audio/'), 'b3d': grp('b3d/'), 'i18n': grp('i18n/'), 'total': sum(files.values())}.items()}
res['gzip_kb'] = {k: round((gz(os.path.join(a.game, k)) or 0) / 1e3) for k in ['index.html', 'battle.js', 'b3d/mj.json', 'b3d/clips.json']}

srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(a.port), '-d', a.game], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.7)
try:
    with sync_playwright() as p:
        br = p.chromium.launch(args=(os.environ.get('PERF_FLAGS') or '--use-gl=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist').split() + ['--autoplay-policy=no-user-gesture-required'])
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True)
        pg = ctx.new_page(); cdp = ctx.new_cdp_session(pg); pg.context.cdp = cdp
        cdp.send('Performance.enable'); cdp.send('Network.enable')
        cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 60, 'downloadThroughput': 9e6 / 8, 'uploadThroughput': 3e6 / 8})
        cdp.send('Emulation.setCPUThrottlingRate', {'rate': a.cpu})
        got = []; errs = []
        cdp.on('Network.loadingFinished', lambda e: got.append(e.get('encodedDataLength', 0)))
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        pg.add_init_script(HOOK)
        # 2. 첫 화면: 타이틀이 보일 때까지
        t0 = time.time(); pg.goto('http://localhost:%d/index.html' % a.port, wait_until='load'); t_load = time.time() - t0
        pg.wait_for_function("document.querySelector('#title') && getComputedStyle(document.querySelector('#title')).display !== 'none'", timeout=60000)
        pg.wait_for_timeout(2500)
        paint = pg.evaluate("() => Object.fromEntries(performance.getEntriesByType('paint').map(e => [e.name, Math.round(e.startTime)]))")
        res['title'] = {'load_s': round(t_load, 2), 'fcp_ms': paint.get('first-contentful-paint'), 'lcp_ms': round(pg.evaluate('window.__lcp')), 'requests': len(got), 'kb': round(sum(got) / 1e3)}
        res['title'].update(frames(pg, 3))
        # 3. 대화 장면: 인물 둘이 말하는 장면까지 가서 그대로 둔다(무대가 숨쉬고 둘러보고 깜박임)
        n0, b0 = len(got), sum(got)
        S = pg.evaluate("S.map((n,i)=>n&&n.bg?[i,n.bg]:null).filter(Boolean)")
        i = next(x[0] for x in S if x[1] == a.scene)
        t0 = time.time()
        pg.evaluate("i => { location.hash = '#title'; st = fresh(); st.i = i; store(SAVE, st); }", i); pg.wait_for_timeout(200); pg.evaluate("location.hash = '#play'")
        for _ in range(12):
            pg.evaluate("() => { const c = document.getElementById('chcard'); if (c && !c.hidden) c.click(); }"); pg.wait_for_timeout(250)
            if pg.evaluate("() => !!document.querySelector('#stage canvas, canvas.stage') "): break
        for _ in range(8): pg.evaluate("advance()"); pg.wait_for_timeout(150)
        pg.wait_for_timeout(2000)
        res['scene'] = {'open_s': round(time.time() - t0, 2), 'requests': len(got) - n0, 'kb': round((sum(got) - b0) / 1e3)}
        res['scene'].update(frames(pg, a.secs))
        # 4. 3D 전투: 불러오기(숨을 고르는 중…)가 걷힐 때까지 + 싸우는 동안
        n0, b0 = len(got), sum(got)
        pg.evaluate("window.__fullBattle = true")
        B = pg.evaluate("S.map((n,i)=>n&&n.act==='battle'?[i,n.a]:null).filter(Boolean)")
        i = next(x[0] for x in B if x[1] == a.battle)
        t0 = time.time()
        pg.evaluate("i => { location.hash = '#title'; st = fresh(); st.i = i; store(SAVE, st); }", i); pg.wait_for_timeout(200); pg.evaluate("location.hash = '#play'")
        pg.wait_for_function("window.VNBattle && VNBattle.current && VNBattle.current.fighters && VNBattle.current.fighters.length >= 2 && !document.querySelector('.b3 .load')", timeout=120000)
        res['battle'] = {'load_s': round(time.time() - t0, 2), 'requests': len(got) - n0, 'kb': round((sum(got) - b0) / 1e3)}
        pg.wait_for_timeout(1500)
        res['battle'].update(frames(pg, a.secs))
        res['errors'] = errs[:5]
        br.close()
finally:
    srv.terminate()
json.dump(res, open(a.out, 'w'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
