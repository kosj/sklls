# Closes tunnels and handles of a closed triangle mesh: shortest loop that cannot be drawn together on the surface is cut and both rims are capped. numpy only.
import numpy as np, heapq
def euler(P, F): e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); return len(np.unique(F)) - len(np.unique(e[:, 0].astype(np.int64) * len(P) + e[:, 1])) + len(F)
def _loop(P, F, adj, ef, root):                                                # shortest-path tree from root, dual tree over the faces; the edges in neither tree close the loops
    d = np.full(len(P), np.inf); par = np.full(len(P), -1); d[root] = 0; h = [(0., root)]
    while h:
        x, i = heapq.heappop(h)
        if x > d[i]: continue
        for j, l in adj[i]:
            if x + l < d[j]: d[j] = x + l; par[j] = i; heapq.heappush(h, (x + l, j))
    tree = {(min(i, p), max(i, p)) for i, p in enumerate(par.tolist()) if p >= 0}; fa = [[] for _ in F]
    rest = [(-(d[a] + d[b]), a, b, f, g) for (a, b), (f, g) in ef.items() if (a, b) not in tree]; rest.sort(); up = list(range(len(F)))    # long loops go into the dual tree first, short ones are left over
    def find(x):
        while up[x] != x: up[x] = up[up[x]]; x = up[x]
        return x
    left = []
    for _, a, b, f, g in rest:
        f, g = find(f), find(g)
        if f == g: left.append((a, b))
        else: up[f] = g
    best = None
    for a, b in left:
        pa, pb = [a], [b]
        while par[pa[-1]] >= 0: pa.append(int(par[pa[-1]]))
        while par[pb[-1]] >= 0: pb.append(int(par[pb[-1]]))
        while len(pa) > 1 and len(pb) > 1 and pa[-2] == pb[-2]: pa.pop(); pb.pop()
        c = pa + pb[-2::-1] if pa[-1] == pb[-1] else None
        if c and len(set(c)) == len(c) and len(c) > 2: L = sum(np.linalg.norm(P[c[i]] - P[c[i - 1]]) for i in range(len(c))); best = min(best, (L, c)) if best else (L, c)
    return best
def close_tunnels(P, F, limit=.12, log=print):
    P, F = np.asarray(P, float), np.asarray(F, np.int64)
    while euler(P, F) < 2:
        ef, adj, he = {}, [[] for _ in P], {}
        for f, t in enumerate(F.tolist()):
            for i in range(3): a, b = t[i], t[(i + 1) % 3]; he[(a, b)] = f; ef.setdefault((min(a, b), max(a, b)), []).append(f)
        for a, b in ef: l = float(np.linalg.norm(P[a] - P[b])); adj[a].append((b, l)); adj[b].append((a, l))
        best = _loop(P, F, adj, ef, int(F[0, 0]))
        for _ in range(4):
            new = min([x for x in (_loop(P, F, adj, ef, r) for r in best[1][::max(1, len(best[1]) // 6)]) if x], default=best)
            if new[0] >= best[0] - 1e-9: break
            best = new
        L, c = best; log('  tunnel loop length', round(L, 4), 'at', P[c].mean(0).round(3), len(c), 'points')
        if L > limit: log('  longer than the limit, left open'); break
        n = len(c); new = {v: len(P) + i for i, v in enumerate(c)}; G = F.copy()
        for i, v in enumerate(c):                                              # faces on the left of the loop at v, walked around v from the next to the previous loop point
            q, end = c[(i + 1) % n], c[i - 1]; k = v; x = q
            while True:
                f = he[(k, x)]; t = F[f].tolist(); y = [w for w in t if w not in (k, x)][0]; G[f][F[f] == v] = new[v]; x = y
                if y == end: break
        m = len(P) + n; caps = [(new[c[(i + 1) % n]], new[c[i]], m) for i in range(n)] + [(c[i], c[(i + 1) % n], m + 1) for i in range(n)]; P = np.concatenate([P, P[c], [P[c].mean(0)] * 2]); F = np.concatenate([G, np.array(caps)])
    return P, F
