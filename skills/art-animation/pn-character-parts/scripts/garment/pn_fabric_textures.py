"""Tileable fabric textures for the garment master material (numpy only; run with Blender's bundled Python).

    "<Blender>/5.2/python/bin/python.exe" SkillPackages/pn-character-parts/scripts/garment/pn_fabric_textures.py --out <dir> [--size 1024]

Writes 8-bit PNGs (zlib, no PIL needed):
  T_PNFabric_Weave_N.png    twill weave tangent-space normal (one tile = `weave_threads` threads each way)
  T_PNFabric_Damask_M.png   tone-on-tone damask motif mask (R) for the outer cloth (period = one tile)
  T_PNFabric_Border_N.png   embroidered border normal: scrolls + beads along U, V = 0 at the hem edge .. 1 at the band top
  T_PNFabric_Border_M.png   border mask (R = thread coverage, G = edge cord, B = bead)
All deterministic (fixed formulas, no random seeds) so the same script reproduces the same textures.
"""
import argparse
import json
import math
import struct
import zlib
from pathlib import Path

import numpy as np


def write_png(path, rgb):
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    h, w, c = rgb.shape
    raw = b''.join(b'\x00' + rgb[y].tobytes() for y in range(h))
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    color_type = {3: 2, 4: 6}[c]
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, color_type, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
    Path(path).write_bytes(png)


def height_to_normal(height, strength):
    """Tileable central differences -> tangent normal (OpenGL-style Y up converted to DirectX by flipping G)."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    n = np.dstack([-dx, dy, np.ones_like(height)])     # DirectX convention (UE): green down
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return (n * 0.5 + 0.5) * 255.0


def weave(size, threads=48):
    """2/1 twill: warp/weft over-under with a diagonal shift; thread profile = sin bump."""
    u = np.arange(size)[None, :] / size * threads
    v = np.arange(size)[:, None] / size * threads
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - iu, v - iv
    warp_up = ((iu - iv) % 3) != 0          # warp on top two of three crossings (twill diagonal)
    warp = np.sin(np.pi * fu) ** 0.6 * (1.0 - 0.35 * np.cos(2 * np.pi * fv))
    weft = np.sin(np.pi * fv) ** 0.6 * (1.0 - 0.35 * np.cos(2 * np.pi * fu))
    return np.where(warp_up, 0.6 + 0.4 * warp, 0.6 + 0.4 * weft) * 0.5 + 0.25 * np.broadcast_to(warp_up, warp.shape)


def damask(size):
    """Symmetric floral medallion on a half-drop lattice (one tile), soft edges."""
    y, x = np.mgrid[0:size, 0:size] / size
    out = np.zeros((size, size))
    for cx, cy in ((0.5, 0.5), (0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)):
        dx, dy = x - cx, (y - cy) * 1.15
        r = np.hypot(dx, dy)
        a = np.arctan2(dy, dx)
        petals = 0.5 + 0.5 * np.cos(6 * a)
        rosette = np.clip(1.0 - np.abs(r - (0.12 + 0.05 * petals)) / 0.025, 0, 1)
        heart = np.clip(1.0 - r / 0.05, 0, 1)
        leaves = np.clip(1.0 - np.abs(r - 0.24 - 0.03 * np.cos(4 * a)) / 0.012, 0, 1) * (0.5 + 0.5 * np.cos(8 * a)) ** 2
        out = np.maximum(out, np.maximum(np.maximum(rosette, heart), leaves * 0.8))
    return out


def border(size_u, size_v):
    """Embroidered band: edge cords at both edges, running S-scrolls, beads between scrolls."""
    u = np.arange(size_u)[None, :] / size_u
    v = np.arange(size_v)[:, None] / size_v
    cord = np.clip(1 - np.abs(v - 0.08) / 0.05, 0, 1) + np.clip(1 - np.abs(v - 0.92) / 0.05, 0, 1)
    cord = cord * (0.75 + 0.25 * np.sin(2 * np.pi * u * 24 + v * 40) ** 2)      # twisted cord
    phase = 2 * np.pi * u * 2
    center = 0.5 + 0.22 * np.sin(phase)
    scroll = np.clip(1 - np.abs(v - center) / 0.06, 0, 1)
    curl_u = (u * 2) % 1.0
    curl = np.clip(1 - np.abs(np.hypot((curl_u - 0.25) * 2.0, (v - 0.5) * 1.2) - 0.18) / 0.03, 0, 1)
    curl2 = np.clip(1 - np.abs(np.hypot((curl_u - 0.75) * 2.0, (v - 0.5) * 1.2) - 0.18) / 0.03, 0, 1)
    bead_u = (u * 4) % 1.0
    bead = np.clip(1 - np.hypot((bead_u - 0.5) * 3.0, (v - 0.5) * 3.0) / 0.12, 0, 1)
    thread = np.clip(np.maximum(np.maximum(scroll, curl), curl2), 0, 1)
    return thread, np.clip(cord, 0, 1), bead


def _star(x, y, cx, cy, r, points=4, sharp=0.28):
    """Soft star mask: `points` rays of length r, waist `sharp`*r (tileable: distances wrap)."""
    dx = (x - cx + 0.5) % 1.0 - 0.5
    dy = (y - cy + 0.5) % 1.0 - 0.5
    d = np.hypot(dx, dy)
    a = np.arctan2(dy, dx)
    ray = np.abs(np.cos(points / 2.0 * a)) ** 6
    edge = r * (sharp + (1.0 - sharp) * ray)
    return np.clip((edge - d) / (0.012 * 0.5 + r * 0.15), 0, 1)


def stars(size, seed=11):
    """Gold star embroidery, one tile: R = stars (4- and 8-point) + thin constellation lines, G = seed dots."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size] / size
    big = [(0.22, 0.25, 0.085, 8), (0.72, 0.68, 0.07, 8)]
    mid = [(0.55, 0.2, 0.04, 4), (0.85, 0.3, 0.035, 4), (0.3, 0.72, 0.045, 4), (0.08, 0.6, 0.03, 4), (0.5, 0.9, 0.035, 4)]
    r = np.zeros((size, size))
    for cx, cy, rad, pts in big + mid:
        r = np.maximum(r, _star(x, y, cx, cy, rad, 4))
        if pts == 8:   # second, smaller cross rotated 45 deg + a ring
            dx = (x - cx + 0.5) % 1.0 - 0.5; dy = (y - cy + 0.5) % 1.0 - 0.5
            c, s_ = np.cos(np.pi / 4), np.sin(np.pi / 4)
            r = np.maximum(r, _star(dx * c - dy * s_ + 0.5, dx * s_ + dy * c + 0.5, 0.5, 0.5, rad * 0.6, 4))
            r = np.maximum(r, np.clip(1 - np.abs(np.hypot(dx, dy) - rad * 0.42) / 0.004, 0, 1) * 0.8)
    chain = [(0.22, 0.25), (0.55, 0.2), (0.85, 0.3), (0.72, 0.68), (0.3, 0.72), (0.08, 0.6)]
    for (ax, ay), (bx, by) in zip(chain, chain[1:]):
        px, py = x - ax, y - ay
        vx, vy = bx - ax, by - ay
        t = np.clip((px * vx + py * vy) / (vx * vx + vy * vy), 0, 1)
        dist = np.hypot(px - t * vx, py - t * vy)
        dash = (np.sin(t * np.hypot(vx, vy) * 260) > 0)
        r = np.maximum(r, np.clip(1 - dist / 0.0028, 0, 1) * dash * 0.7)
    g = np.zeros((size, size))
    for _ in range(46):
        cx, cy, rad = rng.random(), rng.random(), 0.004 + 0.006 * rng.random()
        dx = (x - cx + 0.5) % 1.0 - 0.5; dy = (y - cy + 0.5) % 1.0 - 0.5
        g = np.maximum(g, np.clip(1 - np.hypot(dx, dy) / rad, 0, 1))
    return r, g


def leather(size, seed=5):
    """Pebbled leather grain height (tileable): Voronoi-like cells from wrapped random points."""
    rng = np.random.default_rng(seed)
    n = 34
    pts = (np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2) + rng.random((n * n, 2))) / n
    y, x = np.mgrid[0:size, 0:size] / size
    cell = np.floor(np.stack([x, y], -1) * n).astype(int)
    best = np.full((size, size), 9.0); second = np.full((size, size), 9.0)
    grid = pts.reshape(n, n, 2)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            q = grid[(cell[..., 1] + oy) % n, (cell[..., 0] + ox) % n]
            dx = (x - q[..., 0] + 0.5) % 1.0 - 0.5; dy = (y - q[..., 1] + 0.5) % 1.0 - 0.5
            d = np.hypot(dx, dy) * n
            second = np.where(d < best, best, np.minimum(second, d)); best = np.minimum(best, d)
    return np.clip((second - best) * 1.6, 0, 1)        # 0 in the creases, 1 on the pebbles


def leg_detail(width, height, half_width_cm=26.0, top_cm=106.0):
    """Leg ornament for a front projection (u = x across both legs, v = height 0..top_cm, v=0 at the top of the image):
    R = front-only gold (boot lacing, strap buckles, knee star), G = gold on both sides (small stars, stitched seam dots)."""
    xs = (np.arange(width)[None, :] / width * 2.0 - 1.0) * half_width_cm        # cm, -left .. +right
    zs = (1.0 - np.arange(height)[:, None] / height) * top_cm                  # cm above the floor
    r = np.zeros((height, width)); g = np.zeros((height, width))
    def star(cx, cz, rad, out, pts8=False):
        dx, dz = xs - cx, zs - cz
        d = np.hypot(dx, dz); a = np.arctan2(dz, dx)
        m = np.clip((rad * (0.25 + 0.75 * np.abs(np.cos(2 * a)) ** 6) - d) / 0.25, 0, 1)
        if pts8:
            m = np.maximum(m, np.clip((rad * 0.6 * (0.25 + 0.75 * np.abs(np.cos(2 * (a + np.pi / 4))) ** 6) - d) / 0.25, 0, 1))
            m = np.maximum(m, np.clip(1 - np.abs(d - rad * 0.45) / 0.12, 0, 1) * 0.8)
        return np.maximum(out, m)
    for side in (-1.0, 1.0):
        cx = side * 9.5
        r = star(cx, 47.0, 3.4, r, True)                       # knee star
        for cz in (85.2, 79.2):                                # strap buckles (hollow rectangles)
            dx, dz = np.abs(xs - cx), np.abs(zs - cz)
            outer = np.clip((1.9 - dx) / 0.15, 0, 1) * np.clip((1.45 - dz) / 0.15, 0, 1)
            inner = np.clip((1.25 - dx) / 0.15, 0, 1) * np.clip((0.8 - dz) / 0.15, 0, 1)
            r = np.maximum(r, outer * (1 - inner))
        lace = (zs > 13.0) & (zs < 40.0)                        # boot lacing: crisscross + eyelets
        phase = ((zs - 13.0) / 4.5) % 1.0
        off = np.abs(phase - 0.5) * 2.0 * 2.4 - 1.2
        for sign in (-1.0, 1.0):
            r = np.maximum(r, np.clip(1 - np.abs(xs - cx - sign * off) / 0.14, 0, 1) * lace)
            eye = np.clip(1 - np.hypot(xs - cx - sign * 1.5, ((zs - 13.0) % 4.5) - 2.25) / 0.38, 0, 1) * lace
            r = np.maximum(r, eye)
        for cz, rad in ((98.0, 1.5), (92.0, 1.0), (72.0, 1.3), (63.0, 1.6), (55.0, 1.1), (9.0, 1.4)):
            g = star(cx + (1.6 if int(cz) % 2 else -1.6) * side, cz, rad, g)
        seam = np.clip(1 - np.abs(xs - cx - side * 5.2) / 0.1, 0, 1) * (((zs / 1.2) % 1.0) < 0.55) * ((zs > 62) & (zs < 102))
        g = np.maximum(g, seam * 0.8)
    # Hip chains (2026-11-22, reference: gold chains draped from the belt over the hips, a star pendant on one side):
    # two swags per side hanging from the belt line, drawn as separate links; front projection only.
    def swag(x0, x1, z_top, sag, out):
        u = np.clip((xs - x0) / (x1 - x0), 0, 1)
        curve = z_top - sag * 4.0 * u * (1.0 - u)
        slope = -sag * 4.0 * (1.0 - 2.0 * u) / (x1 - x0)
        dist = np.abs(zs - curve) / np.sqrt(1.0 + slope ** 2)
        inside = (xs >= min(x0, x1)) & (xs <= max(x0, x1))
        arc = np.abs(xs - x0) * np.sqrt(1.0 + slope ** 2)
        links = ((arc / 0.85) % 1.0) < 0.72
        return np.maximum(out, np.clip(1 - dist / 0.2, 0, 1) * inside * links)
    for side in (-1.0, 1.0):
        r = swag(side * 2.5, side * 21.0, 101.5, 9.0, r)
        r = swag(side * 6.0, side * 21.0, 101.5, 4.5, r)
    r = star(11.75, 92.5 - 2.6, 2.3, r, True)                  # pendant under the deep swag (one side)
    r = np.maximum(r, np.clip(1 - np.hypot(xs + 11.75, zs - (92.5 - 1.2)) / 0.8, 0, 1))   # small drop on the other
    return r, g


def straps(size):
    """Corset front lacing, one tile (position independent): R = two gold strap lines + studs every quarter tile, G = fine stitches."""
    y, x = np.mgrid[0:size, 0:size] / size
    line = np.clip(1 - np.abs(y - 0.42) / 0.035, 0, 1) + np.clip(1 - np.abs(y - 0.58) / 0.035, 0, 1)
    stud_u = (x * 4) % 1.0
    stud = np.clip(1 - np.hypot((stud_u - 0.5) / 4, y - 0.5) / 0.075, 0, 1)
    stitch = np.clip(1 - np.abs(y - 0.12) / 0.015, 0, 1) * (((x * 16) % 1.0) < 0.55)
    return np.clip(np.maximum(line, stud), 0, 1), stitch


def top_detail(width, height, half_width_cm=26.0, top_cm=160.0):
    """Blouse detail for a front projection (u = x, v = height 0..top_cm): R = gold (buttons on the placket, yoke
    embroidery), G = tone-on-tone relief (placket edges, pintucks either side, yoke seam)."""
    xs = (np.arange(width)[None, :] / width * 2.0 - 1.0) * half_width_cm
    zs = (1.0 - np.arange(height)[:, None] / height) * top_cm
    r = np.zeros((height, width)); g = np.zeros((height, width))
    torso = (zs > 100.0) & (zs < 151.0)
    for cz in np.arange(106.0, 148.0, 5.0):                                   # buttons
        r = np.maximum(r, np.clip(1 - np.hypot(xs, zs - cz) / 0.55, 0, 1))
    for off in (1.4, -1.4):                                                   # placket edges
        g = np.maximum(g, np.clip(1 - np.abs(xs - off) / 0.12, 0, 1) * torso)
    for off in (3.2, 4.4, 5.6, 6.8, 8.0):                                     # pintucks
        for side in (-1.0, 1.0):
            g = np.maximum(g, np.clip(1 - np.abs(xs - side * off) / 0.09, 0, 1) * ((zs > 112.0) & (zs < 150.0)) * 0.8)
    yoke = 141.0 + 0.012 * xs ** 2                                             # curved yoke seam with a gold vine above it
    g = np.maximum(g, np.clip(1 - np.abs(zs - yoke) / 0.15, 0, 1) * (np.abs(xs) < 20))
    vine = yoke + 2.2 + 0.7 * np.sin(xs * 1.6)
    r = np.maximum(r, np.clip(1 - np.abs(zs - vine) / 0.16, 0, 1) * (np.abs(xs) > 2.0) * (np.abs(xs) < 17))
    for cx in np.arange(-15.0, 15.1, 5.0):
        if abs(cx) < 2:
            continue
        cz = 141.0 + 0.012 * cx * cx + 4.6
        d = np.hypot(xs - cx, zs - cz)
        a = np.arctan2(zs - cz, xs - cx)
        r = np.maximum(r, np.clip((0.9 * (0.3 + 0.7 * np.abs(np.cos(2 * a)) ** 6) - d) / 0.2, 0, 1))
    return r, g


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    parser.add_argument('--size', type=int, default=1024)
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    s = args.size
    w = weave(s)
    write_png(out / 'T_PNFabric_Weave_N.png', height_to_normal(w, 6.0))
    d = damask(s)
    write_png(out / 'T_PNFabric_Damask_M.png', np.dstack([d * 255, d * 255, d * 255]))
    thread, cord, bead = border(s, s // 4)
    height = np.maximum(np.maximum(thread * 0.8, cord), bead * 1.2)
    write_png(out / 'T_PNFabric_Border_N.png', height_to_normal(height, 10.0))
    write_png(out / 'T_PNFabric_Border_M.png', np.dstack([thread * 255, cord * 255, bead * 255]))
    star, dots = stars(s)
    write_png(out / 'T_PNFabric_Stars_M.png', np.dstack([star * 255, dots * 255, np.zeros_like(star)]))
    write_png(out / 'T_PNFabric_Leather_N.png', height_to_normal(leather(s), 3.0))
    front, both = leg_detail(s // 2, s)
    write_png(out / 'T_PNLeg_Detail_M.png', np.dstack([front * 255, both * 255, np.zeros_like(front)]))
    strap, stitch = straps(s // 2)
    write_png(out / 'T_PNFabric_Straps_M.png', np.dstack([strap * 255, stitch * 255, np.zeros_like(strap)]))
    top_r, top_g = top_detail(s // 2, s)
    write_png(out / 'T_PNTop_Detail_M.png', np.dstack([top_r * 255, top_g * 255, np.zeros_like(top_r)]))
    manifest = dict(size=s, files=sorted(p.name for p in out.glob('*.png')),
                    weave_threads=48, border_aspect='4:1 (U along the hem, V across the band)')
    (out / 'textures.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    print(json.dumps(manifest))


if __name__ == '__main__':
    main()
