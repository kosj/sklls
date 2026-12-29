#!/usr/bin/env python3
"""Spell-accent textures for the game-fx-resource-kit that need numpy ONLY (no scipy, no Pillow).

Why a second script: fxkit_textures.py imports numpy + scipy + Pillow at module load. Some machines have no single
Python with all three (2026-11-14: Blender's bundled Python has numpy only, the system Python has Pillow only). These
generators use plain numpy and write 8-bit grayscale PNGs with zlib, so Blender's Python runs them:

  "<Blender>/5.2/python/bin/python.exe" fxkit_spell_textures.py --out <kit>/Textures [--only T_FX_StarFlare4]

Each PNG gets the kit's sidecar <name>.meta.json, and the script writes <out>/manifest.json in the format
unreal_import_fxkit.py reads (entries: name, path, kind, import rules), so the import step is the kit's usual one:
  py unreal_import_fxkit.py --manifest <kit>/Textures/manifest.json --dest /Game/FXKit --apply

Textures (all single-channel masks, clamp, used as MaskTex = R):
  T_FX_StarFlare4    four-point star flare: hot core, two long thin spikes, two weaker diagonals, soft glow.
                     Release / contact "star" flash that stays a crisp shape instead of a round bloom.
  T_FX_CelestialRing thin double ring with 24 ticks and four cardinal diamonds (astrolabe-like).
                     Release ring / small spell glyph; reads as an instrument, not a plain shockwave.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
import time
import zlib
from pathlib import Path

import numpy as np

GENERATOR = "fxkit_spell_textures"
VERSION = "1.0.0"
IMPORT_MASK = dict(compression="TC_GRAYSCALE", srgb=False, lod_group="TEXTUREGROUP_EFFECTS", address="clamp",
                   why="scalar mask, used as MaskTex (R spread to RGB)")


def save_png_gray8(path: Path, a: np.ndarray) -> None:
    """8-bit grayscale PNG with zlib only."""
    data = (np.clip(a, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    height, width = data.shape
    raw = b"".join(b"\x00" + data[y].tobytes() for y in range(height))

    def chunk(tag: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _grid(size):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    c = (size - 1) / 2.0
    x = (xx - c) / (size / 2.0)
    y = (yy - c) / (size / 2.0)
    return x, y, np.sqrt(x * x + y * y)


def gen_star_flare4(size, rng):
    x, y, r = _grid(size)
    core = np.exp(-(r / 0.06) ** 2)
    glow = np.exp(-r / 0.16) * 0.45

    def spike(u, v, width, length, gain):
        # thin along v, long along u, tapering to a point
        return gain * np.exp(-np.abs(v) / (width * (1.0 - np.clip(np.abs(u), 0, 1)) + 1e-4)) * np.exp(-np.abs(u) / length)

    d1, d2 = (x + y) / np.sqrt(2.0), (x - y) / np.sqrt(2.0)
    spikes = spike(x, y, 0.018, 0.30, 1.0) + spike(y, x, 0.018, 0.30, 1.0)
    diag = spike(d1, d2, 0.010, 0.16, 0.35) + spike(d2, d1, 0.010, 0.16, 0.35)
    a = np.clip(core + glow + spikes + diag, 0, 1) * smoothstep(1.0, 0.82, r)
    return a, dict(kind="mask", role=["Accent"], tileable=False, address="clamp",
                   notes="Four-point star flare. Release/contact flash; keep it 1-3 frames and small (spec: star, not bloom).")


def gen_celestial_ring(size, rng):
    x, y, r = _grid(size)
    theta = np.arctan2(y, x)
    main = np.exp(-((r - 0.82) / 0.012) ** 2)
    inner = 0.6 * np.exp(-((r - 0.70) / 0.006) ** 2)
    glow = 0.22 * np.exp(-np.abs(r - 0.82) / 0.05)
    # 24 ticks between the two rings; every 6th (cardinal) one longer and brighter
    k = np.round(theta / (np.pi / 12.0))
    dtheta = np.abs(theta - k * np.pi / 12.0) * r            # arc distance to the nearest tick line
    cardinal = (np.mod(k, 6) == 0)
    tick_band = np.where(cardinal, smoothstep(0.64, 0.66, r) * smoothstep(0.90, 0.88, r),
                         smoothstep(0.71, 0.72, r) * smoothstep(0.80, 0.79, r))
    ticks = np.exp(-(dtheta / 0.006) ** 2) * tick_band * np.where(cardinal, 1.0, 0.7)
    # four small diamonds just outside the main ring at the cardinal points
    diamonds = np.zeros_like(r)
    for angle in (0.0, np.pi / 2, np.pi, -np.pi / 2):
        cx, cy = 0.91 * np.cos(angle), 0.91 * np.sin(angle)
        dist = np.abs(x - cx) + np.abs(y - cy)
        diamonds = np.maximum(diamonds, smoothstep(0.045, 0.03, dist))
    a = np.clip(main + inner + glow + ticks + diamonds, 0, 1) * smoothstep(1.0, 0.97, r)
    return a, dict(kind="mask", role=["Accent"], tileable=False, address="clamp",
                   notes="Astrolabe ring: double ring, 24 ticks, cardinal diamonds. Release ring / small glyph.")


GENERATORS = {"T_FX_StarFlare4": (gen_star_flare4, 256), "T_FX_CelestialRing": (gen_celestial_ring, 512)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--only", default="")
    args = ap.parse_args(argv)
    names = [n for n in args.only.split(",") if n] or list(GENERATORS)
    entries = []
    for i, name in enumerate(names):
        t0 = time.time()
        fn, size = GENERATORS[name]
        rng = np.random.default_rng(args.seed * 1000 + i)
        data, meta = fn(size, rng)
        path = args.out / f"{name}.png"
        save_png_gray8(path, data)
        meta.update(name=name, file=path.name, size=[size, size], bits=8, channels=1,
                    generator=GENERATOR, version=VERSION, coverage=round(float((data > 0.05).mean()), 4))
        (args.out / f"{name}.meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        entries.append(dict(name=name, path=path.name, kind=meta["kind"], import_=None))
        entries[-1]["import"] = IMPORT_MASK
        del entries[-1]["import_"]
        print(f"[{GENERATOR}] {name} {size}px coverage={meta['coverage']} {time.time() - t0:.2f}s")
    (args.out / "manifest.json").write_text(json.dumps(dict(generator=GENERATOR, version=VERSION, entries=entries), indent=1),
                                            encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
