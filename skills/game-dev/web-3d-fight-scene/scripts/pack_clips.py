"""클립 원본(export_model.mjs clip 의 결과)에서 쓸 구간만 잘라 한 파일로 묶습니다.

  python3 pack_clips.py clip_table.json <클립 JSON 폴더> out/clips.json

clip_table.json: {"클립 이름": {"src": "원본 파일 이름(확장자 빼고)", "t0": 시작초, "t1": 끝초, "loop": 0|1|2, "hit": [닿는 순간(초, 잘라 낸 구간 기준)…], "pos": [hit_points.py 가 잰 칼끝·손 위치…]}}
  loop: 0 한 번, 1 반복, 2 왔다 갔다(끝이 처음과 안 이어지는 대기 자세에 쓴다)
  src 가 없거나 구간이 원본보다 길면 실패합니다(종료 코드 1).
"""
import base64
import json
import os
import sys

if len(sys.argv) != 4:
    sys.exit(__doc__)
table = json.load(open(sys.argv[1], encoding='utf-8'))
src_dir, out_path = sys.argv[2], sys.argv[3]
out, cache, bad = {}, {}, []
for name, t in table.items():
    p = os.path.join(src_dir, t['src'] + '.json')
    if not os.path.exists(p):
        bad.append('%s: 원본 %s 이 없습니다' % (name, p)); continue
    src = cache.setdefault(t['src'], json.load(open(p)))
    fps = src['fps']
    f0 = round(t.get('t0', 0) * fps)
    f1 = round(t.get('t1', src['dur']) * fps) + 1
    if f0 < 0 or f1 > src['frames'] + 1 or f1 - f0 < 3:
        bad.append('%s: 구간 %.2f~%.2f 초가 원본(%.2f초)을 벗어납니다' % (name, t.get('t0', 0), t.get('t1', src['dur']), src['dur'])); continue
    f1 = min(f1, src['frames'])
    dur = (f1 - f0 - 1) / fps
    for h in t.get('hit', []):
        if not 0 <= h <= dur:
            bad.append('%s: hit %.2f 초가 구간 길이 %.2f 초 밖입니다' % (name, h, dur))
    rot = {b: base64.b64encode(base64.b64decode(v)[f0 * 8:f1 * 8]).decode() for b, v in src['rot'].items()}
    tr = {b: base64.b64encode(base64.b64decode(v)[f0 * 12:f1 * 12]).decode() for b, v in src['tr'].items()}
    out[name] = {'fps': fps, 'frames': f1 - f0, 'rot': rot, 'tr': tr, 'loop': t.get('loop', 0), 'hit': t.get('hit', []), 'pos': t.get('pos', [])}
if bad:
    print('\n'.join(bad)); sys.exit(1)
os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
json.dump(out, open(out_path, 'w'), separators=(',', ':'))
print('clips %d · frames %d · %d KB' % (len(out), sum(c['frames'] for c in out.values()), os.path.getsize(out_path) // 1024))
