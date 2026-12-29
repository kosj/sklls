# Reads a skinned, animated GLB without Blender: exact key times and the world matrix of every joint at every key, turned to Z-up (x, -z, y).
import json, struct, numpy as np
TY = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
Z = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])
def quat(q): x, y, z, w = np.moveaxis(q / np.linalg.norm(q, axis=-1, keepdims=True), -1, 0); return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1), np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)
def read(path, order=None):                                                      # order: bone names in the order the caller wants; files differ in theirs
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); bin_ = b[28 + n:]
    def acc(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; c = NC[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); return np.frombuffer(bin_, TY[a['componentType']], a['count'] * c, o).reshape(a['count'], c).astype(float)
    N = j['nodes']; par = {c: i for i, x in enumerate(N) for c in x.get('children', [])}; sk = j['skins'][0]; J = sk['joints']; ib = acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1); bind = np.linalg.inv(ib)
    ch, times = {}, None
    for an in j.get('animations', [])[:1]:
        for c in an['channels']: s = an['samplers'][c['sampler']]; t = acc(s['input'])[:, 0]; ch[(c['target']['node'], c['target']['path'])] = (t, acc(s['output']), s.get('interpolation', 'LINEAR')); times = t if times is None or len(t) > len(times) else times
    T_ = times if times is not None else np.zeros(1); K = len(T_); G = {}
    def track(i, p, d):
        if (i, p) not in ch: return np.repeat(np.array(d, float)[None], K, 0)
        t, v, _ = ch[(i, p)]
        if len(t) == K and np.allclose(t, T_): return v
        return np.stack([np.interp(T_, t, v[:, c]) for c in range(v.shape[1])], 1)
    def world(i):
        if i in G: return G[i]
        x = N[i]; M = np.repeat(np.eye(4)[None], K, 0)
        if 'matrix' in x: M[:] = np.array(x['matrix']).reshape(4, 4).T
        else: M[:, :3, :3] = quat(track(i, 'rotation', x.get('rotation', [0, 0, 0, 1]))) * track(i, 'scale', x.get('scale', [1, 1, 1]))[:, None, :]; M[:, :3, 3] = track(i, 'translation', x.get('translation', [0, 0, 0]))
        G[i] = world(par[i]) @ M if i in par else M; return G[i]
    pose = np.stack([world(i) for i in J], 1); names = [N[i].get('name', str(i)) for i in J]; jp = np.array([J.index(par[i]) if par.get(i) in J else -1 for i in J]); inter = {v[2] for v in ch.values()}
    if order is not None: o = [names.index(n) for n in order]; bind, pose = bind[o], pose[:, o]; jp = np.array([o.index(jp[i]) if jp[i] >= 0 else -1 for i in o]); names = list(order)
    return dict(names=names, parent=jp, times=T_, bind=Z @ bind @ Z.T, pose=Z @ pose @ Z.T, interpolation=inter)
