#!/usr/bin/env python3
"""Validate a generated FX kit and write manifest.json (game-fx-resource-kit).

Reads every ``*.png`` with a ``*.meta.json`` sidecar under the kit root, measures
objective properties and records recommended engine import settings.

Checks (objective only - NOT an art-quality verdict):
  * power-of-two dimensions
  * tile seam metric for tileable textures (wrap edge diff / interior neighbour diff; ~1 = seamless, <2 pass)
  * alpha range / non-empty content
  * flipbooks: grid integrity (no empty frames unless faded tail), tile-border alpha ~0,
    first/last frame energy, loop continuity (last->first vs. mean neighbour diff)

Usage: python fxkit_check.py <kit_root> [--manifest <path>] [--sheet <png>]
Exit code 1 if any hard failure.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

VERSION = "1.0.0"

# Recommended Unreal import settings by kind. Values are unreal enum member names
# (resolved defensively by unreal_import_fxkit.py) plus a plain-language rationale.
IMPORT_RULES = {
    "noise": dict(compression="TC_GRAYSCALE", srgb=False, lod_group="TEXTUREGROUP_EFFECTS", address="wrap",
                  why="scalar data -> linear, single channel (G8/G16 or BC4)"),
    "cellular": dict(compression="TC_GRAYSCALE", srgb=False, lod_group="TEXTUREGROUP_EFFECTS", address="wrap", why="scalar data"),
    "crack": dict(compression="TC_GRAYSCALE", srgb=False, lod_group="TEXTUREGROUP_EFFECTS", address="wrap", why="scalar mask"),
    "erosion": dict(compression="TC_GRAYSCALE", srgb=False, lod_group="TEXTUREGROUP_EFFECTS", address="clamp",
                    why="threshold ramp: needs linear precision (16-bit source)"),
    "mask": dict(compression="TC_GRAYSCALE", srgb=False, lod_group="TEXTUREGROUP_EFFECTS", address="clamp", why="scalar mask"),
    "lightning_strip": dict(compression="TC_GRAYSCALE", srgb=False, lod_group="TEXTUREGROUP_EFFECTS", address="wrap_u_clamp_v",
                            why="intensity strip; tint/HDR in material"),
    "packed_masks": dict(compression="TC_MASKS", srgb=False, lod_group="TEXTUREGROUP_EFFECTS", address="wrap",
                         why="4 independent linear channels -> Masks (no sRGB, BC7/BC3-class)"),
    "gradient_lut": dict(compression="TC_VECTOR_DISPLACEMENTMAP", srgb=True, lod_group="TEXTUREGROUP_EFFECTS", address="clamp",
                         mips="TMGS_NO_MIPMAPS", filter="TF_BILINEAR",
                         why="LUT must not be block-compressed or mipped (banding / colour bleed); uncompressed RGBA8"),
    "flipbook_color": dict(compression="TC_DEFAULT", srgb=True, lod_group="TEXTUREGROUP_EFFECTS", address="clamp",
                           why="colour + straight alpha (BC3/BC7). Tiles fade to 0 alpha at borders so mips bleed little"),
    "flipbook_emissive": dict(compression="TC_GRAYSCALE", srgb=False, lod_group="TEXTUREGROUP_EFFECTS", address="clamp",
                              why="linear intensity; drive gradient LUT / HDR gain in material"),
    "flipbook_motion_vector": dict(compression="TC_NORMALMAP", srgb=False, lod_group="TEXTUREGROUP_EFFECTS", address="clamp",
                                   why="2 signed channels -> BC5. Sampled as Normal the RG come back in [-1,1] = disp/S"),
    "preview": dict(skip_import=True, why="review image only"),
}


def load(path: Path) -> np.ndarray:
    im = Image.open(path)
    if im.mode == "I;16" or im.mode == "I":
        return np.asarray(im, dtype=np.float64) / 65535.0
    return np.asarray(im, dtype=np.float64) / 255.0


def is_pow2(n):
    return n > 0 and (n & (n - 1)) == 0


def seam(a, ax_u=True, ax_v=True):
    """Wrap-edge difference relative to the 99th percentile of interior adjacent-line differences.

    Using a percentile (not the mean) keeps sparse line art (cracks, Voronoi edges) from failing just
    because one line happens to run along the edge. <=1 means the wrap is no rougher than the interior.
    """
    g = a if a.ndim == 2 else a[..., :3].mean(axis=2)
    out = {}
    if ax_u:
        inner = np.mean(np.abs(np.diff(g, axis=1)), axis=0)
        out["u_ratio"] = float(np.mean(np.abs(g[:, 0] - g[:, -1])) / max(np.percentile(inner, 99), 1e-9))
    if ax_v:
        inner = np.mean(np.abs(np.diff(g, axis=0)), axis=1)
        out["v_ratio"] = float(np.mean(np.abs(g[0] - g[-1])) / max(np.percentile(inner, 99), 1e-9))
    return out


def check_flipbook(img, meta):
    rows, cols = meta["flipbook_rows"], meta["flipbook_cols"]
    h, w = img.shape[:2]
    th, tw = h // rows, w // cols
    res = {"grid_divides": h % rows == 0 and w % cols == 0}
    chan = img[..., 3] if (img.ndim == 3 and img.shape[2] == 4) else (img if img.ndim == 2 else img[..., 0])
    energy, border, frames = [], [], []
    for i in range(rows * cols):
        r, c = divmod(i, cols)
        t = chan[r * th:(r + 1) * th, c * tw:(c + 1) * tw]
        frames.append(t)
        energy.append(float(t.mean()))
        b = np.concatenate([t[0], t[-1], t[:, 0], t[:, -1]])
        border.append(float(b.max()))
    res["frame_energy_first"] = energy[0]
    res["frame_energy_last"] = energy[-1]
    res["frame_energy_max"] = max(energy)
    res["max_tile_border_alpha"] = max(border)
    empties = [i for i, e in enumerate(energy) if e < 1e-4]
    # a faded tail at the end of one-shots is expected; empties in the middle are not
    mid_empty = [i for i in empties if i < len(energy) * 0.85]
    res["empty_frames"] = empties
    if meta.get("loop"):
        diffs = [float(np.mean(np.abs(frames[i + 1] - frames[i]))) for i in range(len(frames) - 1)]
        wrap = float(np.mean(np.abs(frames[0] - frames[-1])))
        res["loop_wrap_ratio"] = wrap / max(np.mean(diffs), 1e-9)
    fails = []
    if not res["grid_divides"]:
        fails.append("grid does not divide atlas")
    if mid_empty and meta["kind"] == "flipbook_color":  # emissive legitimately goes dark once fire cools
        fails.append(f"empty frames mid-sequence {mid_empty}")
    if meta["kind"] == "flipbook_color" and res["max_tile_border_alpha"] > 0.02:
        fails.append("alpha touches tile border (visible square edges)")
    if meta.get("loop") and res.get("loop_wrap_ratio", 0) > 2.0:
        fails.append("loop discontinuity")
    return res, fails


def contact_sheet(entries, root: Path, out: Path):
    cell, lab = 220, 18
    items = [e for e in entries if e["kind"] != "preview"]
    cols = 7
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + lab) + 30), (28, 28, 30))
    d = ImageDraw.Draw(sheet)
    d.text((6, 8), "game-fx-resource-kit preview (alpha shown over black; LUTs stretched; MV shown raw)", fill=(230, 230, 230))
    yy, xx = np.mgrid[0:cell, 0:cell]
    for i, e in enumerate(items):
        im = Image.open(root / e["path"])
        if im.mode in ("I;16", "I"):
            im = Image.fromarray((np.asarray(im, dtype=np.float64) / 257).astype(np.uint8))
        if im.mode == "RGBA":
            bg = Image.new("RGBA", im.size, (0, 0, 0, 255))
            bg.alpha_composite(im)
            im = bg
        im = im.convert("RGB").resize((cell, cell if im.height > 32 else 40))
        x, y = (i % cols) * cell, 30 + (i // cols) * (cell + lab)
        sheet.paste(im, (x, y + lab))
        d.text((x + 3, y + 3), e["name"].replace("T_FX_", "").replace("FB_", "FB:")[:30], fill=(255, 210, 80))
    sheet.save(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", type=Path)
    ap.add_argument("--manifest", type=Path)
    ap.add_argument("--sheet", type=Path)
    args = ap.parse_args(argv)
    root = args.root
    entries, hard = [], []
    for meta_path in sorted(root.rglob("*.meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        png = meta_path.with_name(meta_path.name.replace(".meta.json", ".png"))
        if not png.exists():
            hard.append(f"missing png for {meta_path}")
            continue
        img = load(png)
        h, w = img.shape[:2]
        kind = meta.get("kind", "unknown")
        e = {"name": meta.get("name", png.stem), "path": png.relative_to(root).as_posix(), "kind": kind,
             "role": meta.get("role", []), "size": [w, h], "bytes": png.stat().st_size,
             "seed": meta.get("seed"), "generator": meta.get("generator"), "generator_version": meta.get("generator_version"),
             "notes": meta.get("notes", ""), "import": IMPORT_RULES.get(kind, {}), "checks": {}, "failures": []}
        for k in ("flipbook_rows", "flipbook_cols", "frame_count", "recommended_fps", "loop", "motion_vector_strength",
                  "motion_vector_encoding", "alpha", "channels", "atlas_rows", "tile_px"):
            if k in meta:
                e[k] = meta[k]
        if kind == "preview":
            entries.append(e)
            continue
        if kind != "gradient_lut" and not (is_pow2(w) and is_pow2(h)):
            e["failures"].append(f"non power-of-two {w}x{h}")
        if meta.get("tileable"):
            sm = seam(img)
            e["checks"]["seam"] = sm
            if max(sm.values()) > 1.5:
                e["failures"].append(f"tile seam {sm}")
        elif meta.get("tileable_u"):
            sm = seam(img, True, False)
            e["checks"]["seam"] = sm
            if sm["u_ratio"] > 1.5:
                e["failures"].append(f"U seam {sm}")
        e["checks"]["value_range"] = [float(img.min()), float(img.max())]
        if float(img.max()) - float(img.min()) < 0.05 and kind != "gradient_lut":
            e["failures"].append("almost flat image")
        if kind.startswith("flipbook_"):
            res, fails = check_flipbook(img, meta)
            e["checks"]["flipbook"] = res
            e["failures"] += fails
        if e["failures"]:
            hard.append(f"{e['name']}: {e['failures']}")
        entries.append(e)
    manifest = {"kit": "game-fx-resource-kit", "checker_version": VERSION, "root": ".", "count": len(entries),
                "total_bytes": sum(e["bytes"] for e in entries), "hard_failures": hard,
                "note": "Objective checks only. Art quality must be judged on the engine screen with the real camera.",
                "entries": entries}
    mpath = args.manifest or (root / "manifest.json")
    mpath.write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    if args.sheet:
        contact_sheet(entries, root, args.sheet)
    print(json.dumps({"entries": len(entries), "total_mb": round(manifest["total_bytes"] / 1e6, 2), "hard_failures": hard}, ensure_ascii=False, indent=1))
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
