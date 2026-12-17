// 가벼운 모델 JSON → THREE.SkinnedMesh, 클립 JSON → AnimationClip. 모든 인물이 같은 뼈 이름을 써서 클립 하나를 함께 쓴다.
import * as THREE from 'three';
// 모델·모션 데이터는 base64 글자(예전 JSON) 또는 이미 풀어 둔 바이트(meshopt .bin)로 온다
const u8 = s => typeof s === 'string' ? Uint8Array.from(atob(s), c => c.charCodeAt(0)) : s;
const arr = (T, s) => { const b = u8(s); return new T(b.buffer, b.byteOffset, b.byteLength / T.BYTES_PER_ELEMENT); };

export function buildClips(pack, refRoot) {
  // pack: {이름: {fps, frames, rot:{뼈: b64 Int16 사원수}, tr:{Root: b64 Float32}, loop:0|1|2, hit:[초…]}}
  const clips = {};
  for (const k in pack) {
    const c = pack[k], tracks = [], times = new Float32Array(c.frames);
    for (let f = 0; f < c.frames; f++) times[f] = f / c.fps;
    for (const b in c.rot) { const q = arr(Int16Array, c.rot[b]), v = new Float32Array(q.length); for (let i = 0; i < q.length; i++) v[i] = q[i] / 32767; tracks.push(new THREE.QuaternionKeyframeTrack(b + '.quaternion', times, v)); }
    if (c.tr && c.tr.Root) { const p = arr(Float32Array, c.tr.Root), v = new Float32Array(p.length); for (let i = 0; i < p.length; i += 3) { v[i] = p[i] - refRoot[0]; v[i+1] = p[i+1] - refRoot[1]; v[i+2] = p[i+2] - refRoot[2]; } tracks.push(new THREE.VectorKeyframeTrack('RootDelta.position', times, v)); }
    clips[k] = new THREE.AnimationClip(k, (c.frames - 1) / c.fps, tracks); clips[k].meta = { loop: c.loop || 0, hit: c.hit || [], reach: c.reach || 0, pos: c.pos || [] };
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
    this.mat = new THREE.MeshToonMaterial(ink ? { color: 0x17130f, gradientMap: GRAD } : { map: tex, gradientMap: GRAD });
    if (!ink && tex) { tex.colorSpace = THREE.SRGBColorSpace; tex.flipY = false; }
    this.mesh = new THREE.SkinnedMesh(g, this.mat); this.mesh.bind(this.skeleton, new THREE.Matrix4()); this.mesh.frustumCulled = false;
    this.root.add(this.mesh);
    // 먹선 윤곽: 뒤집은 껍질을 법선 쪽으로 조금 부풀린다
    const om = new THREE.MeshBasicMaterial({ color: ink ? 0x7a1c14 : 0x120e0b, side: THREE.BackSide });
    om.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n transformed += normalize(objectNormal) * ' + (ink ? '0.0042' : '0.0034') + ';'); };
    this.outline = new THREE.SkinnedMesh(g, om); this.outline.bind(this.skeleton, new THREE.Matrix4()); this.outline.frustumCulled = false; this.root.add(this.outline);
    this.mixer = new THREE.AnimationMixer(this.lean);
    this.actions = {}; this.cur = null; this.bone = Object.fromEntries(bones.map(b => [b.name, b]));
    this.height = m.max[1] - m.min[1];
    // 검: 쥔 주먹 안에 손잡이를 넣는다. 칼날은 엄지 쪽으로 나가고, 손끝 쪽으로 tilt만큼 눕힌다(검을 앞으로 겨누는 쥠새).
    const sw = new THREE.Group(), c = opt.sword || {}, len = c.len || 0.46, bw = c.w || 0.024, MB = col => new THREE.MeshBasicMaterial({ color: col });   // bw: 칼날 폭(도처럼 넓은 칼은 0.03 넘게)
    const blade = new THREE.Mesh(new THREE.BoxGeometry(0.006, bw, len), MB(c.blade || 0xdfe6ee)); blade.position.z = -(len / 2 + 0.052);
    const tipM = new THREE.Mesh(new THREE.ConeGeometry(bw / 2, 0.045, 4), MB(c.blade || 0xdfe6ee)); tipM.rotation.x = -Math.PI / 2; tipM.scale.set(0.25, 1, 1); tipM.position.z = -(len + 0.052 + 0.0225);
    const edge = new THREE.Mesh(new THREE.BoxGeometry(0.0095, bw + 0.005, len + 0.006), new THREE.MeshBasicMaterial({ color: 0x15100c, side: THREE.BackSide })); edge.position.copy(blade.position);
    const guard = new THREE.Mesh(new THREE.BoxGeometry(0.016, 0.046 + bw, 0.012), MB(c.guard || 0x2a2118)); guard.position.z = -0.05;
    const hilt = new THREE.Mesh(new THREE.BoxGeometry(0.014, 0.019, 0.105), MB(c.grip || 0x3a1512)); hilt.position.z = 0.0;
    const pommel = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.026, 0.014), MB(c.guard || 0x2a2118)); pommel.position.z = 0.058;
    sw.add(blade, tipM, edge, guard, hilt, pommel);
    if (grip) {
      const tilt = opt.tilt === undefined ? 1.0 : opt.tilt, B = grip.t.clone().multiplyScalar(Math.cos(tilt)).addScaledVector(grip.f, Math.sin(tilt)).normalize();
      const Z = B.clone().negate(), Y = grip.f.clone().addScaledVector(B, -grip.f.dot(B)).normalize(), X = new THREE.Vector3().crossVectors(Y, Z);
      sw.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, Y, Z)); sw.position.copy(grip.c);
    } else sw.position.set(-0.035, -0.012, 0.0);
    this.sword = sw; this.blade = blade; this.swordLen = len + 0.045; this.grip = grip;
    if (this.bone.RightHand) this.bone.RightHand.add(sw);
    this.tip = new THREE.Vector3(); this.base = new THREE.Vector3();
    this.lf = []; this.aim = 0;
    // 스프링 상태
    this.x = 0; this.z = 0; this.face = 1; this.kx = 0; this.kv = 0; this.kz = 0; this.kzv = 0; this.tilt = 0; this.tiltV = 0;
  }
  setClips(clips) { for (const k in clips) { const a = this.mixer.clipAction(clips[k]); a.clampWhenFinished = true; a.setLoop(clips[k].meta.loop === 2 ? THREE.LoopPingPong : clips[k].meta.loop ? THREE.LoopRepeat : THREE.LoopOnce, Infinity); this.actions[k] = a; } }
  play(name, fade = 0.15, speed = 1, at = 0) {
    const a = this.actions[name]; if (!a) return null;
    a.reset(); a.time = at; a.setEffectiveTimeScale(speed); a.setEffectiveWeight(1); a.play();
    if (this.cur && this.cur !== a) a.crossFadeFrom(this.cur, fade, false); 
    this.cur = a; this.curName = name; return a;
  }
  lift(b, off, k) {
    if (!b) return; const st = this.lf[k] || (this.lf[k] = { base: new THREE.Quaternion(), out: new THREE.Quaternion(), init: false }), q = b.quaternion;
    if (!st.init || !q.equals(st.out)) { st.base.copy(q); st.init = true; }
    q.copy(st.base).multiply(off); st.out.copy(q);
  }
  kick(v) { this.kv += v; } tip_(v) { this.tiltV += v; }
  update(dt) {
    this.mixer.update(dt);
    // 모션 데이터가 고개를 숙인 채라 얼굴이 가려진다: 목과 머리를 조금 들어 준다(매 프레임 덧붙임)
    // 믹서는 값이 바뀐 프레임에만 뼈에 쓰므로(멈춘 동작·히트스톱에서는 안 씀), 덧붙인 회전이 쌓이지 않게 믹서가 쓴 값을 따로 기억한다
    this.lift(this.bone.Neck, LIFT_N, 0); this.lift(this.bone.Head, LIFT_H, 1);
    // 밀림·기울어짐 스프링(임계 감쇠)
    const w = 5.5; this.kv += (-w * w * this.kx - 2 * w * this.kv) * dt; this.kx += this.kv * dt;
    const w2 = 8; this.tiltV += (-w2 * w2 * this.tilt - 2 * w2 * this.tiltV) * dt; this.tilt += this.tiltV * dt;
    this.root.position.set(this.x + this.kx, 0, this.z);
    this.root.rotation.y = (this.face > 0 ? Math.PI / 2 : -Math.PI / 2) + this.aim;
    this.lean.rotation.x = -this.tilt;
    this.root.updateMatrixWorld(true);
    this.tip.set(0, 0, -this.swordLen / 2 - 0.02).applyMatrix4(this.blade.matrixWorld); this.base.set(0, 0, -this.swordLen * 0.02).applyMatrix4(this.blade.matrixWorld);
  }
  dispose() { this.mesh.geometry.dispose(); this.mat.dispose(); if (this.mat.map) this.mat.map.dispose(); }
}
