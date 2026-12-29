#!/usr/bin/env python3
"""Deterministic procedural FX mesh kit (engine-agnostic).

Authoring space: right-handed, Z-up, centimetres (same as Blender scene space).
Every mesh documents its pivot. UV contract for all FX surfaces:
  U = flow / around direction (panning noise along U follows the motion)
  V = 0 inner / bottom / root  ->  1 outer / top / tip
Vertex colour (linear): R = 0..1 along the mesh length or growth axis (erosion
reveal gradient), G = per-piece random id 0..1 (variation), B = 0, A = 1.

Exports:
  .glb  glTF 2.0 binary, Y-up metres (Blender convention: gltf = (x, z, -y)/100,
        UV v flipped to glTF top-left origin). Primary format for Unreal 5.x Interchange.
  .obj  Y-up metres with the same axis mapping, vt in bottom-left convention (DCC interchange).
  meshes_manifest.json  tris, bounds (cm, authoring space), pivot, UV convention.

Only numpy is required. matplotlib is optional (preview sheet).

Usage:
  python fxkit_meshes.py --out ContentSource/FXKit/Meshes [--seed 7] [--preview] [--only name,...]
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

TAU = 2.0 * math.pi


# --------------------------------------------------------------------------- mesh container
@dataclass
class Mesh:
    name: str
    pos: np.ndarray              # (N,3) float, cm, Z-up
    uv: np.ndarray               # (N,2)
    col: np.ndarray              # (N,4) linear 0..1
    tri: np.ndarray              # (M,3) int, CCW seen from the front (normal) side
    nrm: np.ndarray | None = None
    pivot: str = ""
    use: str = ""
    flat: bool = False
    two_sided_geometry: bool = False
    meta: dict = field(default_factory=dict)


def concat(name: str, parts: list[Mesh], **kw) -> Mesh:
    pos, uv, col, tri, nrm = [], [], [], [], []
    off = 0
    for p in parts:
        pos.append(p.pos); uv.append(p.uv); col.append(p.col); tri.append(p.tri + off)
        nrm.append(p.nrm if p.nrm is not None else compute_normals(p.pos, p.tri))
        off += len(p.pos)
    return Mesh(name, np.vstack(pos), np.vstack(uv), np.vstack(col), np.vstack(tri),
                np.vstack(nrm), **kw)


def compute_normals(pos: np.ndarray, tri: np.ndarray) -> np.ndarray:
    a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
    fn = np.cross(b - a, c - a)  # area weighted
    n = np.zeros_like(pos)
    for k in range(3):
        np.add.at(n, tri[:, k], fn)
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln < 1e-12] = 1.0
    return n / ln


def flat_shade(m: Mesh) -> Mesh:
    """Duplicate vertices per face -> hard normals (crystals)."""
    idx = m.tri.reshape(-1)
    pos = m.pos[idx]
    tri = np.arange(len(idx)).reshape(-1, 3)
    a, b, c = pos[0::3], pos[1::3], pos[2::3]
    fn = np.cross(b - a, c - a)
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    nrm = np.repeat(fn, 3, axis=0)
    return Mesh(m.name, pos, m.uv[idx], m.col[idx], tri, nrm, m.pivot, m.use, True,
                m.two_sided_geometry, m.meta)


def grid_surface(P, nu: int, nv: int, *, u_wrap: bool = False, color_r=None, color_g: float = 0.0,
                 flip: bool = False) -> Mesh:
    """Parametric surface P(u,v)->xyz on a (nu+1)x(nv+1) grid (seam duplicated when wrapping
    so U runs cleanly 0..1). Triangles CCW for d/du x d/dv orientation (flip=True reverses)."""
    us = np.linspace(0.0, 1.0, nu + 1)
    vs = np.linspace(0.0, 1.0, nv + 1)
    U, V = np.meshgrid(us, vs, indexing="ij")
    pos = np.array([P(u, v) for u, v in zip(U.ravel(), V.ravel())], dtype=np.float64)
    uv = np.stack([U.ravel(), V.ravel()], 1)
    r = V.ravel() if color_r is None else np.array([color_r(u, v) for u, v in zip(U.ravel(), V.ravel())])
    col = np.stack([r, np.full_like(r, color_g), np.zeros_like(r), np.ones_like(r)], 1)
    tris = []
    W = nv + 1
    for i in range(nu):
        for j in range(nv):
            a = i * W + j; b = (i + 1) * W + j; c = (i + 1) * W + j + 1; d = i * W + j + 1
            tris += [[a, b, c], [a, c, d]]
    tri = np.array(tris, dtype=np.int64)
    if flip:
        tri = tri[:, [0, 2, 1]]
    return Mesh("grid", pos, uv, col, tri)


def orient_by(m: Mesh, ref_dir_fn) -> Mesh:
    """Make the majority of faces point along ref_dir_fn(centroid) (e.g. outward)."""
    a, b, c = m.pos[m.tri[:, 0]], m.pos[m.tri[:, 1]], m.pos[m.tri[:, 2]]
    fn = np.cross(b - a, c - a)
    cen = (a + b + c) / 3.0
    ref = np.array([ref_dir_fn(p) for p in cen])
    if np.sum(np.einsum("ij,ij->i", fn, ref)) < 0:
        m.tri = m.tri[:, [0, 2, 1]]
    return m


def drop_degenerate(m: Mesh, min_area: float = 1e-4) -> Mesh:
    a, b, c = m.pos[m.tri[:, 0]], m.pos[m.tri[:, 1]], m.pos[m.tri[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    m.tri = m.tri[area > min_area]
    used = np.unique(m.tri)
    remap = -np.ones(len(m.pos), dtype=np.int64)
    remap[used] = np.arange(len(used))
    m.pos, m.uv, m.col = m.pos[used], m.uv[used], m.col[used]
    if m.nrm is not None:
        m.nrm = m.nrm[used]
    m.tri = remap[m.tri]
    return m


def finalize(m: Mesh) -> Mesh:
    m = drop_degenerate(m)
    if m.flat:
        return m
    if m.nrm is None or len(m.nrm) != len(m.pos):
        m.nrm = compute_normals(m.pos, m.tri)
    return m


def make_two_sided(m: Mesh) -> Mesh:
    back = Mesh(m.name, m.pos.copy(), m.uv.copy(), m.col.copy(), m.tri[:, [0, 2, 1]].copy(),
                -(m.nrm if m.nrm is not None else compute_normals(m.pos, m.tri)))
    front = Mesh(m.name, m.pos, m.uv, m.col, m.tri,
                 m.nrm if m.nrm is not None else compute_normals(m.pos, m.tri))
    out = concat(m.name, [front, back], pivot=m.pivot, use=m.use)
    out.two_sided_geometry = True
    return out


# --------------------------------------------------------------------------- generators
def shockwave_ring(cupped: bool, r_in=50.0, r_out=100.0, seg=48) -> Mesh:
    rows = 4 if cupped else 1
    def P(u, v):
        r = r_in + (r_out - r_in) * v
        z = 18.0 * v * v if cupped else 0.0
        return (r * math.cos(TAU * u), r * math.sin(TAU * u), z)
    m = grid_surface(P, seg, rows)
    m = orient_by(m, lambda p: (0.0, 0.0, 1.0))
    m.name = "SM_FXKit_ShockwaveRing_Cupped" if cupped else "SM_FXKit_ShockwaveRing_Flat"
    m.pivot = "centre of ring at ground (0,0,0); normal +Z"
    m.use = "Impact/Accent: expanding shockwave; scale XY over particle age, erode with V/R"
    return finalize(m)


def beam_shell(cone: bool, seg=32, rows=8, h=200.0) -> Mesh:
    r0, r1 = (60.0, 15.0) if cone else (50.0, 50.0)
    def P(u, v):
        r = r0 + (r1 - r0) * v
        return (r * math.cos(TAU * u), r * math.sin(TAU * u), h * v)
    m = grid_surface(P, seg, rows)
    m = orient_by(m, lambda p: (p[0], p[1], 0.0))
    m.name = "SM_FXKit_BeamShell_Cone" if cone else "SM_FXKit_BeamShell_Cylinder"
    m.pivot = "base centre (0,0,0); axis +Z, open both ends"
    m.use = "Core/Secondary: beam, pillar, charge column, energy shell; pan noise along U or V"
    return finalize(m)


def swirl_shell(n_ribbons: int, rng: np.random.Generator, seg=40, wrows=3) -> Mesh:
    parts = []
    h, r0, r1, twist = 340.0, 30.0, 130.0, 1.25  # turns
    for k in range(n_ribbons):
        ph = TAU * k / n_ribbons + rng.uniform(-0.25, 0.25)
        tw = twist * rng.uniform(0.85, 1.15)
        wmax = rng.uniform(45.0, 65.0)
        g = (k + 0.5) / n_ribbons
        def P(u, v, ph=ph, tw=tw, wmax=wmax):
            t = u
            ang = ph + TAU * tw * t
            r = r0 + (r1 - r0) * t ** 0.85
            w = wmax * (math.sin(math.pi * min(max(t, 0.0), 1.0)) ** 0.6 + 0.08)
            zc = h * t
            z = zc + (v - 0.5) * w
            rr = r + (v - 0.5) * w * 0.35
            return (rr * math.cos(ang), rr * math.sin(ang), z)
        m = grid_surface(P, seg, wrows, color_r=lambda u, v: u, color_g=g)
        m = orient_by(m, lambda p: (p[0], p[1], 0.0))
        parts.append(m)
    out = concat(f"SM_FXKit_SwirlShell_{n_ribbons}Ribbon", parts,
                 pivot="base centre at ground (0,0,0); spiral rises +Z, CCW from above",
                 use="Secondary: tornado/storm wind body; rotate around Z, pan along U (flow)")
    return finalize(out)


def ribbon_arc(kind: str, seg=40, wrows=2) -> Mesh:
    if kind == "SlashThin":
        R, span, wmax, tilt, swave = 150.0, math.radians(160), 22.0, math.radians(8), 0.0
    elif kind == "SlashWide":
        R, span, wmax, tilt, swave = 160.0, math.radians(150), 60.0, math.radians(12), 0.0
    else:  # WindRibbon (S-curve)
        R, span, wmax, tilt, swave = 180.0, math.radians(120), 35.0, math.radians(4), 30.0
    a0 = -span / 2
    def P(u, v):
        a = a0 + span * u
        w = wmax * (math.sin(math.pi * u) ** 0.7 + 0.04)
        r = R + (v - 0.5) * w
        z = swave * math.sin(TAU * u) + r * math.sin(tilt) * math.sin(a)
        return (r * math.cos(a), r * math.sin(a), z)
    m = grid_surface(P, seg, wrows, color_r=lambda u, v: u)
    m = orient_by(m, lambda p: (0.0, 0.0, 1.0))
    m.name = f"SM_FXKit_RibbonArc_{kind}"
    m.pivot = "arc centre (0,0,0); arc lies around +X, faces +Z"
    m.use = "Accent/Secondary: slash, sweep, wind gust; erode along R (=U) for travelling reveal"
    return finalize(m)


def ground_crack_star(rng: np.random.Generator, n=7) -> Mesh:
    parts = []
    for k in range(n):
        ang = TAU * k / n + rng.uniform(-0.25, 0.25)
        L = rng.uniform(120.0, 200.0)
        steps = 10
        pts = [np.array([0.0, 0.0])]
        d = np.array([math.cos(ang), math.sin(ang)])
        for s in range(1, steps + 1):
            jitter = rng.uniform(-0.45, 0.45)
            dd = np.array([math.cos(ang + jitter), math.sin(ang + jitter)])
            pts.append(pts[-1] + dd * L / steps)
        pts = np.array(pts)
        w0 = rng.uniform(14.0, 22.0)
        verts, uvs, cols, tris = [], [], [], []
        for s, p in enumerate(pts):
            t = s / steps
            if s < steps:
                tang = pts[s + 1] - p
            else:
                tang = p - pts[s - 1]
            tang /= max(np.linalg.norm(tang), 1e-9)
            nrm2 = np.array([-tang[1], tang[0]])
            w = max(w0 * (1.0 - t) ** 1.2, 0.6)
            for side, vv in ((-0.5, 0.0), (0.5, 1.0)):
                q = p + nrm2 * w * side
                verts.append([q[0], q[1], 0.5])
                uvs.append([t, vv]); cols.append([t, (k + 0.5) / n, 0, 1])
        for s in range(steps):
            a, b, c, d2 = 2 * s, 2 * s + 1, 2 * s + 3, 2 * s + 2
            tris += [[a, d2, c], [a, c, b]]
        m = Mesh("crack", np.array(verts), np.array(uvs), np.array(cols), np.array(tris))
        m = orient_by(m, lambda p: (0.0, 0.0, 1.0))
        parts.append(m)
    out = concat("SM_FXKit_GroundCrackStar", parts,
                 pivot="impact centre on ground; strips lie 0.5 cm above Z=0",
                 use="Dissipation/Accent: ground crack; reveal with R (centre->tip). Prefer decal "
                     "for large areas, mesh for close shots")
    return finalize(out)


def shard(rng: np.random.Generator, height: float, radius: float, tilt_dir: float, tilt: float,
          base_xy: tuple[float, float], gid: float) -> Mesh:
    sides = int(rng.integers(5, 7))
    angs = np.sort(rng.uniform(0, TAU, sides))
    angs = np.linspace(0, TAU, sides, endpoint=False) + rng.uniform(-0.25, 0.25, sides)
    radii = radius * rng.uniform(0.7, 1.15, sides)
    shoulder = height * rng.uniform(0.62, 0.8)
    ring0 = np.stack([radii * np.cos(angs), radii * np.sin(angs), np.full(sides, -6.0)], 1)
    ring1 = np.stack([radii * 0.82 * np.cos(angs), radii * 0.82 * np.sin(angs), np.full(sides, shoulder)], 1)
    tip = np.array([[rng.uniform(-0.15, 0.15) * radius, rng.uniform(-0.15, 0.15) * radius, height]])
    pos = np.vstack([ring0, ring1, tip])
    tri = []
    for i in range(sides):
        j = (i + 1) % sides
        tri += [[i, j, sides + j], [i, sides + j, sides + i]]   # side faces
        tri += [[sides + i, sides + j, 2 * sides]]              # tip facets
    tri = np.array(tri)
    uv = np.zeros((len(pos), 2))
    uv[:sides, 0] = uv[sides:2 * sides, 0] = np.arange(sides) / sides
    uv[sides:2 * sides, 1] = shoulder / height
    uv[2 * sides] = [0.5, 1.0]
    col = np.zeros((len(pos), 4)); col[:, 3] = 1; col[:, 1] = gid
    col[:, 0] = np.clip((pos[:, 2] + 6.0) / (height + 6.0), 0, 1)
    # tilt about axis perpendicular to tilt_dir, around base
    ax = np.array([-math.sin(tilt_dir), math.cos(tilt_dir), 0.0])
    c, s = math.cos(tilt), math.sin(tilt)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    Rm = np.eye(3) + s * K + (1 - c) * K @ K
    pos = pos @ Rm.T
    pos[:, 0] += base_xy[0]; pos[:, 1] += base_xy[1]
    m = Mesh("shard", pos, uv, col, tri)
    cen = pos.mean(0)
    return orient_by(m, lambda p, cen=cen: tuple(np.array(p) - cen))


def crystal_cluster(variant: int, rng: np.random.Generator) -> Mesh:
    n = [3, 5, 6, 4][variant % 4]
    main_h = [105.0, 140.0, 90.0, 160.0][variant % 4]
    parts = [shard(rng, main_h, main_h * 0.14, rng.uniform(0, TAU), math.radians(rng.uniform(3, 10)), (0, 0), 0.0)]
    for k in range(1, n):
        d = rng.uniform(0, TAU)
        dist = rng.uniform(10.0, 28.0)
        h = main_h * rng.uniform(0.35, 0.75)
        parts.append(shard(rng, h, h * rng.uniform(0.12, 0.18), d, math.radians(rng.uniform(18, 38)),
                           (dist * math.cos(d), dist * math.sin(d)), k / n))
    m = concat(f"SM_FXKit_CrystalCluster_{chr(65 + variant)}", parts,
               pivot="ground contact at (0,0,0); bases sink 6 cm below Z=0 to hide the seam",
               use="Core/Accent: frost spikes, crystal eruption; grow with scale or erode bottom-up with R")
    m.flat = True
    return finalize(flat_shade(m))


def ice_chunk(variant: int, rng: np.random.Generator) -> Mesh:
    """Broken crystal fragment for shatter debris: a faceted, slightly twisted prism with a sharp tip and a short
    jagged broken end. Pivot at the centroid so mesh particles tumble around their middle (added 2026-11-14 for the
    frost wave shatter; the clusters above are ground-anchored and tumble badly)."""
    length = [34.0, 26.0, 40.0, 22.0][variant % 4]
    radius = length * rng.uniform(0.2, 0.28)
    sides = int(rng.integers(5, 8))
    angs = np.linspace(0, TAU, sides, endpoint=False) + rng.uniform(-0.3, 0.3, sides)
    radii = radius * rng.uniform(0.65, 1.2, sides)
    twist = rng.uniform(-0.35, 0.35)
    ring0 = np.stack([radii * np.cos(angs), radii * np.sin(angs), rng.uniform(-0.06, 0.06, sides) * length], 1)
    shoulder = length * rng.uniform(0.5, 0.62)
    ring1 = np.stack([radii * 0.78 * np.cos(angs + twist), radii * 0.78 * np.sin(angs + twist), np.full(sides, shoulder)], 1)
    tip = np.array([[rng.uniform(-0.2, 0.2) * radius, rng.uniform(-0.2, 0.2) * radius, length]])
    broken = np.array([[rng.uniform(-0.35, 0.35) * radius, rng.uniform(-0.35, 0.35) * radius, -length * rng.uniform(0.18, 0.3)]])
    pos = np.vstack([ring0, ring1, tip, broken])
    t_tip, t_bot = 2 * sides, 2 * sides + 1
    tri = []
    for i in range(sides):
        j = (i + 1) % sides
        tri += [[i, j, sides + j], [i, sides + j, sides + i]]   # sides
        tri += [[sides + i, sides + j, t_tip]]                  # tip facets
        tri += [[j, i, t_bot]]                                  # broken end facets
    tri = np.array(tri)
    uv = np.zeros((len(pos), 2))
    uv[:sides, 0] = uv[sides:2 * sides, 0] = np.arange(sides) / sides
    uv[sides:2 * sides, 1] = shoulder / length
    uv[t_tip] = [0.5, 1.0]
    zmin = pos[:, 2].min()
    col = np.zeros((len(pos), 4)); col[:, 3] = 1
    col[:, 0] = np.clip((pos[:, 2] - zmin) / (length - zmin), 0, 1)
    pos = pos - pos.mean(0)
    m = Mesh("chunk", pos, uv, col, tri)
    m = orient_by(m, lambda p: tuple(np.array(p)))
    m = concat(f"SM_FXKit_IceChunk_{chr(65 + variant)}", [m],
               pivot="centroid (0,0,0); long axis +Z, sharp tip +Z, broken end -Z",
               use="Accent/Dissipation: shatter debris, ice fragments thrown by an eruption or a hit")
    m.flat = True
    return finalize(flat_shade(m))


def rupture_crown(rng: np.random.Generator, n=9, seg_r=6, seg_w=3) -> Mesh:
    parts = []
    for k in range(n):
        ang = TAU * k / n + rng.uniform(-0.18, 0.18)
        wmax = rng.uniform(34.0, 52.0)              # wedge width in cm (not angle)
        reach = rng.uniform(110.0, 190.0)
        rise = rng.uniform(90.0, 210.0)
        lean = rng.uniform(0.25, 0.6)
        def P(u, v, ang=ang, wmax=wmax, reach=reach, rise=rise, lean=lean):
            # broad shoulder near the root third, narrowing to an irregular tip; slight cup across
            prof = (0.55 + 0.45 * math.sin(math.pi * min(0.35 + v, 1.0))) * (1.0 - v) ** 0.6 + 0.01
            side = (u - 0.5) * wmax * prof
            r = 18.0 + reach * (lean * v + (1 - lean) * v * v) - 10.0 * (2 * (u - 0.5)) ** 2 * prof
            z = rise * math.sin(0.5 * math.pi * v) ** 1.3
            ca, sa = math.cos(ang), math.sin(ang)
            return (r * ca - side * sa, r * sa + side * ca, z)
        m = grid_surface(P, seg_w, seg_r, color_g=(k + 0.5) / n)
        m = orient_by(m, lambda p: (p[0], p[1], 0.0))
        parts.append(m)
    out = concat("SM_FXKit_RuptureCrown", parts,
                 pivot="burst centre at ground (0,0,0); wedges rise and spread outward",
                 use="Accent/Core of area impact: radial rupture; scale over age, erode tip-down with R")
    return finalize(out)


def dome(seg=32, rows=12, r=100.0) -> Mesh:
    def P(u, v):
        el = 0.5 * math.pi * v
        rr = r * math.cos(el)
        return (max(rr, 0.0) * math.cos(TAU * u), max(rr, 0.0) * math.sin(TAU * u), r * math.sin(el))
    # stop at 97% of the elevation and cap with a pole fan (no collapsed quads at the pole)
    m = grid_surface(lambda u, v: P(u, v * 0.97), seg, rows - 1)
    pole = len(m.pos)
    m.pos = np.vstack([m.pos, [[0, 0, r]]]); m.uv = np.vstack([m.uv, [[0.5, 1.0]]])
    m.col = np.vstack([m.col, [[1, 0, 0, 1]]])
    W = rows
    fan = [[i * W + (W - 1), (i + 1) * W + (W - 1), pole] for i in range(seg)]
    m.tri = np.vstack([m.tri, np.array(fan)])
    m = orient_by(m, lambda p: p)
    m.name = "SM_FXKit_Dome"
    m.pivot = "centre of base circle on ground (0,0,0); radius 100 cm, open at the bottom"
    m.use = "Secondary: shield, barrier, area volume; fresnel edge + panning noise (U around, V up)"
    return finalize(m)


def fireball_core(seg=24, rows=12, r=50.0) -> Mesh:
    verts, uvs, cols = [], [], []
    for j in range(1, rows):  # skip poles, add separately
        th = math.pi * j / rows
        for i in range(seg + 1):
            ph = TAU * i / seg
            p = (r * math.sin(th) * math.cos(ph), r * math.sin(th) * math.sin(ph), r * math.cos(th))
            verts.append(p); uvs.append((i / seg, 1.0 - j / rows)); cols.append((1.0 - j / rows, 0, 0, 1))
    top = len(verts); verts.append((0, 0, r)); uvs.append((0.5, 1.0)); cols.append((1, 0, 0, 1))
    bot = len(verts); verts.append((0, 0, -r)); uvs.append((0.5, 0.0)); cols.append((0, 0, 0, 1))
    W = seg + 1
    tri = []
    for j in range(rows - 2):
        for i in range(seg):
            a = j * W + i; b = a + 1; c = a + W + 1; d = a + W
            tri += [[a, d, c], [a, c, b]]
    for i in range(seg):
        tri.append([top, i, i + 1])
        base = (rows - 2) * W
        tri.append([bot, base + i + 1, base + i])
    m = Mesh("SM_FXKit_CoreSphere", np.array(verts, float), np.array(uvs, float), np.array(cols, float),
             np.array(tri))
    m = orient_by(m, lambda p: p)
    m.pivot = "sphere centre (0,0,0); radius 50 cm"
    m.use = "Core: fireball/energy core; stretch along velocity in Niagara, fresnel rim, panning noise"
    return finalize(m)


def sigil_plane(size=100.0) -> Mesh:
    h = size / 2
    pos = np.array([[-h, -h, 0], [h, -h, 0], [h, h, 0], [-h, h, 0]], float)
    uv = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float)
    col = np.array([[0, 0, 0, 1], [0, 0, 0, 1], [1, 0, 0, 1], [1, 0, 0, 1]], float)
    tri = np.array([[0, 1, 2], [0, 2, 3]])
    m = Mesh("SM_FXKit_SigilPlane", pos, uv, col, tri, compute_normals(pos, tri))
    m = make_two_sided(m)
    m.pivot = "plane centre (0,0,0); 100x100 cm in XY, front +Z, back faces duplicated"
    m.use = "Core/Accent: cast sigil, rune circle, ground glyph (mesh) when a decal is not suitable"
    return m


def build_all(seed: int) -> list[Mesh]:
    rng = np.random.default_rng(seed)
    meshes = [
        shockwave_ring(False), shockwave_ring(True),
        beam_shell(False), beam_shell(True),
        swirl_shell(2, rng), swirl_shell(3, rng),
        ribbon_arc("SlashThin"), ribbon_arc("SlashWide"), ribbon_arc("WindRibbon"),
        ground_crack_star(rng),
        crystal_cluster(0, rng), crystal_cluster(1, rng), crystal_cluster(2, rng), crystal_cluster(3, rng),
        rupture_crown(rng), dome(), fireball_core(), sigil_plane(),
    ]
    # own stream so adding meshes never changes the ones above
    rng_chunks = np.random.default_rng(seed + 101)
    meshes += [ice_chunk(k, rng_chunks) for k in range(4)]
    return meshes


# --------------------------------------------------------------------------- validation
def validate(m: Mesh) -> dict:
    res = {"name": m.name, "tris": int(len(m.tri)), "verts": int(len(m.pos))}
    finite = bool(np.isfinite(m.pos).all() and np.isfinite(m.uv).all() and np.isfinite(m.nrm).all())
    a, b, c = m.pos[m.tri[:, 0]], m.pos[m.tri[:, 1]], m.pos[m.tri[:, 2]]
    fn = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(fn, axis=1)
    degenerate = int(np.sum(area <= 1e-4))
    # winding consistency over shared edges (positions welded) – excludes deliberate back faces
    key = np.round(m.pos, 4)
    _, weld = np.unique(key, axis=0, return_inverse=True)
    weld = weld.reshape(-1)
    t = weld[m.tri]
    directed = {}
    bad = 0
    shared = 0
    for f in t:
        for e in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            directed[e] = directed.get(e, 0) + 1
    for (u, v), cnt in directed.items():
        if (v, u) in directed:
            shared += 1
        if cnt > 1:
            bad += cnt - 1  # same directed edge used twice -> inconsistent winding
    # normals agree with face winding
    fnn = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    vn = (m.nrm[m.tri[:, 0]] + m.nrm[m.tri[:, 1]] + m.nrm[m.tri[:, 2]])
    agree = float(np.mean(np.einsum("ij,ij->i", fnn, vn) > 0))
    lo, hi = m.pos.min(0), m.pos.max(0)
    res.update({
        "finite": finite, "degenerate_tris": degenerate,
        "inconsistent_directed_edges": int(bad) if not m.two_sided_geometry else "n/a (duplicated back faces)",
        "normal_winding_agreement": round(agree, 4),
        "bounds_cm": {"min": [round(float(x), 2) for x in lo], "max": [round(float(x), 2) for x in hi]},
        "uv_range": [round(float(m.uv.min()), 4), round(float(m.uv.max()), 4)],
    })
    res["ok"] = bool(finite and degenerate == 0 and agree > 0.999 and
                     (m.two_sided_geometry or bad == 0))
    return res


# --------------------------------------------------------------------------- export
def to_export_space(pos_cm: np.ndarray) -> np.ndarray:
    """Z-up cm (right-handed) -> glTF Y-up metres: (x, z, -y)/100. Proper rotation, winding kept."""
    return np.stack([pos_cm[:, 0], pos_cm[:, 2], -pos_cm[:, 1]], 1) / 100.0


def write_obj(m: Mesh, path: Path) -> None:
    p = to_export_space(m.pos)
    n = np.stack([m.nrm[:, 0], m.nrm[:, 2], -m.nrm[:, 1]], 1)
    lines = [f"# {m.name} - FXKit procedural mesh. Y-up metres (x, z, -y)/100 from Z-up cm.",
             f"# pivot: {m.pivot}", f"o {m.name}"]
    lines += [f"v {x:.6f} {y:.6f} {z:.6f} {c[0]:.4f} {c[1]:.4f} {c[2]:.4f}" for (x, y, z), c in zip(p, m.col)]
    lines += [f"vt {u:.6f} {v:.6f}" for u, v in m.uv]
    lines += [f"vn {x:.6f} {y:.6f} {z:.6f}" for x, y, z in n]
    lines += ["s 0" if m.flat else "s 1"]
    for f in m.tri + 1:
        lines.append("f " + " ".join(f"{i}/{i}/{i}" for i in f))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_glb(m: Mesh, path: Path) -> None:
    p = to_export_space(m.pos).astype(np.float32)
    n = np.stack([m.nrm[:, 0], m.nrm[:, 2], -m.nrm[:, 1]], 1).astype(np.float32)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    uv = np.stack([m.uv[:, 0], 1.0 - m.uv[:, 1]], 1).astype(np.float32)  # glTF top-left origin
    col = m.col.astype(np.float32)
    idx = m.tri.astype(np.uint32).reshape(-1)
    blobs, views, accessors = [], [], []
    offset = 0

    def add(arr, comp, typ, target, minmax=False):
        nonlocal offset
        data = arr.tobytes()
        pad = (-len(data)) % 4
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data), "target": target})
        acc = {"bufferView": len(views) - 1, "componentType": comp, "count": int(arr.shape[0]), "type": typ}
        if minmax:
            acc["min"] = [float(x) for x in arr.min(0)]
            acc["max"] = [float(x) for x in arr.max(0)]
        accessors.append(acc)
        blobs.append(data + b"\x00" * pad)
        offset += len(data) + pad
        return len(accessors) - 1

    a_pos = add(p, 5126, "VEC3", 34962, True)
    a_nrm = add(n, 5126, "VEC3", 34962)
    a_uv = add(uv, 5126, "VEC2", 34962)
    a_col = add(col, 5126, "VEC4", 34962)
    a_idx = add(idx, 5125, "SCALAR", 34963)
    accessors[a_idx]["count"] = int(idx.shape[0])
    binary = b"".join(blobs)
    gltf = {
        "asset": {"version": "2.0", "generator": "fxkit_meshes.py"},
        "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": m.name}],
        "materials": [{"name": "MI_FXKit_Placeholder", "doubleSided": True,
                       "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1], "metallicFactor": 0.0,
                                                "roughnessFactor": 1.0}}],
        "meshes": [{"name": m.name, "primitives": [{
            "attributes": {"POSITION": a_pos, "NORMAL": a_nrm, "TEXCOORD_0": a_uv, "COLOR_0": a_col},
            "indices": a_idx, "material": 0, "mode": 4}]}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": views, "accessors": accessors,
        "extras": {"fxkit_pivot": m.pivot, "fxkit_use": m.use,
                   "fxkit_uv_contract": "U=flow/around, V=0 inner/bottom/root -> 1 outer/top/tip",
                   "fxkit_vertex_color": "R=0..1 along length/growth, G=piece id"},
    }
    js = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    js += b" " * ((-len(js)) % 4)
    total = 12 + 8 + len(js) + 8 + len(binary)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<I4s", len(js), b"JSON")); f.write(js)
        f.write(struct.pack("<I4s", len(binary), b"BIN\x00")); f.write(binary)


def check_glb(path: Path) -> dict:
    """Re-read the GLB and confirm header/chunks/accessor sizes."""
    b = path.read_bytes()
    magic, ver, total = struct.unpack("<4sII", b[:12])
    jl, jt = struct.unpack("<I4s", b[12:20])
    js = json.loads(b[20:20 + jl])
    bl, bt = struct.unpack("<I4s", b[20 + jl:28 + jl])
    ok = magic == b"glTF" and ver == 2 and total == len(b) and jt == b"JSON" and bt == b"BIN\x00"
    ok &= js["buffers"][0]["byteLength"] == bl
    return {"ok": bool(ok), "bytes": len(b)}


# --------------------------------------------------------------------------- preview
def preview(meshes: list[Mesh], path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    n = len(meshes)
    cols = 6
    rows = math.ceil(n / cols)
    fig = plt.figure(figsize=(cols * 3.2, rows * 3.4), facecolor="#202124")
    light = np.array([0.4, -0.5, 0.75]); light /= np.linalg.norm(light)
    for i, m in enumerate(meshes):
        ax = fig.add_subplot(rows, cols, i + 1, projection="3d")
        ax.set_facecolor("#202124")
        tri = m.pos[m.tri]
        fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
        shade = 0.35 + 0.65 * np.clip(fn @ light, 0, 1)
        uvc = m.uv[m.tri].mean(1)
        checker = ((np.floor(uvc[:, 0] * 8) + np.floor(uvc[:, 1] * 4)) % 2) * 0.25 + 0.75
        r = m.col[m.tri][:, :, 0].mean(1)
        base = np.stack([0.25 + 0.75 * r, 0.55 + 0.2 * (1 - r), 1.0 - 0.6 * r], 1)
        fc = np.clip(base * (shade * checker)[:, None], 0, 1)
        pc = Poly3DCollection(tri, facecolors=fc, edgecolors=(0, 0, 0, 0.15), linewidths=0.2)
        ax.add_collection3d(pc)
        lo, hi = m.pos.min(0), m.pos.max(0)
        c = (lo + hi) / 2; s = (hi - lo).max() / 2 * 1.05 + 1e-6
        ax.set_xlim(c[0] - s, c[0] + s); ax.set_ylim(c[1] - s, c[1] + s); ax.set_zlim(c[2] - s, c[2] + s)
        ax.view_init(elev=28, azim=-55)
        ax.set_axis_off()
        ax.set_title(f"{m.name.replace('SM_FXKit_', '')}\n{len(m.tri)} tris", color="w", fontsize=8)
    fig.suptitle("FXKit meshes  (colour = vertex R erosion gradient, checker = UV)", color="w")
    fig.tight_layout()
    fig.savefig(path, dpi=90, facecolor=fig.get_facecolor())
    plt.close(fig)


# --------------------------------------------------------------------------- main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="ContentSource/FXKit/Meshes")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--only", default="", help="comma separated mesh names (prefix SM_FXKit_ optional)")
    args = ap.parse_args(argv)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    meshes = build_all(args.seed)
    if args.only:
        want = {w if w.startswith("SM_") else "SM_FXKit_" + w for w in args.only.split(",")}
        meshes = [m for m in meshes if m.name in want]
    manifest = {"generator": "fxkit_meshes.py", "seed": args.seed,
                "authoring_space": "right-handed Z-up centimetres",
                "export_space": "glTF/OBJ Y-up metres, mapping (x, z, -y)/100; glTF UV v flipped",
                "uv_convention": "U=flow/around direction; V=0 inner/bottom/root -> 1 outer/top/tip",
                "vertex_color": "linear; R=0..1 along length/growth (erosion), G=piece id 0..1, B=0, A=1",
                "meshes": []}
    all_ok = True
    for m in meshes:
        v = validate(m)
        write_obj(m, out / f"{m.name}.obj")
        write_glb(m, out / f"{m.name}.glb")
        g = check_glb(out / f"{m.name}.glb")
        v["glb_check"] = g
        all_ok &= v["ok"] and g["ok"]
        manifest["meshes"].append({**v, "pivot": m.pivot, "use": m.use, "hard_normals": m.flat,
                                   "two_sided_geometry": m.two_sided_geometry,
                                   "files": [f"{m.name}.glb", f"{m.name}.obj"]})
        print(f"{'OK ' if v['ok'] and g['ok'] else 'BAD'} {m.name:36s} tris={v['tris']:5d} "
              f"deg={v['degenerate_tris']} wind={v['inconsistent_directed_edges']} nrm={v['normal_winding_agreement']}")
    manifest["total_tris"] = int(sum(x["tris"] for x in manifest["meshes"]))
    manifest["all_ok"] = bool(all_ok)
    (out / "meshes_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    if args.preview:
        try:
            preview(meshes, out / "preview_meshes.png")
        except ImportError:
            print("matplotlib not available; preview skipped", file=sys.stderr)
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
