// 가벼운 모델 JSON → THREE.SkinnedMesh, 클립 JSON → AnimationClip. 모든 인물이 같은 뼈 이름을 써서 클립 하나를 함께 쓴다.
import * as THREE from 'three';
import { makeSword, Tassel } from './sword.js';
// 모델·모션 데이터는 base64 글자(예전 JSON) 또는 이미 풀어 둔 바이트(meshopt .bin)로 온다
const u8 = s => typeof s === 'string' ? Uint8Array.from(atob(s), c => c.charCodeAt(0)) : s;
const arr = (T, s) => { const b = u8(s); return new T(b.buffer, b.byteOffset, b.byteLength / T.BYTES_PER_ELEMENT); };

// ---- 동작 데이터 다듬기
// AI로 만든 동작은 초당 30장이고 떨림이 섞여 있다(대기 동작은 2차 차분/1차 차분이 0.6~0.9: 매끈한 움직임은 0.2 안팎).
// 그대로 선형 보간하면 60fps 화면과 슬로모션에서 30장마다 꺾이고(전투의 약 1/4이 슬로모션) 대기 자세가 바르르 떨린다.
// 불러올 때 한 번: (1) 느린 곳은 세게·빠른 곳(휘두르기)은 약하게 거르고 (2) Catmull-Rom 곡선으로 UP배(초당 120장) 촘촘히 채운다.
const UP = 4;
function smoothSeries(V, frames, dim, loop, speedRef, sMin, sMax) {
  // V: frames×dim. loop 1=반복(끝과 처음을 이어서), 2·0=끝에서 접는다. 속도가 느릴수록 넓은 가우스 창
  const at = i => { if (loop === 1) { i = ((i % (frames - 1)) + (frames - 1)) % (frames - 1); } else { while (i < 0 || i >= frames) i = i < 0 ? -i : 2 * (frames - 1) - i; } return i; };
  const out = new Float32Array(V.length), sp = new Float32Array(frames);
  for (let f = 0; f < frames; f++) { const a = at(f - 1) * dim, b = at(f + 1) * dim; let d = 0; for (let k = 0; k < dim; k++) d += (V[b + k] - V[a + k]) ** 2; sp[f] = Math.sqrt(d) / 2; }
  for (let f = 0; f < frames; f++) {
    const u = Math.min(1, sp[f] / speedRef), sg = sMax + (sMin - sMax) * u, R = Math.ceil(sg * 2.5);
    let wsum = 0; for (let k = 0; k < dim; k++) out[f * dim + k] = 0;
    for (let j = -R; j <= R; j++) { const w = Math.exp(-0.5 * (j / sg) ** 2), src = at(f + j) * dim; wsum += w; for (let k = 0; k < dim; k++) out[f * dim + k] += V[src + k] * w; }
    for (let k = 0; k < dim; k++) out[f * dim + k] /= wsum;
  }
  if (loop === 1) for (let k = 0; k < dim; k++) out[(frames - 1) * dim + k] = out[k];   // 반복 동작은 이음매를 맞춘다
  return out;
}
function upsample(V, frames, dim, loop) {   // Catmull-Rom, 끝은 같은 값으로 늘린다(반복은 이어서)
  const n = (frames - 1) * UP + 1, out = new Float32Array(n * dim);
  const P = i => loop === 1 ? ((i % (frames - 1)) + (frames - 1)) % (frames - 1) : Math.max(0, Math.min(frames - 1, i));
  for (let f = 0; f < frames - 1; f++) for (let s = 0; s < UP; s++) {
    const t = s / UP, t2 = t * t, t3 = t2 * t, a = P(f - 1) * dim, b = f * dim, c = P(f + 1) * dim, d = P(f + 2) * dim, o = (f * UP + s) * dim;
    for (let k = 0; k < dim; k++) out[o + k] = 0.5 * ((2 * V[b + k]) + (-V[a + k] + V[c + k]) * t + (2 * V[a + k] - 5 * V[b + k] + 4 * V[c + k] - V[d + k]) * t2 + (-V[a + k] + 3 * V[b + k] - 3 * V[c + k] + V[d + k]) * t3);
  }
  for (let k = 0; k < dim; k++) out[(n - 1) * dim + k] = V[(frames - 1) * dim + k];
  return out;
}
function normQ(V) { for (let i = 0; i < V.length; i += 4) { const l = Math.hypot(V[i], V[i+1], V[i+2], V[i+3]) || 1; V[i] /= l; V[i+1] /= l; V[i+2] /= l; V[i+3] /= l; } return V; }

export function buildClips(pack, refRoot) {
  // pack: {이름: {fps, frames, rot:{뼈: b64 Int16 사원수}, tr:{Root: b64 Float32}, loop:0|1|2, hit:[초…]}}
  const clips = {}, raw = typeof window !== 'undefined' && window.__rawClips;   // 검사용: 다듬지 않은 원본
  for (const k in pack) {
    const c = pack[k], tracks = [], F = c.frames, loop = c.loop || 0, n = raw ? F : (F - 1) * UP + 1, times = new Float32Array(n);
    for (let f = 0; f < n; f++) times[f] = f / (raw ? c.fps : c.fps * UP);
    for (const b in c.rot) {
      const q = arr(Int16Array, c.rot[b]); let v = new Float32Array(q.length); for (let i = 0; i < q.length; i++) v[i] = q[i] / 32767;
      for (let i = 4; i < v.length; i += 4) if (v[i]*v[i-4] + v[i+1]*v[i-3] + v[i+2]*v[i-2] + v[i+3]*v[i-1] < 0) for (let j = 0; j < 4; j++) v[i+j] = -v[i+j];   // 같은 반구로(사이가 짧은 길)
      if (!raw) v = normQ(upsample(normQ(smoothSeries(v, F, 4, loop, 0.035, 0.55, 1.6)), F, 4, loop));
      tracks.push(new THREE.QuaternionKeyframeTrack(b + '.quaternion', times, v));
    }
    if (c.tr && c.tr.Root) {
      const p = arr(Float32Array, c.tr.Root); let v = new Float32Array(p.length); for (let i = 0; i < p.length; i += 3) { v[i] = p[i] - refRoot[0]; v[i+1] = p[i+1] - refRoot[1]; v[i+2] = p[i+2] - refRoot[2]; }
      if (!raw) v = upsample(smoothSeries(v, F, 3, loop, 0.02, 0.6, 1.4), F, 3, loop);
      tracks.push(new THREE.VectorKeyframeTrack('RootDelta.position', times, v));
    }
    clips[k] = new THREE.AnimationClip(k, (F - 1) / c.fps, tracks); clips[k].meta = { loop, hit: c.hit || [], reach: c.reach || 0, pos: c.pos || [], rm: c.rm || null, fps: c.fps };
  }
  return clips;
}

// 검을 쥘 손: 펴져 있는 손가락을 쥔 주먹으로 접는다(손가락 뼈가 없어서 묶인 자세의 정점을 직접 고친다).
// 돌려주는 값: 손 뼈 좌표계에서 검이 놓일 자리 {c: 손잡이 중심, f: 손끝 쪽, d: 손등 쪽, t: 엄지 쪽}
function makeFist(m, pos, nor, boneName) {
  const bi = m.names.indexOf(boneName); if (bi < 0 || !m.ibm) return null;
  const ibm = new THREE.Matrix4().fromArray(m.ibm, bi * 16), bm = ibm.clone().invert(), jo = u8(m.jo), we = u8(m.we);
  const rot = new THREE.Matrix3().setFromMatrix4(ibm), v = new THREE.Vector3(), idx = [], loc = [];
  const cen = new THREE.Vector3();
  for (let i = 0; i < m.n; i++) { let w = 0; for (let k = 0; k < 4; k++) if (jo[i*4+k] === bi) w += we[i*4+k]; if (w < 128) continue; v.set(pos[i*3], pos[i*3+1], pos[i*3+2]).applyMatrix4(ibm); idx.push(i); loc.push(v.clone()); cen.add(v); }
  if (idx.length < 30) return null;
  const f = cen.clone().divideScalar(idx.length).normalize();                       // 손목 → 손끝
  const up = new THREE.Vector3(0, 1, 0).applyMatrix3(rot); const d = up.addScaledVector(f, -up.dot(f)).normalize();   // 손등(T자 자세에서 위)
  const fr = new THREE.Vector3(0, 0, 1).applyMatrix3(rot); let t = new THREE.Vector3().crossVectors(f, d).normalize(); if (t.dot(fr) < 0) t.negate();   // 엄지(모델 앞쪽)
  let L = 0; const U = loc.map(q => { const u = q.dot(f); if (u > L) L = u; return u; });
  const u1 = 0.47 * L, u2 = 0.73 * L, band = 0.012 * L / 0.12;
  const pn = loc.filter((q, i) => U[i] < u1).map(q => q.dot(d)).sort((a, b) => a - b), n0 = pn.length ? pn[pn.length >> 1] : 0;
  const ss = k => { k = Math.max(0, Math.min(1, k)); return k * k * (3 - 2 * k); };
  const nrot = new THREE.Matrix3().setFromMatrix4(bm), nv = new THREE.Vector3();
  const bend = (q, n, u0, ang) => {      // (손끝 쪽, 손등 쪽) 평면에서 손바닥 쪽으로 접는다
    const u = q.dot(f), k = ss((u - (u0 - band)) / (2 * band)); if (k <= 0) return;
    const a = ang * k, c = Math.cos(a), s = Math.sin(a), du = u - u0, dn = q.dot(d) - n0;
    q.addScaledVector(f, (du * c + dn * s) - du).addScaledVector(d, (-du * s + dn * c) - dn);
    const nu = n.dot(f), nn = n.dot(d); n.addScaledVector(f, (nu * c + nn * s) - nu).addScaledVector(d, (-nu * s + nn * c) - nn);
  };
  idx.forEach((i, j) => {
    const q = loc[j]; nv.set(nor[i*3], nor[i*3+1], nor[i*3+2]).applyMatrix3(rot).normalize();
    bend(q, nv, u2, 1.75); bend(q, nv, u1, 1.4);
    q.applyMatrix4(bm); pos[i*3] = q.x; pos[i*3+1] = q.y; pos[i*3+2] = q.z;
    nv.applyMatrix3(nrot).normalize(); nor[i*3] = nv.x; nor[i*3+1] = nv.y; nor[i*3+2] = nv.z;
  });
  const r = (u2 - u1) * 0.5;
  return { c: f.clone().multiplyScalar(u1 + r * 0.25).addScaledVector(d, n0 - r * 0.95), f, d, t, L };
}

const GRAD = (() => { const d = new Uint8Array([120, 120, 120, 255, 200, 200, 200, 255, 255, 255, 255, 255]); const t = new THREE.DataTexture(d, 3, 1, THREE.RGBAFormat); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; })();

const LIFT_N = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -0.16), LIFT_H = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -0.12);

export class Fighter {
  constructor(model, tex, opt = {}) {
    const m = model, g = new THREE.BufferGeometry();
    const P = arr(Uint16Array, m.pos), pos = new Float32Array(m.n * 3);
    for (let i = 0; i < m.n; i++) for (let k = 0; k < 3; k++) pos[i*3+k] = m.min[k] + P[i*3+k] / 65535 * (m.max[k] - m.min[k]);
    const N8 = arr(Int8Array, m.nor), nor = new Float32Array(m.n * 3); for (let i = 0; i < nor.length; i++) nor[i] = N8[i] / 127;
    const hasSword = opt.sword && (opt.sword.len || 0.46) > 0.05;
    const grip = hasSword && opt.fist !== false ? makeFist(m, pos, nor, 'RightHand') : null;
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
    g.setAttribute('uv', new THREE.BufferAttribute(arr(Uint16Array, m.uv), 2, true));
    g.setAttribute('skinIndex', new THREE.BufferAttribute(new Uint16Array(u8(m.jo)), 4));
    g.setAttribute('skinWeight', new THREE.BufferAttribute(arr(Uint8Array, m.we), 4, true));
    g.setIndex(new THREE.BufferAttribute(m.idx32 ? arr(Uint32Array, m.idx) : arr(Uint16Array, m.idx), 1));
    const bones = m.names.map(n => { const b = new THREE.Bone(); b.name = n; return b; });
    m.names.forEach((n, i) => { const r = m.rest[i], b = bones[i]; b.position.set(r[0], r[1], r[2]); b.quaternion.set(r[3], r[4], r[5], r[6]); b.scale.set(r[7], r[8], r[9]); if (m.parent[i] >= 0) bones[m.parent[i]].add(b); });
    const inv = m.ibm ? m.names.map((_, i) => new THREE.Matrix4().fromArray(m.ibm, i * 16)) : undefined;
    this.skeleton = new THREE.Skeleton(bones, inv);
    this.root = new THREE.Group();                     // 위치·방향(전투 무대 좌표)
    this.lean = new THREE.Group(); this.root.add(this.lean);   // 발을 축으로 기울이기
    this.rootDelta = new THREE.Group(); this.rootDelta.name = 'RootDelta'; this.lean.add(this.rootDelta);
    const top = bones.filter((b, i) => m.parent[i] < 0); top.forEach(b => this.rootDelta.add(b));
    const ink = opt.ink;
    this.mat = new THREE.MeshToonMaterial(ink ? { color: 0x17130f, gradientMap: GRAD } : { map: tex, gradientMap: GRAD, side: THREE.DoubleSide });   // 옷 안쪽도 천으로 보이게(예전에는 윤곽선 껍질이 비쳐 검은 얼룩이 됐다)
    if (!ink && tex) { tex.colorSpace = THREE.SRGBColorSpace; tex.flipY = false; }
    // 옷자락: 몸이 움직이면 허리 아래 바깥쪽 천이 늦게 따라온다(정점마다 무게, 다리·신발은 0). uDrag = 인물 좌표에서 늦은 만큼
    const drag = this.drag = { value: new THREE.Vector3() }, hem = opt.hem === undefined ? 0.12 : opt.hem;
    const cw = new Float32Array(m.n); for (let i = 0; i < m.n; i++) { const x = pos[i*3], y = pos[i*3+1], z = pos[i*3+2], ss = (a, b, v) => { const t = Math.max(0, Math.min(1, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
      cw[i] = ss(0.52, hem + 0.02, y) * ss(hem - 0.05, hem + 0.01, y) * ss(0.05, 0.13, Math.hypot(x, z)); }
    g.setAttribute('aCloth', new THREE.BufferAttribute(cw, 1));
    const cloth = sh => { sh.uniforms.uDrag = drag; sh.vertexShader = 'attribute float aCloth;\nuniform vec3 uDrag;\n' + sh.vertexShader.replace('#include <skinning_vertex>', '#include <skinning_vertex>\n transformed += uDrag * aCloth;'); };
    this.mat.onBeforeCompile = cloth;
    this.mesh = new THREE.SkinnedMesh(g, this.mat); this.mesh.bind(this.skeleton, new THREE.Matrix4()); this.mesh.frustumCulled = false;
    this.root.add(this.mesh);
    // 먹선 윤곽: 뒤집은 껍질을 법선 쪽으로 조금 부풀린다
    const om = new THREE.MeshBasicMaterial({ color: ink ? 0x7a1c14 : 0x120e0b, side: THREE.BackSide });
    om.onBeforeCompile = s => { cloth(s); s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n transformed += normalize(objectNormal) * ' + (ink ? '0.0042' : '0.0034') + ';'); };
    this.outline = new THREE.SkinnedMesh(g, om); this.outline.bind(this.skeleton, new THREE.Matrix4()); this.outline.frustumCulled = false; this.root.add(this.outline);
    // 잔상: 빠르게 파고들 때 그 순간의 자세를 옅은 색으로 남긴다. 뼈 행렬만 복사해 두고 다시 계산하지 않는다
    this.ghosts = []; this.ghostCol = opt.ghost || 0x9fd8ff; this.ghostGeo = g; this.ghostInv = this.skeleton.boneInverses;
    this.mixer = new THREE.AnimationMixer(this.lean);
    this.actions = {}; this.cur = null; this.bone = Object.fromEntries(bones.map(b => [b.name, b]));
    this.height = m.max[1] - m.min[1];
    // 검: 쥔 주먹 안에 손잡이를 넣는다. 칼날은 엄지 쪽으로 나가고, 손끝 쪽으로 tilt만큼 눕힌다(검을 앞으로 겨누는 쥠새).
    const S = makeSword(opt.sword || {}), sw = S.group, blade = S.blade, len = S.len;
    if (grip) {
      const tilt = opt.tilt === undefined ? 1.0 : opt.tilt, B = grip.t.clone().multiplyScalar(Math.cos(tilt)).addScaledVector(grip.f, Math.sin(tilt)).normalize();
      const Z = B.clone().negate(), Y = grip.f.clone().addScaledVector(B, -grip.f.dot(B)).normalize(), X = new THREE.Vector3().crossVectors(Y, Z);
      sw.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, Y, Z)); sw.position.copy(grip.c);
    } else sw.position.set(-0.035, -0.012, 0.0);
    this.sword = sw; this.blade = blade; this.swordLen = len + 0.045; this.grip = grip;
    if (this.bone.RightHand) this.bone.RightHand.add(sw);
    this.tassel = hasSword && S.tassel ? new Tassel(this.root, S.anchor, S.tassel) : null;   // 칼자루 끝 수술
    this.S = S;
    this.tip = new THREE.Vector3(); this.base = new THREE.Vector3();
    this.lf = []; this.aim = 0;
    // 스프링 상태
    this.x = 0; this.z = 0; this.face = 1; this.kx = 0; this.kv = 0; this.kz = 0; this.kzv = 0; this.tilt = 0; this.tiltV = 0;
  }
  ghost(scene, ttl = 0.3, op = 0.2) {
    let G = this.ghosts.find(q => q.t >= q.ttl);
    if (!G) {
      if (this.ghosts.length >= 7) return;
      const mt = new THREE.MeshBasicMaterial({ color: this.ghostCol, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
      const sk = new THREE.Skeleton(this.skeleton.bones, this.ghostInv); sk.update = () => {}; sk.computeBoneTexture();
      const me = new THREE.SkinnedMesh(this.ghostGeo, mt); me.bind(sk, new THREE.Matrix4()); me.bindMode = 'detached'; me.frustumCulled = false; me.matrixAutoUpdate = false; me.renderOrder = -1;
      G = { me, sk, t: 1, ttl: 0 }; this.ghosts.push(G); scene.add(me);
    }
    // 뼈 행렬(세계 좌표 × 역묶음)을 그대로 적어 둔다: 그 자리에 남는다
    const a = G.sk.boneMatrices, M = new THREE.Matrix4(); this.skeleton.bones.forEach((b, i) => { M.multiplyMatrices(b.matrixWorld, this.ghostInv[i]); M.toArray(a, i * 16); });
    G.sk.boneTexture.needsUpdate = true; G.t = 0; G.ttl = ttl; G.op = op; G.me.visible = true;
  }
  setClips(clips) {
    const names = new Set();
    for (const k in clips) { const a = this.mixer.clipAction(clips[k]); a.clampWhenFinished = true; a.setLoop(clips[k].meta.loop === 2 ? THREE.LoopPingPong : clips[k].meta.loop ? THREE.LoopRepeat : THREE.LoopOnce, Infinity); this.actions[k] = a; clips[k].tracks.forEach(t => names.add(t.name.split('.')[0])); }
    // 동작이 움직이는 뼈마다: 믹서가 쓴 값(clip), 화면에 낸 값(out), 바로 전 프레임 값(prev), 전환 오프셋(inertial)
    this.chan = [...names].map(n => { const o = n === 'RootDelta' ? this.rootDelta : this.bone[n]; if (!o) return null; const isQ = n !== 'RootDelta';
      return { o, isQ, lift: n === 'Neck' ? LIFT_N : n === 'Head' ? LIFT_H : null, lim: n === 'Head' ? 0.9 : n === 'Neck' ? 0.62 : 0, clip: isQ ? o.quaternion.clone() : o.position.clone(), out: isQ ? o.quaternion.clone() : o.position.clone(), pre: isQ ? o.quaternion.clone() : o.position.clone(), prev: isQ ? o.quaternion.clone() : o.position.clone(), ax: new THREE.Vector3(), c: null }; }).filter(Boolean);
    this.it = { t: 0, T: 0 }; this.lastDt = 1 / 60;
  }
  // 동작 바꾸기. 예전에는 crossFade(두 동작을 0.06~0.14초 선형으로 섞기)라 바뀌는 첫 프레임에 칼끝·머리가 튀었다(달리기→베기 칼끝 가속이 평소의 250배).
  // 이제는 관성 전환(inertialization, Bollo 2017 'Gears of War'): 새 동작으로 바로 바꾸되, 바뀌기 직전 자세·속도와의 차이를
  // 5차 다항식으로 T초 동안 0으로 줄인다. 자세도 속도도 이어지고, 섞을 동작을 두 번 계산하지 않는다.
  play(name, fade = 0.15, speed = 1, at = 0) {
    const a = this.actions[name]; if (!a) return null;
    const prevA = this.cur, T = fade > 0 && prevA && this.chan ? Math.min(0.42, Math.max(0.1, fade * 1.6)) : 0;
    if (prevA && prevA !== a) prevA.stop();
    a.reset(); a.time = at; a.setEffectiveTimeScale(speed); a.setEffectiveWeight(1); a.play();
    this.cur = a; this.curName = name;
    if (T && !this.sampling) this.inertialize(a, at, speed, T); else if (this.it) { this.it.T = 0; this.velOK = false; this.velN = 0; }
    return a;
  }
  inertialize(a, at, speed, T) {
    const h = 1 / 60, ch = this.chan, tq = [], tq1 = [];
    const read = dst => ch.forEach((c, i) => { dst[i] = c.isQ ? c.o.quaternion.clone() : c.o.position.clone(); });
    a.time = at; this.mixer.update(0); read(tq);                     // 새 동작의 첫 자세
    a.time = at + h * speed; this.mixer.update(0); read(tq1);       // 한 프레임 뒤(속도)
    a.time = at; this.mixer.update(0);
    const dq = new THREE.Quaternion(), vs = new THREE.Vector3(), vt = new THREE.Vector3(), dt = Math.max(1 / 240, this.lastDt);
    const angVel = (q1, q0, step, out) => { dq.copy(q1).multiply(q0.clone().invert()); if (dq.w < 0) { dq.x = -dq.x; dq.y = -dq.y; dq.z = -dq.z; dq.w = -dq.w; } const s = Math.sqrt(1 - Math.min(1, dq.w * dq.w)), ang = 2 * Math.acos(Math.min(1, dq.w)); return s < 1e-6 ? out.set(0, 0, 0) : out.set(dq.x / s, dq.y / s, dq.z / s).multiplyScalar(ang / step); };
    ch.forEach((c, i) => {
      let x0, v0;
      if (c.isQ) {
        // 오프셋 = 지금 낸 자세(목·머리 들기 전) × 새 자세⁻¹ → 축 u, 각 x0. 속도 = 두 자세의 각속도 차이를 u에 투영
        dq.copy(c.pre).multiply(tq[i].clone().invert()); if (dq.w < 0) { dq.x = -dq.x; dq.y = -dq.y; dq.z = -dq.z; dq.w = -dq.w; }
        const s = Math.sqrt(1 - Math.min(1, dq.w * dq.w)); x0 = 2 * Math.acos(Math.min(1, dq.w));
        if (s < 1e-6 || x0 < 1e-5) { c.c = null; return; }
        c.ax.set(dq.x / s, dq.y / s, dq.z / s);
        angVel(c.pre, c.prev, dt, vs); angVel(tq1[i], tq[i], h, vt); v0 = vs.sub(vt).dot(c.ax);
      } else {
        const d = c.pre.clone().sub(tq[i]); x0 = d.length(); if (x0 < 1e-6) { c.c = null; return; }
        c.ax.copy(d).divideScalar(x0);
        v0 = c.pre.clone().sub(c.prev).divideScalar(dt).sub(tq1[i].clone().sub(tq[i]).divideScalar(h)).dot(c.ax);
      }
      c.c = { x0, v0 };
    });
    // 뼈마다 따로 속도를 맞추면 곡선 모양이 달라져 다리와 몸통이 따로 놀고 발이 떴다(10~14cm).
    // 모든 뼈가 같은 모양으로 줄어들게: 큰 오프셋 위주로 평균한 '정규화 초기 속도' k = Σv0 / Σx0 하나만 쓴다(멀어지는 쪽은 0, 넘치지 않게 −5/T까지)
    let sx = 0, sv = 0; ch.forEach(c => { if (c.c && c.isQ) { sx += c.c.x0; sv += c.c.v0; } });   // 각도(라디안)만: 뿌리 이동(미터)은 섞지 않는다
    const k = this.velOK && sx > 1e-6 ? Math.min(0, Math.max(-5 / T, sv / sx)) : 0;
    const a0n = Math.max(0, (-8 * k * T - 20) / (T * T));
    ch.forEach(c => { if (!c.c) return; const x0 = c.c.x0, v0 = k * x0, a0 = a0n * x0;
      c.c = { x0, v0, a0, T, A: -(a0 * T * T + 6 * v0 * T + 12 * x0) / (2 * T ** 5), B: (3 * a0 * T * T + 16 * v0 * T + 30 * x0) / (2 * T ** 4), C: -(3 * a0 * T * T + 12 * v0 * T + 20 * x0) / (2 * T ** 3) }; });
    this.it.t = 0; this.it.T = T;
  }
  // 믹서는 값이 바뀐 프레임에만 뼈에 쓴다(멈춘 동작·히트스톱에서는 안 씀). 그래서 '믹서가 쓴 값'을 따로 기억하고,
  // 화면에 낼 값 = 전환 오프셋 × 믹서 값 × (목·머리 들기)를 매번 새로 만든다. 덧붙인 회전이 쌓이지 않는다.
  pose(dt) {
    // 검광 길을 미리 잴 때(sampling)는 그 동작 시각에 해당하는 전환 시각(sampleIt)의 오프셋을 얹는다: 전환 중에 그은 검광도 보이는 칼을 따라가게
    const it = this.it, smp = this.sampling && this.sampleIt !== undefined, live = it.T > 0 && (!this.sampling || smp), t = smp ? Math.max(0, this.sampleIt) : it.t, qo = this._qo || (this._qo = new THREE.Quaternion());
    for (const c of this.chan) {
      const o = c.o, cur = c.isQ ? o.quaternion : o.position;
      if (!cur.equals(c.out)) c.clip.copy(cur);                        // 믹서가 새로 쓴 값
      c.prev.copy(c.pre);
      let x = 0;
      if (live && c.c) { const k = c.c; if (t < k.T) x = ((((k.A * t + k.B) * t + k.C) * t + k.a0 / 2) * t + k.v0) * t + k.x0; }
      if (c.isQ) { if (x) { qo.setFromAxisAngle(c.ax, x); c.pre.copy(qo).multiply(c.clip); } else c.pre.copy(c.clip); cur.copy(c.pre);
 if (c.lift) cur.multiply(c.lift);
        if (c.lim) { const w = Math.min(1, Math.abs(cur.w)), ang = 2 * Math.acos(w); if (ang > c.lim) { const to = c.lim + (ang - c.lim) * 0.25, r = Math.sin(to / 2) / (Math.sin(ang / 2) || 1), sg = cur.w < 0 ? -1 : 1; cur.set(cur.x * r * sg, cur.y * r * sg, cur.z * r * sg, Math.cos(to / 2)); } } /* 목·머리가 지나치게 꺾이지 않게 부드럽게 줄인다 */
        }
      else { c.pre.copy(c.clip); if (x) c.pre.addScaledVector(c.ax, x); cur.copy(c.pre); }
      c.out.copy(cur);
    }
    if (live && !this.sampling) { it.t += dt; if (it.t >= it.T) it.T = 0; }
    if (dt > 0) { this.lastDt = dt; this.velN = (this.velN || 0) + 1; this.velOK = this.velN >= 2; }
  }
  // 칼이 부러진다(배신 전투): 남는 칼날로 바꾸고, 떨어져 나간 칼끝 조각을 세계 좌표 자리와 함께 돌려준다
  breakSword(frac = 0.48) {
    if (!this.S || !this.S.snap) return null;
    this.root.updateMatrixWorld(true); const M = this.blade.matrixWorld.clone();
    const r = this.S.snap(frac); this.swordLen = r.Lk; this.root.updateMatrixWorld(true);
    return { geo: r.frag, mat: r.mat, matrix: M.multiply(new THREE.Matrix4().makeTranslation(0, 0, r.fragZ)) };
  }
  kick(v) { this.kv += v; } tip_(v) { this.tiltV += v; }
  update(dt) {
    this.mixer.update(dt);
    // 모션 데이터가 고개를 숙인 채라 얼굴이 가려진다: 목과 머리를 조금 들어 준다. 전환 오프셋과 함께 pose()가 매번 새로 만든다
    if (this.chan) this.pose(dt);
    // 밀림·기울어짐 스프링(임계 감쇠)
    const w = 5.5; this.kv += (-w * w * this.kx - 2 * w * this.kv) * dt; this.kx += this.kv * dt;
    const w2 = 8; this.tiltV += (-w2 * w2 * this.tilt - 2 * w2 * this.tiltV) * dt; this.tilt += this.tiltV * dt;
    this.root.position.set(this.x + this.kx, 0, this.z);
    this.root.rotation.y = (this.face > 0 ? Math.PI / 2 : -Math.PI / 2) + this.aim;
    this.lean.rotation.x = -this.tilt;
    this.root.updateMatrixWorld(true);
    if (!this.sampling && this.chan) this.feet(dt);
    if (!this.sampling && dt > 0) {   // 옷자락 용수철: 골반의 세계 좌표를 늦게 따라가는 점과의 차이
      const hp = this.bone.Hips, w = this._hw || (this._hw = new THREE.Vector3()); w.setFromMatrixPosition(hp.matrixWorld);
      if (!this._hl || this._hl.distanceTo(w) > 0.7) { this._hl = w.clone(); this._hv = new THREE.Vector3(); }
      const K = 95, C = 11, n = Math.max(1, Math.ceil(dt / 0.012)), q = dt / n; for (let i = 0; i < n; i++) { this._hv.addScaledVector(w.clone().sub(this._hl), K * q).multiplyScalar(Math.max(0, 1 - C * q)); this._hl.addScaledVector(this._hv, q); }
      const d = this._hl.clone().sub(w).clampLength(0, 0.11); d.y *= 0.5; this.drag.value.copy(d.applyQuaternion(this.root.getWorldQuaternion(new THREE.Quaternion()).invert()).divideScalar(this.root.scale.x || 1));
      for (const G of this.ghosts) if (G.t < G.ttl) { G.t += dt; const k = Math.min(1, G.t / G.ttl); G.me.material.opacity = G.op * (1 - k) * (1 - k); G.me.visible = k < 1; }
    }
    if (this.tassel && !this.sampling) this.tassel.update(dt, this.sword.visible && this.root.visible);
    this.tip.set(0, 0, -this.swordLen / 2).applyMatrix4(this.blade.matrixWorld);   // 칼날 모양의 실제 끝
    this.base.set(0, 0, -this.swordLen * 0.02).applyMatrix4(this.blade.matrixWorld);   // 칼날 가운데(닿는 자리는 가운데~끝). 예전에는 이 줄이 위 주석 안에 들어가 (0,0,0) 그대로였다
  }
  // 발 고정: 디딘 발은 바닥의 그 자리에 붙들어 두고(다리를 두 마디 역운동학으로 맞춘다), 몸이 너무 멀어지면 짧게 들어 새 자리로 옮긴다.
  // 동작이 바뀌는 순간(전환)과 걸음 폭을 맞출 때 발이 바닥을 미끄러지던 것이 한 걸음으로 바뀐다
  feet(dt) {
    const V = THREE.Vector3, Q = THREE.Quaternion, sc = this.root.scale.x || 1, S = this._ft || (this._ft = [0, 1].map(() => ({ on: false, L: new V(), o: new V(), t: 1 })));
    const off = this.down || ['fall', 'roll', 'leap', 'stagger', 'broad'].includes(this.curName), rx = this.root.position.x; if (this._rx !== undefined && Math.abs(rx - this._rx) > 0.4) S.forEach(q => { q.on = false; q.t = 1; }); this._rx = rx;
    const T = this._fv || (this._fv = Array.from({ length: 8 }, () => new V())), pq = this._fq || (this._fq = Array.from({ length: 4 }, () => new Q()));
    ['Left', 'Right'].forEach((n, i) => {
      const U = this.bone[n + 'UpLeg'], K = this.bone[n + 'Leg'], F = this.bone[n + 'Foot'], q = S[i]; if (!U || !K || !F) return;
      const [a, b, c, t, d, pole, nb, tmp] = T; a.setFromMatrixPosition(U.matrixWorld); b.setFromMatrixPosition(K.matrixWorld); c.setFromMatrixPosition(F.matrixWorld);
      if (q.h === undefined || c.y < q.h) q.h = Math.max(0.02 * sc, c.y);                       // 이 인물의 발목이 가장 낮을 때 높이
      const low = c.y < q.h + 0.045 * sc, far = Math.hypot(c.x - q.L.x, c.z - q.L.z);
      if (off) { q.on = false; q.t = 1; return; }
      if (q.on && (c.y > q.h + 0.075 * sc || far > 0.15 * sc)) { q.on = false; q.t = 0; q.o.set(q.L.x - c.x, 0, q.L.z - c.z); q.lift = c.y > q.h + 0.05 * sc ? 0 : Math.min(0.06, far * 0.35) * sc; }
      if (!q.on && q.t < 1) q.t = Math.min(1, q.t + dt / 0.17);
      if (!q.on && q.t >= 1 && low) { q.on = true; q.L.copy(c); }
      if (q.on) t.set(q.L.x, c.y, q.L.z); else if (q.t < 1) { const u = q.t, e = 1 - u * u * u * (10 - 15 * u + 6 * u * u); t.copy(c).addScaledVector(q.o, e); t.y += Math.sin(Math.PI * u) * (q.lift || 0); } else return;
      if (t.distanceToSquared(c) < 1e-7) return;
      const l1 = a.distanceTo(b), l2 = b.distanceTo(c); d.copy(t).sub(a); let D = d.length(); const mx = (l1 + l2) * 0.998; d.divideScalar(D || 1); if (D > mx) { D = mx; t.copy(a).addScaledVector(d, D); }
      pole.copy(b).sub(a); pole.addScaledVector(d, -pole.dot(d)); if (pole.lengthSq() < 1e-8) return; pole.normalize();
      const cA = Math.max(-1, Math.min(1, (l1 * l1 + D * D - l2 * l2) / (2 * l1 * D || 1))); nb.copy(a).addScaledVector(d, l1 * cA).addScaledVector(pole, l1 * Math.sqrt(1 - cA * cA));
      const [r, P, W, R2] = pq; F.getWorldQuaternion(W);
      const turn = (bone, from, to) => { r.setFromUnitVectors(from.normalize(), to.normalize()); bone.parent.getWorldQuaternion(P); bone.quaternion.premultiply(P).premultiply(r).premultiply(P.invert()); bone.updateMatrixWorld(true); };
      turn(U, tmp.copy(b).sub(a), d.copy(nb).sub(a)); b.setFromMatrixPosition(K.matrixWorld); c.setFromMatrixPosition(F.matrixWorld);
      turn(K, tmp.copy(c).sub(b), d.copy(t).sub(b)); K.getWorldQuaternion(R2); F.quaternion.copy(R2.invert().multiply(W)); F.updateMatrixWorld(true);
      if (!this._lc) this._lc = this.chan.filter(x => /^(Left|Right)(UpLeg|Leg|Foot)$/.test(x.o.name)); for (const x of this._lc) x.out.copy(x.o.quaternion);   // 고친 자세를 '믹서가 새로 쓴 값'으로 오해하지 않게
    });
  }
  dispose() { this.ghosts.forEach(G => { G.me.removeFromParent(); G.me.material.dispose(); G.sk.dispose(); }); this.mesh.geometry.dispose(); this.mat.dispose(); if (this.mat.map) this.mat.map.dispose(); }
}
