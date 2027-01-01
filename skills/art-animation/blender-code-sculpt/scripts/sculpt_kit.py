"""코드로 조형할 때 되풀이해 쓰는 부품 (Blender bpy/bmesh).

    import sculpt_kit as K
    prof = K.radial_profile(obj, z0, z1)          # 몸을 둘러싼 반지름 지도
    r    = prof(각도, 높이)                       # 바깥에 덧댈 껍데기의 기준
    K.plate(bm, prof, ...)                        # 두께·부조·이 빠진 단·금테가 있는 판
    K.taut(points)                                # 천처럼 팽팽하게 잇기(볼록 껍질)
    K.face_outward(bm, faces, want)               # 면이 바라볼 쪽 맞추기

시험:  blender -b -P sculpt_kit.py -- demo.blend      (원통 몸에 흉갑 한 단을 씌워 저장)
       python3 sculpt_kit.py demo.blend               (pip bpy)
각도는 정면(-Y)에서 잰 도, 높이는 Z.
"""
import math
import random
import sys

import bpy  # pip bpy 에서는 이것을 먼저 불러야 bmesh·mathutils 가 생긴다
import bmesh
import numpy as np
from mathutils import Vector as V
from mathutils import noise
from mathutils.bvhtree import BVHTree

lerp = lambda a, b, t: a + (b - a) * t


def sm(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def bvh_of(obj):
    m = obj.matrix_world
    return BVHTree.FromPolygons([m @ v.co for v in obj.data.vertices], [list(p.vertices) for p in obj.data.polygons])


def blur(a, s, wrap):
    """간단한 가우스 흐림. wrap=True 면 둘레 방향으로 이어 붙인다."""
    n = int(3 * s + 1)
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / s) ** 2)
    k /= k.sum()
    p = np.pad(a, n, mode="wrap" if wrap else "edge")
    return np.convolve(p, k, "valid")


def radial_profile(obj, z0, z1, dz=0.02, step=2, center=(0.0, 0.0), smooth=3.0, widest=4):
    """몸 바깥에서 축을 향해 광선을 쏘아 반지름 지도를 만든다.

    widest 칸만큼 가장 바깥값을 퍼뜨린 뒤 흐리므로, 껍데기가 원래 몸보다 작아지거나 몸이 뚫고 나오지 않는다.
    """
    T = bvh_of(obj)
    zs = np.arange(z0, z1 + 1e-6, dz)
    na = int(360 / step)
    R = np.full((len(zs), na), np.nan)
    c = V((center[0], center[1], 0))
    for j, z in enumerate(zs):
        for a in range(na):
            an = math.radians(-90 + a * step)
            d = V((math.cos(an), math.sin(an), 0))
            o = c + V((0, 0, z))
            h = T.ray_cast(o + d * 100, -d)
            if h[0] is not None:
                R[j, a] = (h[0] - o).length
    if np.isnan(R).all():
        raise ValueError("광선이 한 번도 맞지 않았다: 높이 범위와 중심을 확인한다")
    for a in range(na):
        ok = ~np.isnan(R[:, a])
        R[:, a] = np.interp(zs, zs[ok], R[ok, a]) if ok.any() else np.nanmedian(R)
    W = R.copy()
    for s in range(-widest, widest + 1):
        W = np.maximum(W, np.roll(R, s, axis=1))
    R = np.apply_along_axis(blur, 1, W, smooth, True)
    R = np.apply_along_axis(blur, 0, R, smooth, False)

    def at(a, z):
        f = (a % 360) / step
        i = int(f) % na
        g = max(0.0, min(len(zs) - 1.001, (z - z0) / dz))
        j = int(g)
        u, v = f - int(f), g - j
        k = (i + 1) % na
        return float(lerp(lerp(R[j, i], R[j, k], u), lerp(R[j + 1, i], R[j + 1, k], u), v))

    return at


def grid(bm, P, uv, mat=0):
    """P[i][j] 점 배열로 면을 깐다. 면 목록을 돌려준다."""
    L = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    vs = [[bm.verts.new(p) for p in r] for r in P]
    out = []
    for i in range(len(P) - 1):
        for j in range(len(P[0]) - 1):
            f = bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
            f.material_index, f.smooth = mat, True
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[L].uv = uv(a, b)
            out.append(f)
    return out


def face_outward(bm, faces, want):
    """면 묶음이 want(중심) 쪽을 보게 통째로 맞춘다.

    뒤집힌 판은 미리보기에서는 멀쩡해 보이지만, 주변 가림(AO) 굽기와 실시간 음영에서 새까맣게 나온다.
    """
    s = 0.0
    for f in faces:
        f.normal_update()
        s += f.normal.dot(want(f.calc_center_median())) * f.calc_area()
    if s < 0:
        bmesh.ops.reverse_faces(bm, faces=faces)


def sweep(bm, pts, rad, seg=8, mat=0, cap=True):
    """점을 따라가는 관. rad(t)는 0~1 위치의 굵기."""
    n = len(pts) - 1
    up, rows = V((0.3, 0.7, 0.64)), []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
        u = (up - d * up.dot(d)).normalized()
        up, w, r = u, d.cross(u), rad(i / n)
        rows.append([p + (u * math.cos(k / seg * math.tau) + w * math.sin(k / seg * math.tau)) * r for k in range(seg + 1)])
    F = grid(bm, rows, lambda i, j: (i * 0.1, j / seg), mat)
    bmesh.ops.remove_doubles(bm, verts=list({v for f in F for v in f.verts}), dist=1e-5)
    F = [f for f in F if f.is_valid]
    if cap:
        edge = list({e for f in F for e in f.edges if e.is_boundary})
        F += bmesh.ops.holes_fill(bm, edges=edge)["faces"] if edge else []
        for f in F:
            f.material_index = mat
    bmesh.ops.recalc_face_normals(bm, faces=F)
    return F


def taut(R, angles):
    """가로 한 줄의 반지름 R(각도별)을 볼록 껍질로 잇는다: 콧등과 광대 사이를 건너뛰는 팽팽한 천."""
    a = np.radians(angles)
    P = np.stack([R * np.sin(a), R * np.cos(a)], 1)
    hull = []
    for k in range(len(P)):
        while len(hull) > 1:
            p, q = P[hull[-1]] - P[hull[-2]], P[k] - P[hull[-2]]
            if p[0] * q[1] - p[1] * q[0] < 0:
                break
            hull.pop()
        hull.append(k)
    out = np.array(R, float)
    for s, e in zip(hull[:-1], hull[1:]):
        d = P[e] - P[s]
        for k in range(s, e + 1):
            u = np.array([math.sin(a[k]), math.cos(a[k])])
            den = u[0] * d[1] - u[1] * d[0]
            if abs(den) > 1e-9:
                out[k] = (P[s][0] * d[1] - P[s][1] * d[0]) / den
    return np.maximum(out, R)


def plate(bm, prof, a0, a1, top, bot, off_top, off_bot, na=96, nv=20, rim=0.025, thick=0.05, chips=5, seed=1, center=(0.0, 0.0), mat=0, mat_rim=1):
    """몸 바깥에 얹는 판 한 장: 낮은 부조, 이 빠진 아랫단, 안으로 접힌 두께, 끊긴 금테.

    top(a), bot(a)는 각도별 윗단·아랫단 높이. off는 몸에서 띄우는 거리(위, 아래).
    """
    rg = random.Random(seed)
    w = (a1 - a0) * 0.02
    C = [(rg.uniform(a0 + w, a1 - w), rg.uniform(0.6, 1.4) * max(1.2, (a1 - a0) * 0.02), rg.uniform(0.4, 1.0) * 0.06) for _ in range(chips)]
    nick = lambda a: max([0.0] + [d * max(0.0, 1 - abs(a - c) / k) ** 0.55 for c, k, d in C])
    cx, cy = center

    def pt(a, v, extra=0.0):
        z = lerp(top(a), bot(a) + nick(a), v)
        r = prof(a, z) + lerp(off_top, off_bot, v ** 1.4) + extra
        an = math.radians(-90 + a)
        return V((cx + math.cos(an) * r, cy + math.sin(an) * r, z))

    rel = lambda a, v: 0.014 * sm(0.80, 0.86, v) - 0.012 * math.exp(-(((v - 0.785) / 0.018) ** 2)) + 0.0035 * noise.noise(V((a * 0.09, v * 5, seed)))
    A = [lerp(a0, a1, i / na) for i in range(na + 1)]
    G = [[pt(a, j / nv, rel(a, j / nv)) for j in range(nv + 1)] for a in A]
    out = lambda c: V((c.x - cx, c.y - cy, 0)).normalized()
    inw = lambda p, t, dz=0.0: p - out(p) * t + V((0, 0, dz))
    uv = lambda i, j: (i / na * (a1 - a0) * 0.02, j / nv * 0.6)
    face_outward(bm, grid(bm, G, uv, mat), out)
    face_outward(bm, grid(bm, [[g[-1], inw(g[-1], thick * 0.6, 0.006), inw(g[-1], thick, 0.03)] for g in G], uv, mat), lambda c: V((0, 0, -1)))
    face_outward(bm, grid(bm, [[g[0], inw(g[0], thick), inw(g[0], thick * 2.4)] for g in G], uv, mat), lambda c: V((0, 0, 1)))
    run = []
    for a in [lerp(a0, a1, i / (na * 2)) for i in range(na * 2 + 1)] + [None]:  # 이 빠진 자리에서는 금테도 끊긴다
        if a is not None and nick(a) < 0.012:
            run.append(pt(a, 1.0, 0.010))
            continue
        if len(run) > 5:
            sweep(bm, run, lambda t: rim * min(1.0, 0.45 + 5 * min(t, 1 - t)), 8, mat_rim)
        run = []
    return pt


def outward_ratio(obj, center=(0.0, 0.0), mat=None):
    """바깥을 보는 면의 넓이 비율. 껍데기는 0.6보다 커야 한다(안으로 접힌 단 때문에 1은 되지 않는다)."""
    good = tot = 0.0
    for p in obj.data.polygons:
        if mat is not None and p.material_index != mat:
            continue
        d = V((p.center.x - center[0], p.center.y - center[1], 0))
        if d.length < 1e-6 or abs(p.normal.z) > 0.9:
            continue
        tot += p.area
        good += p.area if p.normal.dot(d) > 0 else 0
    return good / tot if tot else 0.0


def finish(name, bm, mats=(), angle=42):
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(angle))
    return ob


def demo(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.0, depth=2.0, location=(0, 0, 1))
    body = bpy.context.object
    prof = radial_profile(body, 0.1, 1.9)
    bm = bmesh.new()
    edge = lambda a: 0.7 + 0.05 * math.cos(math.radians(a)) ** 2 - 0.11 * math.exp(-((abs(a) / 8.5) ** 1.15))  # 가운데가 뾰족하게 내려온다
    plate(bm, prof, -64, 64, lambda a: 1.6, edge, 0.05, 0.10)
    ob = finish("plate", bm)
    r = outward_ratio(ob, mat=0)
    print("바깥을 보는 비율", round(r, 2))
    bpy.ops.wm.save_as_mainfile(filepath=path)
    if r < 0.6:
        sys.exit(1)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    demo(args[0] if args else "sculpt_demo.blend")
