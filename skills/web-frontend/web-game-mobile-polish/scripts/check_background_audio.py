"""페이지가 숨겨질 때 소리와 자동 진행이 멈추고, 돌아오면 이어지는지 헤드리스 브라우저로 확인합니다.

  pip install playwright && playwright install chromium
  python3 check_background_audio.py 주소 [--click 선택자 ...] [--progress JS식] [--via pagehide]

예:
  python3 check_background_audio.py file:///.../assets/audio-demo.html --click '#start' --progress 'demo.step'
  python3 check_background_audio.py file:///.../index.html --click '#mNew' --click '#chcard' --eval "document.getElementById('auto').click()" --progress 'st.i'

하는 일
  1. 자동 재생 제한을 끈 Chromium으로 연 뒤 --click 을 차례로 누르고 기다립니다.
  2. document.hidden / visibilityState 를 '숨김'으로 덮어쓰고 visibilitychange(또는 pagehide)를 보냅니다.
  3. 숨긴 동안: 재생된 적 있는 모든 <audio>·<video>가 멈췄는지, 모든 AudioContext가 running이 아닌지,
     play()가 새로 불리지 않았는지, --progress 값(자동 넘김 단계 등)이 그대로인지 봅니다.
  4. 다시 보이게 한 뒤: 숨기 전에 재생 중이던 트랙이 다시 재생되고, 돌던 AudioContext가 running인지 봅니다.
결과를 JSON으로 출력하고, 하나라도 어긋나면 종료 코드 1을 돌려줍니다.
"""
import argparse
import json
import sys
from playwright.sync_api import sync_playwright

INIT = r"""
(() => {
  window.__media = new Set(); window.__ctxs = []; window.__playsHidden = 0;
  const play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () {
    window.__media.add(this);
    if (document.hidden) window.__playsHidden++;
    return play.apply(this, arguments);
  };
  for (const name of ['AudioContext', 'webkitAudioContext']) {
    const C = window[name];
    if (!C) continue;
    window[name] = class extends C { constructor(...a) { super(...a); window.__ctxs.push(this); } };
  }
})();
"""
STATE = """() => ({
  media: [...window.__media].map((m, i) => ({i, src: (m.currentSrc || m.src || '').slice(-40), paused: m.paused})),
  ctxs: window.__ctxs.map(c => c.state),
  playsHidden: window.__playsHidden,
})"""
HIDE = """via => {
  Object.defineProperty(document, 'hidden', {configurable: true, get: () => true});
  Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => 'hidden'});
  if (via === 'pagehide') window.dispatchEvent(new PageTransitionEvent('pagehide', {persisted: true}));
  else document.dispatchEvent(new Event('visibilitychange'));
}"""
SHOW = """via => {
  Object.defineProperty(document, 'hidden', {configurable: true, get: () => false});
  Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => 'visible'});
  if (via === 'pagehide') window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted: true}));
  else document.dispatchEvent(new Event('visibilitychange'));
}"""

ap = argparse.ArgumentParser()
ap.add_argument('url')
ap.add_argument('--click', action='append', default=[], help='차례로 누를 선택자 (여러 번 줄 수 있음)')
ap.add_argument('--eval', action='append', default=[], help='누른 뒤 실행할 JS (예: 자동 넘김 켜기)')
ap.add_argument('--wait', type=int, default=1500, help='누른 뒤 소리가 시작될 때까지 기다릴 ms')
ap.add_argument('--hidden-ms', type=int, default=2000, help='숨겨 둘 시간 ms')
ap.add_argument('--progress', help='숨긴 동안 바뀌면 안 되는 값을 돌려주는 JS 식 (예: st.i, demo.step)')
ap.add_argument('--via', choices=['visibilitychange', 'pagehide'], default='visibilitychange')
ap.add_argument('--width', type=int, default=390)
ap.add_argument('--height', type=int, default=844)
a = ap.parse_args()

problems = []
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    pg = b.new_page(viewport={'width': a.width, 'height': a.height})
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.add_init_script(INIT)
    pg.goto(a.url)
    pg.wait_for_timeout(500)
    for sel in a.click:
        try:
            pg.click(sel, timeout=5000)
        except Exception as e:
            sys.exit(f'{sel} 를 누르지 못했습니다: {str(e).splitlines()[0]}')
        pg.wait_for_timeout(300)
    for js in a.eval:
        pg.evaluate(js)
    pg.wait_for_timeout(a.wait)
    before = pg.evaluate(STATE)
    playing = [m['i'] for m in before['media'] if not m['paused']]
    running = [i for i, s in enumerate(before['ctxs']) if s == 'running']
    if not playing and not running:
        problems.append('숨기기 전에 재생 중인 소리가 없습니다. --click 으로 소리를 켜는 버튼을 누르게 하세요')

    prog0 = pg.evaluate(a.progress) if a.progress else None
    pg.evaluate(HIDE, a.via)
    pg.wait_for_timeout(a.hidden_ms)
    hidden = pg.evaluate(STATE)
    prog1 = pg.evaluate(a.progress) if a.progress else None
    for m in hidden['media']:
        if not m['paused']:
            problems.append(f"숨긴 동안 재생 중: media[{m['i']}] {m['src']}")
    for i, s in enumerate(hidden['ctxs']):
        if s == 'running':
            problems.append(f'숨긴 동안 AudioContext[{i}]가 running')
    if hidden['playsHidden']:
        problems.append(f"숨긴 동안 play()가 {hidden['playsHidden']}번 불림 (타이머·효과음이 away 검사를 안 함)")
    if a.progress and prog0 != prog1:
        problems.append(f'숨긴 동안 {a.progress} 값이 {prog0} → {prog1}로 바뀜 (자동 진행이 멈추지 않음)')

    pg.evaluate(SHOW, a.via)
    pg.wait_for_timeout(800)
    after = pg.evaluate(STATE)
    for i in playing:
        if after['media'][i]['paused']:
            problems.append(f"돌아온 뒤 다시 재생되지 않음: media[{i}] {after['media'][i]['src']}")
    for i in running:
        if after['ctxs'][i] != 'running':
            problems.append(f"돌아온 뒤 AudioContext[{i}]가 {after['ctxs'][i]}")
    if errors:
        problems.append('페이지 오류: ' + ' | '.join(errors[:3]))
    b.close()

print(json.dumps({'before': before, 'hidden': hidden, 'after': after,
                  'progress': [prog0, prog1] if a.progress else None,
                  'ok': not problems, 'problems': problems}, ensure_ascii=False, indent=1))
sys.exit(1 if problems else 0)
