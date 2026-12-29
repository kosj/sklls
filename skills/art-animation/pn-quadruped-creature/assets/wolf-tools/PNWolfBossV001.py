# The pack leader's face: the accepted head texture with a whitened muzzle, chin and brow (same model, same fur; only colour and later size differ).
#   python PNWolfBossV001.py <Wolf3DV001 dir>
# Out: GameV001/Textures/T_PNWolf_HeadBoss_BC.png. The fur takes the same colours: PNWolfFurV001.py ... --head HeadBoss
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
SRC = sys.argv[1].replace('\\', '/').rstrip('/'); CM = 113.6; ss = lambda x, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - lo) / (hi - lo), 0, 1))
r = np.load(SRC + '/RigV001/PNWolf_RiggedV001.npz'); uv = np.load(SRC + '/GameV001/PNWolf_UnwrapV001.npz')['uv']; P, F, reg = r['P'] * CM, r['F'].astype(int), r['region']; nm = [str(q) for q in r['names']]; e = r['head'][nm.index('eye_l')] * CM; x, y, z = P.T
print('eye', e.round(1), 'nose y', y.min().round(1))
rng = np.random.default_rng(5); low = ss(e[2] - z, -.5, 3.5)      # 1 below the eyes
m = ss(e[1] - 1.0 - y, -2.2, 3.4) * (.38 + .52 * low)      # nose bridge half, sides and lips full, ending in front of the eyes
m = np.maximum(m, ss(e[2] - 5.5 - z, 0, 2) * ss(e[1] + 6 - y, 0, 5)); ax = np.abs(x); brow = np.exp(-(((ax - e[0] * 1.0) / 1.0) ** 2 + ((y - e[1] - 1.2) / 1.0) ** 2 + ((z - e[2] - 2.0) / .9) ** 2)); m = np.maximum(m, .6 * brow); m *= 1 - ss(2.7 - np.linalg.norm((P - np.array([0, -6.3, 63.7])) * (.9, 1, 1), axis=1), 0, .6)      # the nose itself stays black
im = Image.open(SRC + '/GameV001/Textures/T_PNWolf_Head_BC.png').convert('RGB'); W, H = im.size; mk = Image.new('L', (W // 2, H // 2), 0); d = ImageDraw.Draw(mk); head = np.nonzero(np.isin(reg, (7, 8, 9)))[0]
T = np.stack([uv[..., 0] * W / 2, (1 - uv[..., 1]) * H / 2], -1); fm = m[F].mean(1)
for f in head[np.argsort(fm[head])]: v = int(255 * fm[f]); d.polygon([tuple(q) for q in T[f]], fill=v, outline=v)
M = np.asarray(mk.filter(ImageFilter.GaussianBlur(W / 512)).resize((W, H), Image.BICUBIC), float) / 255; n = np.asarray(Image.fromarray((rng.random((H // 8, W // 8)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), float) / 255; M = np.clip(M * (.72 + .5 * n), 0, 1)[..., None]
A = np.asarray(im, float) / 255; lin = np.where(A <= .04045, A / 12.92, ((A + .055) / 1.055) ** 2.4); lum = lin.mean(-1, keepdims=True); keep = ss(lum, .012, .05)      # nose, lips and lid lines stay dark
soft = (np.asarray(Image.fromarray((np.sqrt(np.clip(lum[..., 0], 0, 1)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(W / 128)), float)[..., None] / 255) ** 2; det = np.clip(lum / np.maximum(soft, .004), .55, 1.5); white = np.array([.50, .465, .41]) * det ** 1.5
out = lin + (white - lin) * M * keep * .85; o = np.where(out <= .0031308, out * 12.92, 1.055 * np.clip(out, 0, 1) ** (1 / 2.4) - .055); Image.fromarray((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8)).save(SRC + '/GameV001/Textures/T_PNWolf_HeadBoss_BC.png'); print('size', im.size, 'whitened share', round(float((M > .5).mean()), 3))
