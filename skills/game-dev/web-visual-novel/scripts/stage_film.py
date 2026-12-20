"""브라우저 시계를 한 프레임씩 돌려 실제 속도(30fps) 화면을 찍는다. 헤드리스에서도 프레임이 빠지지 않아 움직임을 프레임마다 볼 수 있다.

  python3 stage_film.py <게임 폴더> <줄 번호> <초> <출력 폴더> [x,y,w,h]
  → <출력 폴더>/f0000.jpg … (1280×720 화면 또는 잘라 낸 부분). 처음 1초는 인물이 들어오는 중이니 비교할 때 빼고 본다.
  영상: ffmpeg -framerate 30 -i <출력 폴더>/f%04d.jpg -c:v libx264 -pix_fmt yuv420p out.mp4
엔진은 fresh(), store(SAVE, st), advance(), setLang()을 전역에 내놓아야 한다(시작 키트 그대로).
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
        pg.clock.install()
        pg.goto(f'http://localhost:{port}/index.html'); pg.clock.run_for(1500); pg.mouse.click(10, 10)
        pg.evaluate("([i])=>{ st = fresh(); st.i = i-1; store(SAVE, st); if(L!=='ko') setLang('ko'); location.hash = '#play'; }", [line]); pg.clock.run_for(3000)
        pg.evaluate("advance()"); pg.clock.run_for(50)
        if pg.evaluate("st.i") != line: pg.evaluate("advance()"); pg.clock.run_for(50)
        n = int(secs * 30)
        acc = 0
        for k in range(n):
            t1 = round((k + 1) * 1000 / 30); pg.clock.run_for(t1 - acc); acc = t1
            pg.screenshot(path=f'{out}/f{k:04d}.jpg', clip={'x': clip[0], 'y': clip[1], 'width': clip[2], 'height': clip[3]}, type='jpeg', quality=85)
        b.close()
finally: srv.terminate()
print(n)
