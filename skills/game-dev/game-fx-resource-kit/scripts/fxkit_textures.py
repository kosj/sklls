#!/usr/bin/env python3
"""Engine-agnostic procedural FX texture generator (game-fx-resource-kit).

Deterministic (seeded) generation of tileable noises, masks, gradient LUTs,
lightning strips, ice cracks, shockwave rings, sparks and channel-packed masks.
Every output PNG gets a sidecar ``<name>.meta.json`` (role, tileable, kind,
seed, generator version) that ``fxkit_check.py`` turns into ``manifest.json``.

Usage:
  python fxkit_textures.py --out <dir> [--size 1024] [--seed 7] [--only name,name]
  python fxkit_textures.py --list

Only numpy / scipy / Pillow are required. No project paths are hard-coded.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

GENERATOR = "fxkit_textures"
VERSION = "1.0.0"

# --------------------------------------------------------------------------- io


def _to_u8(a: np.ndarray) -> np.ndarray:
    return (np.clip(a, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def _to_u16(a: np.ndarray) -> np.ndarray:
    return (np.clip(a, 0.0, 1.0) * 65535.0 + 0.5).astype(np.uint16)


def save_png(path: Path, data: np.ndarray, bits: int = 8) -> None:
    """data: HxW (gray), HxWx3 (RGB) or HxWx4 (RGBA) floats in [0,1]."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if data.ndim == 2 and bits == 16:
        Image.fromarray(_to_u16(data)).save(path, optimize=True)  # uint16 2D -> I;16
        return
    Image.fromarray(_to_u8(data)).save(path, optimize=True)  # L / RGB / RGBA inferred from shape


def write_meta(path: Path, **meta) -> None:
    meta.setdefault("generator", GENERATOR)
    meta.setdefault("generator_version", VERSION)
    path.with_suffix(".meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")


def normalize(a: np.ndarray, lo_pct: float = 0.5, hi_pct: float = 99.5) -> np.ndarray:
    lo, hi = np.percentile(a, [lo_pct, hi_pct])
    return np.clip((a - lo) / max(hi - lo, 1e-9), 0.0, 1.0)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ------------------------------------------------------------- periodic noises


def periodic_perlin(size: int, period: int, rng: np.random.Generator) -> np.ndarray:
    """Classic gradient (Perlin) noise that tiles exactly over `size` pixels."""
    ang = rng.uniform(0, 2 * np.pi, (period, period))
    gx, gy = np.cos(ang), np.sin(ang)
    coords = np.arange(size) * (period / size)
    x, y = np.meshgrid(coords, coords)
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    xf, yf = x - xi, y - yi
    x0, y0 = xi % period, yi % period
    x1, y1 = (xi + 1) % period, (yi + 1) % period

    def dot(ix, iy, dx, dy):
        return gx[iy, ix] * dx + gy[iy, ix] * dy

    n00 = dot(x0, y0, xf, yf)
    n10 = dot(x1, y0, xf - 1, yf)
    n01 = dot(x0, y1, xf, yf - 1)
    n11 = dot(x1, y1, xf - 1, yf - 1)
    u = xf * xf * xf * (xf * (xf * 6 - 15) + 10)
    v = yf * yf * yf * (yf * (yf * 6 - 15) + 10)
    return (n00 * (1 - u) + n10 * u) * (1 - v) + (n01 * (1 - u) + n11 * u) * v


def fbm(size: int, base_period: int, octaves: int, rng, gain=0.5, lacunarity=2, ridged=False) -> np.ndarray:
    total = np.zeros((size, size))
    amp, period, norm = 1.0, base_period, 0.0
    for _ in range(octaves):
        if period > size:
            break
        n = periodic_perlin(size, period, rng)
        if ridged:
            n = 1.0 - np.abs(n) * 1.6
            n = n * n
        total += amp * n
        norm += amp
        amp *= gain
        period *= lacunarity
    return total / norm


def spectral_noise(size: int, rng, beta=2.0, aniso=(1.0, 1.0), lowcut=1.0) -> np.ndarray:
    """1/f^beta noise via FFT filtering (always tileable). aniso stretches frequencies."""
    white = rng.standard_normal((size, size))
    fx = np.fft.fftfreq(size) * size / aniso[0]
    fy = np.fft.fftfreq(size) * size / aniso[1]
    FX, FY = np.meshgrid(fx, fy)
    f = np.sqrt(FX ** 2 + FY ** 2)
    f[0, 0] = 1.0
    amp = 1.0 / np.power(np.maximum(f, lowcut), beta / 2.0)
    amp[0, 0] = 0.0
    out = np.real(np.fft.ifft2(np.fft.fft2(white) * amp))
    return out


def periodic_warp(field: np.ndarray, wx: np.ndarray, wy: np.ndarray) -> np.ndarray:
    size = field.shape[0]
    yy, xx = np.mgrid[0:size, 0:size].astype(float)
    return ndimage.map_coordinates(field, [yy + wy, xx + wx], order=1, mode="grid-wrap")


def voronoi(size: int, n_cells: int, rng, jitter: float = 1.0, warp=None, return_edge=False):
    """Tileable Worley/Voronoi F1/F2 (cell units) using 3x3 tiled seed copies.

    Seeds are a jittered grid (one per grid cell) so no two seeds collapse together;
    near-coincident seeds produce wide bright wedges in F2-F1 edge maps.
    """
    g = max(2, int(round(math.sqrt(n_cells))))
    gy, gx = np.mgrid[0:g, 0:g].astype(float)
    off = 0.5 + (rng.uniform(-0.5, 0.5, (g, g, 2)) * jitter * 0.85)
    pts = np.stack([(gx + off[..., 0]) / g, (gy + off[..., 1]) / g], axis=-1).reshape(-1, 2)
    n_cells = g * g
    tiles = np.concatenate([pts + [dx, dy] for dx in (-1, 0, 1) for dy in (-1, 0, 1)]) * size
    tree = cKDTree(tiles)
    yy, xx = np.mgrid[0:size, 0:size].astype(float)
    if warp is not None:
        xx = xx + warp[0]
        yy = yy + warp[1]
    q = np.stack([xx.ravel() % size, yy.ravel() % size], axis=1)
    d, idx = tree.query(q, k=2, workers=-1)
    cell = size / math.sqrt(n_cells)
    f1 = d[:, 0].reshape(size, size) / cell
    if not return_edge:
        return f1, d[:, 1].reshape(size, size) / cell
    # true distance to the bisector between the two nearest seeds (avoids F2-F1 wedges)
    a, b = tiles[idx[:, 0]], tiles[idx[:, 1]]
    ab = b - a
    n = ab / (np.linalg.norm(ab, axis=1, keepdims=True) + 1e-9)
    # query point expressed in the same tile copy as seed a
    # q lies in [0,size); the 3x3 tiled copies make (a, b) the nearest copies to q itself
    edge = np.abs(np.sum((q - (a + b) / 2) * n, axis=1)).reshape(size, size) / cell
    return f1, edge


# ------------------------------------------------------------- line rendering


def raster_polyline(mask: np.ndarray, pts: np.ndarray, wrap_x: bool, wrap_y: bool, value=1.0, thickness=1) -> None:
    """Draw densely sampled polyline points into mask (in place)."""
    h, w = mask.shape
    for a, b in zip(pts[:-1], pts[1:]):
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 2) + 2
        t = np.linspace(0, 1, n)[:, None]
        seg = a + (b - a) * t
        xs = np.round(seg[:, 0]).astype(int)
        ys = np.round(seg[:, 1]).astype(int)
        for ox in range(-(thickness // 2), thickness // 2 + 1):
            for oy in range(-(thickness // 2), thickness // 2 + 1):
                x = xs + ox
                y = ys + oy
                x = x % w if wrap_x else np.clip(x, 0, w - 1)
                y = y % h if wrap_y else np.clip(y, 0, h - 1)
                mask[y, x] = np.maximum(mask[y, x], value)


def wrapped_distance(mask: np.ndarray, wrap_x: bool, wrap_y: bool) -> np.ndarray:
    """Euclidean distance to nonzero pixels with optional periodic wrap."""
    h, w = mask.shape
    py = h if wrap_y else 0
    px = w if wrap_x else 0
    big = np.pad(mask > 0, ((py, py), (px, px)), mode="wrap" if (wrap_x or wrap_y) else "constant")
    if wrap_x and not wrap_y:
        big = np.pad(mask > 0, ((0, 0), (w, w)), mode="wrap")
        d = ndimage.distance_transform_edt(~big)
        return d[:, w:2 * w]
    if wrap_y and not wrap_x:
        big = np.pad(mask > 0, ((h, h), (0, 0)), mode="wrap")
        d = ndimage.distance_transform_edt(~big)
        return d[h:2 * h, :]
    d = ndimage.distance_transform_edt(~big)
    return d[py:py + h, px:px + w]


def midpoint_bolt(p0, p1, rng, roughness=0.32, depth=9):
    pts = [np.array(p0, float), np.array(p1, float)]
    disp = np.linalg.norm(np.array(p1) - np.array(p0)) * roughness
    for _ in range(depth):
        new = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            mid = (a + b) / 2
            d = b - a
            nrm = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-9)
            mid = mid + nrm * rng.normal(0, disp * 0.5)
            new += [mid, b]
        pts = new
        disp *= 0.55
    return np.array(pts)


# ------------------------------------------------------------------ generators
# Each returns (array, bits, meta) ; meta adds role/kind/tileable/notes.


def gen_noise_perlin_fbm(size, rng):
    a = normalize(fbm(size, 4, 7, rng))
    return a, 16, dict(kind="noise", role=["Secondary"], tileable=True,
                       notes="fBm gradient noise, 7 octaves, base period 4. Panning breakup / distortion / erosion source.")


def gen_noise_perlin_ridged(size, rng):
    a = normalize(fbm(size, 4, 6, rng, ridged=True))
    return a, 16, dict(kind="noise", role=["Secondary", "Accent"], tileable=True,
                       notes="Ridged multifractal: thin bright ridges for energy filaments / electric texture.")


def gen_noise_spectral_soft(size, rng):
    a = normalize(spectral_noise(size, rng, beta=3.2))
    return a, 16, dict(kind="noise", role=["Secondary", "Dissipation"], tileable=True,
                       notes="Very soft 1/f^3.2 clouds. Smoke density modulation, slow dissolve.")


def gen_noise_streak(size, rng):
    a = normalize(spectral_noise(size, rng, beta=2.6, aniso=(1.0, 14.0)))
    return a, 16, dict(kind="noise", role=["Secondary"], tileable=True,
                       notes="Anisotropic streaks along U (horizontal). Pan along U for wind / speed lines / projectile trails.")


def gen_voronoi_f1(size, rng):
    f1, _ = voronoi(size, 48, rng)
    a = normalize(f1, 0, 100)
    return a, 16, dict(kind="cellular", role=["Secondary"], tileable=True,
                       notes="Voronoi F1 distance (cells dark centre). Crystal / scales / cellular dissolve.")


def gen_voronoi_edges(size, rng):
    _, e = voronoi(size, 48, rng, return_edge=True)
    a = 1.0 - smoothstep(0.0, 0.06, e)
    return a, 8, dict(kind="cellular", role=["Accent", "Secondary"], tileable=True,
                      notes="Voronoi F2-F1 edge lines (white). Shattered glass / crystal facets / energy net.")


def gen_caustic(size, rng):
    wx = spectral_noise(size, rng, beta=3.0)
    wy = spectral_noise(size, rng, beta=3.0)
    wx = wx / np.std(wx) * size * 0.012
    wy = wy / np.std(wy) * size * 0.012
    _, e = voronoi(size, 36, rng, warp=(wx, wy), return_edge=True)
    a = np.exp(-e * 18.0) ** 1.5
    a = normalize(a, 1, 99.8)
    return a, 8, dict(kind="noise", role=["Secondary", "Accent"], tileable=True,
                      notes="Caustic-like bright warped cell network. Water / arcane shimmer / frost surface sparkle.")


def gen_erosion_radial_burst(size, rng):
    yy, xx = np.mgrid[0:size, 0:size].astype(float)
    cx = cy = (size - 1) / 2
    dx, dy = (xx - cx) / (size / 2), (yy - cy) / (size / 2)
    r = np.sqrt(dx ** 2 + dy ** 2)
    th = np.arctan2(dy, dx)
    # angular spikes with periodic noise in angle
    ang_n = np.zeros_like(th)
    for k, amp in ((5, .35), (11, .22), (23, .12), (47, .06)):
        ph = rng.uniform(0, 2 * np.pi)
        ang_n += amp * np.sin(k * th + ph)
    detail = normalize(fbm(size, 8, 5, rng)) - 0.5
    field = r * (1.0 + 0.45 * ang_n) + 0.25 * detail
    # erosion threshold gradient: 0 at centre -> 1 at rim
    a = np.clip(field, 0, 1.2) / 1.2
    return a, 16, dict(kind="erosion", role=["Dissipation", "Accent"], tileable=False, address="clamp",
                       notes="Radial erosion ramp with ragged spikes. Use as dissolve threshold: visible = mask > erode(t). Burst/explosion growth.")


def gen_erosion_ragged_edge(size, rng):
    yy, xx = np.mgrid[0:size, 0:size].astype(float)
    v = yy / (size - 1)
    n = normalize(fbm(size, 4, 7, rng)) - 0.5
    a = np.clip(v + 0.35 * n, 0, 1)
    # make U tileable: fbm already periodic in x; v gradient only depends on y
    return a, 16, dict(kind="erosion", role=["Dissipation"], tileable=False, tileable_u=True, address="wrap_u_clamp_v",
                       notes="Vertical gradient + noise: ragged dissolve front for ribbons/trails (U tiles, V clamps).")


def gen_mask_soft_radial(size, rng):
    yy, xx = np.mgrid[0:size, 0:size].astype(float)
    c = (size - 1) / 2
    r = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / (size / 2)
    a = np.clip(1 - r, 0, 1) ** 2
    a = a * a * (3 - 2 * a)
    return a, 16, dict(kind="mask", role=["Core", "Accent"], tileable=False, address="clamp",
                       notes="Soft radial falloff, exactly 0 at the inscribed circle edge. Sprite base shape, glow.")


def gen_mask_gradient_linear(size, rng):
    v = np.tile(np.linspace(0, 1, size)[None, :], (size, 1))
    return v, 16, dict(kind="mask", role=["Dissipation"], tileable=False, address="clamp",
                       notes="Linear 0->1 along U. Ribbon age fade, wipe masks.")


RAMPS = {
    "fire": [(0.00, (0.00, 0.00, 0.00)), (0.15, (0.18, 0.02, 0.01)), (0.35, (0.65, 0.08, 0.01)),
             (0.55, (1.00, 0.33, 0.03)), (0.75, (1.00, 0.66, 0.16)), (0.90, (1.00, 0.90, 0.55)), (1.00, (1.00, 0.98, 0.90))],
    "frost": [(0.00, (0.00, 0.01, 0.03)), (0.25, (0.02, 0.12, 0.30)), (0.50, (0.10, 0.45, 0.80)),
              (0.75, (0.55, 0.85, 1.00)), (1.00, (0.95, 1.00, 1.00))],
    "lightning": [(0.00, (0.00, 0.00, 0.02)), (0.30, (0.18, 0.05, 0.45)), (0.55, (0.35, 0.30, 1.00)),
                  (0.80, (0.70, 0.80, 1.00)), (1.00, (1.00, 1.00, 1.00))],
    "arcane": [(0.00, (0.00, 0.00, 0.02)), (0.30, (0.10, 0.02, 0.30)), (0.60, (0.40, 0.10, 0.95)),
               (0.85, (0.80, 0.55, 1.00)), (1.00, (1.00, 0.95, 1.00))],
    "storm": [(0.00, (0.01, 0.02, 0.04)), (0.30, (0.10, 0.18, 0.30)), (0.55, (0.30, 0.55, 0.80)),
              (0.80, (0.70, 0.88, 1.00)), (1.00, (1.00, 1.00, 1.00))],
}


def ramp_lut(name: str, width=256, height=8) -> np.ndarray:
    stops = RAMPS[name]
    xs = np.array([s[0] for s in stops])
    cols = np.array([s[1] for s in stops])
    t = np.linspace(0, 1, width)
    row = np.stack([np.interp(t, xs, cols[:, c]) for c in range(3)], axis=1)
    return np.tile(row[None, :, :], (height, 1, 1))


def make_ramp_gen(name):
    def _g(size, rng):
        return ramp_lut(name), 8, dict(kind="gradient_lut", role=["Core", "Secondary"], tileable=False, address="clamp",
                                       srgb=True, notes=f"{name} gradient map LUT (256x8). Sample with U = scalar (temperature/density/age), V=0.5.")
    return _g


def gen_lightning_strips(size, rng):
    """4 variant rows, each tileable along U (endpoints share Y)."""
    w = size
    row_h = size // 4
    out = np.zeros((size, w))
    for r in range(4):
        mask = np.zeros((row_h, w))
        y0 = row_h / 2
        main = midpoint_bolt((0, y0), (w, y0), rng, roughness=0.10 + 0.04 * r, depth=10)
        main[:, 1] = np.clip(main[:, 1], row_h * 0.18, row_h * 0.82)
        raster_polyline(mask, main, wrap_x=True, wrap_y=False)
        # branches
        nb = 3 + r
        for _ in range(nb):
            i = rng.integers(len(main) // 8, len(main) * 7 // 8)
            p0 = main[i]
            ln = rng.uniform(0.06, 0.16) * w
            ang = rng.choice([-1, 1]) * rng.uniform(0.35, 0.9)
            p1 = p0 + np.array([math.cos(ang) * ln, math.sin(ang) * ln * 0.6])
            br = midpoint_bolt(p0, p1, rng, roughness=0.3, depth=6)
            br[:, 1] = np.clip(br[:, 1], 2, row_h - 3)
            bm = np.zeros_like(mask)
            raster_polyline(bm, br, wrap_x=True, wrap_y=False)
            mask = np.maximum(mask, bm * 0.55)
        d_main = wrapped_distance(mask >= 0.99, True, False)
        d_br = wrapped_distance(mask > 0.01, True, False)
        core = np.exp(-(d_main / 1.3) ** 2)
        glow = np.exp(-d_main / (row_h * 0.07)) * 0.55 + np.exp(-d_br / (row_h * 0.035)) * 0.35
        br_core = np.exp(-(d_br / 0.9) ** 2) * 0.75
        a = np.clip(np.maximum(core, br_core) + glow * 0.8, 0, 1)
        # soft fade toward top/bottom of the row to avoid hard row edges
        vfade = np.sin(np.linspace(0, np.pi, row_h))[:, None] ** 0.5
        out[r * row_h:(r + 1) * row_h] = a * vfade
    return out, 8, dict(kind="lightning_strip", role=["Core", "Accent"], tileable=False, tileable_u=True,
                        address="wrap_u_clamp_v", atlas_rows=4,
                        notes="4 bolt variants stacked in V (rows). Each row tiles along U. Ribbon/beam UV: U along bolt, V across; pick row via V offset; flicker by row swap.")


def gen_ice_cracks(size, rng):
    _, e = voronoi(size, 22, rng, return_edge=True)
    edges = np.exp(-(e / 0.012) ** 2) + np.exp(-e / 0.05) * 0.18
    mask = np.zeros((size, size))
    # branching random-walk cracks (tileable via wrap)
    for _ in range(26):
        p = rng.uniform(0, size, 2)
        ang = rng.uniform(0, 2 * np.pi)
        pts = [p.copy()]
        for _ in range(int(rng.integers(6, 16))):
            ang += rng.normal(0, 0.12)  # nearly straight segments with sharp kinks read as brittle ice
            p = p + np.array([math.cos(ang), math.sin(ang)]) * size * rng.uniform(0.01, 0.03)
            pts.append(p.copy())
            if rng.random() < 0.25:
                ang += rng.choice([-1, 1]) * rng.uniform(0.4, 0.9)
        raster_polyline(mask, np.array(pts), True, True, value=1.0)
    d = wrapped_distance(mask > 0, True, True)
    fine = np.exp(-(d / 0.9) ** 2) * 0.85 + np.exp(-d / 3.0) * 0.25
    a = np.clip(np.maximum(edges, fine), 0, 1)
    frost = normalize(fbm(size, 16, 4, rng)) * 0.12
    return np.clip(a + frost * (1 - a), 0, 1), 8, dict(kind="crack", role=["Secondary", "Accent"], tileable=True,
                                                        notes="Ice crack network: thick Voronoi fractures + thin branching hairline cracks + faint frost speckle. Ground frost decal / crystal surface.")


def gen_shockwave_ring(size, rng):
    yy, xx = np.mgrid[0:size, 0:size].astype(float)
    c = (size - 1) / 2
    r = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / (size / 2)
    th = np.arctan2(yy - c, xx - c)
    brk = np.zeros_like(th)
    for k, amp in ((7, .4), (13, .3), (29, .2), (61, .1)):
        brk += amp * np.sin(k * th + rng.uniform(0, 6.28))
    ring_r = 0.78 + 0.015 * brk
    inner = smoothstep(ring_r - 0.32, ring_r - 0.02, r)
    outer = 1 - smoothstep(ring_r - 0.01, ring_r + 0.06, r)
    a = inner * outer
    a *= 0.75 + 0.25 * (normalize(brk) )
    return np.clip(a, 0, 1), 8, dict(kind="mask", role=["Accent"], tileable=False, address="clamp",
                                     notes="Shockwave ring: sharp outer edge, long inner falloff, angular breakup. Scale up over ~0.15-0.3 s at impact.")


def gen_spark_dot(size, rng):
    s = min(size, 256)
    yy, xx = np.mgrid[0:s, 0:s].astype(float)
    c = (s - 1) / 2
    r = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / (s / 2)
    core = np.exp(-(r / 0.08) ** 2)
    glow = np.exp(-r / 0.18) * 0.6
    halo = np.clip(1 - r, 0, 1) ** 4 * 0.25
    a = np.clip(core + glow + halo, 0, 1) * smoothstep(1.0, 0.85, r)
    return a, 8, dict(kind="mask", role=["Accent"], tileable=False, address="clamp",
                      notes="Spark/ember dot (hot core + glow). Velocity-aligned stretched sprite for sparks.")


def gen_packed_masks(size, rng):
    r = normalize(fbm(size, 4, 6, rng))
    g = normalize(spectral_noise(size, rng, beta=2.2))
    b = normalize(spectral_noise(size, rng, beta=2.6, aniso=(1.0, 12.0)))
    yy, xx = np.mgrid[0:size, 0:size].astype(float)
    # A: tileable soft cell mask (blobby Voronoi)
    f1, _ = voronoi(size, 20, rng)
    a = 1 - smoothstep(0.1, 0.75, f1)
    rgba = np.stack([r, g, b, a], axis=2)
    return rgba, 8, dict(kind="packed_masks", role=["Secondary", "Dissipation"], tileable=True,
                         channels={"R": "fBm noise (distortion/breakup)", "G": "soft spectral noise (erosion threshold)",
                                   "B": "U-streak noise (flow/wind pan)", "A": "soft blobby Voronoi mask"},
                         notes="Channel-packed masks: one texture fetch for the uber particle material.")


GENERATORS = {
    "T_FX_Noise_PerlinFBM": gen_noise_perlin_fbm,
    "T_FX_Noise_Ridged": gen_noise_perlin_ridged,
    "T_FX_Noise_SoftClouds": gen_noise_spectral_soft,
    "T_FX_Noise_StreakU": gen_noise_streak,
    "T_FX_Voronoi_F1": gen_voronoi_f1,
    "T_FX_Voronoi_Edges": gen_voronoi_edges,
    "T_FX_Caustic": gen_caustic,
    "T_FX_Erosion_RadialBurst": gen_erosion_radial_burst,
    "T_FX_Erosion_RaggedEdge": gen_erosion_ragged_edge,
    "T_FX_Mask_SoftRadial": gen_mask_soft_radial,
    "T_FX_Mask_GradientU": gen_mask_gradient_linear,
    "T_FX_Lightning_Strips": gen_lightning_strips,
    "T_FX_IceCracks": gen_ice_cracks,
    "T_FX_ShockwaveRing": gen_shockwave_ring,
    "T_FX_SparkDot": gen_spark_dot,
    "T_FX_PackedMasks": gen_packed_masks,
}
for _n in RAMPS:
    GENERATORS[f"T_FX_Ramp_{_n.capitalize()}"] = make_ramp_gen(_n)


def seam_metric(a: np.ndarray, axis_x=True, axis_y=True) -> dict:
    """ratio of wrap-edge difference to average interior neighbour difference (~1 = seamless)."""
    g = a if a.ndim == 2 else a[..., :3].mean(axis=2)
    g = g.astype(float)
    out = {}
    if axis_x:
        interior = np.mean(np.abs(np.diff(g, axis=1)))
        edge = np.mean(np.abs(g[:, 0] - g[:, -1]))
        out["u_ratio"] = float(edge / max(interior, 1e-9))
    if axis_y:
        interior = np.mean(np.abs(np.diff(g, axis=0)))
        edge = np.mean(np.abs(g[0, :] - g[-1, :]))
        out["v_ratio"] = float(edge / max(interior, 1e-9))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, help="output directory")
    ap.add_argument("--size", type=int, default=1024, help="texture size (power of two)")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--only", default="", help="comma separated generator names")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args(argv)
    if args.list:
        for k in GENERATORS:
            print(k)
        return 0
    if not args.out:
        ap.error("--out is required")
    if args.size & (args.size - 1):
        ap.error("--size must be a power of two")
    names = [n for n in args.only.split(",") if n] or list(GENERATORS)
    report = []
    for i, name in enumerate(names):
        t0 = time.time()
        seed = args.seed * 1000 + i * 17 + sum(map(ord, name))
        rng = np.random.default_rng(seed)
        data, bits, meta = GENERATORS[name](args.size, rng)
        path = args.out / f"{name}.png"
        save_png(path, data, bits=bits if data.ndim == 2 else 8)
        meta.setdefault("channels", 1 if data.ndim == 2 else int(data.shape[2]))
        meta.update(name=name, file=path.name, seed=seed, size=list(data.shape[:2][::-1]),
                    bits=bits if data.ndim == 2 else 8)
        if meta.get("tileable"):
            meta["seam"] = seam_metric(data)
        elif meta.get("tileable_u"):
            meta["seam"] = seam_metric(data, True, False)
        write_meta(path, **meta)
        report.append((name, round(time.time() - t0, 2), meta.get("seam")))
        print(f"[{GENERATOR}] {name} {time.time() - t0:.2f}s seam={meta.get('seam')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
