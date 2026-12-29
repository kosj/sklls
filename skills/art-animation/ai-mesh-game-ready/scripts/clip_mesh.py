#!/usr/bin/env python3
"""메시를 선(값이 0인 곳)을 따라 매끈하게 자른다. 삼각형을 통째로 버리면 끝단이 톱니가 된다.

  from clip_mesh import clip
  V2, Q2, UV2, W2 = clip(V, V[:, 1] - 1.2, Q, (UV, W))      # 높이 1.2 위만 남긴다. UV·가중치도 자른 자리에서 보간

  python3 clip_mesh.py --test                               # 도넛을 잘라 끝단이 선 위에 있는지 스스로 검사

V: (n,3) 정점, F: (n,) 정점마다의 값(0 이상이 남는다), Q: (m,3) 삼각형, attrs: 정점마다의 배열들.
여러 조건은 np.minimum(F1, F2)로 합친다(둘 다 만족). 단위를 비슷하게 맞춰야 자른 자리가 정확하다.
뼈 번호처럼 섞으면 안 되는 값은 넣지 말고, 자른 뒤 가장 가까운 원래 정점에서 가져온다.
UV 이음매에서 정점이 나뉘어 있어도 된다. F가 위치만으로 정해지면 양쪽이 같은 자리에서 잘린다.
"""
import sys
import numpy as np


def clip(V, F, Q, attrs=()):
    V, F, Q, n = np.asarray(V, float), np.asarray(F, float), np.asarray(Q), len(V)
    inside = F >= 0
    k = inside[Q].sum(1)
    cuts, memo, tris = [], {}, []

    def cut(a, b):
        key = (min(a, b), max(a, b))
        if key not in memo:
            memo[key] = n + len(cuts)
            cuts.append((key[0], key[1], F[key[0]] / (F[key[0]] - F[key[1]])))
        return memo[key]

    for t in Q[(k == 1) | (k == 2)].tolist():
        s = [bool(inside[x]) for x in t]
        o = s.index(sum(s) == 1)                       # 혼자 다른 쪽에 있는 꼭짓점
        a, b, c = t[o], t[(o + 1) % 3], t[(o + 2) % 3]
        d, e = cut(a, b), cut(a, c)
        tris += [(a, d, e)] if sum(s) == 1 else [(d, b, c), (d, c, e)]
    out = np.vstack([Q[k == 3], np.array(tris, int).reshape(-1, 3)])
    arrays = [V, *map(np.asarray, attrs)]
    if cuts:
        i, j = np.array([c[0] for c in cuts]), np.array([c[1] for c in cuts])
        w = np.array([c[2] for c in cuts])
        arrays = [np.concatenate([A, A[i] * (1 - w.reshape((-1,) + (1,) * (A.ndim - 1))) + A[j] * w.reshape((-1,) + (1,) * (A.ndim - 1))]) for A in arrays]
    used = np.unique(out)
    new = np.full(n + len(cuts), -1)
    new[used] = np.arange(len(used))
    return (arrays[0][used], new[out], *[A[used] for A in arrays[1:]])


def border(Q):
    e = np.sort(np.vstack([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 0]]]), 1)
    u, c = np.unique(e, axis=0, return_counts=True)
    return np.unique(u[c == 1])


def test():
    m, k = 48, 24
    a, b = np.meshgrid(np.arange(m) * 2 * np.pi / m, np.arange(k) * 2 * np.pi / k, indexing='ij')
    V = np.stack([(1 + .35 * np.cos(b)) * np.cos(a), .35 * np.sin(b), (1 + .35 * np.cos(b)) * np.sin(a)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(m), np.arange(k), indexing='ij')
    f = lambda x, y: ((x % m) * k + y % k).ravel()
    Q = np.vstack([np.stack([f(i, j), f(i, j + 1), f(i + 1, j)], 1), np.stack([f(i, j + 1), f(i + 1, j + 1), f(i + 1, j)], 1)])
    F = V[:, 0] + .4 * V[:, 2] + .13
    whole = Q[(F[Q] >= 0).all(1)]                       # 비교: 삼각형을 통째로 버리는 방법
    rough = np.abs(F[border(whole)]).max()
    V2, Q2, F2 = clip(V, F, Q, (F,))
    e = V2[Q2]; o = V[Q]
    area = np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1)
    same = (np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]) * (e.mean(1) - e.mean(1) / np.linalg.norm(e.mean(1)[:, [0, 2]], axis=1)[:, None] * [1, 0, 1])).sum(1)
    want = np.sign((np.cross(o[:, 1] - o[:, 0], o[:, 2] - o[:, 0]) * (o.mean(1) - o.mean(1) / np.linalg.norm(o.mean(1)[:, [0, 2]], axis=1)[:, None] * [1, 0, 1])).sum(1).sum())
    smooth = np.abs(F2[border(Q2)]).max()
    ok = smooth < 1e-9 and F2.min() > -1e-9 and (same[area > 1e-9] * want > 0).all()
    print(f'끝단이 선에서 벗어난 거리: 통째로 버리면 {rough:.3f}, clip은 {smooth:.1e}. 면 방향 유지: {bool((same[area > 1e-9] * want > 0).all())}. ok: {bool(ok)}')
    return 0 if ok else 1


if __name__ == '__main__':
    if '--test' not in sys.argv:
        sys.exit(__doc__)
    sys.exit(test())
