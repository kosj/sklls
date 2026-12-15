"""검을 쥔 채로 모션을 돌려 '칼끝이 실제로 앞으로 나가는 순간'을 찾고, 그 순간의 칼끝·손 위치를 clip_table.json 에 적습니다.

  python3 hit_points.py --dir <작업 폴더> --model mj --table clip_table.json            # hit 마다 pos 를 재서 적는다
  python3 hit_points.py --dir <작업 폴더> --model mj --table clip_table.json --scan      # 클립마다 앞으로 치는 순간(후보)을 찾아 보여 주기만 한다

모션 이름이 '베기'여도 원본은 맨손 동작일 수 있습니다. 눈으로 고른 hit 는 검을 쥐면 어긋나므로, 칼끝 궤적으로 다시 잡습니다.
작업 폴더에는 debug.html, debug.bundle.js(assets/runtime/debug.js 를 esbuild 로 묶은 것), out/<모델>.json·.webp, out/clips.json(pack_clips.py 결과)이 있어야 합니다.
pos 한 줄: [칼끝 x(앞), y(높이), z(옆), 손 x, y, z, 골반 x, z] — 인물이 +X 를 볼 때의 값. battle.js 가 여기서 설 거리와 몸을 틀 각도를 구합니다.
--scan 에서 원본 전체를 훑으려면 clip_table.json 에 t0·t1 없는 항목을 잠시 넣고 pack_clips.py 를 돌립니다. hit 가 있는 클립인데 후보가 하나도 없으면 실패(종료 코드 1).
"""
import argparse, json, os, subprocess, sys, time
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--dir', default='.'); ap.add_argument('--model', required=True); ap.add_argument('--table', required=True); ap.add_argument('--scan', action='store_true')
ap.add_argument('--sword', type=float, default=0.44); ap.add_argument('--port', type=int, default=8771)
a = ap.parse_args(); T = json.load(open(a.table, encoding='utf-8')); bad = []
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(a.port), '-d', a.dir], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = b.new_page(); pg.goto('http://localhost:%d/debug.html' % a.port); pg.wait_for_function('!!window.load')
        have = pg.evaluate('([m,o]) => window.load(m,o)', [a.model, {'sword': {'len': a.sword}}])
        for n, c in T.items():
            if n not in have: continue
            if a.scan:
                tr = pg.evaluate('n => window.tipTrace(n)', n); ev = []
                for i in range(6, len(tr) - 3):
                    spd = max(((tr[k][1] - tr[k-1][1]) ** 2 + (tr[k][2] - tr[k-1][2]) ** 2 + (tr[k][3] - tr[k-1][3]) ** 2) ** 0.5 * 60 for k in range(i - 9, i + 1) if k > 0)
                    if tr[i][1] > 0.42 and tr[i][1] >= max(r[1] for r in tr[i-3:i+4]) and spd > 9:
                        if ev and tr[i][0] - ev[-1][0] < 0.25: ev[-1] = max(ev[-1], tr[i], key=lambda r: r[1])
                        else: ev.append(tr[i])
                print(n, '지금 hit', c.get('hit'), '| 칼끝이 앞으로 나가는 순간:', ', '.join('%.2f초(앞 %.2f, 높이 %.2f, 옆 %.2f)' % (r[0], r[1], r[2], r[3]) for r in ev) or '없음')
                if c.get('hit') and c.get('loop', 0) == 0 and not ev and n not in ('guard', 'dodge', 'hit', 'heavy', 'fall'): bad.append(n)
            elif c.get('hit'):
                c['pos'] = pg.evaluate('([n,t]) => window.hitInfo(n,t)', [n, c['hit']]); print(n, c['pos'])
        b.close()
finally:
    srv.terminate()
if bad: sys.exit('앞으로 치는 순간이 없는 공격 클립: ' + ', '.join(bad))
if not a.scan: json.dump(T, open(a.table, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
