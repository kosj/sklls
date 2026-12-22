"""전투 장면을 한 칸씩 직접 돌리며(실시간이 아니라 전투 시계를 손으로 넘김) 수치와 화면을 함께 검사합니다.

  python3 battle_qa.py --game <게임 폴더> --out <폴더> [--only spar,final] [--size 960x540] [--every 0.4] [--no-shots]

게임은 battle.js(window.VNBattle, __bManual, tick())와 web-visual-novel 시작 키트 엔진을 쓴다고 가정합니다.
만드는 것: <out>/<전투>_NN.jpg (시간 순서 대조표, 타격 순간은 빨간 테두리), <out>/report.json
수치 기준(넘으면 종료 코드 1): 목·머리 꺾임 75도 초과, 발이 바닥에서 0.17 넘게 뜨거나 0.08 넘게 꺼짐(쓰러진 동작 제외),
두 인물이 0.22보다 가깝게 겹침, 한 칸에 0.6 넘게 순간 이동, 맞음·막힘인데 칼날이 상대 몸에서 0.45 넘게 떨어짐,
검기(slash)를 그리려고 동작을 돌려 본 뒤 자세가 제자리로 안 돌아옴, 페이지 오류.
"""
import argparse, json, os, subprocess, sys, time, io, math
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument('--game', required=True); ap.add_argument('--out', required=True); ap.add_argument('--only', default=''); ap.add_argument('--size', default='960x540')
ap.add_argument('--every', type=float, default=0.4); ap.add_argument('--no-shots', action='store_true'); ap.add_argument('--port', type=int, default=8778); ap.add_argument('--max', type=float, default=150)
ap.add_argument('--hit-sheet', action='store_true', help='타격마다 [닿는 순간, 2칸 뒤, 4칸 뒤]를 크게 찍어 <전투>_hits.jpg 로 (검·검기 방향 보기)')
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
S = json.loads(open(os.path.join(a.game, 'build', 'S.gen.js'), encoding='utf-8').read().split('=', 1)[1].rsplit(';', 1)[0])
acts = [(i, n.get('a')) for i, n in enumerate(S) if isinstance(n, dict) and n.get('act') == 'battle']
if a.only: acts = [x for x in acts if x[1] in a.only.split(',')]
W, H = (int(v) for v in a.size.split('x'))
TH = 216 if W >= H else 330; TW = round(W * TH / H); COLS = max(1, 1920 // TW); PER = COLS * (8 if W >= H else 4)
JS_INIT = r'''() => { const b = VNBattle.current; window.__qa = { n: 0, f: b.fighters.map(() => ({ neck: 0, head: 0, tilt: 0, footMax: -9, footMin: 9, jump: 0, lx: null })), minGap: 9, off: [0, 0], hits: [], slash: [], fx: [], ev: 0, bad: [], still: 0, stillMax: 0, stillSum: 0, t: 0 }; return b.fighters.map(f => f.id); }'''
JS_STEP = r'''async ([n, dt, draw]) => {
  const b = VNBattle.current, Q = window.__qa; if (!b || b.dead || b.done) return { end: true };
  const THREE_ang = q => 2 * Math.acos(Math.min(1, Math.abs(q.w))) * 57.3, v = { x: 0, y: 0, z: 0 };
  const wp = o => { const e = o.matrixWorld.elements; return [e[12], e[13], e[14]]; };
  const segPt = (p, a, c) => { const ab = [c[0]-a[0], c[1]-a[1], c[2]-a[2]], t = Math.max(0, Math.min(1, ((p[0]-a[0])*ab[0] + (p[1]-a[1])*ab[1] + (p[2]-a[2])*ab[2]) / (ab[0]**2 + ab[1]**2 + ab[2]**2 || 1))); return Math.hypot(p[0]-a[0]-ab[0]*t, p[1]-a[1]-ab[1]*t, p[2]-a[2]-ab[2]*t); };
  let hit = null;
  for (let k = 0; k < n; k++) {
    b.tick(dt, draw && k === n - 1); await new Promise(r => setTimeout(r, 0)); if (b.dead || b.done) break; Q.n++;
    b.fighters.forEach((f, i) => {
      const q = Q.f[i], bn = f.bone; q.neck = Math.max(q.neck, THREE_ang(bn.Neck.quaternion)); q.head = Math.max(q.head, THREE_ang(bn.Head.quaternion));
      const hu = bn.Head.matrixWorld.elements, up = hu[5] / Math.hypot(hu[4], hu[5], hu[6]); const down = f.down || ['fall', 'stagger', 'leap', 'broad', 'whirl', 'hop', 'roll'].includes(f.curName) || (f.it && f.it.T > 0);   // 도약·구르기는 뜨는 게 맞고, 전환 중에는 발이 잠깐 섞인다
      if (!down) { q.tilt = Math.max(q.tilt, Math.acos(Math.max(-1, Math.min(1, up))) * 57.3);
        const fy = Math.min(wp(bn.LeftFoot)[1], wp(bn.RightFoot)[1], wp(bn.LeftToeBase)[1], wp(bn.RightToeBase)[1]) / f.conf.scale; q.footMax = Math.max(q.footMax, fy); q.footMin = Math.min(q.footMin, fy); }
      const x = f.x + f.kx; if (f.warped) { f.warped = false; q.lx = null; } if (q.lx !== null) q.jump = Math.max(q.jump, Math.abs(x - q.lx)); q.lx = x;
      const c = b.cam, p = new c.position.constructor(x, 0.6 * f.conf.scale, f.z).project(c); if (Math.abs(p.x) > 1.02 || Math.abs(p.y) > 1.02) Q.off[i]++;
    });
    // 멈춘 시간: 두 인물 모두 서 있기만 하고(공격·맞음·숨 고리·이름 소개 없음) 화면에 움직임이 없는 구간
    { const idle = b.fighters.every(f => f.down || (!f.busy && [f.idleName, 'stand', 'focus', 'idle', 'idleB', 'idleC'].includes(f.curName))) && !b.qte.classList.contains('on') && !b.vs.classList.contains('on');
      Q.t += dt; if (idle) Q.still += dt; else { Q.stillMax = Math.max(Q.stillMax, Q.still); if (Q.still > 0.5) Q.stillSum += Q.still; Q.still = 0; } }   // 끝맺는 장면(마지막 자막)은 세지 않는다
    if (b.fighters.length > 1) { const A = b.fighters[0], B = b.fighters[1]; if (!A.down && !B.down) Q.minGap = Math.min(Q.minGap, Math.abs(A.x + A.kx - B.x - B.kx) + Math.abs(A.z - B.z)); }
    while (Q.ev < b.events.length) { const e = b.events[Q.ev++]; if (e[1] === 'slash') { Q.slash.push(e[2]); continue; } if (e[1] === 'fx') { Q.fx.push([+e[0].toFixed(2), e[2], e[3]]); continue; } if (e[1] === 'attack' && !b.fighters[e[3]].conf.sword && !Q.bad.includes(b.fighters[e[3]].id)) Q.bad.push(b.fighters[e[3]].id); if (['hit', 'block', 'dodge', 'stop', 'air'].includes(e[1])) { hit = e;
      const at = b.fighters[e[3]], df = b.fighters[1 - e[3]]; let d = null;
      if (df && at.conf.sword && (e[1] === 'hit' || e[1] === 'block' || e[1] === 'stop')) { const x = df.x + df.kx, lo = [x, 0.35 * df.conf.scale, df.z], hi = [x, 1.0 * df.conf.scale, df.z]; let m = 9; for (let s = 0; s <= 8; s++) { const p = [at.base.x + (at.tip.x - at.base.x) * s / 8, at.base.y + (at.tip.y - at.base.y) * s / 8, at.base.z + (at.tip.z - at.base.z) * s / 8]; m = Math.min(m, segPt(p, lo, hi)); } d = +m.toFixed(2); }
      Q.hits.push({ t: +e[0].toFixed(2), res: e[1], clip: e[2], by: at.id, blade: d, gap: df ? +Math.abs(at.x + at.kx - df.x - df.kx).toFixed(2) : null }); } }
  }
  return { end: b.dead || b.done, rt: b.rt, hit, cap: b.cap.classList.contains('on') ? b.cap.textContent : '' };
}'''
rep, ok = {}, True
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(a.port), '-d', a.game], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.7)
try:
    with sync_playwright() as p:
        br = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = br.new_page(viewport={'width': W, 'height': H}); errs = []
        pg.on('pageerror', lambda e: errs.append('오류 ' + str(e)[:200])); pg.on('console', lambda m: errs.append(m.text[:200]) if m.type == 'error' else None)
        pg.add_init_script('window.__fullBattle=true; window.__bManual=true;')
        pg.goto('http://localhost:%d/index.html' % a.port); pg.wait_for_timeout(600)
        for i, name in acts:
            pg.evaluate("i => { location.hash = '#title'; st = fresh(); st.i = i; store(SAVE, st); }", i); pg.wait_for_timeout(300); pg.evaluate("location.hash = '#play'")
            try: pg.wait_for_function("window.VNBattle && VNBattle.current && VNBattle.current.fighters && !document.querySelector('.b3 .load') ", timeout=40000)
            except Exception:
                print('불러오지 못함', name, pg.evaluate("({hash: location.hash, actOn: typeof actOn !== 'undefined' && actOn, cur: !!(window.VNBattle && VNBattle.current), n: window.VNBattle && VNBattle.current ? VNBattle.current.fighters.length : -1, load: !!document.querySelector('.b3 .load'), hidden: document.getElementById('battle').hidden, i: st.i})"), errs[:5], file=sys.stderr); raise
            pg.wait_for_function("VNBattle.current.fighters.length >= (VNBattle.current.ctx.cfg.b ? 2 : 1)", timeout=60000); pg.wait_for_timeout(300)
            ids = pg.evaluate(JS_INIT); frames = []; hits = []; dt = 1 / 30; n = max(1, round(a.every / dt)); t0 = time.time(); rt = 0
            while rt < a.max:
                # 타격 순간을 놓치지 않게 한 칸씩 가다가, 정해 둔 간격이나 타격에서 화면을 찍는다
                left = n; r = None
                while left > 0:
                    r = pg.evaluate(JS_STEP, [1, dt, left == 1]); left -= 1
                    if r.get('end') or r.get('hit'): break
                if r.get('end'): break
                rt = r['rt']
                if a.hit_sheet and r.get('hit') and r['hit'][1] != 'dodge':
                    pg.evaluate("VNBattle.current.tick(0, true)"); row = [Image.open(io.BytesIO(pg.screenshot(type='jpeg', quality=82)))]
                    for _ in range(2):
                        for _ in range(2): pg.evaluate(JS_STEP, [1, dt, False])
                        pg.evaluate("VNBattle.current.tick(0, true)"); row.append(Image.open(io.BytesIO(pg.screenshot(type='jpeg', quality=82))))
                    hits.append(('%.1f %s %s' % (rt, r['hit'][1], r['hit'][2]), row))
                if not a.no_shots:
                    if r.get('hit') and left > 0: pg.evaluate(JS_STEP, [0, dt, False]); pg.evaluate("VNBattle.current.tick(0, true)")
                    im = Image.open(io.BytesIO(pg.screenshot(type='jpeg', quality=70))).resize((TW, TH))
                    frames.append((rt, r.get('hit'), im))
            for _ in range(40):      # 끝 전환(먹 번짐)이 걷히고 다음 대사로 넘어갈 때까지
                if not pg.evaluate('actOn'): break
                pg.wait_for_timeout(250)
            q = pg.evaluate('window.__qa'); q['ids'] = ids; q['moved_on'] = pg.evaluate('st.i') > i; q['seconds'] = round(rt, 1); q['errors'] = errs[:4]; errs.clear(); q['wall'] = round(time.time() - t0)
            bad = []
            for j, f in enumerate(q['f']):
                if f['neck'] > 75 or f['head'] > 75: bad.append('%s 목·머리 꺾임 %.0f/%.0f도' % (ids[j], f['neck'], f['head']))
                if f['footMax'] > 0.17: bad.append('%s 발이 뜸 %.2f' % (ids[j], f['footMax']))
                if f['footMin'] < -0.08: bad.append('%s 발이 꺼짐 %.2f' % (ids[j], f['footMin']))
                if f['jump'] > 0.6: bad.append('%s 순간 이동 %.2f' % (ids[j], f['jump']))
            if q['minGap'] < 0.22: bad.append('두 인물 겹침 %.2f' % q['minGap'])
            sl = [x for x in q['slash'] if x is not None]
            if sl and max(sl) > 0.02: bad.append('검기를 잰 뒤 자세가 %.2f 어긋남' % max(sl))
            for h in q['hits']:
                if h['blade'] is not None and h['blade'] > 0.45: bad.append('%.1f초 %s %s: 칼날이 %.2f 떨어짐' % (h['t'], h['by'], h['res'], h['blade']))
            for t_, d_, kind in q['fx']:
                if d_ is not None and d_ > 0.2: bad.append('%.1f초 %s 이펙트가 칼날에서 %.2f 떨어짐' % (t_, kind, d_))
            for fid in q['bad']: bad.append('%s 가 검 없이 검 동작을 함(CHAR 의 sword)' % fid)
            if q['stillMax'] > 1.6: bad.append('가만히 서 있는 구간 %.1f초' % q['stillMax'])
            if q['errors']: bad.append('페이지 오류')
            if rt >= a.max: bad.append('끝나지 않음')
            if not q['moved_on']: bad.append('전투 뒤 다음 대사로 넘어가지 않음')
            q['bad'] = bad; ok = ok and not bad; rep[name] = q
            for s0 in range(0, len(frames), PER):
                part = frames[s0:s0 + PER]; sheet = Image.new('RGB', (COLS * TW, math.ceil(len(part) / COLS) * TH), 'black'); dr = ImageDraw.Draw(sheet)
                for k, (t, hit, im) in enumerate(part):
                    x, y = (k % COLS) * TW, (k // COLS) * TH; sheet.paste(im, (x, y)); dr.text((x + 6, y + 4), '%.1f%s' % (t, ' ' + hit[1] + ' ' + hit[2] if hit else ''), fill=(255, 255, 0))
                    if hit: dr.rectangle([x, y, x + TW - 1, y + TH - 1], outline=(255, 60, 40), width=3)
                sheet.save(os.path.join(a.out, '%s_%02d.jpg' % (name, s0 // PER)), quality=78)
            if hits:
                hw, hh = (640, 360) if W >= H else (300, 650); sheet = Image.new('RGB', (3 * hw, len(hits) * hh), 'black'); dr = ImageDraw.Draw(sheet)
                for k, (lb, row) in enumerate(hits):
                    for j, im in enumerate(row): sheet.paste(im.resize((hw, hh)), (j * hw, k * hh)); dr.text((j * hw + 6, k * hh + 4), lb + ['', ' +2', ' +4'][j], fill=(255, 255, 0))
                sheet.save(os.path.join(a.out, '%s_hits.jpg' % name), quality=80)
            print(name, q['seconds'], 's', 'wall', q['wall'], 'bad', bad, file=sys.stderr)
        br.close()
finally:
    srv.terminate()
json.dump(rep, open(os.path.join(a.out, 'report.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps({'ok': ok, 'battles': {k: {'seconds': v['seconds'], 'bad': v['bad'], 'neck': [round(f['neck']) for f in v['f']], 'head': [round(f['head']) for f in v['f']], 'tilt': [round(f['tilt']) for f in v['f']], 'foot': [[round(f['footMin'], 2), round(f['footMax'], 2)] for f in v['f']], 'minGap': round(v['minGap'], 2), 'slash': [len(v['slash']), max(v['slash'] or [0])], 'off': v['off'], 'ticks': v['n'], 'still': [round(v['stillMax'], 2), round(v['stillSum'], 1)], 'fx': len(v['fx']), 'hits': v['hits']} for k, v in rep.items()}}, ensure_ascii=False))
sys.exit(0 if ok else 1)
