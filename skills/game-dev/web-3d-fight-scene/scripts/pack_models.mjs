// 3D 모델·모션 JSON(base64 글자) → meshoptimizer로 압축한 바이너리(.bin) + 작은 머리 JSON
//   node pack_models.mjs b3d_src ../b3d mj bh ng
// b3d_src/<id>.json 과 b3d_src/clips.json 이 원본(export.mjs·pack_clips.py 의 결과)이다.
// 게임은 b3d/<id>.json 하나를 받는다: 뼈·범위 같은 작은 정보 + 압축한 바이트(base64)와 그 안의 자리.
// 왜: 모델 하나가 1.1~1.2MB(base64는 원래 크기의 4/3)라 전투 하나에 2.6MB를 받았다. meshopt 부호화는 브라우저에서 바로 풀린다.
import fs from 'node:fs';
import path from 'node:path';
import { MeshoptEncoder } from 'meshoptimizer/encoder';

const [src, out, ...ids] = process.argv.slice(2);
if (!src || !out || !ids.length) { console.error('쓰는 법: node pack_models.mjs <원본 폴더> <게임 b3d 폴더> <id…>'); process.exit(1); }
await MeshoptEncoder.ready;
const b64 = s => new Uint8Array(Buffer.from(s, 'base64'));
const pad4 = n => (n + 3) & ~3;

function pack(parts) {   // [이름, Uint8Array] … → 하나의 버퍼와 자리표
  const at = {}; let o = 0;
  for (const [k, u] of parts) { at[k] = [o, u.length]; o = pad4(o + u.length); }
  const buf = new Uint8Array(o); for (const [k, u] of parts) buf.set(u, at[k][0]);
  return { buf, at };
}

for (const id of ids) {
  const m = JSON.parse(fs.readFileSync(path.join(src, id + '.json'), 'utf8')), n = m.n;
  const pos = b64(m.pos), uv = b64(m.uv), jo = b64(m.jo), we = b64(m.we), nor = b64(m.nor), idx = b64(m.idx);
  // 정점 하나 24바이트: 위치 u16×3 | uv u16×2 | 뼈 번호 u8×4 | 무게 u8×4 | 법선 i8×3 | 빈칸 3
  const V = new Uint8Array(n * 24);
  for (let i = 0; i < n; i++) {
    V.set(pos.subarray(i * 6, i * 6 + 6), i * 24); V.set(uv.subarray(i * 4, i * 4 + 4), i * 24 + 6);
    V.set(jo.subarray(i * 4, i * 4 + 4), i * 24 + 10); V.set(we.subarray(i * 4, i * 4 + 4), i * 24 + 14); V.set(nor.subarray(i * 3, i * 3 + 3), i * 24 + 18);
  }
  const isz = m.idx32 ? 4 : 2, icount = idx.length / isz;
  // 그리는 순서대로 정점을 다시 늘어놓으면(캐시·압축에 유리) 크기가 더 줄어든다. 정점 순서에 기대는 곳은 없다(쥔 주먹도 값으로 고른다)
  const I = new Uint32Array(icount); const src16 = isz === 2 ? new Uint16Array(idx.buffer, idx.byteOffset, icount) : new Uint32Array(idx.buffer, idx.byteOffset, icount); I.set(src16);
  const [remap, uniq] = MeshoptEncoder.reorderMesh(I, true, false);
  if (uniq !== n) console.warn(id, '쓰이지 않는 정점', n - uniq);
  const V2 = new Uint8Array(n * 24); for (let i = 0; i < n; i++) if (remap[i] !== 0xffffffff) V2.set(V.subarray(i * 24, i * 24 + 24), remap[i] * 24);
  const idxOut = isz === 2 ? new Uint8Array(Uint16Array.from(I).buffer) : new Uint8Array(I.buffer);
  const { buf, at } = pack([['v', MeshoptEncoder.encodeVertexBuffer(V2, n, 24)], ['i', MeshoptEncoder.encodeIndexBuffer(idxOut, icount, isz)]]);
  const head = Object.fromEntries(Object.entries(m).filter(([k]) => !['pos', 'nor', 'uv', 'jo', 'we', 'idx'].includes(k)));
  // 압축한 바이트는 JSON 안에 base64로 넣는다: .bin 을 내주지 않는 호스팅(Claude 아티팩트 등)이 있다. 서버가 gzip 하면 차이는 거의 없다
  head.bin = { data: Buffer.from(buf).toString('base64'), at, stride: 24, icount, isz };
  fs.writeFileSync(path.join(out, id + '.json'), JSON.stringify(head));
  console.log(id, '정점', n, '원본', fs.statSync(path.join(src, id + '.json')).size, '→', fs.statSync(path.join(out, id + '.json')).size);
}

// 모션: 클립마다 뼈 회전(i16×4)을 한 줄로 이어 붙여 부호화(이웃 프레임이 비슷해서 잘 줄어든다)
const C = JSON.parse(fs.readFileSync(path.join(src, 'clips.json'), 'utf8')), parts = [], head = {};
for (const [k, c] of Object.entries(C)) {
  const h = Object.fromEntries(Object.entries(c).filter(([x]) => x !== 'rot' && x !== 'tr')); h.rot = {}; h.tr = {};
  for (const [b, s] of Object.entries(c.rot)) { const u = b64(s); parts.push([k + '/r/' + b, MeshoptEncoder.encodeVertexBuffer(u, u.length / 8, 8)]); h.rot[b] = u.length / 8; }
  for (const [b, s] of Object.entries(c.tr || {})) { const u = b64(s); parts.push([k + '/t/' + b, MeshoptEncoder.encodeVertexBuffer(u, u.length / 12, 12)]); h.tr[b] = u.length / 12; }
  head[k] = h;
}
const { buf, at } = pack(parts);
fs.writeFileSync(path.join(out, 'clips.json'), JSON.stringify({ bin: { data: Buffer.from(buf).toString('base64'), at }, clips: head }));
console.log('clips 원본', fs.statSync(path.join(src, 'clips.json')).size, '→', fs.statSync(path.join(out, 'clips.json')).size);
