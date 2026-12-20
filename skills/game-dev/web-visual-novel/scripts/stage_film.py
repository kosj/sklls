"""무대 시계를 1/30초씩 직접 돌려(Stage.filmStep) 실제 속도 화면과 움직임 값을 찍는다.

  python3 scripts/stage_film.py <게임 폴더> <줄 번호> <초> <출력 폴더> [x,y,w,h]
  → <출력 폴더>/f0000.jpg …, info.json(프레임마다 Stage.info())
  영상: ffmpeg -framerate 30 -i <출력 폴더>/f%04d.jpg -c:v libx264 -pix_fmt yuv420p out.mp4
브라우저 시계를 가짜로 바꾸는 방법(page.clock)이나 실시간 캡처는 캡처하는 동안 실제 시간이 흘러 움직임이 3~7배 빨리 찍힌다.
"""
import time, subprocess, sys, io, os
from playwright.sync_api import sync_playwright
root, line, secs, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
clip = [int(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 else [0, 0, 1280, 720]
os.makedirs(out, exist_ok=True)
port = 8890 + (os.getpid() % 50)
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '-d', root], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(.7)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required', '--use-gl=angle', '--use-angle=swiftshader'])
        pg = b.new_page(viewport={'width': 1280, 'height': 720})
        pg.goto(f'http://localhost:{port}/index.html'); pg.wait_for_timeout(1200); pg.mouse.click(10, 10)
        pg.evaluate("([i])=>{ st = fresh(); st.i = i-1; store(SAVE, st); if(L!=='ko') setLang('ko'); location.hash = '#play'; }", [line]); pg.wait_for_timeout(2500)
        pg.evaluate("advance()"); pg.wait_for_timeout(50)
        if pg.evaluate("st.i") != line: pg.evaluate("advance()"); pg.wait_for_timeout(50)
        pg.wait_for_timeout(600)   # 그림을 다 받을 때까지(이 사이 실제 시간으로 움직인 것은 버린다)
        n = int(secs * 30)
        acc = 0; infos = []
        for k in range(n):
            pg.evaluate("Stage.filmStep(1/30)")
            pg.screenshot(path=f'{out}/f{k:04d}.jpg', clip={'x': clip[0], 'y': clip[1], 'width': clip[2], 'height': clip[3]}, type='jpeg', quality=85)
            infos.append(pg.evaluate("Stage.info()"))
        b.close()
        import json; json.dump(infos, open(f'{out}/info.json', 'w'))
finally: srv.terminate()
print(n)
