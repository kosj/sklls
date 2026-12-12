"""backdrop-filter(유리 흐림)를 쓴 요소가 애니메이션 도중 흐림을 잃는지(깜박임) 확인합니다.

  pip install playwright opencv-python-headless numpy && playwright install chromium
  python3 check_blur_flicker.py 주소 --target 선택자 --trigger 'JS' [--at 300,450,550]

예:
  python3 check_blur_flicker.py 'file:///.../assets/blur-demo.html?mode=bad'  --target '#glass' --trigger 'pop()'
  python3 check_blur_flicker.py 'file:///.../assets/blur-demo.html?mode=good' --target '#glass' --trigger 'pop()'

원리
  브라우저는 backdrop-filter 요소의 조상이 opacity·filter·mask·clip-path 효과를 받는 동안 그 조상을
  '배경의 뿌리'로 삼습니다. 그동안 흐림 요소는 뒤 장면을 볼 수 없어 흐림이 꺼진 것처럼 보입니다.
  이 도구는 요소 안쪽 영역의 선명도(라플라시안 분산)를 세 번 잽니다.
    - 끝난 상태(흐림 켜짐) = 0
    - 같은 상태에서 backdrop-filter 를 잠깐 끈 상태 = 1
    - --trigger 로 애니메이션을 시작하고 document.getAnimations()을 --at 시각에 멈춰 세운 상태
  세 번째 값을 0~1 사이 '새는 정도(leak)'로 바꾸고, 그 시각 요소의 실제 불투명도(자신과 조상
  opacity의 곱)와 함께 봅니다. 불투명도가 0.7 이상인데 leak 가 0.5를 넘으면 흐림이 꺼진 것입니다.
  (요소 자신이 투명한 초반에는 뒤가 비치는 게 정상이라 불투명도로 걸러 냅니다.)
결과를 JSON으로 출력하고, 깜박임이 있으면 종료 코드 1을 돌려줍니다.
"""
import argparse
import json
import sys

import cv2
import numpy as np
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('url')
ap.add_argument('--target', required=True, help='backdrop-filter 를 가진 요소의 선택자')
ap.add_argument('--trigger', required=True, help='애니메이션을 시작하는 JS')
ap.add_argument('--setup', action='append', default=[], help='측정 전에 실행할 JS (여러 번 줄 수 있음)')
ap.add_argument('--at', default='300,450,550', help='멈춰 세울 시각(ms), 쉼표로 구분')
ap.add_argument('--settle', type=int, default=1500, help='끝난 상태를 잴 때 기다릴 ms')
ap.add_argument('--inset', type=float, default=0.2, help='테두리를 피하려고 안쪽으로 줄일 비율')
ap.add_argument('--leak', type=float, default=0.5, help='이보다 많이 새면 깜박임 (0=흐림 그대로, 1=흐림 없음)')
ap.add_argument('--min-opacity', type=float, default=0.7, help='이 불투명도 이상인 시각만 판정')
ap.add_argument('--width', type=int, default=1280)
ap.add_argument('--height', type=int, default=720)
a = ap.parse_args()


def sharpness(pg):
    box = pg.eval_on_selector(a.target, 'e => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }')
    x, y, w, h = box
    dx, dy = w * a.inset, h * a.inset
    clip = {'x': x + dx, 'y': y + dy, 'width': max(4, w - 2 * dx), 'height': max(4, h - 2 * dy)}
    png = pg.screenshot(clip=clip)
    g = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE)
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': a.width, 'height': a.height})
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(a.url)
    pg.wait_for_timeout(500)
    for js in a.setup:
        pg.evaluate(js)
        pg.wait_for_timeout(300)
    pg.evaluate(a.trigger)
    pg.wait_for_timeout(a.settle)
    settled = sharpness(pg)
    pg.eval_on_selector(a.target, "e => { e.dataset.bf = e.style.backdropFilter; e.style.backdropFilter = 'none'; e.style.webkitBackdropFilter = 'none'; }")
    pg.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')
    sharp = sharpness(pg)
    pg.eval_on_selector(a.target, "e => { e.style.backdropFilter = e.dataset.bf; e.style.webkitBackdropFilter = e.dataset.bf; }")
    span = sharp - settled
    samples = []
    for t in [int(v) for v in a.at.split(',') if v.strip()]:
        pg.evaluate(a.trigger)
        n = pg.evaluate("""t => { const an = document.getAnimations(); an.forEach(x => { x.pause(); x.currentTime = t; }); return an.length; }""", t)
        pg.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')
        s = sharpness(pg)
        alpha = pg.eval_on_selector(a.target, "e => { let o = 1; for (let x = e; x && x.nodeType === 1; x = x.parentElement) o *= parseFloat(getComputedStyle(x).opacity); return o; }")
        samples.append({'at_ms': t, 'animations': n, 'opacity': round(alpha, 2), 'leak': round((s - settled) / span, 2) if span > 0 else None})
        pg.evaluate('() => document.getAnimations().forEach(x => x.finish())')
        pg.wait_for_timeout(200)
    b.close()

problems = []
if span < 50:
    problems.append('요소 뒤 배경이 단조로워 흐림을 잴 수 없습니다. 무늬가 많은 장면 위에서 재세요')
bad = [s for s in samples if s['leak'] is not None and s['opacity'] >= a.min_opacity and s['leak'] > a.leak]
problems += [f"{s['at_ms']}ms(불투명도 {s['opacity']})에 흐림의 {round(s['leak'] * 100)}%가 사라짐 → 깜박임" for s in bad]
if not any(s['opacity'] >= a.min_opacity for s in samples):
    problems.append(f'--at 시각의 불투명도가 모두 {a.min_opacity} 미만이라 판정하지 못했습니다. 더 늦은 시각을 주세요')
if samples and all(s['animations'] == 0 for s in samples):
    problems.append('--trigger 뒤에 돌아가는 애니메이션이 없습니다')
if errors:
    problems.append('페이지 오류: ' + ' | '.join(errors[:3]))
print(json.dumps({'sharpness_blurred': round(settled, 1), 'sharpness_unblurred': round(sharp, 1), 'samples': samples, 'ok': not problems, 'problems': problems},
                 ensure_ascii=False, indent=1))
sys.exit(1 if problems else 0)
