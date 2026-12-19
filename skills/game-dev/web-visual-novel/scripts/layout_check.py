#!/usr/bin/env python3
"""휴대폰 세로·가로, 데스크톱 화면 크기마다 비주얼 노벨 화면이 겹치거나 잘리지 않는지 검사한다.

'우리 아빠'는 세로 화면용 배치만 있어, 휴대폰을 가로로 돌리면(높이 340px 안팎) 제목이 위로 잘리고,
선택지가 얼굴 창·이름표를 덮고, 엔딩의 올라가는 글 자리가 0px이 되었다. 큰 화면 스크린샷만 봐서는 보이지 않는다.

사용:
  python3 layout_check.py --url file:///.../index.html \
      --init-js "localStorage.setItem('mygame-conf', JSON.stringify({lang:'ko'}))" [--shots out/]
  --sizes  검사할 화면(기본: 세로 390x844·375x667, 가로 844x390·844x340·667x375·667x320, 데스크톱 1280x720)
  --start  새 게임 단추(기본 #mNew), --card 장 카드(기본 #chcard, 없으면 건너뜀)
  --ending 엔딩 화면을 띄우는 JS(기본: ENDS 의 첫 엔딩으로 showEnding). 엔딩이 없으면 ''
검사(하나라도 걸리면 종료 코드 1, --no-fail 이면 0):
  - 가로로 넘치는 화면이 없다(문서 너비 ≤ 화면 너비)
  - 타이틀 제목(h1)과 메뉴 단추가 화면 안에 있다
  - 대사창이 화면 안에 있고, 대사가 대사창을 넘치지 않는다
  - 선택지 단추가 얼굴 창·이름표·대사창과 겹치지 않는다 (단추가 선택지 칸 안에서 스크롤돼야 보이면 경고)
  - 엔딩: 올라가는 글 칸 높이가 60px 이상이고, 엔딩 사진이 화면 안에 있으며 아래 단추와 겹치지 않는다
  - 회전: 휴대폰 세로 → 가로 → 세로로 돌린 뒤에도 화면 배율이 1이다(축소된 채 남지 않는다)
    '빛 없는 자'는 가로 크기로 잡힌 무대가 회전 순간 세로 화면을 넘쳐, 휴대폰 브라우저가 페이지를 0.5배로 줄인 채 남았다.
    고침: viewport 메타에 minimum-scale=1, 무대 요소에 max-width:100vw; max-height:100vh.
  --rotate-js  회전 검사 전에 게임을 진행시키는 JS(기본: 새 게임 단추를 누르고 advance() 40번). '' 이면 타이틀에서만 검사
  --sizes ''   크기별 검사를 건너뛰고 회전 검사만 한다
엔진 약속: 시작 키트·'우리 아빠' 엔진의 #box #face #who #text #choices #title h1 .menu .rollwin .polaroid .endbtns, advance()
요구: pip install playwright && playwright install chromium
"""
import argparse, json, os, sys
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--url', required=True); ap.add_argument('--init-js', default='')
ap.add_argument('--sizes', default='390x844,375x667,844x390,844x340,667x375,667x320,1280x720')
ap.add_argument('--start', default='#mNew'); ap.add_argument('--card', default='#chcard')
ap.add_argument('--ending', default="typeof ENDS==='object' && showEnding(Object.keys(ENDS)[0])")
ap.add_argument('--rotate-js', default=None); ap.add_argument('--no-rotate', action='store_true')
ap.add_argument('--max-steps', type=int, default=1500); ap.add_argument('--shots'); ap.add_argument('--no-fail', action='store_true')
a = ap.parse_args()
if a.shots: os.makedirs(a.shots, exist_ok=True)

RECT = """(sel)=>{const e=document.querySelector(sel); if(!e) return null; const s=getComputedStyle(e);
  if(e.hidden||s.display==='none'||s.visibility==='hidden'||+s.opacity===0) return null;
  const r=e.getBoundingClientRect(); if(!r.width||!r.height) return null; return [r.left,r.top,r.right,r.bottom]}"""
JS = "(()=>{const R=" + RECT + """;
 const bs=[...document.querySelectorAll('#choices button:not(.gone)')].map(b=>{const r=b.getBoundingClientRect(); return [r.left,r.top,r.right,r.bottom]});
 const c=document.getElementById('choices'), t=document.getElementById('text');
 return {vw:innerWidth, vh:innerHeight, docW:document.documentElement.scrollWidth, box:R('#box'), face:R('#face'), who:R('#who'),
   text:R('#text'), textOver:t? t.scrollHeight-t.clientHeight:0, buttons:bs, chWin:c&&!c.hidden? R('#choices'):null}})()"""

def hit(p, q, pad=2):
    return p and q and p[0] < q[2] - pad and q[0] < p[2] - pad and p[1] < q[3] - pad and q[1] < p[3] - pad

def inside(r, vw, vh, pad=1):
    return r is None or (r[0] >= -pad and r[1] >= -pad and r[2] <= vw + pad and r[3] <= vh + pad)

fails, warns, report = [], [], []
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for size in [x for x in a.sizes.split(',') if x]:
        w, h = (int(v) for v in size.split('x')); tag = size
        ctx = br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1, is_mobile=w < 1000, has_touch=w < 1000)
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
        pg.goto(a.url)
        if a.init_js: pg.evaluate(a.init_js); pg.reload()
        pg.wait_for_timeout(2600)
        t = pg.evaluate("(()=>{const R=" + RECT + ";return {vw:innerWidth,vh:innerHeight,docW:document.documentElement.scrollWidth,h1:R('#title h1')||R('h1'),"
                        "menu:[...document.querySelectorAll('#title .menu button,#title .menu a')].filter(b=>b.offsetParent).map(b=>{const r=b.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]})}})()")
        if a.shots: pg.screenshot(path=os.path.join(a.shots, f'{tag}_title.png'))
        if t['docW'] > t['vw'] + 1: fails.append(f'{tag} 타이틀: 가로로 넘침 ({t["docW"]}px)')
        if not inside(t['h1'], w, h): fails.append(f'{tag} 타이틀: 제목이 화면 밖으로 잘림 {[round(v) for v in t["h1"]]}')
        if any(not inside(m, w, h) for m in t['menu']): fails.append(f'{tag} 타이틀: 메뉴 단추가 화면 밖')
        pg.locator(a.start).first.click(); pg.wait_for_timeout(700)
        if a.card and pg.locator(a.card).count():
            try: pg.locator(a.card).first.click(timeout=1500)
            except Exception: pass
        pg.wait_for_timeout(300)
        line = choice = None
        for i in range(a.max_steps):
            if pg.query_selector_all('#choices button:not(.gone)') and pg.is_visible('#choices'):
                pg.wait_for_timeout(1300); choice = pg.evaluate(JS); break
            if line is None:   # 얼굴 창이 있는 대사, 얼굴 창 없이 스탠딩을 쓰는 작품은 이름표가 보이는 대사
                m = pg.evaluate(JS)
                if (m['face'] or m['who']) and m['text'] and m['text'][3] - m['text'][1] > 40:
                    pg.wait_for_timeout(1500); line = pg.evaluate(JS)
                    if a.shots: pg.screenshot(path=os.path.join(a.shots, f'{tag}_line.png'))
            pg.evaluate('advance()'); pg.wait_for_timeout(20)
        for name, m in (('대사', line), ('선택지', choice)):
            if not m: warns.append(f'{tag} {name} 화면을 찾지 못함'); continue
            if m['docW'] > m['vw'] + 1: fails.append(f'{tag} {name}: 가로로 넘침')
            if not inside(m['box'], w, h): fails.append(f'{tag} {name}: 대사창이 화면 밖 {[round(v) for v in m["box"]]}')
            if m['textOver'] > 2: fails.append(f'{tag} {name}: 대사가 대사창을 {m["textOver"]}px 넘침')
        if choice:
            if a.shots: pg.screenshot(path=os.path.join(a.shots, f'{tag}_choice.png'))
            for k, b in enumerate(choice['buttons']):
                for part, label in (('face', '얼굴 창과'), ('who', '이름표와'), ('box', '대사창과')):
                    if hit(b, choice[part]): fails.append(f'{tag} 선택지 {k + 1}번이 {label} 겹침')
                win = choice['chWin']
                if win and (b[3] > win[3] + 1 or b[1] < win[1] - 1): warns.append(f'{tag} 선택지 {k + 1}번은 선택지 칸을 스크롤해야 보임')
                elif not inside(b, w, h): fails.append(f'{tag} 선택지 {k + 1}번이 화면 밖')
        if a.ending:
            try:
                pg.evaluate(a.ending); pg.wait_for_timeout(3800)
                e = pg.evaluate("(()=>{const R=" + RECT + ";return {roll:R('.rollwin'),pol:R('.polaroid'),btns:R('.endbtns')}})()")
                if a.shots: pg.screenshot(path=os.path.join(a.shots, f'{tag}_ending.png'))
                rh = (e['roll'][3] - e['roll'][1]) if e['roll'] else 0
                if rh < 60: fails.append(f'{tag} 엔딩: 올라가는 글 칸이 {round(rh)}px (사진 아래 자리가 없음)')
                if not inside(e['pol'], w, h, pad=24): fails.append(f'{tag} 엔딩: 사진이 화면 밖')
                if hit(e['pol'], e['btns'], pad=6): fails.append(f'{tag} 엔딩: 사진이 아래 단추와 겹침')
            except Exception as ex:
                warns.append(f'{tag} 엔딩 검사를 못 함: {str(ex)[:80]}')
        if errs: fails.append(f'{tag} 페이지 오류: {errs[0]}')
        report.append({'size': tag, 'line': bool(line), 'choice': bool(choice)})
        ctx.close()
    if not a.no_rotate:   # 회전: 세로 → 가로 → 세로
        VV = "({iw:innerWidth, sc:visualViewport?visualViewport.scale:1})"
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page(); pg.goto(a.url)
        if a.init_js: pg.evaluate(a.init_js); pg.reload()
        pg.wait_for_timeout(2600)
        try:
            if a.rotate_js is None:
                pg.locator(a.start).first.click(); pg.wait_for_timeout(700)
                for i in range(40): pg.evaluate('advance()'); pg.wait_for_timeout(20)
            elif a.rotate_js: pg.evaluate(a.rotate_js); pg.wait_for_timeout(700)
        except Exception as ex:
            warns.append(f'회전 검사: 게임을 진행하지 못해 타이틀에서 검사함 ({str(ex)[:60]})')
        for vw, vh in ((844, 390), (390, 844)):
            pg.set_viewport_size({'width': vw, 'height': vh}); pg.wait_for_timeout(900)
            r = pg.evaluate(VV)
            if r['sc'] < 0.99 or r['iw'] != vw:
                fails.append(f'회전 {vw}x{vh}: 화면이 {r["sc"]:.2f}배로 줄어든 채 남음 (innerWidth {r["iw"]})'); break
        if a.shots: pg.screenshot(path=os.path.join(a.shots, 'rotate_back.png'))
        report.append({'size': 'rotate 390x844>844x390>390x844'})
        ctx.close()
    br.close()

ok = not fails
print(json.dumps({'ok': ok, 'fail': fails, 'warn': warns, 'checked': report}, ensure_ascii=False, indent=1))
sys.exit(0 if ok or a.no_fail else 1)
