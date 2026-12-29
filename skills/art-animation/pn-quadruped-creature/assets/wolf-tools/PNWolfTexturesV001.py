# Wolf textures from the raw bakes: shoulder colour border cross-faded, fur strands added along the painted hair, tear stains, cracked nose, lips, scar, ribs.
#   python PNWolfTexturesV001.py <GameV001 dir> <body|head>          (numpy and Pillow; writes GameV001/Textures/T_PNWolf_<Part>_BC, _N (DirectX), _ORM)
# Arrays keep Blender's order: row 0 is the bottom of the picture. Colours are stored sRGB values 0..1.
import sys, time, numpy as np
from pathlib import Path
from PIL import Image
G, part = Path(sys.argv[1]), sys.argv[2]; T0 = time.time(); B = G / 'Bake'; f4 = np.float32; say = lambda *a: print(part, *a, round(time.time() - T0, 1), 's', flush=True)
load = lambda n: np.load(B / f'{part}_{n}.npy').astype(f4); pos = load('pos')[:, :, :3]; M = np.abs(pos).sum(2) > 1e-6; lab = np.where(M, load('geo')[:, :, 0].round(), -1).astype(np.int8); S = M.shape[0]
TORSO, TAIL, FL, FR, HL, HR, SOLE, HEAD, EARL, EARR, POCKET, SOCKET = range(12); X, Y, Z = pos[:, :, 0], pos[:, :, 1], pos[:, :, 2]
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); mix = lambda a, b, t: a + (np.asarray(b, f4) - a) * t[..., None]
def box(a, r):                                                                 # box blur, edges clamped
    for ax in (0, 1):
        a = np.moveaxis(a, ax, 0); p = np.concatenate([np.repeat(a[:1], r + 1, 0), a, np.repeat(a[-1:], r, 0)]); c = np.cumsum(p, 0, dtype=np.float64 if r > 8 else f4); a = np.moveaxis(((c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)).astype(f4), 0, ax)
    return a
def blur(a, r, m=None):                                                        # two boxes, only over covered texels
    m = M if m is None else m; w = box(box(m.astype(f4), r), r); v = a * (m[..., None] if a.ndim == 3 else m); v = box(box(v, r), r); return v / np.maximum(w[..., None] if a.ndim == 3 else w, 1e-4)
def fill(a, m, n=0):                                                           # holes and the space between islands: averages of ever larger blocks, sharpest available first
    sq = a.ndim == 2; v = (a[..., None] if sq else a) * m[..., None]; w = m.astype(f4)[..., None]; lv = [(v, w)]
    while lv[-1][0].shape[0] > 1: v, w = lv[-1]; h = v.shape[0] // 2; lv.append((v.reshape(h, 2, h, 2, -1).sum((1, 3)), w.reshape(h, 2, h, 2, 1).sum((1, 3))))
    r = lv[-1][0] / np.maximum(lv[-1][1], 1e-9)
    for v, w in lv[-2::-1]: r = np.repeat(np.repeat(r, 2, 0), 2, 1); r = np.where(w > 0, v / np.maximum(w, 1e-9), r)
    r = r.astype(f4); return r[..., 0] if sq else r
def hashn(ix, iy, iz, s): h = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + s * 974711) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; return ((h ^ (h >> 16)) & 0xffff).astype(f4) / 65535
def noise3(p, cell, seed=0):                                                   # smooth 3D value noise, 0..1, over covered texels
    q = p / cell; i = np.floor(q).astype(np.int64); f = (q - i).astype(f4); f = f * f * (3 - 2 * f); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1): out = out + hashn(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed) * (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
    return out
PM = pos[M]; full = lambda v: (lambda a: (a.__setitem__(M, v), a)[1])(np.zeros(M.shape, f4)); 
def N3(c, s=0):
    k = 4 if c / (1 / 136 / 24) > 40 * 4096 / S else 1                          # wide noise is worked out on every fourth texel
    if k == 1: return full(noise3(PM, c, s))
    q = M[::k, ::k]; v = np.zeros(q.shape, f4); v[q] = noise3(pos[::k, ::k][q], c, s); return box(np.repeat(np.repeat(fill(v, q), k, 0), k, 1), k // 2)
# 1. colour: the unmirrored scan takes over on the right shoulder, over a wide band with a ragged edge
A, Bc = load('colorA'), load('colorB'); okA, okB = (A[:, :, 3] > .5) & M, (Bc[:, :, 3] > .5) & M; A, Bc = A[:, :, :3], Bc[:, :, :3]
n_ = N3(.018, 1) * .6 + N3(.006, 2) * .4; g = (Y - .12) * .9 + (.68 - Z) * .43; er = okB | ~M      # both scans carry the corrected tone already (they share one material)
for _ in range(6): er &= np.roll(er, 1, 0) & np.roll(er, -1, 0) & np.roll(er, 1, 1) & np.roll(er, -1, 1)          # not right up to the rim of what the second scan reaches
wB = blur(er.astype(f4), max(2, S // 400)) * okB; wB = ss(wB, .35, .95) * ss(g + (n_ - .5) * .07, .185, .275) * (X < .004); both = okA & okB
dl = blur((A - Bc) * both[..., None], S // 100, both & (g > .16) & (g < .34)) if (both & (g > .16) & (g < .34)).any() else 0; Bm = np.clip(Bc + dl * (1 - ss(g, .24, .40))[..., None], 0, 1)      # broad colour difference carried away from the border
C = np.where(okA[..., None], A, Bc); C = C + (Bm - C) * wB[..., None]; C = fill(C, okA | okB, 30) * M[..., None]; say('colour joined, second scan used on', round(float((wB > .5)[M].mean()), 3))
# 2. closer to the chosen picture: darker charcoal, warmer rust, chalk-white band
L = C @ np.array([.30, .59, .11], f4); sat = C - L[..., None]; warm = np.clip((C[:, :, 0] - C[:, :, 2]) * 4.5, 0, 1); Ln = np.interp(L, [0, .12, .25, .38, .55, .75, 1], [0, .085, .185, .315, .535, .775, 1]).astype(f4); C = np.clip(Ln[..., None] + sat * (1.12 + .42 * warm * (1 - ss(L, .45, .65)))[..., None], 0, 1)
bl = N3(.05, 11) * .6 + N3(.02, 12) * .4 - .5; C = np.clip(C * (1 + np.stack([bl * .26, bl * .20, bl * .12], 2)), 0, 1); say('graded')              # broad uneven patches, different on both sides
# 3. fur: direction from the painted hair itself, noise drawn out along it
L = C @ np.array([.30, .59, .11], f4); Ls = blur(L, 1); gy, gx = np.gradient(Ls); inside = blur(M.astype(f4), 3, np.ones_like(M)) > .999; gx *= inside; gy *= inside; r = max(4, S // 340); Jxx, Jyy, Jxy = blur(gx * gx, r), blur(gy * gy, r), blur(gx * gy, r); an = .5 * np.arctan2(2 * Jxy, Jxx - Jyy) + np.pi / 2; dx, dy = np.cos(an).astype(f4), np.sin(an).astype(f4)
rg = np.random.default_rng(7); W = rg.random((S, S), f4); iy, ix = np.nonzero(M); acc = np.zeros(len(iy), f4); D0x, D0y = dx[M], dy[M]
for sg in (1, -1):
    px, py, vx, vy = ix.astype(f4), iy.astype(f4), D0x * sg, D0y * sg
    for k in range(7): px += vx; py += vy; j, i = np.clip(px + .5, 0, S - 1).astype(np.int32), np.clip(py + .5, 0, S - 1).astype(np.int32); acc += W[i, j]; nx, ny = dx[i, j], dy[i, j]; s = np.sign(nx * vx + ny * vy); s[s == 0] = 1; vx, vy = nx * s, ny * s
acc = (acc - acc.mean()) / acc.std(); hair = full(np.clip(acc, -2.6, 2.6)); say('hair drawn')
skin = np.isin(lab, (POCKET, SOCKET, SOLE)).astype(f4); H = np.zeros((S, S), f4); rough = np.full((S, S), .80, f4)                                         # skin: 1 where no fur grows
def path(U, V, pts, wd):                                                       # distance to a poly-line in units of its width there; t = 0..1 along it
    pts = np.asarray(pts, f4); wd = np.asarray(wd, f4); best = np.full(U.shape, 1e9, f4); tt = np.zeros(U.shape, f4); n = len(pts) - 1
    for i in range(n): a, b = pts[i], pts[i + 1]; e = b - a; t = np.clip(((U - a[0]) * e[0] + (V - a[1]) * e[1]) / (e @ e), 0, 1); d = np.hypot(U - a[0] - t * e[0], V - a[1] - t * e[1]) / (wd[i] + (wd[i + 1] - wd[i]) * t); k = d < best; best = np.where(k, d, best); tt = np.where(k, (i + t) / n, tt)
    return best, tt
if part == 'head':
    n1, n2 = N3(.0022, 21), N3(.0009, 22); c45 = np.float32(np.sqrt(.5)); front = (Y < .06) & (Z > .50); eye = {}
    for sd in (1, -1):                                                          # the plane that looks at each eye from 45 degrees, thousandths
        U = ((X * sd - .036) * c45 + (Y - .0123) * c45) * 1e3; V = (Z - .655) * 1e3; near = front & (X * sd > .012) & (lab != POCKET); eye[sd] = (U, V, near)
        st = np.zeros((S, S), f4)                                               # tear stains: two on the left, longer; on the right one long, one short
        for pts, wd in ([([(-5.4, -10), (-8, -17), (-9.6, -28), (-10.4, -41), (-10, -54)], (2.4, 2.0, 1.5, 1.1, .3)), ([(3.5, -11.5), (4.4, -21), (3.6, -33), (4.8, -47), (6.6, -60)], (2.2, 1.7, 1.5, 1.2, .3)), ([(8, -9), (9.6, -17), (9.2, -25)], (1.3, 1.0, .3))] if sd == 1 else [([(-5.4, -10), (-8.6, -18), (-11, -30), (-12.4, -45), (-11.6, -60)], (2.6, 2.1, 1.7, 1.2, .3)), ([(2.5, -11.5), (2.6, -20), (4.2, -29), (4.6, -38)], (2.0, 1.5, 1.1, .3))]):
            d, t = path(U + (n1 - .5) * 2.6, V, pts, wd); st = np.maximum(st, (1 - ss(d + (n2 - .5) * .9 + (hair * .10), .45, 1.35)) * (1 - .35 * t) * near)
        C = mix(C, C * np.array([.20, .17, .165], f4) + .012, st * .93); rough = rough - .34 * st
        rimd, _ = path(U, V, [(-5.6, -9.5), (-4.2, -6.2), (-2.2, -3.5), (.4, -2.1), (3.4, -1.7), (6.4, -2.1), (9.4, -3.2), (12, -5.2), (10.2, -7.6), (7, -10.1), (3.2, -11.6), (-1.2, -11.8), (-5.6, -9.5)], [1.] * 13); e_ = (1 - ss(rimd + (n1 - .5) * 1.2, 1.3, 4.2)) * near * (Y > -.02); C = mix(C, (.040, .032, .030), e_ * .94); skin = np.maximum(skin, 1 - ss(rimd, .8, 2.) * 1. if False else (1 - ss(rimd, .8, 2.)) * near); rough = np.where((rimd < 1.8) & near, .32, rough)
    U, V, near = eye[-1]; dA, tA = path(U + (n1 - .5) * 1.2, V, [(-1.5, 22), (1.2, 12), (2.6, 3.5)], (.7, 1.1, .8)); dB, tB = path(U + (n1 - .5) * 1.2, V, [(6.0, -13), (9.0, -22), (13.5, -33), (15.5, -40)], (.9, 1.2, .9, .4)); d = np.minimum(dA, dB); sc = (1 - ss(d, .7, 1.5)) * near          # old scar over the right eye: the face is no longer its own mirror image
    C = mix(C, np.array([.40, .285, .255], f4) * (1 + (n2 - .5)[..., None] * .35), sc * .9); C = mix(C, C * .62, ((1 - ss(np.abs(d - 2.0), .2, 1.0)) * near) * .55); skin = np.maximum(skin, sc); H -= sc * 2.2; rough = rough - .22 * sc
    e = np.sqrt((X / .0225) ** 2 + ((Y + .0590) / .0140) ** 2 + ((Z - .5615) / .0125) ** 2) + (n1 - .5) * .10; nose = (1 - ss(e, .93, 1.05)) * (Y < -.046) * (Z > .5475)                                                                                     # nose leather: pale crust split by dark cracks
    k = np.nonzero(nose > .01); p = pos[k]; cell = .0062; q = p / cell + (np.stack([noise3(p, .006, 31), noise3(p, .006, 32), noise3(p, .006, 33)], 1) - .5) * 1.5 + (np.stack([noise3(p, .0016, 35), noise3(p, .0016, 36), noise3(p, .0016, 37)], 1) - .5) * .35; b0 = np.floor(q).astype(np.int64); f1 = np.full(len(p), 9., f4); f2 = f1.copy()
    for ax in (-1, 0, 1):
        for ay in (-1, 0, 1):
            for az in (-1, 0, 1): c = b0 + [ax, ay, az]; pt = c + np.stack([hashn(c[:, 0], c[:, 1], c[:, 2], s) for s in (41, 42, 43)], 1); d = np.linalg.norm(q - pt, axis=1).astype(f4); f2 = np.where(d < f1, f1, np.minimum(f2, d)); f1 = np.minimum(f1, d)
    cr = (1 - ss(f2 - f1, .015, .075)) * (.35 + .65 * ss(noise3(p, .009, 38), .3, .65)); w = nose[k]; crust = np.array([.300, .270, .262], f4) * (.72 + .30 * noise3(p, .0014, 34) + .26 * noise3(p, .008, 39))[:, None]; col = crust * (1 - cr)[:, None] + np.array([.045, .036, .036], f4) * cr[:, None]; C[k] += (col - C[k]) * w[:, None]; H[k] -= cr * 2.6 * w; skin[k] = np.maximum(skin[k], w); rough[k] = rough[k] * (1 - w) + (.50 - .10 * cr) * w
    import json; UP = [(-.045, .5368), (-.035, .5371), (-.03, .5380), (-.025, .5395), (-.02, .5420), (-.015, .5450), (-.01, .5488), (-.005, .5525), (0, .5560), (.005, .5595), (.01, .5630), (.015, .5658), (.018, .5668), (.0212, .5662)]; LO = [(-.0275, .5270), (-.0235, .5282), (-.018, .5308), (-.012, .5338), (-.006, .5370), (0, .5410), (.006, .5445), (.012, .5485), (.0165, .5525), (.0195, .5580), (.0212, .5662)]
    d = np.minimum(path(Y, Z, UP, [.001] * len(UP))[0], path(Y, Z, LO, [.001] * len(LO))[0]); lipm = (1 - ss(d + (n1 - .5) * 2.2, 1.2, 3.4)) * (lab == HEAD) * (Y < .03) * (Z < .575); C = mix(C, np.array([.062, .048, .048], f4) * (1 + (n2 - .5)[..., None] * .5), lipm * .95); skin = np.maximum(skin, lipm); rough = rough * (1 - lipm) + .34 * lipm
    k = lab == POCKET; dp = ss(Y, -.03, .045); C[k] = (np.array([.235, .105, .105], f4) * (1 - dp[k])[:, None] + np.array([.055, .022, .024], f4) * dp[k][:, None]) * (.75 + .5 * n1[k])[:, None]; rough[k] = .30; C[lab == SOCKET] = (.035, .018, .018); rough[lab == SOCKET] = .4
else:                                                                           # ribs: thin fur over the cage, light ridges and dark hollows, both flanks
    nb, nf = N3(.045, 51), N3(.010, 52); q = np.abs(X); el = ((Y - .555) / .165) ** 2 + ((Z - .505) / .085) ** 2 + (nb - .5) * 1.1 + (nf - .5) * .5; zone = (1 - ss(el, .30, 1.15)) * (q > .045) * (lab == TORSO); ph = (Y + (Z - .50) * .42 + (Z - .50) ** 2 * 1.4) / .0315; rib = .5 + .5 * np.cos(2 * np.pi * ph); rib = ss(rib, .15, .85)
    C = mix(C, np.array([.40, .355, .335], f4) * (.80 + .35 * nf[..., None]), zone * rib * (.16 + .34 * nb)); C = mix(C, C * .60, zone * (1 - rib) * (.14 + .36 * nb)); H += blur(rib * zone, 6) * 11.; hair *= 1 - .35 * zone
    say('ribs on', round(float((zone > .3)[M].mean()), 3)); k = lab == SOLE; C[k] = C[k] * .45 + np.array([.045, .038, .036], f4); rough[k] = .7
fur = 1 - np.clip(skin, 0, 1); L = C @ np.array([.30, .59, .11], f4); C = np.clip(C * (1 + hair * .085 * fur)[..., None], 0, 1); hp = np.clip((L - blur(L, 3)) * fur, -.12, .12)
# 4. normal: baked form plus strand relief
N = load('normal')[:, :, :3] * 2 - 1; bad = (N[:, :, 2] < .35) | ~M; N[bad] = (0, 0, 1); say('unusable normals replaced', round(float(((bad) & M).sum() / M.sum()), 5)); H = H + hair * .42 * fur + hp * 14.; H = fill(H, M, 6); hy, hx = np.gradient(H); N[:, :, 0] -= hx * .42; N[:, :, 1] -= hy * .42; N /= np.linalg.norm(N, axis=2, keepdims=True); N[~M] = (0, 0, 1)
ao = load('ao')[:, :, 0]; ao = blur(np.clip(ao * 1.05, 0, 1), 1); C = C * (.62 + .38 * ss(ao, 0, .75))[..., None]; rough = np.clip(rough + hair * .02, .2, .95)
pad = 24 if part == 'body' else 16; out = G / 'Textures'; out.mkdir(exist_ok=True)
def save(a, n): Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + .5).astype(np.uint8)).save(out / f'T_PNWolf_{part.capitalize()}_{n}.png', compress_level=3)
save(fill(C, M, pad), 'BC'); Nd = N * [1, -1, 1] * .5 + .5; save(Nd.astype(f4), 'N'); save(fill(np.stack([ao, rough, np.zeros_like(ao)], 2), M, pad), 'ORM'); np.save(B / f'{part}_skin.npy', skin.astype(np.float16)); say('saved')
