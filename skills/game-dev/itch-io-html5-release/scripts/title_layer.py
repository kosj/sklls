#!/usr/bin/env python3
"""표지·배너용 제목 글자 층을 브라우저로 만든다(Google Fonts 글꼴, 투명 배경 PNG, 아래쪽 어둡게 덮기 포함).
cover_gif.py --overlay 에 넣거나, --bg 를 주면 그림과 합친 완성 표지·배너를 바로 만든다.

사용:
  python3 title_layer.py --title "The Lightless" --subtitle "빛 없는 자 · 光なき者" --out title.png              # 630x500 투명 층
  python3 title_layer.py --title "The Lightless" --subtitle "빛 없는 자 · 光なき者" --bg art.png --out cover.png   # 완성 표지
  python3 title_layer.py --kind banner --bg roof.png --title "The Lightless" --subtitle "…" --out banner.png --panel '#1D2742' --shift 150

- 제목은 페이지 기본 언어로 크게, 다른 언어 제목은 작게 둔다. 영어 페이지인데 한국어 제목이 크면 목록에서 읽히지 않는다('빛 없는 자'에서 다시 만듦).
- --font 기본 'Gowun Batang'(Google Fonts, 한글 포함). 일본어 가나는 그 글꼴에 없으므로 --jp-font(기본 Noto Serif CJK JP)로 따로 그린다.
  두 글꼴이 다르면 가나만 다른 굵기로 튀어 보인다.
- 배너는 양 끝을 --panel 색(itch 테마 BG2)으로 녹여 본문 판과 이어지게 한다. --shift 로 제목을 오른쪽으로 옮겨 인물 머리를 피한다.
- 글꼴을 쓴 사실은 크레딧(THIRD_PARTY_NOTICES)에 적는다(표지에만 쓴 글꼴도).
요구: pip install playwright && playwright install chromium, 인터넷(Google Fonts)
"""
import argparse, os, re, socket, subprocess, sys, tempfile, time, shutil, html
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--title', required=True); ap.add_argument('--subtitle', default=''); ap.add_argument('--out', required=True)
ap.add_argument('--kind', choices=['cover', 'banner'], default='cover'); ap.add_argument('--bg')
ap.add_argument('--font', default='Gowun Batang'); ap.add_argument('--jp-font', default='Noto Serif CJK JP')
ap.add_argument('--color', default='#F5F3EE'); ap.add_argument('--accent', default='#F4B740'); ap.add_argument('--panel', default='#1D2742')
ap.add_argument('--shift', type=int, default=0, help='제목 가로 이동(px, 배너)'); ap.add_argument('--chrome')
a = ap.parse_args()
W, H = (630, 500) if a.kind == 'cover' else (960, 320)
tmp = tempfile.mkdtemp()
bgcss = 'transparent'
if a.bg:
    shutil.copy(a.bg, os.path.join(tmp, 'bg' + os.path.splitext(a.bg)[1])); bgcss = f"url(bg{os.path.splitext(a.bg)[1]}) center/cover"
JP = re.compile(r'([぀-ヿ一-鿿]+)')
sub = JP.sub(lambda m: f"<span style=\"font-family:'{a.jp_font}',serif\">{m.group(1)}</span>", html.escape(a.subtitle))
fam = a.font.replace(' ', '+')
cover_css = f""".c:after{{content:'';position:absolute;inset:0;background:linear-gradient(to bottom,rgba(16,22,43,0) 52%,rgba(16,22,43,.55) 74%,rgba(16,22,43,.88) 100%)}}
.t{{bottom:34px}} h1{{font-size:58px}} p{{font-size:17px}}"""
banner_css = f""".c:before{{content:'';position:absolute;inset:0;background:linear-gradient(to right,{a.panel} 0,transparent 9%,transparent 91%,{a.panel} 100%)}}
.c:after{{content:'';position:absolute;inset:0;background:radial-gradient(ellipse 36% 46% at 50% 52%,rgba(8,12,30,.45),rgba(8,12,30,0))}}
.t{{top:110px;left:{a.shift}px}} h1{{font-size:58px}} p{{font-size:18px}}"""
open(os.path.join(tmp, 'p.html'), 'w').write(f"""<!doctype html><html><head><meta charset=utf-8>
<link href="https://fonts.googleapis.com/css2?family={fam}:wght@700&display=block" rel="stylesheet"><style>
html,body{{margin:0;background:transparent}}
.c{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:{bgcss}}}
.t{{position:absolute;left:0;right:0;text-align:center;z-index:2;font-family:'{a.font}',serif;color:{a.color}}}
h1{{margin:0;font-weight:700;letter-spacing:.06em;text-shadow:0 2px 18px rgba(0,0,0,.65),0 0 2px rgba(0,0,0,.6)}}
p{{margin:6px 0 0;color:{a.accent};letter-spacing:.14em;font-weight:700;text-shadow:0 1px 8px rgba(0,0,0,.8)}}
{cover_css if a.kind == 'cover' else banner_css}
</style></head><body><div class=c id=c><div class=t><h1>{html.escape(a.title)}</h1><p>{sub}</p></div></div></body></html>""")
s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1', '--directory', tmp], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(.6)
try:
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=a.chrome) if a.chrome else pw.chromium.launch()
        pg = br.new_page(viewport={'width': W + 40, 'height': H + 40})
        pg.goto(f'http://127.0.0.1:{port}/p.html'); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(800)
        loaded = pg.evaluate("[...document.fonts].some(f=>f.status==='loaded')")
        pg.locator('#c').screenshot(path=a.out, omit_background=not a.bg)
        br.close()
finally:
    srv.terminate(); shutil.rmtree(tmp, ignore_errors=True)
print(a.out, f'{W}x{H}', '글꼴 불러옴' if loaded else '경고: 웹 글꼴을 불러오지 못해 기본 글꼴로 그림')
