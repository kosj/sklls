#!/usr/bin/env python3
"""전투 한 편을 1/60초씩 직접 넘기며 프레임마다 걸린 시간(그리기 포함), 셰이더 프로그램 수, 사건, 뼈·칼끝·카메라 위치를 기록한다.
끊김 진단용: 동작 전환 때 튀는 곳, 떨림, 전투 중 셰이더 재컴파일(프로그램 수가 바뀜), 첫 프레임 멈춤을 찾는다.
매 프레임 setTimeout으로 마이크로태스크를 비운다(안 비우면 안무 스크립트가 30프레임씩 밀려 가짜 튐이 생긴다).

  python3 motion_probe.py <전투 id> <out.json> [게임 폴더=.]
  python3 motion_jerk.py <이름>   # <이름>_old.json 과 <이름>_new.json 을 비교
게임 쪽에 window.VNBattle.renderer(three.js 렌더러)와 __bManual/__fullBattle 훅이 있어야 한다(런타임 battle.js).
"""
import sys, time, json, subprocess
from playwright.sync_api import sync_playwright
battle = sys.argv[1]; out = sys.argv[2]; game = sys.argv[3] if len(sys.argv) > 3 else '.'
srv = subprocess.Popen([sys.executable,'-m','http.server','8820','-d',game],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(0.7)
try:
  with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ctx=b.new_context(viewport={'width':960,'height':540})
    pg=ctx.new_page(); pg.add_init_script('window.__bManual=true; window.__fullBattle=true;')
    pg.goto('http://localhost:8820/index.html'); pg.wait_for_timeout(1500)
    B=pg.evaluate("S.map((n,i)=>n&&n.act==='battle'?[i,n.a]:null).filter(Boolean)")
    i=next(x[0] for x in B if x[1]==battle)
    pg.evaluate("i => { location.hash = '#title'; st = fresh(); st.i = i; store(SAVE, st); }", i); pg.wait_for_timeout(200); pg.evaluate("location.hash = '#play'")
    pg.wait_for_function("window.VNBattle && VNBattle.current && VNBattle.current.fighters && VNBattle.current.fighters.length >= 1 && !document.querySelector('.b3 .load')", timeout=120000)
    rec = pg.evaluate("""async()=>{
      const b=VNBattle.current, R=VNBattle.renderer, V=new (b.cam.position.constructor)(), rows=[];
      const P=o=>[+o.x.toFixed(4),+o.y.toFixed(4),+o.z.toFixed(4)];
      let ev0=b.events.length;
      for(let n=0;n<60*40 && !b.dead && !b.done;n++){
        const t0=performance.now(); b.tick(1/60,true); const ms=performance.now()-t0;
        const fr=b.fighters.map(f=>({hip:P(f.bone.Hips?f.bone.Hips.getWorldPosition(V):f.root.position), head:P(f.bone.Head.getWorldPosition(V)), hand:P(f.bone.RightHand.getWorldPosition(V)), tip:P(f.tip), clip:f.curName, x:+f.x.toFixed(4)}));
        rows.push({n, rt:+b.rt.toFixed(4), t:+b.t.toFixed(4), ms:+ms.toFixed(2), progs:R.info.programs.length, cam:P(b.cam.position), freeze:b.freeze>0?1:0, scale:b.scale, fr, ev:b.events.slice(ev0)});
        ev0=b.events.length;
        await new Promise(r=>setTimeout(r,0));   // 매 프레임 마이크로태스크를 비워 안무 스크립트가 실제처럼 따라오게
      }
      return rows;}""")
    json.dump(rec, open(out,'w'))
    print(battle, 'frames', len(rec))
    b.close()
finally: srv.terminate()
