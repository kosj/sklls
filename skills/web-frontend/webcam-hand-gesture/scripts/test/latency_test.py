#!/usr/bin/env python3
"""손 제스처 인식의 타이밍을 실제 카메라·모델 없이 잰다.

가짜 카메라(캔버스)가 정해진 시각마다 손가락을 서서히 바꾸고(전환 TR ms), 가짜 MediaPipe(mock-hand-landmarker.mjs)가
그 화면 픽셀을 읽어 손 관절을 돌려준다. 앱이 기록한 '동작 시작 시각'(onset)을 실제 전환 시각과 비교한다.

  onset error      : 기록 시각 - 실제 전환 시각(ms). 평균은 보정값으로 맞추면 되고, 표준편차(흔들림)가 작을수록 좋다.
  feedback delay   : 실제 전환부터 앱이 입력을 확정하기까지 걸린 시간(ms). 판정이 화면에 뜨기까지의 체감 지연.
  false            : 실제로 하지 않은 동작이 잡힌 횟수(전환 도중의 잘못된 인식).

사용법:
  python3 latency_test.py --url http://127.0.0.1:8765/ --start '#btn-cam' \\
      --ready "window.__game.screen === 'select'" --input "window.__input" --tracker "window.__game.tracker" \\
      [--cost 45] [--secs 24] [--tr 40] [--name base]

앱에 필요한 것(시험용 훅):
  --input   : onOnset(lane, gesture, tSeconds) 콜백을 가진 객체(이 스킬의 LaneInput). 화면이 플레이 중이 아닐 때 t는 performance.now()/1000.
  --tracker : HandTracker 객체(fps, detectMs, useWorker를 읽는다)
  MediaPipe 번들 주소가 '**/tasks-vision@*/vision_bundle.mjs' 패턴이어야 가짜로 바꿔 끼울 수 있다.
필요: pip install playwright && playwright install chromium
"""
import argparse
import os
import statistics as st

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))

FAKE_CAMERA = """
(() => {
  const EXT = { R: [0, 0, 0, 0], S: [1, 1, 0, 0], P: [1, 1, 1, 1] };
  const SEQ = ['R', 'S', 'P', 'R', 'P', 'S', 'R', 'S', 'P', 'S', 'R', 'P'];
  const STEP = 650, TR = window.__TR || 40;
  window.__truth = []; let t0 = 0;
  const at = (now) => {
    if (!t0) return EXT.R;
    const k = Math.floor((now - t0) / STEP);
    const cur = SEQ[(k + 1) % SEQ.length], prev = SEQ[k % SEQ.length], mid = t0 + k * STEP + STEP / 2;
    const s = Math.max(0, Math.min(1, (now - (mid - TR / 2)) / TR));
    return EXT[prev].map((a, i) => a + (EXT[cur][i] - a) * s);
  };
  window.__startTruth = () => { t0 = performance.now(); window.__truth = [];
    for (let k = 0; k < 400; k++) window.__truth.push({ g: SEQ[(k + 1) % SEQ.length], t: t0 + k * STEP + STEP / 2 }); };
  let stream = null;
  navigator.mediaDevices.getUserMedia = async () => {
    if (stream) return stream;
    const c = document.createElement('canvas'); c.width = 480; c.height = 640;
    const g = c.getContext('2d');
    const paint = () => {
      g.fillStyle = '#7a8a99'; g.fillRect(0, 0, c.width, c.height);
      at(performance.now()).forEach((v, i) => { g.fillStyle = `rgb(${Math.round(v * 255)},0,0)`; g.fillRect(i * 4, 0, 4, 8); });
      g.fillStyle = '#00ff00'; g.fillRect(16, 0, 8, 8);   // 손 있음
      g.fillStyle = '#ff00ff'; g.fillRect(40, 0, 8, 8);   // 가짜 카메라 표시
      const ts = Math.round(performance.now()) & 0xffffff; // 칠한 시각(촬영 시각 추정 오차 측정용)
      for (let i = 0; i < 4; i++) { const v = ((ts >> (6 * i)) & 63) * 4 + 2; g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(24 + i * 4, 0, 4, 8); }
    };
    setInterval(paint, 8); paint();
    stream = c.captureStream(30); return stream;
  };
})();
"""


def fmt(xs):
    return f"mean {st.mean(xs):6.1f}  sd {st.pstdev(xs):5.1f}  min {min(xs):6.1f}  max {max(xs):6.1f}" if xs else '-'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--url', required=True)
    ap.add_argument('--start', required=True, help='카메라를 켜는 버튼의 CSS 선택자')
    ap.add_argument('--ready', required=True, help='카메라가 준비됐는지 판단하는 JS 식')
    ap.add_argument('--input', required=True, help='onOnset 콜백을 가진 입력 객체의 JS 식')
    ap.add_argument('--tracker', required=True, help='HandTracker 객체의 JS 식')
    ap.add_argument('--cost', default='45', help='가짜 인식 한 번에 쓰는 시간(ms). 느린 폰 흉내')
    ap.add_argument('--secs', type=float, default=24)
    ap.add_argument('--tr', type=int, default=40, help='손가락이 바뀌는 데 걸리는 시간(ms)')
    ap.add_argument('--name', default='run')
    a = ap.parse_args()

    mock = open(os.path.join(HERE, 'mock-hand-landmarker.mjs'), encoding='utf-8').read().replace('__COST__', a.cost)
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True).new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        pg.add_init_script('window.__TR = %d;' % a.tr + FAKE_CAMERA)
        pg.route('**/tasks-vision@*/vision_bundle.mjs', lambda r: r.fulfill(status=200, body=mock, headers={'content-type': 'text/javascript', 'access-control-allow-origin': '*'}))
        pg.goto(a.url); pg.wait_for_timeout(800)
        pg.click(a.start)
        pg.wait_for_function('() => ' + a.ready, timeout=30000)
        pg.evaluate("""() => { window.__on = [];
          const inp = %s; inp.onOnset = (lane, g, t) => window.__on.push({ g, t: t * 1000, wall: performance.now() });
          window.__startTruth(); }""" % a.input)
        pg.wait_for_timeout(int(a.secs * 1000))
        r = pg.evaluate("() => { const T = %s; return { on: window.__on, truth: window.__truth, fps: T.fps, det: T.detectMs, worker: T.useWorker }; }" % a.tracker)
        b.close()

    on = r['on']
    end = on[-1]['wall'] - 300 if on else 0
    truth = [x for x in r['truth'] if x['t'] < end]
    err, dly, missed, used = [], [], 0, set()
    for tr in truth[1:]:
        cand = [i for i, o in enumerate(on) if i not in used and o['g'] == tr['g'] and tr['t'] - 250 < o['t'] < tr['t'] + 400]
        if not cand:
            missed += 1; continue
        i = cand[0]; used.add(i); err.append(on[i]['t'] - tr['t']); dly.append(on[i]['wall'] - tr['t'])
    print(f"{a.name}: cost {a.cost}ms  det {r['det'] or 0:.0f}ms  fps {r['fps'] or 0:.1f}  worker {r['worker']}  "
          f"changes {max(0, len(truth) - 1)}  matched {len(err)}  missed {missed}  false {len(on) - len(used)}")
    print(f"  onset error (ms)    {fmt(err)}")
    print(f"  feedback delay (ms) {fmt(dly)}")
    if errs:
        print('  page errors:', errs[:3])


if __name__ == '__main__':
    main()
