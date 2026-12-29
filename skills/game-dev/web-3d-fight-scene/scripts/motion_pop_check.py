#!/usr/bin/env python3
"""동작 기록에서 한 프레임에 확 튀는 곳(순간 가속)을 찾아 실패로 알린다.

  python3 motion_pop_check.py <기록.json> [--height 1.7] [--limit 0.08] [--parts hip,head,hand] [--top 5]

기록은 motion_probe.py가 쓰는 형식이다: [{"n", "freeze", "fr": [{"hip":[x,y,z], "head", "hand", "tip", "clip"}]}], 1/60초마다 한 줄.
재는 값은 위치의 3차 차분(m/프레임³)이고, 기준은 키 x limit 이다. 키 2.8m 보스에서 고친 뒤 0.071, 고치기 전 0.18~0.21이었다.
히트스톱(freeze) 앞뒤 프레임은 뺀다. 무기 끝(tip)은 빠른 휘두르기에서 원래 크므로 기본 검사에서 뺐다. 넘는 곳이 있으면 종료 코드 1.
동작이 바뀔 때의 튐과 떨림을 전후로 비교하려면 motion_jerk.py를 쓴다.
"""
import argparse, json, math, sys

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('log')
ap.add_argument('--height', type=float, default=1.7, help='인물 키(m)')
ap.add_argument('--limit', type=float, default=0.08, help='허용값 = 키 x limit')
ap.add_argument('--parts', default='hip,head,hand')
ap.add_argument('--top', type=int, default=5)
a = ap.parse_args()

rows = json.load(open(a.log, encoding='utf-8'))
if len(rows) < 10:
    sys.exit('기록이 너무 짧습니다(10프레임 미만)')
limit, found, worst = a.height * a.limit, [], 0.0
for f in range(len(rows[0]['fr'])):
    for part in a.parts.split(','):
        if part not in rows[0]['fr'][f]:
            sys.exit(f'기록에 {part} 위치가 없습니다')
        for i in range(3, len(rows)):
            w = rows[i - 3:i + 1]
            if any(r.get('freeze') for r in w):
                continue
            p = [r['fr'][f][part] for r in w]
            j = math.sqrt(sum((p[3][k] - 3 * p[2][k] + 3 * p[1][k] - p[0][k]) ** 2 for k in range(3)))
            worst = max(worst, j)
            if j > limit:
                found.append((j, i, f, part, rows[i]['fr'][f].get('clip')))
groups = []  # 한 번의 튐은 이웃 프레임·부위에 함께 나타나므로 묶어서 하나로 센다
for x in sorted(found, key=lambda x: (x[2], x[1])):
    if groups and groups[-1][-1][2] == x[2] and x[1] - groups[-1][-1][1] <= 6:
        groups[-1].append(x)
    else:
        groups.append([x])
pops = sorted((max(g) for g in groups), reverse=True)
print(json.dumps({'ok': not pops, 'frames': len(rows), 'limit_mm': round(limit * 1000), 'worst_mm': round(worst * 1000), 'pops': [
    {'mm': round(j * 1000), 'frame': i, 'sec': round(i / 60, 2), 'fighter': f, 'part': part, 'clip': clip} for j, i, f, part, clip in pops[:a.top]]}, ensure_ascii=False, indent=1))
sys.exit(1 if pops else 0)
