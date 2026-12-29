"""Hair strands vs garments: count strand points inside the garment shell and write the shell grid (Blender python, numpy).

    blender -b --factory-startup --python SkillPackages/pn-character-parts/scripts/PNGroomGarmentShellV001.py --         <strands.bin (UPNGroomEditLibrary.ExportStrands)> <garments dir (*.garment.json)> <out shell.json> [Garment,Garment] [hang_from_cm]

Why (2026-11-22): the long hair was shaped against the body; a cloak and shoulder cape were added over it and 72% of the
strands had points inside them (user: hair and cloak overlap). The shell is the largest garment radius per (azimuth 6 deg,
height 2 cm) about the mesh origin. Below hang_from_cm a simulated cloak hangs about straight down from its widest
pinned row, so the shell there is that row's radius + 1 cm instead of the flared rest shape. The shell JSON feeds
ExtendStrandsLayered ("shell": {"file", "margin_cm"}), which pushes strand points outside it.
"""
import sys, struct, json, glob, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
hair_bin, garments_dir, out_grid = argv[0], argv[1], argv[2]
NAMES = argv[3].split(',') if len(argv) > 3 else ['Cloak', 'Mantle']
HANG = float(argv[4]) if len(argv) > 4 else 128.0
AZ, ZS, Z0, NZ = 6.0, 2.0, 60.0, 55
grid = np.zeros((int(360 / AZ), NZ))
for path in glob.glob(garments_dir + '/*.garment.json'):
    d = json.load(open(path, encoding='utf-8'))
    if d['garment'] not in NAMES: continue
    v = np.array(d['verts'], dtype=float)
    if np.abs(v).max() < 10: v = v * 100.0
    a = (np.degrees(np.arctan2(v[:, 0], v[:, 1])) % 360.0 / AZ).astype(int) % grid.shape[0]
    z = ((v[:, 2] - Z0) / ZS).astype(int)
    r = np.hypot(v[:, 0], v[:, 1])
    ok = (z >= 0) & (z < NZ)
    np.maximum.at(grid, (a[ok], z[ok]), r[ok])
    print(d['garment'], 'verts', len(v), 'z %.0f..%.0f' % (v[:, 2].min(), v[:, 2].max()), 'r max %.0f' % r.max())
# fill small holes along azimuth
for _ in range(2):
    left, right = np.roll(grid, 1, 0), np.roll(grid, -1, 0)
    grid = np.where(grid == 0, np.maximum(left, right) * ((left > 0) & (right > 0)), grid)
hang = int((HANG - Z0) / ZS)
top = grid[:, hang:].max(axis=1)
for zi in range(hang):
    grid[:, zi] = np.where(grid[:, zi] > 0, np.minimum(grid[:, zi], top + 1.0), 0.0)
b = open(hair_bin, 'rb').read(); o = 0
(count,) = struct.unpack_from('<i', b, o); o += 4
inside = total = strands_in = strands = 0; worst = 0.0; byz = {}
for _ in range(count):
    g, guide, n = struct.unpack_from('<iii', b, o); o += 12
    p = np.frombuffer(b, dtype='<f4', count=n * 3, offset=o).reshape(n, 3); o += n * 12
    if guide: continue
    a = (np.degrees(np.arctan2(p[:, 0], p[:, 1])) % 360.0 / AZ).astype(int) % grid.shape[0]
    z = ((p[:, 2] - Z0) / ZS).astype(int)
    ok = (z >= 0) & (z < NZ)
    shell = np.where(ok, grid[a, np.clip(z, 0, NZ - 1)], 0.0)
    depth = np.where(shell > 0, shell - np.hypot(p[:, 0], p[:, 1]), -1.0)
    m = depth > 0.0
    inside += int(m.sum()); total += n; strands += 1; strands_in += int(m.any()); worst = max(worst, float(depth.max()))
    for zz in np.unique(z[m]): byz[int(zz)] = byz.get(int(zz), 0) + int((z[m] == zz).sum())
print('hair strands %d, with points inside the cloak/mantle shell %d (%.0f%%); points inside %d of %d (%.0f%%); deepest %.1f cm' % (
    strands, strands_in, 100.0 * strands_in / strands, inside, total, 100.0 * inside / total, worst))
print('inside points by height (cm):', {int(Z0 + k * ZS): v for k, v in sorted(byz.items()) if v > 2000})
json.dump(dict(az_step=AZ, z0=Z0, z_step=ZS, radius=[[round(float(x), 2) for x in row] for row in grid]), open(out_grid, 'w'))
