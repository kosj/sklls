// 3D 자료 불러오기: 모델(머리 JSON + meshopt로 압축한 정점·삼각형), 텍스처, 모션. 전투(battle.js)와 클로즈업 검사(debug.js)가 함께 쓴다.
import * as THREE from 'three';
import { buildClips } from './fighter.js';
import { MeshoptDecoder as MD } from 'meshoptimizer/decoder';
import { MeshoptDecoder as MDref } from './meshopt_ref.js';   // WebAssembly를 못 쓰는 곳(보안 정책 등)에서 쓰는 순수 JS 해독기(meshoptimizer의 참조 구현, MIT)

export function loader(BASE) {
  const cache = { p: {} };
  // 불러오기는 한 번만(같은 약속을 돌려줌), 실패하면 다음에 다시 시도. 모델·그림·모션을 한꺼번에 받는다(예전에는 하나씩 차례로 받아 기다림이 길었다)
  const once = (k, f) => cache.p[k] || (cache.p[k] = f().catch(e => { delete cache.p[k]; throw e; }));
  async function getJSON(u) { const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); }
  async function getBin(u) { const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status); return new Uint8Array(await r.arrayBuffer()); }
  const bytes = bin => bin.data ? Promise.resolve(Uint8Array.from(atob(bin.data), c => c.charCodeAt(0))) : getBin(BASE + bin.file);   // JSON 안의 base64, 또는 따로 둔 .bin
  const decoder = () => once('dec', () => (MD.supported ? MD.ready.then(() => MD) : Promise.reject(new Error('no wasm'))).catch(() => MDref));
  // 모델: 머리 JSON + meshopt로 압축한 정점·삼각형(pack_models.mjs). 정점 하나 24바이트를 Fighter가 읽는 배열들로 나눈다
  const model = m => once('m:' + m, async () => {
    const h = await getJSON(BASE + m + '.json'); if (!h.bin) return h;
    const [b, D] = await Promise.all([bytes(h.bin), decoder()]), at = k => b.subarray(h.bin.at[k][0], h.bin.at[k][0] + h.bin.at[k][1]);
    const n = h.n, V = new Uint8Array(n * 24), I = new Uint8Array(h.bin.icount * h.bin.isz);
    D.decodeVertexBuffer(V, n, 24, at('v')); D.decodeIndexBuffer(I, h.bin.icount, h.bin.isz, at('i'));
    const pos = new Uint8Array(n * 6), uv = new Uint8Array(n * 4), jo = new Uint8Array(n * 4), we = new Uint8Array(n * 4), nor = new Uint8Array(n * 3);
    for (let i = 0, o = 0; i < n; i++, o += 24) {
      for (let k = 0; k < 6; k++) pos[i * 6 + k] = V[o + k];
      for (let k = 0; k < 4; k++) { uv[i * 4 + k] = V[o + 6 + k]; jo[i * 4 + k] = V[o + 10 + k]; we[i * 4 + k] = V[o + 14 + k]; }
      for (let k = 0; k < 3; k++) nor[i * 3 + k] = V[o + 18 + k];
    }
    return Object.assign(h, { pos, uv, jo, we, nor, idx: I });
  });
  const texture = m => once('t:' + m, () => new THREE.TextureLoader().loadAsync(BASE + m + '.webp'));
  const clips = () => once('clips', async () => {
    const [h, ref] = await Promise.all([getJSON(BASE + 'clips.json'), model('mj')]);
    let pack = h;
    if (h.bin) {
      const [b, D] = await Promise.all([bytes(h.bin), decoder()]); pack = {};
      const un = (key, cnt, st) => { const t = new Uint8Array(cnt * st), a = h.bin.at[key]; D.decodeVertexBuffer(t, cnt, st, b.subarray(a[0], a[0] + a[1])); return t; };
      for (const [k, c] of Object.entries(h.clips)) {
        const o = Object.assign({}, c, { rot: {}, tr: {} });
        for (const [bn, cnt] of Object.entries(c.rot)) o.rot[bn] = un(k + '/r/' + bn, cnt, 8);
        for (const [bn, cnt] of Object.entries(c.tr || {})) o.tr[bn] = un(k + '/t/' + bn, cnt, 12);
        pack[k] = o;
      }
    }
    return buildClips(pack, ref.rest[0]);
  });
  return { model, texture, clips };
}
