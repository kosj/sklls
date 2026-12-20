"""스탠딩 움직임 측정(시작 키트 엔진용, 사용: python3 stage_probe.py <게임 폴더> <시작 줄> <초>): 실제 진행(음성 줄 포함)에서 프레임마다 Stage.info()를 기록해
눈 위치 이동(얼굴 너비 단위), 방향 바뀜 간격, 깜박임 간격, 말할 때/쉴 때 크기를 영상 측정값과 같은 지표로 낸다."""
import time, subprocess, sys, json, statistics as st
from playwright.sync_api import sync_playwright
ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
START = int(sys.argv[2]) if len(sys.argv) > 2 else 248
SECS = float(sys.argv[3]) if len(sys.argv) > 3 else 30
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8861', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(.7)
try:
  with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    pg = b.new_page(viewport={'width': 1280, 'height': 720}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://localhost:8861/index.html'); pg.wait_for_timeout(800); pg.mouse.click(10, 10)
    pg.evaluate("([i])=>{ st = fresh(); st.i = i; store(SAVE, st); if(L!=='ko') setLang('ko'); location.hash = '#play'; }", [START]); pg.wait_for_timeout(2500)
    pg.evaluate("setAuto(true); typing || afterType()")
    rows = pg.evaluate("""async (secs)=>{ const out=[]; const t0=performance.now();
      await new Promise(res=>{ const f=()=>{ const t=(performance.now()-t0)/1000; out.push([+t.toFixed(3), st.i, Stage.info()]); if(t<secs) requestAnimationFrame(f); else res(); }; requestAnimationFrame(f); });
      return out; }""", SECS)
    pg.evaluate("setAuto(false)")
    b.close()
finally:
  srv.terminate()
# 눈 위치(얼굴 너비 단위): 셰이더와 같은 식, 눈 근처 z≈0.95
def eye(i): return ((i.get('yaw',0))*(0.08+0.24*0.95) + i.get('lean',0)*0.10) / 1.6
by = {}
for t, si, info in rows:
    for i in info:
        if i['a'] < .5: continue
        by.setdefault(i['who'], []).append((t, si, i))
rep = {'frames': len(rows), 'fps': round(len(rows)/SECS, 1), 'errors': errs[:3]}
for who, seq in by.items():
    xs = [eye(i) for _, _, i in seq]; ts = [t for t, _, _ in seq]
    talk = [eye(i) for _, _, i in seq if i['talk'] and i['en'] > .05]; idle = [eye(i) for _, _, i in seq if not (i['talk'] and i['en'] > .05)]
    # 방향 바뀜: 0.2초 이동 평균한 눈 위치의 극값(앞뒤로 얼굴 너비 1% 넘게 되돌아간 곳)
    sm = [st.mean(xs[max(0, k-5):k+6]) for k in range(len(xs))]
    turns = []; piv = 0; dirn = 0
    for k in range(1, len(sm)):
        if dirn >= 0 and sm[k] < sm[piv] - .01:
            if dirn > 0: turns.append(ts[piv])
            dirn = -1; piv = k
        elif dirn <= 0 and sm[k] > sm[piv] + .01:
            if dirn < 0: turns.append(ts[piv])
            dirn = 1; piv = k
        elif (dirn > 0 and sm[k] > sm[piv]) or (dirn < 0 and sm[k] < sm[piv]) or dirn == 0 and abs(sm[k]-sm[0]) < 1e-9:
            piv = k
    gaps = [round(b - a, 2) for a, b in zip(turns, turns[1:])]
    bl = []; prev = 0
    for t, _, i in seq:
        if i['bl'] > .5 and prev <= .5: bl.append(t)
        prev = i['bl']
    rep[who] = {'n': len(seq), 'range_all': round(max(xs) - min(xs), 3),
                'range_talk': round(max(talk) - min(talk), 3) if talk else None, 'range_idle': round(max(idle) - min(idle), 3) if idle else None,
                'turn_gap_median': st.median(gaps) if gaps else None, 'turn_gaps': gaps[:12],
                'blink_gaps': [round(b - a, 2) for a, b in zip(bl, bl[1:])], 'nod_max': round(max(abs(i['nod']) for _, _, i in seq), 3),
                'hair_max': [round(max(abs(i['hair'][k]) for _, _, i in seq), 3) for k in range(3)], 'mouth_max': max(i['mo'] for _, _, i in seq),
                'talk_frames': len(talk)}
rep['lines'] = sorted(set(si for _, si, _ in rows))
rep['sample'] = [ (t, si, [(i['who'], i['a'], i['talk'], i['en'], i['yaw']) for i in info]) for t, si, info in rows[::60] ]
print(json.dumps(rep, ensure_ascii=False, indent=1))
