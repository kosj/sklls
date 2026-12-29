# Frame times of the wolf stage's "perf" shot: one csv per block, the variants taken in turn several times.
#   python PNWolfPerfSummaryV001.py <stage folder> [base variant = old]
# Prints per variant the median of the block medians (GPU, render thread, game thread, ms), its spread over the rounds, the difference from the
# base measured round by round, and the hair passes. Writes Perf.json into the folder.
import csv, glob, json, os, sys
import numpy as np
D = sys.argv[1]; BASE = sys.argv[2] if len(sys.argv) > 2 else 'old'; B = {}
def read(p):
    r = [q for q in csv.reader(open(p, encoding='utf-8', errors='replace')) if q]; h = r[0]; rows = [q for q in r[1:] if len(q) >= len(h) - 1 and q[0] != h[0] and not q[0].startswith('[')]; out = {}
    for i, n in enumerate(h):
        try: out[n] = np.array([float(q[i]) if q[i] else 0. for q in rows])
        except (ValueError, IndexError): pass
    return out
for p in glob.glob(D + '/**/*.csv', recursive=True):
    n = os.path.basename(p)[:-4].rsplit('_', 1)
    if len(n) == 2 and n[1].isdigit(): B.setdefault(n[0], {})[int(n[1])] = read(p)
assert BASE in B, sorted(B); med = lambda c, k: float(np.median(c[k])) if k in c else float('nan'); K = ['GPUTime', 'RenderThreadTime', 'GameThreadTime', 'FrameTime']; R = {}
for v, blocks in B.items():
    r = {k: [med(blocks[i], k) for i in sorted(blocks)] for k in K}; base = B['Hold'] if v[0] == 'H' and 'Hold' in B else B[BASE]; d = [med(blocks[i], 'GPUTime') - med(base[i], 'GPUTime') for i in sorted(blocks) if i in base]      # H variants against today's wolf with the same extra strands
    hair = {}
    for c in blocks.values():
        for k, x in c.items():
            if k.startswith('GPU') and 'air' in k: hair.setdefault(k, []).append(float(np.median(x)))
    R[v] = dict(frames=[len(c.get('GPUTime', [])) for c in blocks.values()], **{k: round(float(np.median(x)), 2) for k, x in r.items()}, gpu_rounds=[round(q, 2) for q in r['GPUTime']], more_than_base=round(float(np.median(d)), 2), more_rounds=[round(q, 2) for q in d], hair={k: round(float(np.median(x)), 3) for k, x in hair.items() if np.median(x) > .02})
json.dump(R, open(D + '/Perf.json', 'w'), indent=1); print('%-10s %7s %7s %7s  %8s  rounds' % ('variant', 'GPU', 'Render', 'Game', '+GPU'))
for v, q in sorted(R.items(), key=lambda x: x[1]['GPUTime']): print('%-10s %7.2f %7.2f %7.2f  %+8.2f  %s  hair %s' % (v, q['GPUTime'], q['RenderThreadTime'], q['GameThreadTime'], q['more_than_base'], q['more_rounds'], q['hair']))
