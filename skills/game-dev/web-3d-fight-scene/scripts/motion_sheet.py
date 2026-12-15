"""클립마다 시간 순서 대조표(같은 간격으로 찍은 자세)를 만들어, 쓸 구간과 '닿는 순간'을 눈으로 고릅니다.

  python3 motion_sheet.py --dir <작업 폴더> --model mj --clips slash,double --step 0.2 [--yaw 0.6] [--out sheets]

작업 폴더에는 preview.html, preview.bundle.js(assets/runtime/preview.js 를 esbuild 로 묶은 것), out/<모델>.json·.webp,
out/clips/<클립>.json(export_model.mjs clip 결과) 이 있어야 합니다. 헤드리스 Chromium(SwiftShader)으로 그립니다.
모델이 하나도 안 보이면(그림이 배경색뿐이면) 실패합니다(종료 코드 1).
"""
import argparse, base64, io, math, os, subprocess, sys, time
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument('--dir', default='.'); ap.add_argument('--model', required=True); ap.add_argument('--clips', required=True)
ap.add_argument('--step', type=float, default=0.2); ap.add_argument('--yaw', type=float, default=0.6); ap.add_argument('--out', default='sheets'); ap.add_argument('--port', type=int, default=8765)
a = ap.parse_args()
names = a.clips.split(','); os.makedirs(os.path.join(a.dir, a.out), exist_ok=True)
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(a.port), '-d', a.dir], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
empty = []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('http://localhost:%d/preview.html' % a.port)
        pg.wait_for_function('!!window.load')          # 주의: 'window.load' 만 쓰면 Playwright 가 그 함수를 불러 버린다
        durs = pg.evaluate('([m, n]) => window.load(m, n)', [a.model, names])
        for n in names:
            d = durs[n]; ts = [round(i * a.step, 2) for i in range(int(d / a.step) + 1)]
            cols = min(16, len(ts)); rows = math.ceil(len(ts) / cols); sheet = Image.new('RGB', (cols * 150, rows * 165), 'black'); dr = ImageDraw.Draw(sheet); spread = 0
            for i, t in enumerate(ts):
                url = pg.evaluate('([c, t, y]) => window.shot(c, t, y)', [n, t, a.yaw])
                im = Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGB')
                ex = im.resize((40, 44)).getextrema(); spread = max(spread, max(hi - lo for lo, hi in ex))
                x, y = (i % cols) * 150, (i // cols) * 165; sheet.paste(im.resize((150, 165)), (x, y)); dr.text((x + 4, y + 4), '%.2f' % t, fill=(255, 255, 0))
            sheet.save(os.path.join(a.dir, a.out, n + '.jpg'), quality=80)
            if spread < 60: empty.append(n)
            print(n, '%.2f초' % d, sheet.size)
        b.close()
        if errs: print('페이지 오류:', errs[:3]); sys.exit(1)
finally:
    srv.terminate()
if empty:
    print('모델이 보이지 않는 클립:', empty, '(buildClips 인자, 텍스처 경로, 뼈 이름을 확인)'); sys.exit(1)
