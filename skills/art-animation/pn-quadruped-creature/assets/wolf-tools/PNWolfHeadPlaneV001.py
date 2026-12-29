# The mirror plane of the scan's head, needed by PNWolfHeadRepairV001.py and PNWolfRigFrameV001.py: the head of a generated animal is often turned to one side.
#   blender --factory-startup -b -P PNWolfHeadPlaneV001.py -- <PNMeshReview.blend> <out PNWolf_HeadPlane.npz>
# 1. torso frame: front -Y, left +X, up Z, centred, feet on 0   2. plane of the head: its own mirror image is fitted onto it (ICP, the worst 45 % of the points left out, so a damaged side does not pull)
# 3. prints how wide the straightened neck is on both sides: the seam of the mirrored half belongs where left and right differ least (G0, G1 in PNWolfHeadRepairV001.py).
import bpy, sys, math, os, numpy as np
from mathutils.kdtree import KDTree
src, out = sys.argv[sys.argv.index('--') + 1:][:2]; bpy.ops.wm.open_mainfile(filepath=src); m = [x for x in bpy.data.objects if x.type == 'MESH'][0].data
P = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(np.float64); ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
# 1. the same steps as in PNWolfHeadRepairV001.py; the numbers are places on the wolf's trunk, in scan units
h = P[:, :2] - P[:, :2].mean(0); f = np.linalg.eigh(h.T @ h)[1][:, 1]; u = h @ f
if P[u > np.quantile(u, .9), 2].max() < P[u < np.quantile(u, .1), 2].max(): f = -f
Q = np.stack([P[:, :2] @ np.array([-f[1], f[0]]), -(P[:, :2] @ f), P[:, 2]], 1); Q -= [np.median(Q[:, 0]), Q[:, 1].min(), Q[:, 2].min()]; print('size', np.ptp(Q, 0).round(3))
k = (Q[:, 1] > .3) & (Q[:, 1] < .92) & (Q[:, 2] > .45); ys = np.arange(.3, .895, .02); c = []
for a in ys: s = Q[k & (Q[:, 1] >= a) & (Q[:, 1] < a + .02), 0]; c.append((s.min() + s.max()) / 2)
sl, ic = np.polyfit(ys + .01, c, 1); an = math.atan(sl); Q = (Q - [ic, 0, 0]) @ np.array([[math.cos(an), -math.sin(an), 0], [math.sin(an), math.cos(an), 0], [0, 0, 1]]).T; Q[:, 1] -= Q[:, 1].min(); print('trunk turned by', round(math.degrees(an), 2), 'deg')
# 2. first guess from the ear tips, then the fit
hd = Q[(Q[:, 1] < .30) & (Q[:, 2] > .5)]; nose = hd[hd[:, 1] < .01].mean(0); t1 = hd[hd[:, 2].argmax()]; far = hd[np.linalg.norm(hd - t1, axis=1) > .08]; t2 = far[far[:, 2].argmax()]; print('nose', nose.round(3), 'ear tips', t1.round(3), t2.round(3))
n = t1 - t2; n /= np.linalg.norm(n); n = n if n[0] > 0 else -n; mid = (t1 + t2) / 2; d = float(n @ mid); rng = np.random.default_rng(1); core = hd[np.linalg.norm(hd - (mid * .55 + nose * .45), axis=1) < .135]
A = core[rng.choice(len(core), min(40000, len(core)), False)]; kd = KDTree(len(A)); [kd.insert(p, i) for i, p in enumerate(A)]; kd.balance(); B = A[rng.choice(len(A), 5000, False)]
for it in range(60):
    r = B - 2 * np.outer(B @ n - d, n); q = [kd.find(p) for p in r]; j = np.array([x[1] for x in q]); e = np.array([x[2] for x in q]); ok = e <= np.quantile(e, .55); t = A[j[ok]]; X = r[ok]; cX, cT = X.mean(0), t.mean(0)
    U, _, Vt = np.linalg.svd((X - cX).T @ (t - cT)); R = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T; ev, E = np.linalg.eig(R @ (np.eye(3) - 2 * np.outer(n, n))); nn = np.real(E[:, np.argmin(np.real(ev))]); nn /= np.linalg.norm(nn); nn = nn if nn @ n > 0 else -nn
    dn = float(nn @ (R @ (2 * d * n) + (cT - R @ cX))) / 2; stop = np.linalg.norm(nn - n) < 1e-6 and abs(dn - d) < 1e-7
    if stop: break
    n, d = nn, dn
print('steps', it, '| distance to the mirror image p25/50/75', np.quantile(e, [.25, .5, .75]).round(5), '| head turned by', round(math.degrees(math.atan2(-n[1], n[0])), 1), 'deg, tilted', round(math.degrees(math.asin(n[2])), 1), '| off the plane: nose', round(float(nose @ n - d), 4), 'ears', round(float(t1 @ n - d), 4), round(float(t2 @ n - d), 4))
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); np.savez(out, n=n, d=d, nose=nose, t1=t1, t2=t2)
# 3. where may the seam sit? g runs from the skull (0) down the neck to the withers
piv = np.array([0., d / n[1]]); yaw = math.atan2(n[1], n[0]); b = np.array([n[1], -n[0]]) + [0, -1]; b /= np.linalg.norm(b); r = Q[:, :2] - piv; w = ss(r @ b, -.10, .07) * ss(Q[:, 2], .42, .52); t = -yaw * w
Q[:, :2] = piv + np.stack([r[:, 0] * np.cos(t) - r[:, 1] * np.sin(t), r[:, 0] * np.sin(t) + r[:, 1] * np.cos(t)], 1); g = (Q[:, 1] - .12) * .9 + (.68 - Q[:, 2]) * .43; print('g     left   right  difference')
for a in np.arange(.04, .40, .02):
    s = Q[(g >= a) & (g < a + .02) & (Q[:, 2] > .42), 0]
    if len(s): l, r_ = np.quantile(s, .995), np.quantile(s, .005); print(f'{a:.2f} {l:+.3f} {r_:+.3f} {l + r_:+.3f}')
