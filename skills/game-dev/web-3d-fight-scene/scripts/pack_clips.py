"""클립 원본(export_model.mjs clip 의 결과)에서 쓸 구간만 잘라 한 파일로 묶습니다.

  python3 pack_clips.py clip_table.json <클립 JSON 폴더> out/clips.json [모델.json]
  모델.json: export_model.mjs model 의 결과(압축 전). rm·yaw 를 쓰는 클립이 있으면 꼭 준다(쉬는 자세의 뿌리 자리를 맞춘다)

clip_table.json: {"클립 이름": {"src": "원본 파일 이름(확장자 빼고)", "t0": 시작초, "t1": 끝초, "loop": 0|1|2, "hit": [닿는 순간(초, 잘라 낸 구간 기준)…], "pos": [hit_points.py 가 잰 칼끝·손 위치…]}}
  loop: 0 한 번, 1 반복, 2 왔다 갔다(끝이 처음과 안 이어지는 대기 자세에 쓴다)
  rm: 1 이면 실제로 걸음을 옮기는 동작(VARCO Animate inPlace 0): 앞으로 나간 거리를 뿌리에서 떼어 rm 배열로 따로 담는다(엔진의 drive()가 그만큼 인물을 옮긴다)
  yaw: 동작이 앞이 아니라 비스듬히 나가면 그만큼(도) 돌려 앞(+z)으로 맞춘다
  src 가 없거나 구간이 원본보다 길면 실패합니다(종료 코드 1).
"""
import base64
import json
import os
import sys

import numpy as np

if len(sys.argv) not in (4, 5):
    sys.exit(__doc__)
table = json.load(open(sys.argv[1], encoding='utf-8'))
src_dir, out_path = sys.argv[2], sys.argv[3]
out, cache, bad = {}, {}, []
REST = json.load(open(sys.argv[4]))['rest'][0] if len(sys.argv) == 5 else None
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
    rm = None
    if (t.get('rm') or t.get('yaw')) and REST is None:
        bad.append('%s: rm·yaw 를 쓰려면 모델 JSON 을 네 번째 인자로 주세요' % name); continue
    if t.get('rm') or t.get('yaw'):
        th = np.radians(t.get('yaw', 0)); c, s = np.cos(th), np.sin(th)
        p3 = np.frombuffer(base64.b64decode(tr['Root']), np.float32).reshape(-1, 3).copy()
        rest = REST
        p3[:, 0] -= p3[0, 0]; p3[:, 2] -= p3[0, 2]; x, z = p3[:, 0].copy(), p3[:, 2].copy()
        p3[:, 0] = x * c + z * s; p3[:, 2] = -x * s + z * c
        q = np.frombuffer(base64.b64decode(rot['Hips']), np.int16).reshape(-1, 4).astype(float) / 32767; hy, hw = np.sin(th / 2), np.cos(th / 2)
        X, Y, Z, W = q.T; q = np.stack([hw * X + hy * Z, hw * Y + hy * W, hw * Z - hy * X, hw * W - hy * Y], 1)
        rot['Hips'] = base64.b64encode(np.round(q * 32767).astype(np.int16).tobytes()).decode()
        if t.get('rm'):
            rm = [round(float(v), 4) for v in p3[:, 2]]; p3[:, 2] = rest[2]; p3[:, 0] += rest[0]
            if t.get('loop') == 1: p3[:, 0] = rest[0]
        tr['Root'] = base64.b64encode(p3.astype(np.float32).tobytes()).decode()
    out[name] = {'fps': fps, 'frames': f1 - f0, 'rot': rot, 'tr': tr, 'loop': t.get('loop', 0), 'hit': t.get('hit', []), 'pos': t.get('pos', [])}
    if rm: out[name]['rm'] = rm
if bad:
    print('\n'.join(bad)); sys.exit(1)
os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
json.dump(out, open(out_path, 'w'), separators=(',', ':'))
print('clips %d · frames %d · %d KB' % (len(out), sum(c['frames'] for c in out.values()), os.path.getsize(out_path) // 1024))
