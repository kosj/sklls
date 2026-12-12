"""VARCO 플로에서 노드별 결과를 모으고, 결과 그림을 끝까지 받았는지 확인하며 내려받습니다.

플로가 크면 get_flow_graph 결과가 파일로 저장됩니다. 그 파일과 확인할 노드 목록(ids.json)을 줍니다.

  python3 varco_results.py <get_flow_graph 결과 파일> ids.json urls.json
  python3 varco_results.py <파일> ids.json urls.json --download raw/
  python3 varco_results.py <파일> ids.json urls.json --download raw/ --jpg game/images/ --prefix bg_ --size 1280x720

ids.json   {"이름": "노드 id", ...}
urls.json  {"이름": "/api/objects/<hash>.png", ...}  (노드마다 마지막으로 성공한 결과)

출력: 상태별 노드 수, 실패한 노드(같은 노드를 run_flow로 다시 돌리면 됩니다), 받은 파일.
내려받은 PNG는 끝까지 열어 보고(잘린 파일은 'Truncated File Read'로 실패) 잘렸으면 다시 받습니다.
--jpg 를 주면 16:9 가운데를 잘라 --size 로 줄인 JPG(품질 86)도 만듭니다.
"""
import argparse
import collections
import json
import os
import subprocess
import time

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('graph')
ap.add_argument('ids')
ap.add_argument('urls')
ap.add_argument('--download', help='원본 PNG를 받을 폴더')
ap.add_argument('--host', default='https://3d.varco.ai')
ap.add_argument('--jpg', help='게임용 JPG를 저장할 폴더')
ap.add_argument('--prefix', default='')
ap.add_argument('--size', default='1280x720')
ap.add_argument('--quality', type=int, default=86)
a = ap.parse_args()

g = json.load(open(a.graph))
g = g.get('graph', g)
nodes = {n['id']: n for n in g['nodes']}
ids = json.load(open(a.ids))

count = collections.Counter()
urls, failed = {}, {}
for name, nid in ids.items():
    n = nodes.get(nid)
    if not n:
        count['missing'] += 1
        failed[name] = nid
        continue
    count[n.get('status', '?')] += 1
    ok = [o for o in (n.get('output') or []) if o.get('status') == 'success']
    if ok:
        urls[name] = ok[-1]['value']['url']
    else:
        errs = [str(o.get('error'))[:160] for o in (n.get('output') or []) if o.get('error')]
        if errs or n.get('status') in ('failed', 'error'):
            failed[name] = nid
            print('실패', name, nid, errs[:1])
print('상태', dict(count), '| 결과 있음', len(urls), '/', len(ids))
if failed:
    print('다시 돌릴 노드:', json.dumps(list(failed.values())))
json.dump(urls, open(a.urls, 'w'), ensure_ascii=False, indent=1)


def complete(path):
    try:
        with Image.open(path) as im:
            im.load()
        return True
    except Exception:
        return False


if a.download:
    os.makedirs(a.download, exist_ok=True)
    bad = []
    for name, url in urls.items():
        path = os.path.join(a.download, name + '.png')
        for attempt in range(3):
            if os.path.exists(path) and complete(path):
                break
            full = url if url.startswith('http') else a.host + url
            subprocess.run(['curl', '-s', '-m', '180', '-o', path, full])
            if not complete(path):
                time.sleep(2)
        if not complete(path):
            bad.append(name)
    print('받음', len(urls) - len(bad), '| 받지 못함', bad)

    if a.jpg:
        W, H = map(int, a.size.split('x'))
        os.makedirs(a.jpg, exist_ok=True)
        for name in urls:
            src = os.path.join(a.download, name + '.png')
            if name in bad:
                continue
            im = Image.open(src).convert('RGB')
            w, h = im.size
            if abs(w / h - W / H) > 0.01:
                if w / h > W / H:
                    tw = round(h * W / H)
                    im = im.crop(((w - tw) // 2, 0, (w - tw) // 2 + tw, h))
                else:
                    th = round(w * H / W)
                    im = im.crop((0, (h - th) // 2, w, (h - th) // 2 + th))
            out = os.path.join(a.jpg, a.prefix + name + '.jpg')
            im.resize((W, H), Image.LANCZOS).save(out, quality=a.quality, optimize=True, progressive=True)
        print('JPG', len(urls) - len(bad), '→', a.jpg)
