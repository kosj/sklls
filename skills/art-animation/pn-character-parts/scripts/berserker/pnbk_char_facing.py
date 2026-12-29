# Triangles that face the wrong way: the game draws no back faces, so each is a black hole in the skin (seen on the chest, capture-face86, 2026-12-26).
#   blender -b --factory-startup -P <this> -- --blend <rig .blend> --out <rig .blend>
# A welded surface runs every inner edge once in each direction. Triangles are walked across edges with exactly two of them; inside each connected piece the smaller
# share that runs the other way round is turned. Picture places go with the corners, normals stay with the points and are turned out where they looked in.
import bpy, sys, numpy as np
from mathutils import kdtree, Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
def arg(n, d=None): return argv[argv.index(n) + 1] if n in argv else d
bpy.ops.wm.open_mainfile(filepath=arg('--blend')); o = bpy.data.objects['PNBK_Body']; me = o.data; nv, nf, nl = len(me.vertices), len(me.polygons), len(me.loops)
def get(c, k, n, t=np.float32): a = np.empty(n, t); c.foreach_get(k, a); return a
tot = get(me.polygons, 'loop_total', nf, np.int32); assert (tot == 3).all(), 'triangles only'
base = me.shape_keys.key_blocks[0].data if me.shape_keys else me.vertices; p = get(base, 'co', nv * 3).reshape(-1, 3).astype(float); T = get(me.loops, 'vertex_index', nl, np.int32).reshape(-1, 3); cn = get(me.corner_normals, 'vector', nl * 3).reshape(-1, 3, 3).astype(float)
w = np.unique(np.round(p / 1e-5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)
# a patch that was laid into a hole a tenth of a millimetre off has points of its own: open edges within GAP of each other count as one
GAP = .00035; Q = w[T]; e = np.sort(np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 0]]]), 1); e = e[e[:, 0] != e[:, 1]]; key = e[:, 0].astype(np.int64) * (int(w.max()) + 1) + e[:, 1]; _, at, c = np.unique(key, return_index=True, return_counts=True); rim = np.unique(e[at[c == 1]]); pos = np.zeros((int(w.max()) + 1, 3)); pos[w] = p
kd = kdtree.KDTree(len(rim)); [kd.insert(pos[v], i) for i, v in enumerate(rim)]; kd.balance(); to = np.arange(int(w.max()) + 1)
for i, v in enumerate(rim):
    near = min((int(rim[j]) for _, j, _ in kd.find_range(pos[v], GAP)), default=int(v)); to[v] = min(near, int(v))
while (to[to] != to).any(): to = to[to]
print('PNBK_FACING open points', len(rim), 'joined', int((to != np.arange(len(to))).sum())); w = to[w]; Q = w[T]; ok = (Q[:, 0] != Q[:, 1]) & (Q[:, 1] != Q[:, 2]) & (Q[:, 2] != Q[:, 0])
E = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 0]]]); ti = np.tile(np.arange(nf), 3); keep = ok[ti]; E, ti = E[keep], ti[keep]; up = E[:, 0] < E[:, 1]; key = E.min(1).astype(np.int64) * (int(w.max()) + 1) + E.max(1)
s = np.argsort(key, kind='stable'); u, at, c = np.unique(key[s], return_index=True, return_counts=True); at = at[c == 2]; a, b = s[at], s[at + 1]; A, B_, odd = ti[a], ti[b], (up[a] == up[b]).astype(np.int8)
# parity by label spreading with pointer jumping: root and side of every triangle
root = np.arange(nf); side = np.zeros(nf, np.int8)
while True:
    ra, rb = root[A], root[B_]; d = ra != rb
    if not d.any(): break
    hi, lo = np.maximum(ra, rb)[d], np.minimum(ra, rb)[d]; sg = (side[A] ^ side[B_] ^ odd)[d]; first = np.unique(hi, return_index=True); par = np.arange(nf); ps = np.zeros(nf, np.int8); par[first[0]] = lo[first[1]]; ps[first[0]] = sg[first[1]]
    while True:
        g = par[par]
        if (g == par).all(): break
        ps = ps ^ ps[par]; par = g
    side = side ^ ps[root]; root = par[root]
area = np.linalg.norm(np.cross(p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]]), axis=1); one = np.bincount(root, area * (side == 1), nf); zero = np.bincount(root, area * (side == 0), nf); turn = ok & np.where(side == 1, one[root] < zero[root], zero[root] < one[root]) & (one[root] != zero[root])
# the smaller share is not always the wrong one: a patch is turned only when there is more free room on the side it will face (rays, area-weighted, patch by patch)
i = np.nonzero(turn)[0]; lab = np.arange(nf); k = turn[A] & turn[B_] & (odd == 0); a_, b_ = A[k], B_[k]
while True:
    m = np.minimum(lab[a_], lab[b_]); new = lab.copy(); np.minimum.at(new, a_, m); np.minimum.at(new, b_, m)
    if (new == lab).all(): break
    lab = new
tree = BVHTree.FromPolygons(p.tolist(), T.tolist()); nrm = np.cross(p[T[i, 1]] - p[T[i, 0]], p[T[i, 2]] - p[T[i, 0]]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12); mid = p[T[i]].mean(1); room = np.zeros((len(i), 2))
for j in range(len(i)):
    for q, sign in enumerate((1., -1.)): hit = tree.ray_cast(Vector(mid[j] + nrm[j] * sign * .0005), Vector(nrm[j] * sign), .3); room[j, q] = hit[3] if hit[3] is not None else .3
gain = np.bincount(lab[i], area[i] * (room[:, 1] - room[:, 0]), nf); left = turn & (gain[lab] <= 0); turn &= ~left; print('PNBK_FACING left as they were', int(left.sum()), 'in patches', len(np.unique(lab[left])), ', turned patches', len(np.unique(lab[turn])))
print('PNBK_FACING pieces', len(np.unique(root)), 'triangles to turn', int(turn.sum()), 'area cm2', round(float(area[turn].sum() / 2 * 1e4), 2), 'edges still against each other', int(((side[A] ^ side[B_] ^ odd) == 1).sum()))
for f in np.nonzero(turn)[0]: me.polygons[int(f)].flip()
me.update(); T2 = get(me.loops, 'vertex_index', nl, np.int32).reshape(-1, 3); assert (np.sort(T2, 1) == np.sort(T, 1)).all()
order = (T2[:, :, None] == T[:, None, :]).argmax(2); n2 = np.take_along_axis(cn, order[:, :, None], 1); g = np.cross(p[T2[:, 1]] - p[T2[:, 0]], p[T2[:, 2]] - p[T2[:, 0]]); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)
inn = turn & (np.einsum('nki,ni->n', n2, g) < 0); n2[inn] = -n2[inn]; print('PNBK_FACING normals that looked in', int(inn.sum()))
# the turned triangles take the normal of their welded points from the neighbours that were right
good = ok & ~turn; sm = np.zeros((int(w.max()) + 1, 3)); np.add.at(sm, w[T2[good]].reshape(-1), n2[good].reshape(-1, 3)); m = np.linalg.norm(sm, axis=1); r = np.nonzero(turn)[0]; k = w[T2[r]]; v = sm[k] / np.maximum(m[k], 1e-9)[:, :, None]; use = (m[k] > .1) & (np.einsum('nki,ni->nk', v, g[r]) > .2); n2[r] = np.where(use[:, :, None], v, n2[r])
n2 /= np.maximum(np.linalg.norm(n2, axis=2, keepdims=True), 1e-9); me.normals_split_custom_set(n2.reshape(-1, 3).tolist()); me.update(); bpy.ops.wm.save_as_mainfile(filepath=arg('--out'), compress=True); print('PNBK_FACING done')
