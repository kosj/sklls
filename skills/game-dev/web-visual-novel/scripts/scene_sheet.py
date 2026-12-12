"""이야기 순서대로 장면 그림을 모아 대조표(contact sheet)를 만듭니다.

인물이 장면마다 다르게 그려졌는지(나이가 젊어졌다 늙었다 하는지, 옷·소품이 이어지는지)를 한눈에 보려고 씁니다.
빌드를 한 번 돌린 뒤 실행하세요. 변환기가 만든 대본 데이터(const S = [...]; 형태의 JS/JSON)를 읽습니다.

  python3 scene_sheet.py --game 게임폴더 --script tools/build/S.gen.js                 # 모든 장, 한 장에 9컷
  python3 scene_sheet.py --game 게임폴더 --script tools/build/S.gen.js --from 5 --to 9 --out /tmp/sheets

대본 데이터 형식: 장 시작 {"ch": 번호, "t": 제목}, 장면 전환 {"bg": 키}, 컷·표정 변형 {"v": 이름 또는 ""},
선택지 {"c": [{"r": [응답 줄…]}]}, 조건 {"a": […], "b": […]}. 그림은 게임폴더/images/anim/bg_<키>[_<변형>].jpg|avif|webp|png.

결과: <out>/sheet_00.jpg … 각 칸에 순번, 그림 이름, 나오는 장 번호가 적힙니다.
그림을 그 장의 캐릭터 시트(나이별 얼굴 세트)와 나란히 놓고 보면 어긋난 장면이 바로 보입니다.
"""
import argparse
import json
import os
import re
from PIL import Image, ImageDraw, ImageFont
try:
    import pillow_avif  # noqa: F401
except Exception:
    pass

ap = argparse.ArgumentParser()
ap.add_argument('--game', default=os.environ.get('VN_OUT') or '.', help='images/anim 이 있는 게임 폴더')
ap.add_argument('--script', default='tools/build/S.gen.js', help='변환기가 만든 대본 데이터')
ap.add_argument('--from', dest='lo', type=int, default=1)
ap.add_argument('--to', dest='hi', type=int, default=99)
ap.add_argument('--cols', type=int, default=3)
ap.add_argument('--rows', type=int, default=3)
ap.add_argument('--width', type=int, default=520, help='칸 하나의 폭(px)')
ap.add_argument('--font', default=os.path.expanduser('~/.fonts/GowunDodum-Regular.ttf'), help='한글 글꼴 (없으면 기본 글꼴)')
ap.add_argument('--out', default='scene_sheets')
a = ap.parse_args()

src = open(a.script, encoding='utf-8').read()
S = json.loads(re.sub(r'^\s*const\s+S\s*=\s*', '', src).rstrip().rstrip(';'))

order, chs = [], {}
state = {'ch': 0, 'bg': None}


def see(name):
    if name not in chs:
        order.append(name)
        chs[name] = set()
    chs[name].add(max(1, state['ch']))


def walk(nodes):
    for n in nodes:
        if not isinstance(n, dict):
            continue
        if 'ch' in n and 't' in n:
            state['ch'] = n['ch']
        if n.get('bg'):
            state['bg'] = n['bg']
            see('bg_' + n['bg'])
        if 'v' in n and state['bg']:   # @=표정, @+컷
            see('bg_' + state['bg'] + ('_' + n['v'] if n['v'] else ''))
        for o in n.get('c') or []:
            walk(o.get('r') or [])
        walk(n.get('a') or [])
        walk(n.get('b') or [])


walk(S)
anim = os.path.join(a.game, 'images', 'anim')


def path(name):
    for ext in ('.jpg', '.avif', '.webp', '.png'):
        p = os.path.join(anim, name + ext)
        if os.path.exists(p):
            return p


items = [(n, sorted(chs[n])) for n in order if a.lo <= min(chs[n]) <= a.hi]
missing = [n for n, _ in items if not path(n)]
if missing:
    print('그림 파일이 없는 장면:', missing)
items = [(n, c) for n, c in items if path(n)]

os.makedirs(a.out, exist_ok=True)
W = a.width
H = W * 9 // 16
F = ImageFont.truetype(a.font, max(14, W // 26)) if os.path.exists(a.font) else ImageFont.load_default()
per = a.cols * a.rows
for si in range(0, len(items), per):
    sheet = Image.new('RGB', (W * a.cols, (H + 28) * a.rows), 'white')
    d = ImageDraw.Draw(sheet)
    for k, (name, cs) in enumerate(items[si:si + per]):
        x, y = (k % a.cols) * W, (k // a.cols) * (H + 28)
        sheet.paste(Image.open(path(name)).convert('RGB').resize((W - 4, H - 4)), (x + 2, y + 26))
        d.text((x + 4, y + 2), '%d. %s  %s장' % (si + k + 1, name[3:], ','.join(map(str, cs))), font=F, fill='black')
    out = os.path.join(a.out, 'sheet_%02d.jpg' % (si // per))
    sheet.save(out, quality=86)
print('장면 %d개 → %s (%d장)' % (len(items), a.out, (len(items) + per - 1) // per))
