#!/usr/bin/env python3
"""인식기를 다시 만드는 경로(GPU→CPU 전환, 모델 바꾸기)가 실제로 되는지 검사한다. 실패하면 종료 코드 1.

MediaPipe는 인식기를 하나 만들 때마다 wasm 로더가 만든 전역 ModuleFactory를 쓰고 지운다.
워커에서 로더를 한 번만 실행해 두면 첫 인식기는 되지만 두 번째부터 'ModuleFactory not set.'으로 실패하고,
자가진단에서 GPU가 손을 못 찾아도 CPU로 바뀌지 않는다(가위바위비트에서 실제로 겪음: 폰에서 손 인식이 안 되는 원인).
가짜 MediaPipe(mock-hand-landmarker.mjs)가 이 동작을 흉내 내므로 실제 모델 없이 잡힌다.

사용법:
  python3 recreate_test.py --url http://127.0.0.1:8765/ --start '#btn-cam' \\
      --ready "window.__game.screen === 'select'" --tracker "window.__game.tracker"
앱에 필요한 것: --tracker 가 가리키는 HandTracker(switchDelegate, 있으면 switchModel). 번들 주소가 '**/tasks-vision@*/vision_bundle.mjs' 패턴.
카메라는 Chromium 가짜 카메라를 쓴다. 필요: pip install playwright && playwright install chromium
"""
import argparse
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))

ap = argparse.ArgumentParser()
ap.add_argument('--url', required=True)
ap.add_argument('--start', required=True, help='카메라를 켜는 버튼 선택자')
ap.add_argument('--ready', required=True, help='인식기가 준비되면 참이 되는 JS 식')
ap.add_argument('--tracker', required=True, help='HandTracker 객체를 가리키는 JS 식')
ap.add_argument('--cost', type=int, default=10, help='가짜 인식 한 번에 걸리는 ms')
a = ap.parse_args()

MOCK = open(os.path.join(HERE, 'mock-hand-landmarker.mjs'), encoding='utf-8').read().replace('__COST__', str(a.cost))
CHECK = """async ([T, step, value]) => {
  const t = eval(T);
  if (typeof t[step] !== 'function') return { skip: true };
  const ok = await t[step](value);
  const f0 = t.frames; await new Promise((r) => setTimeout(r, 1500));
  return { ok, delegate: t.delegate, model: t.modelKind, frames: t.frames - f0, err: t.lastError || '' };
}"""

fails = []
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    ctx = b.new_context(permissions=['camera'])
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    ctx.route('**/tasks-vision@*/vision_bundle.mjs', lambda r: r.fulfill(status=200, body=MOCK, headers={'content-type': 'text/javascript', 'access-control-allow-origin': '*'}))
    pg.goto(a.url); pg.wait_for_timeout(800)
    pg.click(a.start)
    pg.wait_for_function('() => ' + a.ready, timeout=60000)
    start = pg.evaluate('(T) => { const t = eval(T); return { delegate: t.delegate, model: t.modelKind, worker: t.useWorker } }', a.tracker)
    print('start', start)
    other = 'CPU' if start['delegate'] == 'GPU' else 'GPU'
    for step, value in (('switchDelegate', other), ('switchModel', 'full' if start.get('model') != 'full' else 'fast')):
        r = pg.evaluate(CHECK, [a.tracker, step, value])
        print(step, value, r)
        if r.get('skip'): continue
        if not r['ok'] or r['frames'] <= 0: fails.append(f"{step}({value}) 실패: {r}")
    b.close()
if errs: print('page errors', errs[:3])
if fails:
    print('FAIL\n  ' + '\n  '.join(fails)); sys.exit(1)
print('OK: 인식기를 다시 만들어도 인식이 계속된다')
