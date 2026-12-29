#!/usr/bin/env python3
"""Engine-agnostic 2D fluid flipbook generator (game-fx-resource-kit).

A compact stable-fluids solver (semi-Lagrangian advection, FFT pressure projection,
vorticity confinement, buoyancy, temperature cooling) renders sprite flipbooks:

  fire_burst   one-shot explosion: hot core -> orange flame shell -> dark smoke
  smoke_puff   one-shot soft billowing puff that grows and fades
  fire_loop    seamlessly looping flame column (crossfaded overlapping windows)
  magic_wisp   seamlessly looping curl-noise swirl (arcane/energy density)

Per effect it writes (grid R x C of square tiles):
  <Name>_Color.png     RGBA, straight (non-premultiplied) colour + alpha (sRGB)
  <Name>_Emissive.png  L, temperature / emissive intensity (linear, 0..1 -> drive a gradient LUT or HDR gain)
  <Name>_MotionVec.png RGB, R/G = 0.5 + disp/(2*S), B = 0; disp = per-frame displacement in tile UV
                       (S = "motion_vector_strength" in the meta); V grows downwards (texture space)
  <Name>_Preview.png   one-row contact sheet of 8 evenly spaced frames over black and checker
Plus <file>.meta.json sidecars consumed by fxkit_check.py.

Usage:
  python fxkit_flipbook.py --out <dir> [--effects fire_burst,smoke_puff,fire_loop,magic_wisp]
                           [--grid 8x8] [--tile 256] [--fps 30] [--seed 3]
Only numpy / scipy / Pillow are required.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

GENERATOR = "fxkit_flipbook"
VERSION = "1.0.0"


# ----------------------------------------------------------------- utilities

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def periodic_noise(n: int, rng, beta=2.4) -> np.ndarray:
    white = rng.standard_normal((n, n))
    f = np.sqrt(np.add.outer(np.fft.fftfreq(n) ** 2, np.fft.fftfreq(n) ** 2)) * n
    f[0, 0] = 1
    amp = f ** (-beta / 2)
    amp[0, 0] = 0
    out = np.real(np.fft.ifft2(np.fft.fft2(white) * amp))
    return out / (np.std(out) + 1e-9)


def ramp(stops, x):
    xs = np.array([s[0] for s in stops])
    cols = np.array([s[1] for s in stops])
    x = np.clip(x, 0, 1)
    return np.stack([np.interp(x, xs, cols[:, c]) for c in range(3)], axis=-1)


FIRE_STOPS = [(0.00, (0.10, 0.02, 0.01)), (0.18, (0.45, 0.05, 0.01)), (0.38, (0.90, 0.22, 0.02)),
              (0.60, (1.00, 0.50, 0.08)), (0.80, (1.00, 0.80, 0.35)), (1.00, (1.00, 0.97, 0.85))]
ARCANE_STOPS = [(0.00, (0.05, 0.01, 0.15)), (0.35, (0.30, 0.08, 0.85)), (0.65, (0.55, 0.35, 1.00)),
                (0.85, (0.80, 0.75, 1.00)), (1.00, (1.00, 1.00, 1.00))]


# -------------------------------------------------------------------- solver

class Fluid:
    """Square periodic-domain stable fluids; a sponge keeps content off the borders."""

    def __init__(self, n: int, rng):
        self.n = n
        self.rng = rng
        self.u = np.zeros((n, n))  # x velocity (pixels / step)
        self.v = np.zeros((n, n))  # y velocity (pixels / step), +y = down
        self.d = np.zeros((n, n))  # smoke density
        self.t = np.zeros((n, n))  # temperature / fire
        yy, xx = np.mgrid[0:n, 0:n].astype(float)
        self.xx, self.yy = xx, yy
        kx = np.fft.fftfreq(n) * 2 * np.pi
        self.KX, self.KY = np.meshgrid(kx, kx)
        k2 = self.KX ** 2 + self.KY ** 2
        k2[0, 0] = 1
        self.K2 = k2
        e = np.minimum(np.minimum(xx, n - 1 - xx), np.minimum(yy, n - 1 - yy)) / n
        self.sponge = smoothstep(0.0, 0.08, e)
        # advected high-frequency "detail" texture: breaks up smooth solver output into flame licks /
        # billows (texture advection). Refreshed slowly so it does not smear into streaks.
        self._fresh = [periodic_noise(n, rng, 2.3), periodic_noise(n, rng, 2.3)]
        self.detail = self._norm01(self._fresh[0])
        self._steps = 0

    @staticmethod
    def _norm01(a):
        return np.clip(0.5 + a * 0.30, 0, 1)

    def advect(self, f, u, v, order=1):
        return ndimage.map_coordinates(f, [self.yy - v, self.xx - u], order=order, mode="constant", cval=0.0)

    def project(self, div_target=None):
        """Make the velocity field match a target divergence (0 = incompressible).

        A positive target divergence models gas expansion (combustion); a pure radial
        impulse alone would be removed by an incompressible projection.
        """
        U = np.fft.fft2(self.u)
        V = np.fft.fft2(self.v)
        div = 1j * self.KX * U + 1j * self.KY * V
        if div_target is not None:
            T = np.fft.fft2(div_target)
            T[0, 0] = 0
            div = div - T
        P = div / (-self.K2)
        U -= 1j * self.KX * P
        V -= 1j * self.KY * P
        self.u = np.real(np.fft.ifft2(U))
        self.v = np.real(np.fft.ifft2(V))

    def vorticity(self, eps):
        w = np.gradient(self.v, axis=1) - np.gradient(self.u, axis=0)
        aw = np.abs(w)
        gx = np.gradient(aw, axis=1)
        gy = np.gradient(aw, axis=0)
        mag = np.sqrt(gx ** 2 + gy ** 2) + 1e-6
        nx, ny = gx / mag, gy / mag
        self.u += eps * ny * w
        self.v += eps * -nx * w

    def step(self, buoy_t=0.0, buoy_d=0.0, vort=0.0, cool=0.0, smoke_from_heat=0.0,
             d_decay=1.0, vel_decay=1.0, ext_u=None, ext_v=None, expansion=None):
        if vort:
            self.vorticity(vort)
        self.v -= buoy_t * self.t - buoy_d * self.d  # upward = -y
        if ext_u is not None:
            self.u += ext_u
            self.v += ext_v
        self.u *= self.sponge * vel_decay
        self.v *= self.sponge * vel_decay
        u0, v0 = self.u.copy(), self.v.copy()
        self.u = self.advect(u0, u0, v0)
        self.v = self.advect(v0, u0, v0)
        self.project(expansion)
        self.d = self.advect(self.d, self.u, self.v) * d_decay * self.sponge
        self.t = self.advect(self.t, self.u, self.v) * self.sponge
        self._steps += 1
        ph = self._steps * 0.07
        fresh = self._norm01(self._fresh[0] * math.cos(ph) + self._fresh[1] * math.sin(ph))
        self.detail = self.advect(self.detail, self.u, self.v) * 0.94 + fresh * 0.06
        if smoke_from_heat:
            self.d += smoke_from_heat * self.t * cool
        if cool:
            self.t *= math.exp(-cool)
        np.clip(self.d, 0, None, out=self.d)
        np.clip(self.t, 0, None, out=self.t)


# ----------------------------------------------------------------- rendering

@dataclass
class Frame:
    color: np.ndarray       # HxWx3 straight colour 0..1
    alpha: np.ndarray       # HxW
    emissive: np.ndarray    # HxW 0..1
    u: np.ndarray           # HxW px/step
    v: np.ndarray


def tile_edge_mask(n, margin=0.05):
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    e = np.minimum(np.minimum(xx, n - 1 - xx), np.minimum(yy, n - 1 - yy)) / n
    return smoothstep(0.0, margin, e)


def billow_shading(d: np.ndarray, light=(-0.45, -0.75), blur=3.0) -> np.ndarray:
    """Fake volumetric lighting: lambert on a normal derived from the blurred density
    gradient (light from top-left in image space) times top-down transmittance."""
    b = ndimage.gaussian_filter(d, blur)
    gx, gy = np.gradient(b, axis=1), np.gradient(b, axis=0)
    nz = 0.08
    nx, ny = -gx, -gy
    ln = math.hypot(*light) + 1e-6
    lx, ly = light[0] / ln * 0.8, light[1] / ln * 0.8
    lz = 0.6
    mag = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    lam = np.clip((nx * lx + ny * ly + nz * lz) / mag, 0, 1)
    trans = np.exp(-np.cumsum(b, axis=0) * 0.03)
    return lam * (0.4 + 0.6 * trans)


def render_fire(sim: Fluid, kd=2.4, kt=3.2, emissive_gain=1.0) -> Frame:
    d, t = sim.d * (0.85 + 0.3 * sim.detail), sim.t
    # top-down self shadowing of smoke (cheap light from above)
    smoke = (0.07 + 0.42 * billow_shading(d))[..., None] * np.array([1.0, 0.95, 0.90])
    # fire light bleeding into nearby smoke
    glow = ndimage.gaussian_filter(t, 4.0)
    smoke = smoke + ramp(FIRE_STOPS, np.clip(glow * 0.9, 0, 1)) * np.clip(glow * 0.8, 0, 0.6)[..., None]
    td = t * (0.7 + 0.6 * sim.detail)  # mottled flame licks instead of a smooth disc
    temp = np.clip(td, 0, 1.7) / 1.7
    fire = ramp(FIRE_STOPS, temp)
    wf = 1 - np.exp(-kt * td)
    ws = 1 - np.exp(-kd * d)
    alpha = np.clip(wf + ws * (1 - wf), 0, 1)
    col = (fire * wf[..., None] + smoke * (ws * (1 - wf))[..., None]) / np.maximum(alpha, 1e-4)[..., None]
    em = np.clip(temp ** 1.2 * emissive_gain, 0, 1) * wf
    return Frame(np.clip(col, 0, 1), alpha, em, sim.u.copy(), sim.v.copy())


def render_smoke(sim: Fluid, kd=2.0, tint=(0.82, 0.82, 0.86)) -> Frame:
    d = sim.d * (0.85 + 0.3 * sim.detail)
    lit = 0.22 + 0.62 * billow_shading(d)
    col = lit[..., None] * np.array(tint)
    alpha = 1 - np.exp(-kd * d)
    return Frame(np.clip(col, 0, 1), alpha, np.zeros_like(d), sim.u.copy(), sim.v.copy())


def render_energy(sim: Fluid, stops=ARCANE_STOPS, kd=2.2) -> Frame:
    d = sim.d
    core = np.clip(d / 1.1, 0, 1)
    col = ramp(stops, core ** 0.8)
    alpha = 1 - np.exp(-kd * d)
    em = np.clip(core ** 1.5, 0, 1) * alpha
    return Frame(col, alpha, em, sim.u.copy(), sim.v.copy())


# -------------------------------------------------------------------- effects

@dataclass
class EffectSpec:
    name: str
    loop: bool
    frames: list = field(default_factory=list)
    steps_per_frame: int = 2
    notes: str = ""
    role: list = field(default_factory=list)


def _blob(sim, cx, cy, r, rng, noise_amp=0.5):
    dist = np.sqrt((sim.xx - cx) ** 2 + (sim.yy - cy) ** 2) / r
    n = periodic_noise(sim.n, rng, 2.0)
    return np.clip(1 - dist + noise_amp * 0.25 * n, 0, 1) ** 1.5


def effect_fire_burst(n, frames, rng) -> EffectSpec:
    sim = Fluid(n, rng)
    cx, cy = n * 0.5, n * 0.64
    spf = max(2, round(2 * n / 128))
    # lumpy fuel: a core plus scattered pockets, broken up by noise -> non-uniform fireball
    pockets = _blob(sim, cx, cy, n * 0.09, rng, 1.0)
    for _ in range(11):
        a, rr = rng.uniform(0, 2 * np.pi), rng.uniform(0.03, 0.10) * n
        px, py = cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.8
        pockets = np.maximum(pockets, _blob(sim, px, py, n * rng.uniform(0.035, 0.06), rng, 0.6) * rng.uniform(0.5, 1.0))
    breakup = np.clip(0.55 + 0.45 * periodic_noise(n, rng, 1.6), 0, 1)
    fuel = pockets * breakup * 3.2
    sim.t += pockets * 1.8
    sim.d += pockets * 0.35
    # small random swirl so the shell curls instead of expanding as a perfect disc
    sim.u += periodic_noise(n, rng, 2.2) * 0.6 * pockets
    sim.v += periodic_noise(n, rng, 2.2) * 0.6 * pockets
    out = []
    total = frames * spf
    lumps = np.clip(0.25 + 0.75 * (0.5 + 0.35 * periodic_noise(n, rng, 2.6)), 0.05, 1.5)  # uneven expansion
    for s in range(total):
        burn = fuel * 0.16
        sim.t += burn
        fuel = sim.advect(fuel - burn, sim.u, sim.v)
        early = math.exp(-s / (total * 0.05))
        expansion = burn * 9.0 * lumps * (0.2 + 0.8 * early)
        sim.step(buoy_t=0.070, buoy_d=0.006, vort=0.9, cool=0.065, smoke_from_heat=2.4,
                 d_decay=0.996, vel_decay=0.99, expansion=expansion)
        if s % spf == spf - 1:
            k = s // spf
            fr = render_fire(sim, kd=2.2, kt=2.6)
            fade = 1 - smoothstep(0.60, 1.0, k / (frames - 1))  # end fully dissipated
            fr.alpha *= fade
            fr.emissive *= fade
            out.append(fr)
    return EffectSpec("FB_FireBurst", False, out, spf,
                      "One-shot explosion: hot white-yellow core flash, lumpy expanding flame shell (combustion expansion + vorticity), cooling to dark-red then rising smoke, fully faded on the last frame.",
                      ["Accent", "Core", "Dissipation"])


def effect_smoke_puff(n, frames, rng) -> EffectSpec:
    sim = Fluid(n, rng)
    cx, cy = n * 0.5, n * 0.56
    spf = max(2, round(2 * n / 128))
    blob = _blob(sim, cx, cy, n * 0.12, rng, 0.6)
    for _ in range(9):
        a, rr = rng.uniform(0, 2 * np.pi), rng.uniform(0.05, 0.12) * n
        blob = np.maximum(blob, _blob(sim, cx + math.cos(a) * rr, cy + math.sin(a) * rr, n * rng.uniform(0.05, 0.08), rng, 0.4))
    blob = ndimage.gaussian_filter(blob, 1.0)
    sim.d += blob * 1.6
    out = []
    total = frames * spf
    for s in range(total):
        # volume-controlled expansion: the divergence field integrates to a fixed area per step,
        # so growth does not run away as the puff gets larger (target ~0.22 n^2 extra area).
        tau = total * 0.07
        w = ndimage.gaussian_filter(sim.d, 2.0)
        expansion = w / (w.sum() + 1e-6) * (0.22 * n * n / tau) * math.exp(-s / tau)
        sim.step(buoy_d=-0.003, vort=0.9, d_decay=0.997, vel_decay=0.985, expansion=expansion)
        if s % spf == spf - 1:
            k = s // spf
            fr = render_smoke(sim)
            fr.alpha *= 1 - smoothstep(0.55, 1.0, k / (frames - 1))
            out.append(fr)
    return EffectSpec("FB_SmokePuff", False, out, spf,
                      "One-shot soft puff: fast expansion, slow billow and slight rise, fade-out. Neutral grey: tint in material.",
                      ["Secondary", "Dissipation"])


def _crossfade_loop(raw: list, frames: int, k: int) -> list:
    """raw has frames + k entries; returns `frames` frames whose last->first transition is continuous."""
    out = []
    for i in range(frames):
        if i < k:
            w = i / k
            a, b = raw[i], raw[i + frames]
            mix = lambda x, y: x * w + y * (1 - w)  # noqa: E731
            alpha = mix(a.alpha, b.alpha)
            col = (a.color * (a.alpha * w)[..., None] + b.color * (b.alpha * (1 - w))[..., None]) / np.maximum(alpha, 1e-4)[..., None]
            out.append(Frame(np.clip(col, 0, 1), alpha, mix(a.emissive, b.emissive), mix(a.u, b.u), mix(a.v, b.v)))
        else:
            out.append(raw[i])
    return out


def effect_fire_loop(n, frames, rng) -> EffectSpec:
    sim = Fluid(n, rng)
    spf = 2
    k = max(8, frames // 4)
    cx, base = n * 0.5, n * 0.84
    raw = []
    warm = 70
    for s in range((warm + frames + k) * spf):
        flick = 0.85 + 0.3 * rng.random()
        src = np.exp(-(((sim.xx - cx) / (n * 0.09)) ** 2 + ((sim.yy - base) / (n * 0.035)) ** 2))
        jitter = periodic_noise(n, rng, 1.6) * 0.35
        sim.t += src * 0.55 * flick * (1 + jitter)
        sim.v -= src * 0.6
        sim.step(buoy_t=0.030, buoy_d=0.001, vort=0.45, cool=0.075, smoke_from_heat=0.8,
                 d_decay=0.955, vel_decay=0.995)
        if s % spf == spf - 1 and s // spf >= warm:
            raw.append(render_fire(sim, kd=1.6, kt=3.0))
    out = _crossfade_loop(raw, frames, k)
    return EffectSpec("FB_FireLoop", True, out, spf,
                      f"Looping flame column, crossfade window {k} frames. Base sits near the tile bottom; pivot sprite at bottom-centre.",
                      ["Core", "Secondary"])


def effect_magic_wisp(n, frames, rng) -> EffectSpec:
    sim = Fluid(n, rng)
    spf = 2
    k = max(8, frames // 4)
    cx = cy = n * 0.5
    dx, dy = sim.xx - cx, sim.yy - cy
    r = np.sqrt(dx * dx + dy * dy) + 1e-3
    A, B = periodic_noise(n, rng, 3.0), periodic_noise(n, rng, 3.0)
    falloff = np.exp(-(r / (n * 0.36)) ** 2)
    vs = n / 128.0  # keep motion resolution independent (px/step scales with n)
    swirl_u = -dy / r * falloff
    swirl_v = dx / r * falloff
    raw = []
    warm = 50
    period = frames * spf  # the forcing repeats every loop length
    for s in range(((warm + frames + k) * spf)):
        ph = 2 * np.pi * s / period
        psi = A * math.cos(ph) + B * math.sin(ph)
        cu = np.gradient(psi, axis=0)
        cv = -np.gradient(psi, axis=1)
        cn = np.sqrt(np.mean(cu ** 2 + cv ** 2)) + 1e-6
        # three emitters orbiting the centre leave spiralling tendrils
        for e in range(3):
            a = ph * 2 + e * 2 * np.pi / 3
            ex, ey = cx + math.cos(a) * n * 0.10, cy + math.sin(a) * n * 0.10
            sim.d += np.exp(-(((sim.xx - ex) ** 2 + (sim.yy - ey) ** 2) / (n * 0.016) ** 2)) * 0.45
        target_u = (swirl_u * 1.2 + cu / cn * 1.8 * falloff + dx / r * 0.45 * falloff) * vs
        target_v = (swirl_v * 1.2 + cv / cn * 1.8 * falloff + dy / r * 0.45 * falloff) * vs
        sim.u = sim.u * 0.7 + target_u * 0.3
        sim.v = sim.v * 0.7 + target_v * 0.3
        sim.step(vort=0.35, d_decay=0.975, vel_decay=1.0)
        if s % spf == spf - 1 and s // spf >= warm:
            raw.append(render_energy(sim))
    out = _crossfade_loop(raw, frames, k)
    return EffectSpec("FB_MagicWisp", True, out, spf,
                      f"Looping curl-noise energy swirl: three orbiting emitters leave spiralling tendrils (crossfade {k} frames). Colour is a baked arcane ramp; use Emissive + LUT to recolour.",
                      ["Secondary", "Core"])


EFFECTS = {
    "fire_burst": effect_fire_burst,
    "smoke_puff": effect_smoke_puff,
    "fire_loop": effect_fire_loop,
    "magic_wisp": effect_magic_wisp,
}


# --------------------------------------------------------------------- atlas

def dilate_velocity(fr: Frame, sigma=3.0):
    """alpha-weighted blur so empty pixels inherit nearby motion (prevents MV seams at sprite edges)."""
    w = ndimage.gaussian_filter(fr.alpha, sigma) + 1e-5
    u = ndimage.gaussian_filter(fr.u * fr.alpha, sigma) / w
    v = ndimage.gaussian_filter(fr.v * fr.alpha, sigma) / w
    cov = smoothstep(0.0, 0.02, w)
    return u * cov, v * cov


def build_atlas(spec: EffectSpec, rows: int, cols: int, tile: int, sim_n: int):
    nfr = rows * cols
    assert len(spec.frames) == nfr, (len(spec.frames), nfr)
    edge = tile_edge_mask(tile)
    scale = tile / sim_n
    color = np.zeros((rows * tile, cols * tile, 4))
    emis = np.zeros((rows * tile, cols * tile))
    mvs = []
    for i, fr in enumerate(spec.frames):
        u, v = dilate_velocity(fr)
        if scale != 1:
            z = lambda a, o=1: ndimage.zoom(a, scale, order=o)  # noqa: E731
            c = np.stack([z(fr.color[..., j]) for j in range(3)], axis=-1)
            a, e, u, v = z(fr.alpha), z(fr.emissive), z(u), z(v)
        else:
            c, a, e = fr.color, fr.alpha, fr.emissive
        a = ndimage.gaussian_filter(np.clip(a, 0, 1), 0.7) * edge  # soften grid-scale jaggies
        e = np.clip(e, 0, 1) * edge
        r_, c_ = divmod(i, cols)
        sl = (slice(r_ * tile, (r_ + 1) * tile), slice(c_ * tile, (c_ + 1) * tile))
        color[sl[0], sl[1], :3] = np.clip(c, 0, 1)
        color[sl[0], sl[1], 3] = a
        emis[sl] = e
        # displacement per output frame, in tile-UV units (velocity px/step * steps/frame / sim_n)
        mvs.append((u * spec.steps_per_frame / sim_n, v * spec.steps_per_frame / sim_n, a))
    allm = np.concatenate([np.sqrt(m[0] ** 2 + m[1] ** 2)[m[2] > 0.05] for m in mvs] + [np.zeros(1)])
    strength = float(max(0.005, np.percentile(allm, 99.5)))
    strength = math.ceil(strength * 1000) / 1000
    mv = np.zeros((rows * tile, cols * tile, 3))
    for i, (u, v, a) in enumerate(mvs):
        r_, c_ = divmod(i, cols)
        sl = (slice(r_ * tile, (r_ + 1) * tile), slice(c_ * tile, (c_ + 1) * tile))
        mv[sl[0], sl[1], 0] = np.clip(0.5 + u / (2 * strength), 0, 1)
        mv[sl[0], sl[1], 1] = np.clip(0.5 + v / (2 * strength), 0, 1)
    return color, emis, mv, strength


def save_rgba(path, a):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(path, optimize=True)


def preview(color: np.ndarray, rows, cols, tile, picks=8) -> np.ndarray:
    nfr = rows * cols
    idx = np.linspace(0, nfr - 1, picks).astype(int)
    th = 160
    out = np.zeros((th * 2, th * picks, 3))
    yy, xx = np.mgrid[0:th, 0:th]
    checker = (((yy // 16) + (xx // 16)) % 2) * 0.25 + 0.35
    for k, i in enumerate(idx):
        r_, c_ = divmod(i, cols)
        t = color[r_ * tile:(r_ + 1) * tile, c_ * tile:(c_ + 1) * tile]
        t = np.stack([ndimage.zoom(t[..., j], th / tile, order=1) for j in range(4)], -1)
        a = t[..., 3:4]
        out[:th, k * th:(k + 1) * th] = t[..., :3] * a
        out[th:, k * th:(k + 1) * th] = t[..., :3] * a + checker[..., None] * (1 - a)
    return out


def write_meta(path: Path, **meta):
    meta.setdefault("generator", GENERATOR)
    meta.setdefault("generator_version", VERSION)
    path.with_suffix(".meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--effects", default=",".join(EFFECTS))
    ap.add_argument("--grid", default="8x8", help="RxC, e.g. 8x8 or 6x6")
    ap.add_argument("--tile", type=int, default=256, help="tile size in px (atlas = grid*tile, keep power of two)")
    ap.add_argument("--sim", type=int, default=0, help="simulation resolution (default = tile)")
    ap.add_argument("--fps", type=float, default=30.0, help="recommended playback fps written to meta")
    ap.add_argument("--seed", type=int, default=3)
    args = ap.parse_args(argv)
    rows, cols = map(int, args.grid.lower().split("x"))
    sim_n = args.sim or args.tile
    args.out.mkdir(parents=True, exist_ok=True)
    for ei, name in enumerate([e for e in args.effects.split(",") if e]):
        t0 = time.time()
        seed = args.seed * 101 + ei * 7 + sum(map(ord, name))
        rng = np.random.default_rng(seed)
        spec = EFFECTS[name](sim_n, rows * cols, rng)
        color, emis, mv, strength = build_atlas(spec, rows, cols, args.tile, sim_n)
        base = args.out / spec.name
        common = dict(effect=name, flipbook_rows=rows, flipbook_cols=cols, frame_count=rows * cols,
                      tile_px=args.tile, recommended_fps=args.fps, loop=spec.loop, seed=seed,
                      sim_resolution=sim_n, steps_per_frame=spec.steps_per_frame, notes=spec.notes, role=spec.role)
        p = Path(f"{base}_Color.png")
        save_rgba(p, color)
        write_meta(p, name=p.stem, file=p.name, kind="flipbook_color", alpha="straight", **common)
        p = Path(f"{base}_Emissive.png")
        if emis.max() <= 0:  # e.g. plain smoke: no emission channel needed
            print(f"[{GENERATOR}] {spec.name}: no emission, Emissive atlas skipped")
        else:
            Image.fromarray((np.clip(emis, 0, 1) * 255 + .5).astype(np.uint8)).save(p, optimize=True)
            write_meta(p, name=p.stem, file=p.name, kind="flipbook_emissive", **common)
        p = Path(f"{base}_MotionVec.png")
        save_rgba(p, mv)
        write_meta(p, name=p.stem, file=p.name, kind="flipbook_motion_vector", motion_vector_strength=strength,
                   motion_vector_encoding="R,G = 0.5 + disp/(2*S); disp = displacement to the NEXT frame in tile-UV units; +V is downwards",
                   **common)
        p = Path(f"{base}_Preview.png")
        save_rgba(p, preview(color, rows, cols, args.tile))
        write_meta(p, name=p.stem, file=p.name, kind="preview", **common)
        print(f"[{GENERATOR}] {spec.name}: {rows}x{cols} tile {args.tile} sim {sim_n} mvS={strength} {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
