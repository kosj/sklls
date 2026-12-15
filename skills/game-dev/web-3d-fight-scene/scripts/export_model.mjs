// VARCO 리깅 GLB → 웹용 가벼운 모델 JSON(+텍스처), 애니메이션 GLB → 클립 JSON
//   node export.mjs model glb/mj_rig.glb out/mj        → out/mj.json, out/mj.png(원본 텍스처)
//   node export.mjs clip anim/slash.glb out/clips/slash.json [fps]
import { NodeIO } from '@gltf-transform/core';
import fs from 'fs';
const io = new NodeIO();
const b64 = a => Buffer.from(a.buffer, a.byteOffset, a.byteLength).toString('base64');
const [mode, src, out, arg] = process.argv.slice(2);
const doc = await io.read(src);
const root = doc.getRoot();
if (mode === 'model') {
  const skin = root.listSkins()[0], joints = skin.listJoints();
  const names = joints.map(j => j.getName());
  const parent = joints.map(j => { const p = j.getParentNode(); return p ? names.indexOf(p.getName()) : -1; });
  const rest = joints.map(j => [...j.getTranslation(), ...j.getRotation(), ...j.getScale()].map(v => +v.toFixed(6)));
  const ibm = skin.getInverseBindMatrices() ? Array.from(skin.getInverseBindMatrices().getArray()).map(v => +v.toFixed(6)) : null;
  const meshNode = root.listNodes().find(n => n.getMesh());
  const prim = meshNode.getMesh().listPrimitives()[0];
  const P = prim.getAttribute('POSITION').getArray(), N = prim.getAttribute('NORMAL').getArray(), T = prim.getAttribute('TEXCOORD_0').getArray();
  const J = prim.getAttribute('JOINTS_0').getArray(), Wt = prim.getAttribute('WEIGHTS_0').getArray(), I = prim.getIndices().getArray();
  const n = P.length / 3;
  let mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], P[i*3+k]); mx[k] = Math.max(mx[k], P[i*3+k]); }
  const pos = new Uint16Array(n * 3), nor = new Int8Array(n * 3), uv = new Uint16Array(n * 2), jo = new Uint8Array(n * 4), we = new Uint8Array(n * 4);
  for (let i = 0; i < n; i++) {
    for (let k = 0; k < 3; k++) { pos[i*3+k] = Math.round((P[i*3+k] - mn[k]) / (mx[k] - mn[k]) * 65535); nor[i*3+k] = Math.max(-127, Math.min(127, Math.round(N[i*3+k] * 127))); }
    uv[i*2] = Math.round(Math.max(0, Math.min(1, T[i*2])) * 65535); uv[i*2+1] = Math.round(Math.max(0, Math.min(1, T[i*2+1])) * 65535);
    let s = 0; for (let k = 0; k < 4; k++) s += Wt[i*4+k];
    let acc = 0, big = 0;
    for (let k = 0; k < 4; k++) { jo[i*4+k] = J[i*4+k]; we[i*4+k] = Math.round(Wt[i*4+k] / (s || 1) * 255); acc += we[i*4+k]; if (we[i*4+k] > we[i*4+big]) big = k; }
    we[i*4+big] += 255 - acc;
  }
  const idx = n < 65536 ? new Uint16Array(I) : new Uint32Array(I);
  const meshT = [...meshNode.getTranslation(), ...meshNode.getRotation(), ...meshNode.getScale()];
  fs.writeFileSync(out + '.json', JSON.stringify({ v: 1, n, tris: I.length / 3, min: mn, max: mx, names, parent, rest, ibm, meshT, idx32: n >= 65536,
    pos: b64(pos), nor: b64(nor), uv: b64(uv), jo: b64(jo), we: b64(we), idx: b64(idx) }));
  const tex = prim.getMaterial().getBaseColorTexture();
  fs.writeFileSync(out + '.' + (tex.getMimeType().split('/')[1] || 'png'), tex.getImage());
  console.log(out, 'verts', n, 'tris', I.length / 3, 'joints', names.length, 'tex', tex.getMimeType(), tex.getSize(), 'ibm', !!ibm, 'meshT', meshT.map(v=>+v.toFixed(3)).join(','));
} else {
  const fps = +arg || 30, anim = root.listAnimations()[0];
  const ch = anim.listChannels().map(c => ({ node: c.getTargetNode().getName(), path: c.getTargetPath(), t: c.getSampler().getInput().getArray(), v: c.getSampler().getOutput().getArray() }));
  const dur = Math.max(...ch.map(c => c.t[c.t.length - 1])), frames = Math.round(dur * fps) + 1;
  const sample = (c, time, size) => {
    const t = c.t; let i = 0; while (i < t.length - 2 && t[i + 1] < time) i++;
    const a = Math.max(0, Math.min(1, (time - t[i]) / ((t[i + 1] - t[i]) || 1))), o = new Array(size);
    if (size === 4) { let d = 0; for (let k = 0; k < 4; k++) d += c.v[i*4+k] * c.v[(i+1)*4+k]; const sg = d < 0 ? -1 : 1; let l = 0; for (let k = 0; k < 4; k++) { o[k] = c.v[i*4+k] * (1 - a) + sg * c.v[(i+1)*4+k] * a; l += o[k]*o[k]; } l = Math.sqrt(l) || 1; for (let k = 0; k < 4; k++) o[k] /= l; }
    else for (let k = 0; k < size; k++) o[k] = c.v[i*size+k] * (1 - a) + c.v[(i+1)*size+k] * a;
    return o;
  };
  const rot = {}, tr = {};
  for (const c of ch) {
    if (c.path === 'rotation') { const q = new Int16Array(frames * 4); for (let f = 0; f < frames; f++) { const o = sample(c, f / fps, 4); for (let k = 0; k < 4; k++) q[f*4+k] = Math.round(o[k] * 32767); } rot[c.node] = b64(q); }
    else if (c.path === 'translation') { const p = new Float32Array(frames * 3); for (let f = 0; f < frames; f++) { const o = sample(c, f / fps, 3); p.set(o, f * 3); } tr[c.node] = b64(p); }
  }
  fs.writeFileSync(out, JSON.stringify({ fps, frames, dur: +dur.toFixed(3), rot, tr }));
  console.log(out, 'dur', dur.toFixed(2), 'frames', frames, 'rot', Object.keys(rot).length, 'tr', Object.keys(tr));
}
