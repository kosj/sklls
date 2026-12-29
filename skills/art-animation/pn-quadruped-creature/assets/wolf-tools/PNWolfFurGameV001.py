# Prepares the accepted wolf fur (PNWolf_Fur.npz, not changed) for the game: two groups (coat, mane) and hair cards made from the same strands.
#   python PNWolfFurGameV001.py <Wolf3DV001 dir> [fur folder = FurV001, FurV001/Boss for the pack leader]
# Out, next to the fur: PNWolf_FurGame.usda (same strands, primvars:groom_group_id 0 coat / 1 mane, primvars:groom_ao the shade the fur throws on itself), PNWolf_Cards.json (vertices, uv, triangles in
# Unreal component space, cm), GameV001/Textures/T_PNWolf_{Body,Head}_FurShade.png (the fur's shade on the skin), T_PNWolfCards_Coverage.png, T_PNWolfCards_Attributes.png, PNWolf_FurGame.json (numbers).
import json, sys, time
import numpy as np
from PIL import Image
SRC = sys.argv[1].replace('\\', '/').rstrip('/'); FUR = SRC + '/' + (sys.argv[2].strip('/') if len(sys.argv) > 2 else 'FurV001') + '/'; CM = 113.6; T0 = time.time()
z = np.load(FUR + 'PNWolf_Fur.npz'); Q, L, cl, hd = z['Q'].astype(float), z['length'].astype(float), z['clump'], z['head']; N, K = Q.shape[:2]
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9); R = np.random.default_rng(11)
# groups: a clump goes to one group as a whole, so that no tuft is torn when the mane moves. The head, the rump and the tail stay with the coat.
order = np.argsort(cl, kind='stable'); u, first, count = np.unique(cl[order], return_index=True, return_counts=True); members = [order[a:a + c] for a, c in zip(first, count)]
mane = np.zeros(N, int)
for m in members: mane[m] = np.median(L[m]) > 3.5 and hd[m].mean() < .5 and np.median(Q[m, 0, 1]) < 62      # neck, shoulders and the front of the back (front is -Y); long hair on rump and tail would be torn along when a clip changes at once
# skin normal at every root, from the rest mesh
r = np.load(SRC + '/RigV001/PNWolf_RiggedV001.npz'); P, F = r['P'] * CM, r['F'].astype(int); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); VN = np.zeros_like(P); [np.add.at(VN, F[:, k], fn) for k in range(3)]; VN = unit(VN)
def normal(X, step=256):
    out = np.empty_like(X); P32 = P.astype(np.float32); s = (P32 ** 2).sum(1)
    for a in range(0, len(X), step): q = X[a:a + step].astype(np.float32); out[a:a + step] = VN[np.argmin(s[None] - 2 * q @ P32.T, 1)]
    return out
# the shade of the fur on itself, for every point of every strand: how much of the sky over the skin is still seen through the fur around it. The engine would work
# this out live from voxels (3 to 5 ms a frame for five wolves); stored with the strands it costs nothing and touches no other character's hair.
CELL, KAPPA, REACH = .4, 1.0, 5.; wd = z['rad'][:, 1:].astype(float) * 2; seg = np.linalg.norm(np.diff(Q, axis=1), axis=2); lo = Q.min((0, 1)) - 1; dim = np.ceil((Q.max((0, 1)) + 1 - lo) / CELL).astype(int); dens = np.zeros(int(np.prod(dim)), np.float32)
cell = lambda X: np.ravel_multi_index(np.clip(((X - lo) / CELL).astype(int), 0, dim - 1).reshape(-1, 3).T, dim)
for f in (1 / 6, .5, 5 / 6): np.add.at(dens, cell(Q[:, :-1] + (Q[:, 1:] - Q[:, :-1]) * f), (seg * wd / 3).ravel())
dens *= KAPPA / CELL ** 3
def shade(X, nr):      # X: points in rows, every row with one normal
    h = np.abs(nr[:, 2:]) > .9; tx = unit(np.cross(nr, np.where(h, [1., 0, 0], [0, 0, 1.]))); ty = np.cross(nr, tx); sky, wsum = np.zeros(X.shape[:2]), 0.
    for el, n, w in ((90, 1, 1.), (55, 5, .82), (25, 7, .42)):
        for j in range(n):
            az = 2 * np.pi * (j + .3) / n; e = np.radians(el); d = nr * np.sin(e) + (tx * np.cos(az) + ty * np.sin(az)) * np.cos(e); tau = np.zeros(X.shape[:2])
            for q in np.arange(CELL, REACH, CELL): tau += dens[cell(X + d[:, None] * q)].reshape(X.shape[:2]) * CELL
            sky += w * np.exp(-tau); wsum += w
    return sky / wsum
AO = shade(Q, normal(Q[:, 0])); AO = np.clip(AO / np.percentile(AO, 85), .03, 1)      # hair that lies open keeps its accepted colour; never 0: the material raises it to a power
# the same for the skin under the fur (the voxels also threw the fur's shadow on it): one grey picture per skin material, white where the hair is too short to hide the skin
SK = shade(P[:, None], VN)[:, 0]; lc = lambda X: np.ravel_multi_index(np.clip(((X - lo) / 2).astype(int), 0, dim // 5).T, dim // 5 + 1); n_, l_ = (np.bincount(lc(Q[:, 0]), w_, int(np.prod(dim // 5 + 1))) for w_ in (None, L)); ln = (l_ / np.maximum(n_, 1))[lc(P)]
SK = 1 - (1 - SK) * np.clip((ln - 1.2) / 1.6, 0, 1); ed = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); ed = np.concatenate([ed, ed[:, ::-1]]); deg = np.bincount(ed[:, 0], minlength=len(P))
for _ in range(3): SK = .5 * SK + .5 * np.bincount(ed[:, 0], SK[ed[:, 1]], len(P)) / np.maximum(deg, 1)
uvf = np.load(SRC + '/GameV001/PNWolf_UnwrapV001.npz')['uv']; reg = r['region']; skin = {}
for name, size, parts in (('Body', 1024, range(6)), ('Head', 512, (7, 8, 9))):
    f = np.nonzero(np.isin(reg, parts))[0]; t = uvf[f] * size; e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; k = np.minimum(np.ceil(np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) * 4).astype(int) + 8, 4000); i = np.repeat(np.arange(len(f)), k); a, b = np.random.default_rng(3).random((2, len(i))); a, b = np.where(a + b > 1, 1 - a, a), np.where(a + b > 1, 1 - b, b)
    q = t[i, 0] + e1[i] * a[:, None] + e2[i] * b[:, None]; v = SK[F[f]][i]; v = v[:, 0] * (1 - a - b) + v[:, 1] * a + v[:, 2] * b; px = np.clip(size - 1 - q[:, 1].astype(int), 0, size - 1) * size + np.clip(q[:, 0].astype(int), 0, size - 1); c0, c1 = np.bincount(px, minlength=size * size).reshape(size, size).astype(float), np.bincount(px, v, size * size).reshape(size, size)
    for _ in range(24):      # grow over the edges of the islands, for the smaller mips
        hole = c0 == 0; g0, g1 = (sum(np.roll(np.where(hole, 0, m), sh, ax) for sh in (1, -1) for ax in (0, 1)) for m in (c0, c1)); c0, c1 = np.where(hole, g0, c0), np.where(hole, g1, c1)
    im = np.where(c0 > 0, c1 / np.maximum(c0, 1e-9), 1); Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).save(SRC + f'/GameV001/Textures/T_PNWolf_{name}_FurShade.png'); skin[name] = np.percentile(im[c0 > 0], [5, 50, 95]).round(3).tolist()
src = open(FUR + 'PNWolf_Fur.usda', encoding='utf-8').read(); key = ' float3[] primvars:groom_color'; assert src.count(key) == 1
open(FUR + 'PNWolf_FurGame.usda', 'w', encoding='utf-8', newline='\n').write(src.replace(key, f' int[] primvars:groom_group_id = [{",".join(map(str, mane.tolist()))}] (\n  interpolation = "uniform"\n )\n float[] primvars:groom_ao = [{",".join("%.3f" % v for v in AO.ravel())}] (\n  interpolation = "vertex"\n )\n' + key))
# cards: a ribbon along the middle of every tuft, as wide as the tuft; big tufts get several side by side. Very short hair stays in the skin texture.
PTS = [0, 2, 4, 6, 7]; TILES, PER = 8, 13; mid = [m[0] for m in members]; nr = dict(zip(mid, normal(Q[mid, 0]))); V, UV, TRI, GRP, wid = [], [], [], [], []
for m in members:
    ln = np.median(L[m])
    if ln < 1.15 or len(m) < 2: continue
    c = Q[m].mean(0); t = unit(np.gradient(c, axis=0)); n = nr[m[0]]; side = unit(np.cross(t, n)); a = R.normal(0, .22); side = unit(side * np.cos(a) + np.cross(t, side) * np.sin(a)); off = ((Q[m] - c) * side).sum(2)
    parts = max(1, round(len(m) / PER)); rank = np.argsort(np.argsort(off[:, 0])) * parts // len(m)
    for p in range(parts):
        g = m[rank == p]
        if not len(g): continue
        cc, o = Q[g].mean(0), ((Q[g] - Q[g].mean(0)) * side).sum(2); half = np.maximum(np.percentile(np.abs(o), 85, axis=0) * 1.15, .16 + .035 * ln); half = np.minimum(half, 1.5); half[-1] *= .75; tile = int(R.integers(TILES)); flip = R.random() < .5; base = len(V)
        for j, k in enumerate(PTS):
            for s in (0, 1): V.append(cc[k] + side[k] * half[k] * (2 * s - 1)); UV.append(((tile + (.03 + .94 * ((1 - s) if flip else s))) / TILES, j / (len(PTS) - 1) if j in (0, len(PTS) - 1) else PTS[j] / (K - 1)))
        for j in range(len(PTS) - 1): q = base + 2 * j; TRI += [(q, q + 1, q + 2), (q + 2, q + 1, q + 3)]
        GRP.append(int(mane[g[0]])); wid.append(half[2] * 2)
V = np.array(V); E = np.stack([-V[:, 1], -V[:, 0], V[:, 2]], 1)      # Unreal component space
json.dump(dict(v=np.round(E, 4).ravel().tolist(), uv=np.round(np.array(UV), 5).ravel().tolist(), tri=np.array(TRI).ravel().tolist(), group=GRP, per_card=[len(PTS) * 2, (len(PTS) - 1) * 2]), open(FUR + 'PNWolf_Cards.json', 'w'))
# the strands on the cards: 8 tiles of drawn hair, root at the top row. Coverage in R; attributes = root uv, position along the strand, seed.
W, H = 1024, 1024; S = 2; tw = W * S // TILES; cov = np.zeros((H * S, W * S), np.float32); seed = np.zeros_like(cov); yy = np.arange(H * S) / (H * S)
for t in range(TILES):
    for i in range(30):
        x0 = R.uniform(.07, .93); x1 = np.clip(.5 + (x0 - .5) * R.uniform(.55, 1.0) + R.normal(0, .05), .05, .95); bend = R.normal(0, .035); end = 1 - R.random() ** 2.2 * .42 if i > 4 else R.uniform(.93, .99); s = R.random(); x = (x0 + (x1 - x0) * yy ** 1.3 + bend * np.sin(yy * 3.1)) * tw + t * tw
        half = tw * R.uniform(.013, .021) * np.clip((end - yy) / .55, 0, 1) ** .55
        for d in range(-7, 8):
            xi = np.floor(x).astype(int) + d; a = np.clip(half + .5 - np.abs(xi + .5 - x), 0, 1) * (yy < end); ok = (xi >= t * tw) & (xi < (t + 1) * tw) & (a > cov[np.arange(H * S), np.clip(xi, 0, W * S - 1)]); rows = np.nonzero(ok)[0]; cov[rows, xi[rows]] = a[rows]; seed[rows, xi[rows]] = s
half = lambda A: A.reshape(H, S, W, S).mean((1, 3)); c = half(cov); sd = half(seed)
Image.fromarray((c * 255).astype(np.uint8)).save(FUR + 'T_PNWolfCards_Coverage.png')
at = np.zeros((H, W, 4), np.uint8); at[..., :2] = 128; at[..., 2] = (np.arange(H) / (H - 1) * 255).astype(np.uint8)[:, None]; at[..., 3] = np.maximum((sd * 255).astype(np.uint8), 1); Image.fromarray(at, 'RGBA').save(FUR + 'T_PNWolfCards_Attributes.png')
out = dict(strands=N, skin_shade=skin, shade_root_mid_tip=[round(float(AO[:, k].mean()), 3) for k in (0, K // 2, K - 1)], shade_percentiles=np.percentile(AO, [5, 50, 95]).round(3).tolist(), mane=int(mane.sum()), mane_tufts=int(sum(mane[m[0]] for m in members)), cards=len(GRP), mane_cards=int(sum(GRP)), triangles=len(TRI), card_width_cm=np.percentile(wid, [5, 50, 95]).round(2).tolist(), coverage=round(float((c > .33).mean()), 3), box=[E.min(0).round(2).tolist(), E.max(0).round(2).tolist()], seconds=round(time.time() - T0, 1)); json.dump(out, open(FUR + 'PNWolf_FurGame.json', 'w')); print(out)
