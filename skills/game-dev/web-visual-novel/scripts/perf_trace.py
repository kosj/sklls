#!/usr/bin/env python3
"""병목 찾기: perf.py와 같은 휴대폰 조건에서 대화 장면과 3D 전투를 몇 초씩 기록해
스레드별 바쁜 시간, 메인 스레드 일의 종류(스크립트·스타일·레이아웃·페인트·GC…), JS 함수별 자기 시간을 뽑는다.

  python3 tools/perf_trace.py --game . [--scene hut] [--battle final] [--secs 4] [--top 15]
"""
import argparse, collections, json, os, subprocess, sys, time
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--game', default='.'); ap.add_argument('--scene', default='hut'); ap.add_argument('--battle', default='final')
ap.add_argument('--secs', type=float, default=4); ap.add_argument('--top', type=int, default=15); ap.add_argument('--port', type=int, default=8795)
ap.add_argument('--cpu', type=float, default=4); ap.add_argument('--only', default='scene,battle'); ap.add_argument('--out', default='')
a = ap.parse_args()
CATS = ['devtools.timeline', 'disabled-by-default-devtools.timeline', 'v8', 'v8.execute', 'blink', 'cc', 'gpu', 'toplevel', 'viz', 'disabled-by-default-devtools.timeline.frame']
KIND = {  # 메인 스레드 일의 이름 → 묶음
    'FunctionCall': '스크립트', 'EvaluateScript': '스크립트', 'v8.compile': '스크립트', 'TimerFire': '스크립트', 'FireAnimationFrame': '스크립트', 'EventDispatch': '스크립트',
    'UpdateLayoutTree': '스타일', 'ScheduleStyleRecalculation': '스타일', 'Layout': '레이아웃', 'PrePaint': '페인트 준비', 'Paint': '페인트',
    'Layerize': '레이어', 'UpdateLayer': '레이어', 'Commit': '커밋', 'MinorGC': 'GC', 'MajorGC': 'GC', 'V8.GC_SCAVENGER': 'GC', 'BlinkGC.AtomicPhase': 'GC',
    'Decode Image': '그림 해독', 'ImageDecodeTask': '그림 해독', 'Decode LazyPixelRef': '그림 해독', 'ParseHTML': 'HTML', 'ResourceReceivedData': '네트워크',
}

def summarize(evs, secs):
    names = {}
    for e in evs:
        if e.get('ph') == 'M' and e.get('name') == 'thread_name': names[(e['pid'], e['tid'])] = e['args']['name']
    busy = collections.Counter(); kinds = collections.Counter(); raw = collections.Counter()
    for e in evs:
        if e.get('ph') != 'X' or 'dur' not in e: continue
        th = names.get((e['pid'], e['tid']), '?')
        if e['name'] in ('ThreadControllerImpl::RunTask', 'RunTask'): busy[th] += e['dur']
        if th == 'CrRendererMain':
            raw[e['name']] += e['dur']
            if e['name'] in KIND: kinds[KIND[e['name']]] += e['dur']
    ms = lambda us: round(us / 1000 / secs, 1)  # 초당 ms
    return {'thread_busy_ms_per_s': {k: ms(v) for k, v in busy.most_common(8)},
            'main_kinds_ms_per_s': {k: ms(v) for k, v in kinds.most_common()},
            'main_events_ms_per_s': {k: ms(v) for k, v in raw.most_common(a.top)}}

def profile_top(prof, secs):
    nodes = {n['id']: n for n in prof['nodes']}; self_t = collections.Counter()
    dt = prof.get('timeDeltas', []); smp = prof.get('samples', [])
    for i, s in enumerate(smp):
        n = nodes[s]; cf = n['callFrame']
        key = '%s %s:%d' % (cf['functionName'] or '(anon)', cf['url'].split('/')[-1], cf['lineNumber'] + 1)
        self_t[key] += dt[i] if i < len(dt) else 0
    return {k: round(v / 1000 / secs, 2) for k, v in self_t.most_common(a.top)}

def record(br, pg, cdp, label, res):
    cdp.send('Profiler.enable'); cdp.send('Profiler.setSamplingInterval', {'interval': 200}); cdp.send('Profiler.start')
    br.start_tracing(page=pg, categories=CATS)
    pg.wait_for_timeout(int(a.secs * 1000))
    raw = br.stop_tracing(); prof = cdp.send('Profiler.stop')['profile']
    evs = json.loads(raw)['traceEvents'] if raw.strip().startswith(b'{') else json.loads(raw)
    res[label] = summarize(evs, a.secs); res[label]['js_self_ms_per_s'] = profile_top(prof, a.secs)

def go(pg, i):
    pg.evaluate("i => { location.hash = '#title'; st = fresh(); st.i = i; store(SAVE, st); }", i); pg.wait_for_timeout(200); pg.evaluate("location.hash = '#play'")

srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(a.port), '-d', a.game], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.7)
res = {'device': '390x844 @3x, CPU x%g, SwiftShader, 값은 초당 ms(1000이면 꽉 참)' % a.cpu}
try:
    with sync_playwright() as p:
        br = p.chromium.launch(args=(os.environ.get('PERF_FLAGS') or '--use-gl=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist').split() + ['--autoplay-policy=no-user-gesture-required'])
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True)
        pg = ctx.new_page(); cdp = ctx.new_cdp_session(pg)
        cdp.send('Emulation.setCPUThrottlingRate', {'rate': a.cpu})
        pg.goto('http://localhost:%d/index.html' % a.port, wait_until='load'); pg.wait_for_timeout(2500)
        if 'scene' in a.only:
            S = pg.evaluate("S.map((n,i)=>n&&n.bg?[i,n.bg]:null).filter(Boolean)")
            go(pg, next(x[0] for x in S if x[1] == a.scene))
            for _ in range(12):
                pg.evaluate("() => { const c = document.getElementById('chcard'); if (c && !c.hidden) c.click(); }"); pg.wait_for_timeout(250)
            for _ in range(8): pg.evaluate("advance()"); pg.wait_for_timeout(150)
            pg.wait_for_timeout(2500); record(br, pg, cdp, 'scene', res)
        if 'battle' in a.only:
            pg.evaluate("window.__fullBattle = true")
            B = pg.evaluate("S.map((n,i)=>n&&n.act==='battle'?[i,n.a]:null).filter(Boolean)")
            go(pg, next(x[0] for x in B if x[1] == a.battle))
            pg.wait_for_function("window.VNBattle && VNBattle.current && VNBattle.current.fighters && VNBattle.current.fighters.length >= 2 && !document.querySelector('.b3 .load')", timeout=120000)
            pg.wait_for_timeout(1500); record(br, pg, cdp, 'battle', res)
        br.close()
finally:
    srv.terminate()
if a.out: json.dump(res, open(a.out, 'w'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
