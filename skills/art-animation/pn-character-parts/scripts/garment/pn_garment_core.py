"""Garment geometry shared by the Blender blockout and the engine garment builder (pure Python + numpy, no bpy/unreal).

Coordinates: Blender metres as written by PNExportCharacterReferenceV001 (UE cm (x, y, z) -> (x, -y, z) / 100).
Azimuth: 0 = character front (toes), +90 = character left. Heights: metres above the floor ('pelvis+0.14' allowed).

A layer surface is a grid of columns (azimuth) x rows (top -> hem). Its radius at (azimuth, z) is the largest radius of
the body/inner layers from the layer top down to z (never cuts into hips or an inner layer) + ease + flare * t^1.4,
plus optional flute folds whose amplitude grows toward the hem. Same recipe -> same mesh (deterministic).
"""
import json
import math
from pathlib import Path

import numpy as np

AZ_STEP = 3.0
Z_STEP = 0.01


class Reference:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.manifest = json.loads((self.folder / 'manifest.json').read_text(encoding='utf-8'))
        self.meshes = {}
        for row in self.manifest['meshes']:
            if row.get('ok'):
                data = json.loads(Path(row['file']).read_text(encoding='utf-8'))
                self.meshes[row['name']] = dict(row=row, verts=np.array(data['verts'], dtype=float), tris=data['tris'])
        self.landmarks = {k: np.array(v) for k, v in self.manifest['landmarks'].items()}
        body = self.meshes['Body']['verts']
        low = [body[:, 2].min()] + [m['verts'][:, 2].min() for n, m in self.meshes.items() if 'Boots' in n]
        self.floor = float(min(low))
        self.axis = self.landmarks['pelvis'][:2].copy()
        fwd = (self.landmarks['ball_l'] + self.landmarks['ball_r'] - self.landmarks['foot_l'] - self.landmarks['foot_r'])[:2]
        self.fwd = fwd / np.linalg.norm(fwd)
        left = (self.landmarks['thigh_l'] - self.landmarks['thigh_r'])[:2]
        left = left - self.fwd * np.dot(left, self.fwd)
        self.left = left / np.linalg.norm(left)
        self.top = float(max(m['verts'][:, 2].max() for n, m in self.meshes.items() if n in ('Body', 'Face')))

    def height(self, expr):
        if isinstance(expr, (int, float)):
            return float(expr)
        expr = str(expr).replace(' ', '')
        for sign in ('+', '-'):
            if sign in expr[1:]:
                name, value = expr.split(sign, 1)
                return self.landmarks[name][2] - self.floor + float(value) * (1 if sign == '+' else -1)
        return self.landmarks[expr][2] - self.floor

    def direction(self, azimuth_deg):
        a = math.radians(azimuth_deg)
        return self.fwd * math.cos(a) + self.left * math.sin(a)

    def parts(self, sources, hidden=()):
        return [m['verts'] for n, m in self.meshes.items() if any(s in n for s in sources) and not any(h in n for h in hidden)]


class Occupancy:
    """Max radius from the body axis per (azimuth bin, z bin); arms/sleeves beyond the first radial gap are dropped."""

    def __init__(self, ref, point_sets):
        self.ref = ref
        self.az = np.arange(-180.0, 180.0, AZ_STEP)
        self.nz = int(math.ceil((ref.top - ref.floor) / Z_STEP)) + 2
        self.grid = np.zeros((len(self.az), self.nz))
        pts = np.vstack(point_sets)
        radius = np.hypot(*(pts[:, :2] - ref.axis).T)
        z_bin = ((pts[:, 2] - ref.floor) / Z_STEP).astype(int)
        keep = np.ones(len(pts), dtype=bool)
        for zi in np.unique(z_bin):
            mask = z_bin == zi
            r = np.sort(radius[mask])
            gaps = np.where((np.diff(r) > 0.04) & (r[:-1] > 0.06))[0]
            if len(gaps):
                keep &= ~(mask & (radius > r[gaps[0]] + 1e-4))
        pts = pts[keep]
        rel = pts[:, :2] - ref.axis
        fwd, left = rel @ ref.fwd, rel @ ref.left
        az = np.degrees(np.arctan2(left, fwd))
        r = np.hypot(fwd, left)
        ai = np.clip(((az + 180.0) / AZ_STEP).astype(int), 0, len(self.az) - 1)
        zi = np.clip(((pts[:, 2] - ref.floor) / Z_STEP).astype(int), 0, self.nz - 1)
        np.maximum.at(self.grid, (ai, zi), r)
        spread = self.grid.copy()
        for shift in (-2, -1, 1, 2):
            spread = np.maximum(spread, np.roll(self.grid, shift, axis=0))
        # Empty bins inside the body's height range are sampling holes (1 cm x 3 deg bins on a ~30k-vertex body), not
        # gaps: fill them along z. Without this a skirt whose top row hit a hole put that vertex 2-4 cm from the axis,
        # inside the waist (found 2026-11-19 under the mage's belt).
        z_lo = int(max((pts[:, 2].min() - ref.floor) / Z_STEP, 0))
        z_hi = int(min((pts[:, 2].max() - ref.floor) / Z_STEP, self.nz - 1))
        for column in spread:
            inside = column[z_lo:z_hi + 1]
            good = inside > 0.0
            if 2 <= good.sum() < len(inside):
                idx = np.arange(len(inside))
                inside[~good] = np.interp(idx[~good], idx[good], inside[good])
        self.grid = spread

    def index(self, azimuth):
        return int(((azimuth + 180.0) % 360.0) / AZ_STEP) % len(self.az)

    def column(self, azimuth):
        return self.grid[self.index(azimuth)]

    def stamp(self, azimuth, zs, radii):
        i = self.index(azimuth)
        for z, r in zip(zs, radii):
            zi = int(min(max(z / Z_STEP, 0), self.nz - 1))
            self.grid[i, zi] = max(self.grid[i, zi], r)


def interp_keys(keys, azimuth):
    if not isinstance(keys, list):
        return float(keys)
    keys = sorted(keys)
    xs, ys = [k[0] for k in keys], [k[1] for k in keys]
    return float(np.interp(azimuth, xs, ys))


def skirt(ref, occ, layer, row_spacing=0.03, az_step=AZ_STEP):
    """Surface grid for a skirt layer. Returns dict with verts (cols, rows+1, 3), per-vertex t / depth below top, column
    azimuths and arc length, quad material ids (0 body, 2 trim), and the layer report. Stamps the occupancy."""
    a0, a1 = layer['span']
    full = (a1 - a0) >= 359.0
    # a full ring must not repeat the -180/+180 column: the wrap face would be degenerate (Chaos skinning warning)
    azimuths = list(np.arange(a0, a1 + 1e-6, az_step)) if not full else list(np.arange(-180.0, 180.0 - 1e-6, az_step))
    top = ref.height(layer['top'])
    ease, gap = layer.get('ease_top', 0.02), layer.get('offset', 0.008)
    folds = layer.get('folds') or {}
    hem_heights = [interp_keys(layer['hem'], a) for a in azimuths]
    rows = max(4, int(round((top - min(hem_heights)) / row_spacing)))
    grid = np.zeros((len(azimuths), rows + 1, 3))
    radii_all = np.zeros((len(azimuths), rows + 1))
    t_all = np.zeros((len(azimuths), rows + 1))
    depth_all = np.zeros((len(azimuths), rows + 1))
    for c, azimuth in enumerate(azimuths):
        hem = hem_heights[c]
        flare = interp_keys(layer.get('flare', 0.3), azimuth)
        column = occ.column(azimuth)
        running = 0.0
        for k in range(rows + 1):
            t = k / rows
            z = top + (hem - top) * t
            zi_top, zi = int(top / Z_STEP), int(max(z, 0) / Z_STEP)
            running = max(running, column[min(zi, occ.nz - 1):min(zi_top, occ.nz - 1) + 1].max(initial=0.0))
            radii_all[c, k] = running + (ease if k == 0 else max(ease, gap)) + flare * t ** 1.4
            t_all[c, k], depth_all[c, k] = t, top - z
    # arc length along the hem ring drives fold phase and UV u
    arc = np.zeros(len(azimuths))
    for c in range(1, len(azimuths)):
        arc[c] = arc[c - 1] + math.radians(az_step) * 0.5 * (radii_all[c, -1] + radii_all[c - 1, -1])
    if folds:
        per_m, amp_hem, amp_top = folds.get('count_per_m', 6.0), folds.get('amp_hem', 0.02), folds.get('amp_top', 0.0)
        phase = np.sin(2 * math.pi * per_m * arc)
        radii_all += (amp_top + (amp_hem - amp_top) * t_all ** 1.2) * phase[:, None]
    # Hang clearance: a flared column can swing to vertical in motion; its hem then sits at top - (column length).
    # Raise the hem until even a straight hang clears the floor by `hang_clearance` (re-run; occupancy not yet stamped).
    clearance = layer.get('hang_clearance')
    passes = layer.get('_hang_pass', 0)
    if clearance is not None and passes < 4:
        # Columns in front of the feet cannot swing to vertical (the boots stop them) and their length includes the
        # jog over the toes, so the raise is capped at hang_max_raise above the designed hem.
        original = layer.get('_hem_original', layer['hem'])
        max_raise = layer.get('hang_max_raise', 0.04)
        raised, worst = [], 0.0
        for c, azimuth in enumerate(azimuths):
            key_az = float(((azimuth + 180.0) % 360.0) - 180.0 if full else azimuth)
            zs = np.array([top + (hem_heights[c] - top) * t for t in t_all[c]])
            length = float(np.sum(np.hypot(np.diff(radii_all[c]), np.diff(zs))))
            short = clearance - (top - length)
            ceiling = interp_keys(original, key_az) + max_raise
            target = min(hem_heights[c] + max(short, 0.0), ceiling)
            worst = max(worst, target - hem_heights[c])
            raised.append([key_az, target])
        if worst > 0.002:
            again = dict(layer, hem=raised, _hang_pass=passes + 1, _hem_original=original)
            return skirt(ref, occ, again, row_spacing, az_step)
    for c, azimuth in enumerate(azimuths):
        d = ref.direction(azimuth)
        for k in range(rows + 1):
            z = top + (hem_heights[c] - top) * t_all[c, k]
            xy = ref.axis + d * radii_all[c, k]
            grid[c, k] = (xy[0], xy[1], ref.floor + z)
        occ.stamp(azimuth, [top + (hem_heights[c] - top) * t for t in t_all[c]], radii_all[c])
    trim = layer.get('trim') or {}
    trim_w, edges = trim.get('width', 0.0), trim.get('edges', [])
    quad_mats = np.zeros((len(azimuths) - (0 if full else 1), rows), dtype=int)
    total = arc[-1]
    for c in range(quad_mats.shape[0]):
        c2 = (c + 1) % len(azimuths)
        for k in range(rows):
            z_mid = 0.5 * (grid[c, k, 2] + grid[c, k + 1, 2]) - ref.floor
            hem_mid = 0.5 * (hem_heights[c] + hem_heights[c2])
            is_trim = 'hem' in edges and (z_mid - hem_mid) < trim_w
            if 'sides' in edges and not full:
                s = 0.5 * (arc[c] + arc[c2])
                is_trim = is_trim or s < trim_w or (total - s) < trim_w
            quad_mats[c, k] = 2 if is_trim else 0
    report = dict(name=layer['name'], kind='skirt', top_m=round(top, 3), hem_min_m=round(min(hem_heights), 3),
                  hem_max_m=round(max(hem_heights), 3), hem_radius_max_m=round(float(radii_all[:, -1].max()), 3),
                  columns=len(azimuths), rows=rows, full=full, hang_passes=layer.get('_hang_pass', 0),
                  hang_clearance=layer.get('hang_clearance'))
    return dict(grid=grid, t=t_all, depth=depth_all, azimuths=np.array(azimuths), arc=arc, quad_mats=quad_mats, full=full,
                top=top, hem=np.array(hem_heights), hem_depth=np.array([top - h for h in hem_heights]),
                trim_width=trim_w, side_trim='sides' in edges and not full, report=report)


def band(ref, occ, layer, rows=3, az_step=AZ_STEP):
    z0, z1 = ref.height(layer['bottom']), ref.height(layer['top'])
    azimuths = list(np.arange(-180.0, 180.0 + 1e-6, az_step))
    grid = np.zeros((len(azimuths), rows + 1, 3))
    for c, azimuth in enumerate(azimuths):
        column = occ.column(azimuth)
        r = column[int(z0 / Z_STEP):int(z1 / Z_STEP) + 1].max(initial=0.0) + layer.get('ease_top', 0.02)
        d = ref.direction(azimuth)
        row_r = []
        for k in range(rows + 1):
            z = z1 + (z0 - z1) * k / rows
            # "conform": each row follows the surface under it (a belt that hugs the waist); default: one cylinder at
            # the widest radius of the band's height range, which stands off the body where it narrows (2026-11-21).
            rk = float(column[int(z / Z_STEP)]) + layer.get('ease_top', 0.02) if layer.get('conform') else r
            row_r.append(rk)
            xy = ref.axis + d * rk
            grid[c, k] = (xy[0], xy[1], ref.floor + z)
        occ.stamp(azimuth, [z0, z1], [row_r[-1], row_r[0]])
    arc = np.array([math.radians(az_step) * c * float(np.linalg.norm(grid[0, 0, :2] - ref.axis)) for c in range(len(azimuths))])
    return dict(grid=grid, t=np.tile(np.linspace(0, 1, rows + 1), (len(azimuths), 1)), depth=np.zeros((len(azimuths), rows + 1)),
                azimuths=np.array(azimuths), arc=arc, quad_mats=np.full((len(azimuths) - 1, rows), 2, dtype=int), full=False,
                top=z1, hem=np.full(len(azimuths), z0), hem_depth=np.full(len(azimuths), z1 - z0), trim_width=z1 - z0, band=True,
                report=dict(name=layer['name'], kind='band', top_m=round(z1, 3), bottom_m=round(z0, 3)))


def resolve_keys(ref, keys):
    """[[azimuth, height or 'bone+offset'], ...] -> [[azimuth, metres]]; a single value applies to every azimuth."""
    if not isinstance(keys, list):
        h = ref.height(keys)
        return [[-180.0, h], [180.0, h]]
    return [[float(a), ref.height(h)] for a, h in keys]


def wrap_interp(keys, azimuth):
    """Periodic interpolation of [[azimuth, value], ...] over -180..180 (no seam at the back)."""
    keys = sorted(keys)
    xs, ys = [k[0] for k in keys], [k[1] for k in keys]
    xs, ys = [xs[-1] - 360.0] + xs + [xs[0] + 360.0], [ys[-1]] + ys + [ys[0]]
    return float(np.interp(((azimuth + 180.0) % 360.0) - 180.0, xs, ys))


def _gauss_kernel(sigma):
    if sigma <= 0.1:
        return np.array([1.0])
    half = int(math.ceil(3 * sigma))
    x = np.arange(-half, half + 1)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    return k / k.sum()


def _smooth_axis(field, sigma, axis, wrap):
    k = _gauss_kernel(sigma)
    if len(k) == 1:
        return field
    half = len(k) // 2
    moved = np.moveaxis(field, axis, -1)
    padded = np.pad(moved, [(0, 0)] * (moved.ndim - 1) + [(half, half)], mode='wrap' if wrap else 'edge')
    out = np.apply_along_axis(lambda row: np.convolve(row, k, mode='valid'), -1, padded)
    return np.moveaxis(out, -1, axis)


def _closing_z(field, window):
    """Morphological closing along z (axis 1): fills hollows shorter than `window` bins (a stiff bodice spans them)."""
    if window <= 1:
        return field
    half = window // 2
    view = np.lib.stride_tricks.sliding_window_view
    dil = view(np.pad(field, ((0, 0), (half, half)), mode='edge'), window, axis=1).max(axis=-1)
    return view(np.pad(dil, ((0, 0), (half, half)), mode='edge'), window, axis=1).min(axis=-1)[:, :field.shape[1]]


def fitted(ref, occ, layer, row_spacing=0.012, az_step=AZ_STEP):
    """Fitted torso garment (bodice, corset, high collar): follows the body/inner-layer surface per (azimuth, z) instead of
    hanging from its top like a skirt. Between per-azimuth `bottom` and `top` edges (keys like the skirt hem), the radius
    is the occupancy radius with hollows shorter than `bridge_m` filled (it spans under the bust), smoothed by `smooth_m`
    (z) and `smooth_deg` (azimuth), plus `ease`, plus optional `flare_bottom` * t^2 (peplum). Optional azimuth `panels`
    ([{span: [a0, a1], zone}]) get material slot 3 with trim seams; trim `edges` may hold 'top', 'bottom', 'seams'.
    Following the radius per azimuth (not a circle) keeps an off-centre neck or bust right. Stamps the occupancy."""
    azimuths = list(np.arange(-180.0, 180.0 - 1e-6, az_step))
    tops, bottoms = resolve_keys(ref, layer['top']), resolve_keys(ref, layer['bottom'])
    top_h = np.array([wrap_interp(tops, a) for a in azimuths])
    bot_h = np.array([wrap_interp(bottoms, a) for a in azimuths])
    if (top_h <= bot_h).any():
        raise ValueError('%s: top must be above bottom at every azimuth' % layer['name'])
    ease = layer.get('ease', 0.01)
    zi0 = max(int((bot_h.min() - 0.06) / Z_STEP), 0)
    zi1 = min(int((top_h.max() + 0.06) / Z_STEP) + 1, occ.nz - 1)
    field = np.array([occ.column(a)[zi0:zi1 + 1] for a in azimuths], dtype=float)
    for c in range(field.shape[0]):
        good = field[c] > 0.02
        if good.sum() >= 2:
            field[c] = np.interp(np.arange(field.shape[1]), np.where(good)[0], field[c][good])
    field = _closing_z(field, max(1, int(layer.get('bridge_m', 0.08) / Z_STEP)))
    field = _smooth_axis(field, layer.get('smooth_m', 0.02) / Z_STEP, 1, False)
    field = _smooth_axis(field, layer.get('smooth_deg', 6.0) / az_step, 0, True)
    rows = max(6, int(round(float((top_h - bot_h).max()) / row_spacing)))
    cols = len(azimuths)
    grid = np.zeros((cols, rows + 1, 3))
    radii = np.zeros((cols, rows + 1))
    t_all = np.tile(np.linspace(0.0, 1.0, rows + 1), (cols, 1))
    depth = np.zeros((cols, rows + 1))
    zs_all = np.zeros((cols, rows + 1))
    flare = layer.get('flare_bottom', 0.0)
    for c, azimuth in enumerate(azimuths):
        zs = top_h[c] + (bot_h[c] - top_h[c]) * t_all[c]
        zs_all[c] = zs
        r = np.interp(zs / Z_STEP - zi0, np.arange(field.shape[1]), field[c]) + ease + flare * t_all[c] ** 2
        radii[c] = r
        depth[c] = top_h[c] - zs
        d = ref.direction(azimuth)
        grid[c, :, 0] = ref.axis[0] + d[0] * r
        grid[c, :, 1] = ref.axis[1] + d[1] * r
        grid[c, :, 2] = ref.floor + zs
    for c, azimuth in enumerate(azimuths):
        occ.stamp(azimuth, zs_all[c], radii[c])
    mid = rows // 2
    arc = np.zeros(cols)
    for c in range(1, cols):
        arc[c] = arc[c - 1] + math.radians(az_step) * 0.5 * (radii[c, mid] + radii[c - 1, mid])
    trim = layer.get('trim') or {}
    trim_w, edges = trim.get('width', 0.0), trim.get('edges', [])
    seam_w = trim.get('seam_width', trim_w * 0.5)
    panels = layer.get('panels', [])
    quad_mats = np.zeros((cols, rows), dtype=int)
    for c in range(cols):
        c2 = (c + 1) % cols
        az_mid = azimuths[c] + az_step * 0.5
        in_panel = any(p['span'][0] <= az_mid <= p['span'][1] for p in panels)
        near_seam = 'seams' in edges and any(
            min(abs(az_mid - p['span'][0]), abs(az_mid - p['span'][1])) * math.radians(1.0) * radii[c, mid] < seam_w for p in panels)
        for k in range(rows):
            dep = 0.5 * (depth[c, k] + depth[c, k + 1] + depth[c2, k] + depth[c2, k + 1]) * 0.5
            above_bottom = 0.5 * ((top_h[c] - bot_h[c]) + (top_h[c2] - bot_h[c2])) - dep
            slot = 3 if in_panel else 0
            if ('top' in edges and dep < trim_w) or ('bottom' in edges and above_bottom < trim_w) or near_seam:
                slot = 2
            quad_mats[c, k] = slot
    report = dict(name=layer['name'], kind='fitted', top_min_m=round(float(top_h.min()), 3), top_max_m=round(float(top_h.max()), 3),
                  bottom_min_m=round(float(bot_h.min()), 3), bottom_max_m=round(float(bot_h.max()), 3),
                  radius_max_m=round(float(radii.max()), 3), columns=cols, rows=rows, ease_m=ease)
    return dict(grid=grid, t=t_all, depth=depth, azimuths=np.array(azimuths), arc=arc, quad_mats=quad_mats, full=True,
                top=float(top_h.max()), hem=bot_h, hem_depth=top_h - bot_h, trim_width=trim_w, side_trim=False,
                top_trim='top' in edges, report=report)


def _chain_points(ref, side, names):
    return [np.asarray(ref.landmarks['%s_%s' % (n, side)], dtype=float) for n in names]


def sleeve(ref, layer, point_sets, row_spacing=0.015, segments=32):
    """Sleeve: rings along the arm bone chain (default upperarm -> lowerarm -> hand of `side`), each ring the arm's cross
    section (body points within 1.2 cm of the ring plane and `max_body_radius` of the axis, max per angle bin) + `ease`,
    flaring by `bell` * u^1.6 from `bell_start_m` (metres along the chain) to the cuff. `start_m` / `end_m`: sleeve top
    along the chain and cuff relative to the last joint (negative = above it). Ring frames are parallel-transported from
    the character's forward axis, so the seam does not twist. Returns a surface for to_mesh (columns = angle)."""
    side = layer['side']
    pts = _chain_points(ref, side, layer.get('chain', ['upperarm', 'lowerarm', 'hand']))
    lengths = [float(np.linalg.norm(pts[i + 1] - pts[i])) for i in range(len(pts) - 1)]
    total = sum(lengths)
    s0, s1 = layer.get('start_m', 0.05), total + layer.get('end_m', -0.02)

    def point(s):
        acc = 0.0
        for i, length in enumerate(lengths):
            if s <= acc + length or i == len(lengths) - 1:
                return pts[i] + (pts[i + 1] - pts[i]) * ((s - acc) / length)
            acc += length
        return pts[-1]

    rows = max(4, int(round((s1 - s0) / row_spacing)))
    ss = np.linspace(s0, s1, rows + 1)
    centres = np.array([point(s) for s in ss])
    tangents = np.array([point(s + 0.03) - point(s - 0.03) for s in ss])
    tangents /= np.linalg.norm(tangents, axis=1)[:, None]
    fwd3 = np.array([ref.fwd[0], ref.fwd[1], 0.0])
    normals, binormals = [], []
    n = fwd3 - tangents[0] * np.dot(fwd3, tangents[0])
    for d in tangents:
        n = n - d * np.dot(n, d)
        n /= np.linalg.norm(n)
        normals.append(n.copy())
        binormals.append(np.cross(d, n))
    normals, binormals = np.array(normals), np.array(binormals)
    verts = np.vstack(point_sets)
    max_r = layer.get('max_body_radius', 0.10)
    bins = np.zeros((rows + 1, segments))
    for i in range(rows + 1):
        rel = verts - centres[i]
        along = rel @ tangents[i]
        mask = np.abs(along) < 0.012
        perp = rel[mask] - np.outer(along[mask], tangents[i])
        dist = np.linalg.norm(perp, axis=1)
        keep = dist < max_r
        if keep.sum() >= segments // 2:
            ang = np.arctan2(perp[keep] @ binormals[i], perp[keep] @ normals[i])
            idx = ((ang + math.pi) / (2 * math.pi) * segments).astype(int) % segments
            np.maximum.at(bins[i], idx, dist[keep])
        row = bins[i]
        good = row > 0.005
        if good.sum() >= 3:
            x = np.where(good)[0]
            bins[i] = np.interp(np.arange(segments), np.concatenate([x - segments, x, x + segments]), np.tile(row[good], 3))
        elif i > 0:
            bins[i] = bins[i - 1]
    for i in range(rows + 1):           # rings beyond the measured arm (past the wrist) keep the last measured section
        if bins[i].max() <= 0 and i > 0:
            bins[i] = bins[i - 1]
    bins = _smooth_axis(bins, 1.0, 1, True)
    bins = _smooth_axis(bins, layer.get('smooth_rows', 1.5), 0, False)
    bell, bell_start = layer.get('bell', 0.0), layer.get('bell_start_m', s1)
    u = np.clip((ss - bell_start) / max(s1 - bell_start, 1e-6), 0.0, 1.0)
    radii = bins + layer.get('ease', 0.012) + (bell * u ** 1.6)[:, None]
    theta = (np.arange(segments) + 0.5) / segments * 2 * math.pi - math.pi
    grid = np.zeros((segments, rows + 1, 3))
    axis_points = np.zeros((segments, rows + 1, 3))
    for j, th in enumerate(theta):
        offset = normals * math.cos(th) + binormals * math.sin(th)
        grid[j] = centres + offset * radii[:, j][:, None]
        axis_points[j] = centres
    depth = np.tile(ss - s0, (segments, 1))
    t_all = np.tile(np.linspace(0, 1, rows + 1), (segments, 1))
    mean_r = float(radii.mean())
    arc = np.arange(segments) * (2 * math.pi / segments) * mean_r
    trim = layer.get('trim') or {}
    trim_w, edges = trim.get('width', 0.0), trim.get('edges', [])
    quad_mats = np.zeros((segments, rows), dtype=int)
    for k in range(rows):
        s_mid = 0.5 * (ss[k] + ss[k + 1])
        if ('cuff' in edges and s1 - s_mid < trim_w) or ('top' in edges and s_mid - s0 < trim_w):
            quad_mats[:, k] = 2
    report = dict(name=layer['name'], kind='sleeve', side=side, length_m=round(s1 - s0, 3), rows=rows, segments=segments,
                  radius_min_m=round(float(radii.min()), 3), radius_max_m=round(float(radii.max()), 3), cuff_radius_m=round(float(radii[-1].mean()), 3))
    return dict(grid=grid, t=t_all, depth=depth, azimuths=np.degrees(theta), arc=arc, quad_mats=quad_mats, full=True,
                top=0.0, hem=np.zeros(segments), hem_depth=np.full(segments, s1 - s0), trim_width=trim_w, side_trim=False,
                top_trim='top' in edges, axis_points=axis_points, report=report)


def to_mesh(surface, slits=(), slit_top=None, ref=None):
    """Grid -> indexed triangle mesh. Columns at the azimuths in `slits` are split below slit_top (metres above floor),
    so the panels open there in motion. Returns verts (n,3), tris (m,3), tri_mats, uv (n,2 metres), per-vertex t/depth."""
    grid, cols, rows1 = surface['grid'], surface['grid'].shape[0], surface['grid'].shape[1]
    index = -np.ones((cols, rows1), dtype=int)
    verts, uv, uv1, tvals, depth, axis = [], [], [], [], [], []
    axis_points = surface.get('axis_points')
    trim_w = max(surface.get('trim_width', 0.0), 1e-3)
    total_arc = float(surface['arc'][-1]) if len(surface['arc']) else 0.0
    side_trim = surface.get('side_trim', False)
    def border_uv(c, k):
        """UV1 for the embroidered border: U runs along the edge (m), V = 0 at the edge .. 1 at trim width."""
        if surface.get('band'):
            return (surface['arc'][c], k / max(rows1 - 1, 1))
        above_hem = surface['hem_depth'][c] - surface['depth'][c, k]
        from_side = min(surface['arc'][c], total_arc - surface['arc'][c]) if side_trim else 1e9
        from_top = surface['depth'][c, k] if surface.get('top_trim') else 1e9
        if from_side < min(above_hem, from_top):
            return (surface['depth'][c, k], from_side / trim_w)
        if from_top < above_hem:
            return (surface['arc'][c], from_top / trim_w)
        return (surface['arc'][c], above_hem / trim_w)
    def add(c, k):
        verts.append(grid[c, k]); uv.append((surface['arc'][c], surface['depth'][c, k])); uv1.append(border_uv(c, k))
        tvals.append(surface['t'][c, k]); depth.append(surface['depth'][c, k])
        if axis_points is not None:
            axis.append(axis_points[c, k])
        elif ref is not None:
            axis.append((ref.axis[0], ref.axis[1], grid[c, k, 2]))
        else:
            axis.append(grid[c, k])
        return len(verts) - 1
    for c in range(cols):
        for k in range(rows1):
            index[c, k] = add(c, k)
    # split: for each slit column, faces on its right side use duplicated vertices below slit_top
    right_index = index.copy()
    for slit in slits:
        c = int(np.argmin(np.abs(surface['azimuths'] - slit)))
        for k in range(rows1):
            if ref is not None and slit_top is not None and grid[c, k, 2] - ref.floor < slit_top:
                right_index[c, k] = add(c, k)
    tris, tri_mats = [], []
    wrap = surface['full']
    for c in range(cols - (0 if wrap else 1)):
        c2 = (c + 1) % cols
        for k in range(rows1 - 1):
            a, b = right_index[c, k], index[c2, k]
            d, e = right_index[c, k + 1], index[c2, k + 1]
            mat = int(surface['quad_mats'][min(c, surface['quad_mats'].shape[0] - 1), k])
            tris += [(a, b, e), (a, e, d)]
            tri_mats += [mat, mat]
    return dict(verts=np.array(verts), tris=np.array(tris), tri_mats=np.array(tri_mats), uv=np.array(uv), uv1=np.array(uv1),
                t=np.array(tvals), depth=np.array(depth), axis=np.array(axis))


def build_layer(ref, occ, layer, point_sets=None):
    """Dispatch a recipe layer to its surface builder (skirt / band / fitted / sleeve)."""
    kind = layer['kind']
    if kind == 'skirt':
        return skirt(ref, occ, layer)
    if kind == 'band':
        return band(ref, occ, layer)
    if kind == 'fitted':
        return fitted(ref, occ, layer)
    if kind == 'sleeve':
        return sleeve(ref, layer, point_sets if point_sets is not None else [ref.meshes['Body']['verts']])
    raise ValueError('unknown layer kind: ' + kind)
