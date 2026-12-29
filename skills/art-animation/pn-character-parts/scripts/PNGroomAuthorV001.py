r"""Author a whole hairstyle on existing scalp roots in Blender and export it as Alembic for Unreal's groom importer.

    blender -b --python SkillPackages/pn-character-parts/scripts/PNGroomAuthorV001.py -- --recipe <json> [--preview] [--no-export]
        [--limit N] [--dump] [--overlay <trial values .json>] [--out <stem>]
Shape trials: --overlay merges a small JSON of recipe values over the recipe (nested keys merge; preview_views /
preview_size go there too), --out keeps the trial's outputs apart, --limit 3 --preview --no-export gives a sheet in about a
minute. Several trials can run as separate Blender processes at once. Adopt the chosen values into the recipe itself.

Why (2026-11-23): editing an Epic straight groom (extend + wave, PNGroomLayeredLengthV001.py) keeps that groom's guides, so
it cannot make crown volume, hair swept back from the forehead, big clumped curls or braids that run along the head. Here
every strand is rebuilt from its scalp root:
  1. locks      ~120 designed paths: over the head (swept back, lifted off the scalp), then a free fall that slides over the
                body / garment meshes, then a large helical curl.
  2. sub-guides ~2600 paths of their own, pulled into their lock along the length (the lock reads as one twisted curl).
  3. strands    every root follows its sub-guide; the root offset fades into a clump offset.
  4. braids     rows drawn on the scalp (recipe control points, mirrored). Roots near a row join it where they sit and are
                woven as three sub-bundles. They go out as a second curves object with groom_group_id 1 so Unreal makes a
                separate hair group: their roots go to <out>_braid_roots.bin and PNGroomImportAuthoredV001.py moves them into
                a static group (Blender's Alembic export cannot write a per-curve groom_group_id, 2026-11-23).
Optional recipe sections (2026-11-26, V005; a recipe without them gives the same strands as before, checked point for point
against the V004 dump):
  face_waves  {az_deg, start_cm, ramp_cm, lock_ramp_cm}: at the front and sides of the head (azimuth below az_deg, 30 deg
              blend) the curl and the pull into its lock start sooner, so hair framing the face waves from the cheek down
              instead of hanging straight to the shoulders.
  wisp        curl_amplitude_cm / curl_wavelength_cm: waves of the short face-framing wisps (default 0.25-0.6 / 7-10 cm).
  drape       {side (+1 = asset +X = the character's left), zone {min_x, min_y, max_y, max_z}, share, locks, tip_z, jitter_cm,
              start_z, forward, front_y, out, max_length_cm}: a lock from the roots in front of the ear on one side falls beside
              the neck, comes forward over the shoulder below start_z and hangs down the front once past front_y. It gets
              locks of its own so its sub-guides are never pulled into a lock that goes behind the shoulder.
Inputs: roots = first point of each strand in a strands .bin (UPNGroomEditLibrary.ExportStrands), OBJ meshes from
PNExportMeshesForGroomV001.py (asset space, cm, +Y forward, +Z up). Output: <out>.abc, <out>.blend (guides kept as
objects for hand edits), <out>.json receipt, optional CPU preview sheet <out>_preview.png (--preview).
Unreal import needs GroomConversionSettings rotation (90, 0, 0): Blender's Alembic export is Y-up.
"""
import argparse
import json
import math
import struct
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

ROOT = Path(__file__).resolve().parents[3]
DS = 0.5


def say(*parts):
    print(*parts, flush=True)


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def unit(v):
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-9 else v


def read_roots(path):
    raw = open(path, 'rb').read()
    total = struct.unpack_from('<i', raw, 0)[0]
    off, roots = 4, []
    for _ in range(total):
        _, kind, count = struct.unpack_from('<iii', raw, off)
        off += 12
        if kind == 0 and count > 1:
            roots.append(struct.unpack_from('<fff', raw, off))
        off += count * 12
    return np.array(roots, dtype=np.float64)


def read_obj(path):
    verts, faces = [], []
    for line in open(path):
        if line.startswith('v '):
            verts.append(tuple(float(x) for x in line.split()[1:4]))
        elif line.startswith('f '):
            faces.append(tuple(int(x.split('/')[0]) - 1 for x in line.split()[1:4]))
    return verts, faces


def merged_bvh(meshes):
    verts, faces = [], []
    for v, f in meshes:
        base = len(verts)
        verts.extend(v)
        faces.extend((a + base, b + base, c + base) for a, b, c in f)
    return BVHTree.FromPolygons(verts, faces)


def even_spacing(pts, spacing):
    """The polyline at an even arc-length spacing, root and tip kept. Unreal generates the simulation guides from these
    strands; stacked points (near-zero segments) there blow the solver up (2026-11-24)."""
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    keep = np.concatenate([[True], seg > 1e-6])
    pts = pts[keep]
    acc = np.concatenate([[0.0], np.cumsum(seg[seg > 1e-6])])
    count = max(2, int(round(acc[-1] / spacing)) + 1)
    t = np.linspace(0.0, acc[-1], count)
    return np.stack([np.interp(t, acc, pts[:, k]) for k in range(3)], axis=1)


def segment_health(strands, spacing):
    """Shortest segment, the share of segments under a tenth of the point spacing (should be 0) and the share of joints that
    turn more than 90 degrees (folds; Epic-derived grooms here: ~2.9%)."""
    seg = np.concatenate([np.linalg.norm(np.diff(s, axis=0), axis=1) for s in strands])
    folds = joints = 0
    for s in strands[::5]:
        d = np.diff(s, axis=0)
        if len(d) > 1:
            folds += int(np.sum(np.einsum('ij,ij->i', d[:-1], d[1:]) < 0.0))
            joints += len(d) - 1
    return float(seg.min()), float(np.mean(seg < 0.1 * spacing)), folds / max(1, joints)


def fps(points, count, seed):
    """Farthest point sampling: evenly spread indices."""
    rng = np.random.default_rng(seed)
    chosen = [int(rng.integers(len(points)))]
    dist = np.linalg.norm(points - points[chosen[0]], axis=1)
    for _ in range(min(count, len(points)) - 1):
        chosen.append(int(dist.argmax()))
        dist = np.minimum(dist, np.linalg.norm(points - points[chosen[-1]], axis=1))
    return np.array(chosen)


class Author:
    def __init__(self, recipe):
        self.r = recipe
        self.head = np.array(recipe.get('head_centre', [0.0, 1.0, 170.0]))
        self.radii2 = np.array(recipe.get('head_radii', [8.0, 9.0, 9.5])) ** 2
        mesh_dir = ROOT / recipe['mesh_dir']
        self.scalp_mesh = read_obj(mesh_dir / (recipe['scalp'] + '.obj'))
        self.scalp = BVHTree.FromPolygons(*self.scalp_mesh)
        self.meshes = {name: read_obj(mesh_dir / (name + '.obj')) for name in recipe['collide']}
        self.coll = merged_bvh([self.scalp_mesh] + list(self.meshes.values()))
        self.margin = float(recipe.get('margin_cm', 1.1))
        self.rng = np.random.default_rng(int(recipe.get('seed', 5)))
        # Optional sections (face_waves, drape) draw from their own generator so recipes without them keep their exact result.
        self.rng2 = np.random.default_rng(int(recipe.get('seed', 5)) + 1000)
        self.stalls = 0
        self.relaxed = 0

    # ---- optional zones
    def front_weight(self, root):
        """1 for roots at the front and sides of the head, 0 behind (recipe face_waves.az_deg, 30 deg blend). Hair framing the
        face hung straight to the shoulders because the curl and the pull into its lock ramp in over 18-20 cm below the ear
        (2026-11-26, V004 face close-up vs the reference's waves from the cheek down)."""
        fw = self.r.get('face_waves')
        if not fw:
            return 0.0
        az = abs(math.degrees(math.atan2(root[0], root[1])))
        return float(1.0 - smooth((az - fw['az_deg']) / 30.0))

    def in_drape(self, roots):
        """Roots of the lock brought forward over one shoulder (recipe drape.side +1 = asset +X = the character's left)."""
        dr = self.r.get('drape')
        if not dr:
            return np.zeros(len(roots), dtype=bool)
        z = dr['zone']
        x = roots[:, 0] * dr['side']
        return (x > z['min_x']) & (roots[:, 1] > z['min_y']) & (roots[:, 1] < z['max_y']) & (roots[:, 2] < z['max_z'])

    # ---- geometry helpers
    def outward(self, p):
        return unit((p - self.head) / self.radii2)

    def on_scalp(self, p, height):
        hit = self.scalp.find_nearest(Vector(p))
        q = np.array(hit[0])
        return q + self.outward(q) * height

    def push_out(self, p, margin=None):
        margin = self.margin if margin is None else margin
        hit = self.coll.find_nearest(Vector(p), margin + 0.5)
        if hit[0] is None:
            return p
        q = np.array(hit[0])
        d = p - q
        dist = float(np.linalg.norm(d))
        if dist >= margin:
            return p
        if dist < 1e-4:
            d, dist = self.outward(p), 1.0
        return q + d / dist * margin

    # ---- one path from a root
    def tip_height(self, root, jitter):
        s = self.r['length']
        az = abs(math.degrees(math.atan2(root[0], root[1])))
        tip = s['side_tip_z'] + (s['back_tip_z'] - s['side_tip_z']) * float(smooth((az - 70.0) / 60.0))
        if root[2] > 175.5:
            tip = s['back_tip_z'] + 2.0
        return tip + jitter * s['jitter_cm']

    def path(self, root, wisp=False, jitter=0.0, drape=False):
        """Returns (points at DS spacing, index where the free fall starts)."""
        sw = self.r['sweep']
        side = 1.0 if root[0] >= 0 else -1.0
        crown = float(smooth((root[2] - 168.0) / 8.0))
        lift = (sw['lift_side_cm'] + (sw['lift_crown_cm'] - sw['lift_side_cm']) * crown) * (0.35 if wisp else 1.0)
        tip_z = self.r['wisp']['tip_z'] + jitter * 3.0 if wisp else self.tip_height(root, jitter)
        dr = self.r.get('drape') if drape else None
        if dr:
            tip_z = dr['tip_z'] + jitter * dr.get('jitter_cm', 3.0)
        p = np.array(root, dtype=np.float64)
        pts = [p.copy()]
        d = self.outward(p)
        s = 0.0
        # over the head
        while s < sw['max_head_cm']:
            n = self.outward(p)
            if wisp:
                w = np.array([side * 0.55, 0.25, -1.0])
            else:
                turn = float(smooth((sw['turn_y'] + 2.0 - p[1]) / 4.0))
                keep = np.clip((sw['ear_clear_z'] - p[2]) * 0.3, -0.4, 0.4) if abs(p[0]) > 5.5 else -0.12
                back = np.array([sw['fan'] * p[0] / 8.0, -1.0, keep])
                down = np.array([0.0, -0.15, -1.0])
                w = back * (1.0 - turn) + down * turn
            d = unit(w - n * float(w @ n))
            s += DS
            q = self.on_scalp(p + d * DS, lift * float(smooth(s / sw['lift_ramp_cm'])))
            # The nearest-point projection catches on ridges of the scalp mesh (above the ear): the point stops advancing and
            # the rest of the sweep budget stacks up in one spot (2026-11-24: 45% of the V002 strands had 10 points within
            # 0.03 cm, so did the generated guides, and the hair simulation blew up into a mop at any stiffness). A projection
            # that does not move the point forward is replaced by a free step over the collision meshes.
            if float((q - p) @ d) < 0.5 * DS:
                q = self.push_out(p + d * DS)
                self.stalls += 1
            p = q
            pts.append(p.copy())
            if wisp:
                if p[2] < self.r['wisp']['leave_z']:
                    break
            elif p[2] < sw['exit_z'] and p[1] < -1.0:
                break
        free = len(pts) - 1
        # free fall, sliding over the collision meshes
        fall = self.r['fall']
        v = d.copy()
        guard = 0
        budget = (self.r['wisp']['max_length_cm'] if wisp else dr['max_length_cm'] if dr else self.r['length']['max_length_cm']) * (1.0 + 0.06 * jitter)
        # Curtain: above the shoulders hair hangs from the head's outline and does not wrap into the nape. Without it the fall
        # kept the sweep's inward turn under the occiput and slid down the neck surface: a thin dark sheet hugging the neck
        # from behind and behind the ears (V003, 2026-11-24: median 6.8 cm from the neck axis at z 158-164, head 8.7).
        # The radius is the widest point of the strand's own sweep (the head outline at its azimuth), not the exit point,
        # which already sits under the occiput.
        axis = np.array([0.0, -2.0])
        curtain_r = 0.0 if dr else float(np.linalg.norm(np.array(pts)[:, :2] - axis, axis=1).max()) * float(fall.get('curtain_share', 0.0))
        curtain_z = float(fall.get('curtain_until_z', 1e9))
        while p[2] > tip_z and guard < 400 and len(pts) * DS < budget:
            guard += 1
            radial = np.array([p[0], p[1] + 2.0, 0.0])
            if dr:
                # Drape (2026-11-26, reference: one lock over the shoulder onto the chest): falls beside the neck, then is
                # brought forward over the shoulder once below drape.start_z and slides down the garment front.
                # The forward pull stops once the lock is in front of the body (drape.front_y): kept all the way down, it held
                # the lock out in the air in front of the bust (side preview, 2026-11-26).
                ahead = float(smooth((dr['start_z'] - p[2]) / 6.0)) * float(1.0 - smooth((p[1] - dr.get('front_y', 1e9)) / 4.0))
                # drape.inward pulls the lock toward the middle while it comes forward, until it is drape.inner_x from the
                # middle: without it the lock slid over the shoulder cap and hung down the outer edge of the mantle
                # (x 24-30 cm, V005 in game) instead of in front of the collarbone (reference).
                inward = dr.get('inward', 0.0) * ahead * float(smooth((abs(p[0]) - dr.get('inner_x', 0.0)) / 3.0))
                g = np.array([side * (dr['out'] * (1.0 - ahead) - inward), dr['forward'] * ahead, -1.0])
                v = unit(v * (1.0 - fall['turn']) + unit(g) * fall['turn'])
                target = p + v * DS
                p = self.push_out(target)
                push = p - target
                if float(np.linalg.norm(push)) > 1e-6:
                    n = unit(push)
                    v = unit(v - n * min(0.0, float(v @ n)))
                pts.append(p.copy())
                continue
            # Beside the neck the fall leans back so side hair passes behind the shoulders (2026-11-23: side locks slid
            # out over the shoulder caps and hung as a wide bell in front view).
            # Only until the strand is behind the shoulder plane: applied everywhere it pushed the hair 30 cm out behind
            # the back like a wind-blown sheet (side view, 2026-11-23).
            behind = float(smooth((p[1] - fall['behind_y']) / 6.0))
            back = (fall['back_bias'] + fall['side_back_bias'] * float(smooth((abs(p[0]) - 6.0) / 8.0))) * behind
            g = np.array([0.0, 0.2 if wisp else -back, -1.0]) + unit(radial) * fall['out_bias'] * float(1.0 - smooth((len(pts) - free) * DS / 18.0))
            v = unit(v * (1.0 - fall['turn']) + unit(g) * fall['turn'])
            target = p + v * DS
            step = target.copy()
            if curtain_r > 0.0 and step[2] > curtain_z:
                rv = step[:2] - axis
                r = float(np.linalg.norm(rv))
                if r < curtain_r:
                    step[:2] = axis + rv / max(r, 1e-6) * curtain_r
            p = self.push_out(step)
            # Slide, not bounce: a step pushed back out of a collision mesh (or the curtain) loses its velocity into that
            # surface. Keeping it made the strands zig-zag over the collar and upper back (2026-11-24: 7% of the 1.5 cm
            # segments turned > 90 deg).
            push = p - target
            if float(np.linalg.norm(push)) > 1e-6:
                n = unit(push)
                v = unit(v - n * min(0.0, float(v @ n)))
            pts.append(p.copy())
        return np.array(pts), free

    def curl(self, pts, free, amplitude, wavelength, phase, hand, plane=0.0, front=0.0):
        """Helical offset around the path below the head; ramps in over curl.ramp_cm (face_waves.start_cm / ramp_cm at the
        front of the head, blended by front_weight)."""
        c = self.r['curl']
        fw = self.r.get('face_waves') or {}
        start = c['start_cm'] + (fw.get('start_cm', c['start_cm']) - c['start_cm']) * front
        ramp = c['ramp_cm'] + (fw.get('ramp_cm', c['ramp_cm']) - c['ramp_cm']) * front
        out = pts.copy()
        n = len(pts)
        for i in range(free, n):
            s = (i - free) * DS - start
            if s <= 0:
                continue
            t = unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
            ref = np.array([1.0, 0.0, 0.0]) if abs(t[0]) < 0.8 else np.array([0.0, 1.0, 0.0])
            u = unit(np.cross(t, ref))
            w = np.cross(t, u)
            u, w = u * math.cos(plane) + w * math.sin(plane), w * math.cos(plane) - u * math.sin(plane)
            a = amplitude * float(smooth(s / ramp)) * (1.0 + c['tip_gain'] * s / 60.0)
            ang = phase + hand * 2.0 * math.pi * s / wavelength
            out[i] = self.push_out(pts[i] + (u * math.cos(ang) + w * (math.sin(ang) * c['flatten'])) * a)
        return out

    def relax_folds(self, pts, passes=3):
        """Straightens joints that turn back on themselves (> 90 deg): the joint moves to its neighbours' midpoint and is
        pushed out of the collision meshes again. Curls pressed onto the collar and upper back zig-zagged (2026-11-24:
        5.8% of the joints folded, Epic-derived grooms ~2.9%); stiff zig-zag guides read as frizz and load the solver."""
        pts = pts.copy()
        for _ in range(passes):
            d = np.diff(pts, axis=0)
            if len(d) < 2:
                break
            folded = np.nonzero(np.einsum('ij,ij->i', d[:-1], d[1:]) < 0.0)[0] + 1
            if not len(folded):
                break
            for k in folded:
                if k < len(pts) - 1:
                    pts[k] = self.push_out(0.5 * (pts[k - 1] + pts[k + 1]))
            self.relaxed += len(folded)
        return pts

    # ---- braids
    def braid_rows(self):
        spec = self.r.get('braid')
        rows = []
        if not spec:
            return rows
        for row in spec['rows']:
            for mirror in (1.0, -1.0):
                ctrl = np.array(row['points'], dtype=np.float64) * np.array([mirror, 1.0, 1.0])
                seg = np.linalg.norm(np.diff(ctrl, axis=0), axis=1)
                acc = np.concatenate([[0.0], np.cumsum(seg)])
                ts = np.arange(0.0, acc[-1], 0.25)
                line = np.stack([np.interp(ts, acc, ctrl[:, k]) for k in range(3)], axis=1)
                for _ in range(3):  # smooth the polyline, then put it back on the scalp
                    line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4.0
                centre = np.array([self.on_scalp(p, 0.0) for p in line])
                tail = []
                p = centre[-1].copy()
                for _ in range(int(spec['tail_cm'] / 0.25)):
                    p = self.push_out(p + np.array([0.0, -0.05, -0.25]), 0.3)
                    tail.append(p.copy())
                centre = np.vstack([centre, np.array(tail)]) if tail else centre
                normal = np.array([self.outward(p) for p in centre])
                tangent = np.gradient(centre, axis=0)
                tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
                sidev = np.cross(tangent, normal)
                sidev /= np.linalg.norm(sidev, axis=1, keepdims=True)
                rows.append(dict(centre=centre, normal=normal, side=sidev, scalp_count=len(line), mirror=mirror))
        return rows

    def braid_strands(self, roots, rows):
        """Returns (strand list, used root mask)."""
        spec = self.r['braid']
        used = np.zeros(len(roots), dtype=bool)
        strands = []
        if not rows:
            return strands, used
        best = np.full(len(roots), 1e9)
        best_row = np.full(len(roots), -1)
        best_idx = np.zeros(len(roots), dtype=int)
        for ri, row in enumerate(rows):
            line = row['centre'][:row['scalp_count']]
            tree = KDTree(len(line))
            for i, p in enumerate(line):
                tree.insert(Vector(p), i)
            tree.balance()
            for k, root in enumerate(roots):
                _, idx, dist = tree.find(Vector(root))
                if dist < best[k]:
                    best[k], best_row[k], best_idx[k] = dist, ri, idx
        used = best < spec['band_cm']
        a, b, rb, pitch = spec['amp_side_cm'], spec['amp_out_cm'], spec['bundle_cm'], spec['pitch_cm']
        base = b + rb + 0.15
        for k in np.nonzero(used)[0]:
            row = rows[best_row[k]]
            centre, normal, sidev = row['centre'], row['normal'], row['side']
            n = len(centre)
            i0 = int(best_idx[k])
            idx = np.arange(i0, n, 2)  # 0.5 cm
            if len(idx) < 6:
                used[k] = False
                continue
            j = int(self.rng.integers(3))
            ang = self.rng.uniform(0, 2 * math.pi)
            rad = rb * math.sqrt(self.rng.uniform(0.02, 1.0))
            t = idx * 0.25
            theta = 2 * math.pi * t / pitch + 2 * math.pi * j / 3.0
            taper = 1.0 - 0.6 * smooth((idx - row['scalp_count']) / max(1.0, n - row['scalp_count']))
            off_side = (a * np.sin(theta) + rad * math.cos(ang)) * taper
            off_out = base + (b * np.sin(2 * theta) + rad * math.sin(ang)) * taper
            weave = centre[idx] + sidev[idx] * off_side[:, None] + normal[idx] * off_out[:, None]
            lead = roots[k] + (centre[idx] - centre[i0])
            blend = smooth((t - t[0]) / spec['join_cm'])[:, None]
            pts = lead * (1.0 - blend) + weave * blend
            pts[0] = roots[k]
            keep = max(6, int(len(pts) * self.rng.uniform(0.85, 1.0)))
            strands.append(pts[:keep])
        return strands, used

    # ---- the whole style
    def build(self, roots):
        r = self.r
        started = time.time()
        rows = self.braid_rows()
        braid, in_braid = self.braid_strands(roots, rows)
        loose = np.nonzero(~in_braid)[0]
        lr = roots[loose]
        say('[PNGroomAuthor] roots %d, braid %d, loose %d (%.0fs)' % (len(roots), len(braid), len(loose), time.time() - started))

        wz = r['wisp']
        wisp_zone = (lr[:, 1] > wz['min_y']) & (np.abs(lr[:, 0]) > wz['min_abs_x']) & (lr[:, 2] < wz['max_z'])
        drape_zone = self.in_drape(lr)

        # locks
        lock_idx = fps(lr, r['locks'], 1)
        locks = []
        c = r['curl']
        fwr = r.get('face_waves') or {}

        def make_lock(n, li, drape):
            pts, free = self.path(lr[li], False, self.rng.uniform(-1, 1), drape)
            amp = self.rng.uniform(*c['amplitude_cm'])
            lam = self.rng.uniform(*c['wavelength_cm'])
            hand = 1.0 if (lr[li][0] >= 0) == (n % 5 != 0) else -1.0
            phase = self.rng.uniform(0, 2 * math.pi)
            plane = self.rng.uniform(0, math.pi)
            return dict(pts=self.curl(pts, free, amp, lam, phase, hand, plane, self.front_weight(lr[li])), free=free, lam=lam,
                        hand=hand, phase=phase, exit=pts[free], drape=drape)

        for n, li in enumerate(lock_idx):
            locks.append(make_lock(n, li, False))
        if drape_zone.any():
            # The drape gets locks of its own: its sub-guides are pulled only into locks that also come forward.
            zone_idx = np.nonzero(drape_zone)[0]
            for n, k in enumerate(fps(lr[zone_idx], r['drape']['locks'], 3)):
                locks.append(make_lock(len(lock_idx) + n, zone_idx[k], True))
        say('[PNGroomAuthor] locks %d (drape %d) (%.0fs)' % (len(locks), sum(1 for k in locks if k['drape']), time.time() - started))
        trees = {}
        for kind in (False, True):
            members = [i for i, lock in enumerate(locks) if lock['drape'] == kind]
            if members:
                tree = KDTree(len(members))
                for i in members:
                    tree.insert(Vector(locks[i]['exit']), i)
                tree.balance()
                trees[kind] = tree

        # sub-guides
        sub_idx = fps(lr, r['sub_guides'], 2)
        subs = []
        cl = r['clump']
        for si in sub_idx:
            root = lr[si]
            is_wisp = bool(wisp_zone[si]) and self.rng.uniform() < wz['share']
            is_drape = bool(drape_zone[si]) and not is_wisp and self.rng2.uniform() < r['drape']['share']
            pts, free = self.path(root, is_wisp, self.rng.uniform(-1, 1), is_drape)
            front = self.front_weight(root)
            if not is_wisp:
                lock = locks[trees[is_drape].find(Vector(pts[free]))[1]]
                lp = lock['pts']
                ang0 = self.rng.uniform(0, 2 * math.pi)
                rad = cl['lock_radius_cm'] * math.sqrt(self.rng.uniform(0.05, 1.0))
                lock_ramp = cl['lock_ramp_cm'] + (fwr.get('lock_ramp_cm', cl['lock_ramp_cm']) - cl['lock_ramp_cm']) * front
                n = len(pts)
                for i in range(free, n):
                    s = (i - free) * DS
                    w = cl['lock_pull'] * float(smooth(s / lock_ramp))
                    j = min(i - free + lock['free'], len(lp) - 1)
                    target = lp[j] + ((pts[i] - pts[min(n - 1, len(lp) - 1 - lock['free'] + free)]) if i - free + lock['free'] > len(lp) - 1 else 0.0)
                    t = unit(lp[min(j + 1, len(lp) - 1)] - lp[max(j - 1, 0)])
                    ref = np.array([1.0, 0.0, 0.0]) if abs(t[0]) < 0.8 else np.array([0.0, 1.0, 0.0])
                    u = unit(np.cross(t, ref))
                    v = np.cross(t, u)
                    ang = ang0 + lock['hand'] * 2.0 * math.pi * s / lock['lam'] * cl['twist']
                    target = target + (u * math.cos(ang) + v * math.sin(ang)) * rad
                    pts[i] = self.push_out(pts[i] * (1.0 - w) + target * w)
            else:
                amp = self.rng.uniform(*wz.get('curl_amplitude_cm', [0.25, 0.6]))
                pts = self.curl(pts, free, amp, self.rng.uniform(*wz.get('curl_wavelength_cm', [7, 10])), self.rng.uniform(0, 6.28),
                                1.0, 0.0, front)
            subs.append(dict(pts=pts, free=free, wisp=is_wisp, root=root, drape=is_drape))
        say('[PNGroomAuthor] sub-guides %d (%.0fs)' % (len(subs), time.time() - started))
        sub_tree = KDTree(len(sub_idx))
        for i, si in enumerate(sub_idx):
            sub_tree.insert(Vector(lr[si]), i)
        sub_tree.balance()

        # strands
        owner = np.array([sub_tree.find(Vector(p))[1] for p in lr])
        st = r['strand']
        strands = []
        for gi, sub in enumerate(subs):
            members = np.nonzero(owner == gi)[0]
            if not len(members):
                continue
            g = sub['pts']
            n = len(g)
            s = np.arange(n) * DS
            cfade = smooth(s / st['root_fade_cm'])[:, None]
            spread = (st['clump_radius_cm'] * (1.0 + st['tip_spread'] * s / max(s[-1], 1.0)))[:, None]
            for m in members:
                d0 = lr[m] - sub['root']
                e = self.rng.normal(size=3)
                e = e / np.linalg.norm(e) * math.sqrt(self.rng.uniform(0.02, 1.0))
                pts = g + d0 * (1.0 - cfade) + e * spread * cfade
                if self.rng.uniform() < st['flyaway_share']:
                    k = self.rng.normal(size=(3, 3))
                    wob = sum(np.sin(s[:, None] * (0.25 + 0.2 * q) + k[q] * 6.0) * k[q] for q in range(3))
                    pts = pts + wob * st['flyaway_cm'] * cfade
                keep = max(8, int(n * self.rng.uniform(st['length_min'], 1.0)))
                out = pts[:keep].copy()
                out[0] = lr[m]
                relaxed = self.relax_folds(even_spacing(out, st['point_spacing_cm']))
                strands.append(even_spacing(relaxed, st['point_spacing_cm']))  # relaxing shortens the folded segments
        say('[PNGroomAuthor] strands %d (%.0fs)' % (len(strands), time.time() - started))
        return dict(strands=strands, braid=braid, locks=[k['pts'] for k in locks], subs=[k['pts'] for k in subs], rows=rows,
                    wisps=sum(1 for k in subs if k['wisp']), drapes=sum(1 for k in subs if k['drape']))


# ---- Blender side
def curves_object(name, strands, root_radius, tip_radius, group_id=None):
    curves = bpy.data.hair_curves.new(name)
    curves.add_curves([len(s) for s in strands])
    flat = np.concatenate(strands).astype(np.float32)
    curves.points.foreach_set('position', flat.ravel())
    radius = np.concatenate([np.linspace(root_radius, tip_radius, len(s)) for s in strands]).astype(np.float32)
    attribute = curves.attributes.get('radius') or curves.attributes.new('radius', 'FLOAT', 'POINT')
    attribute.data.foreach_set('value', radius)
    # Poly curves (no knots for Unreal's importer). Creating the builtin 'curve_type' attribute by hand crashed / hung the
    # Alembic export (2026-11-23); set_types is the API for it.
    curves.set_types(type='POLY')
    obj = bpy.data.objects.new(name, curves)
    bpy.context.scene.collection.objects.link(obj)
    if group_id is not None:
        obj['groom_group_id'] = int(group_id)
    return obj


def resample(strands, spacing):
    """All strands as one point array at an even spacing, with per-point tangent and strand index."""
    pts, tans, ids = [], [], []
    for i, s in enumerate(strands):
        seg = np.linalg.norm(np.diff(s, axis=0), axis=1)
        acc = np.concatenate([[0.0], np.cumsum(seg)])
        if acc[-1] <= 0:
            continue
        t = np.arange(0.0, acc[-1], spacing)
        q = np.stack([np.interp(t, acc, s[:, k]) for k in range(3)], axis=1)
        d = np.gradient(q, axis=0) if len(q) > 1 else np.zeros_like(q)
        pts.append(q)
        tans.append(d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6))
        ids.append(np.full(len(q), i))
    return np.concatenate(pts), np.concatenate(tans), np.concatenate(ids)


def raster_view(meshes, hair_sets, view, size):
    """Orthographic CPU preview (no GPU, no Cycles: a Cycles CPU hair preview of 12.5k strands did not finish in 7 h,
    2026-11-23). Meshes are ray cast per pixel, strands are splatted with a depth test and Kajiya-Kay shading."""
    name, az, target, height_cm = view
    w, h = size
    scale = h / height_cm
    a = math.radians(az)
    d = np.array([math.sin(a), math.cos(a), 0.0])
    right = np.array([-math.cos(a), math.sin(a), 0.0])
    up = np.array([0.0, 0.0, 1.0])
    t = np.array(target, dtype=np.float64)
    light = unit(np.array([0.35, 0.55, 0.75]))
    img = np.zeros((h, w, 3))
    img[:] = np.linspace(0.62, 0.42, h)[:, None, None] * np.array([0.85, 0.9, 1.0])
    depth = np.full((h, w), -1e9)
    verts, faces, colours, ranges = [], [], [], []
    for mesh, colour in meshes:
        base = len(verts)
        verts.extend(mesh[0])
        faces.extend((x + base, y + base, z + base) for x, y, z in mesh[1])
        ranges.append(len(faces))
        colours.append(np.array(colour))
    bvh = BVHTree.FromPolygons(verts, faces)
    ranges = np.array(ranges)
    ray = Vector(-d)
    for py in range(0, h):
        v = (h / 2 - py) / scale
        row0 = t + up * v + d * 500.0
        for px in range(0, w):
            u = (px - w / 2) / scale
            hit = bvh.ray_cast(Vector(row0 + right * u), ray, 1000.0)
            if hit[0] is None:
                continue
            n = np.array(hit[1])
            if n @ d < 0:
                n = -n
            col = colours[int(np.searchsorted(ranges, hit[2], side='right'))]
            img[py, px] = col * (0.35 + 0.65 * max(0.0, float(n @ light)))
            depth[py, px] = 500.0 - hit[3]
    for (pts, tans, ids), colour in hair_sets:
        rel = pts - t
        px = np.round(rel @ right * scale + w / 2).astype(int)
        py = np.round(h / 2 - rel @ up * scale).astype(int)
        z = rel @ d
        ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
        px, py, z, tt, sid = px[ok], py[ok], z[ok], tans[ok], ids[ok]
        vis = z > depth[py, px] - 0.05
        px, py, z, tt, sid = px[vis], py[vis], z[vis], tt[vis], sid[vis]
        hvec = unit(light + d)
        diff = np.sqrt(np.clip(1.0 - (tt @ light) ** 2, 0.0, 1.0))
        spec = np.sqrt(np.clip(1.0 - (tt @ hvec) ** 2, 0.0, 1.0)) ** 60
        rng = np.random.default_rng(3)
        tone = (0.8 + 0.4 * rng.random(int(sid.max()) + 1))[sid]
        col = np.array(colour)[None, :] * (0.3 + 0.7 * diff)[:, None] * tone[:, None] + spec[:, None] * 0.55
        order = np.argsort(z)
        img[py[order], px[order]] = np.clip(col[order], 0.0, 1.0)
    return img


def save_png(img, path):
    h, w, _ = img.shape
    image = bpy.data.images.new(Path(path).stem, w, h)
    rgba = np.concatenate([img[::-1], np.ones((h, w, 1))], axis=2).astype(np.float32)
    image.pixels.foreach_set(rgba.ravel())
    image.filepath_raw = path
    image.file_format = 'PNG'
    image.save()


def preview(author, result, stem, recipe):
    meshes = [(author.scalp_mesh, (0.82, 0.64, 0.56))]
    for name, mesh in author.meshes.items():
        meshes.append((mesh, (0.78, 0.62, 0.55) if name == 'Body' else (0.16, 0.18, 0.36)))
    hair_colour = tuple(recipe.get('preview_colour', [0.85, 0.62, 0.28]))
    views = recipe.get('preview_views') or [['front', 0, [0, 0, 140], 100], ['q_right', 45, [0, 0, 140], 100],
                                             ['side', 90, [0, 0, 140], 100], ['back', 180, [0, 0, 140], 100],
                                             ['head_q', 35, [0, 2, 165], 36], ['head_side', 90, [0, 0, 165], 36]]
    size = tuple(recipe.get('preview_size', [300, 400]))
    sets = []
    for strands in (result['strands'], result['braid']):
        if strands:
            keep = int(recipe.get('preview_max_strands', 6000))
            strands = strands[::max(1, len(strands) // keep)]  # full grooms would need ~1e8 splat points
            sets.append((resample(strands, 0.5 / (size[1] / 36.0)), hair_colour))
    panels = []
    for view in views:
        started = time.time()
        panels.append(raster_view(meshes, sets, view, size))
        say('[PNGroomAuthor] preview %s (%.0fs)' % (view[0], time.time() - started))
    sheet = np.concatenate(panels, axis=1)
    save_png(sheet, stem + '_preview.png')
    return stem + '_preview.png'


def merge_into(dst, src):
    for key, value in src.items():
        if isinstance(value, dict) and isinstance(dst.get(key), dict):
            merge_into(dst[key], value)
        else:
            dst[key] = value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--recipe', required=True)
    parser.add_argument('--preview', action='store_true')
    parser.add_argument('--no-export', action='store_true')
    parser.add_argument('--limit', type=int, default=0, help='use every Nth root (fast shape checks)')
    parser.add_argument('--dump', action='store_true', help='strand points to <out>_dump.npz')
    parser.add_argument('--overlay', default='', help='trial values: a JSON file merged over the recipe (nested keys merge)')
    parser.add_argument('--out', default='', help='output stem instead of the recipe "out" (keeps trials apart)')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    recipe_path = Path(args.recipe) if Path(args.recipe).is_absolute() else ROOT / args.recipe
    recipe = json.loads(recipe_path.read_text(encoding='utf-8-sig'))
    # Trials (2026-11-26): V005b-d were shape trials of a few recipe values each, run side by side at --limit 3 with
    # --preview; a copied recipe per trial (and a helper to merge it) was replaced by --overlay / --out.
    if args.overlay:
        merge_into(recipe, json.loads(Path(args.overlay).read_text(encoding='utf-8-sig')))
        recipe['overlay'] = str(Path(args.overlay).resolve())
    if args.out:
        recipe['out'] = str(Path(args.out).resolve())
    started = time.time()
    roots = read_roots(ROOT / recipe['roots'])
    if args.limit > 1:
        roots = roots[::args.limit]
    author = Author(recipe)
    result = author.build(roots)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    st = recipe['strand']
    hair = curves_object('PNHair', result['strands'], st['root_radius_cm'], st['tip_radius_cm'], 0)
    objects = [hair]
    if result['braid']:
        objects.append(curves_object('PNHairBraid', result['braid'], st['root_radius_cm'], st['root_radius_cm'] * 0.8, 1))
    guides = curves_object('PNGuides_Locks', result['locks'], 0.05, 0.05)
    guides.hide_render = True
    out = ROOT / recipe['out']
    out.parent.mkdir(parents=True, exist_ok=True)
    receipt = dict(recipe=str(recipe_path), overlay=recipe.get('overlay', ''), roots=int(len(roots)), strands=len(result['strands']), braid_strands=len(result['braid']),
                   locks=len(result['locks']), sub_guides=len(result['subs']), wisp_sub_guides=result['wisps'],
                   drape_sub_guides=result['drapes'],
                   points=int(sum(len(s) for s in result['strands']) + sum(len(s) for s in result['braid'])),
                   max_length_cm=float(max(np.linalg.norm(np.diff(s, axis=0), axis=1).sum() for s in result['strands'])),
                   lowest_tip_z=float(min(s[-1][2] for s in result['strands'])), sweep_stalls=author.stalls, relaxed_joints=author.relaxed)
    receipt['segment_min_cm'], receipt['tiny_segment_share'], receipt['fold_share'] = segment_health(result['strands'], st['point_spacing_cm'])
    if receipt['tiny_segment_share'] > 0.001:
        raise RuntimeError('[PNGroomAuthor] %.2f%% of the segments are near zero: Unreal would simulate stacked points'
                           % (100 * receipt['tiny_segment_share']))
    if not args.no_export:
        bpy.ops.object.select_all(action='DESELECT')
        for obj in objects:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = hair
        bpy.ops.wm.alembic_export(filepath=str(out) + '.abc', selected=True, start=1, end=1, global_scale=1.0,
                                  export_hair=True, export_particles=False, export_custom_properties=True)
        receipt['abc'] = str(out) + '.abc'
        # Blender's Alembic export writes no per-curve groom_group_id: the braid roots go to a side file and Unreal moves those
        # strands into a static group after import (UPNGroomEditLibrary::MoveStrandsToStaticGroup).
        roots_file = str(out) + '_braid_roots.bin'
        np.array([b[0] for b in result['braid']] or np.zeros((0, 3)), dtype='<f4').tofile(roots_file)
        receipt['braid_roots'] = roots_file
    if args.preview:
        receipt['preview'] = preview(author, result, str(out), recipe)
    if args.dump:
        flat = result['strands'] + result['braid']
        np.savez(str(out) + '_dump.npz', points=np.concatenate(flat), counts=np.array([len(x) for x in flat]),
                 braid=np.array([0] * len(result['strands']) + [1] * len(result['braid'])))
        receipt['dump'] = str(out) + '_dump.npz'
    if not args.no_export:
        bpy.ops.wm.save_as_mainfile(filepath=str(out) + '.blend')
    receipt['seconds'] = round(time.time() - started, 1)
    Path(str(out) + '.json').write_text(json.dumps(receipt, indent=1), encoding='utf-8')
    say('[PNGroomAuthor] receipt %s' % json.dumps(receipt))


main()
