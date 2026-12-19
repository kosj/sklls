// 전투 효과: 입자(불티·먹물·눈·꽃잎), 검광(칼끝을 따라가는 빛), 먹 얼룩, 바닥 충격파
import * as THREE from 'three';

export class Particles {
  constructor(scene, max = 700) {
    this.max = max; this.n = 0;
    this.pos = new Float32Array(max * 3); this.vel = new Float32Array(max * 3); this.col = new Float32Array(max * 4); this.size = new Float32Array(max);
    this.life = new Float32Array(max); this.ttl = new Float32Array(max); this.grav = new Float32Array(max); this.drag = new Float32Array(max); this.amb = new Uint8Array(max); this.base = new Float32Array(max);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(this.col, 4)); g.setAttribute('psize', new THREE.BufferAttribute(this.size, 1));
    this.mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uScale: { value: 600 } },
      // 카메라 바로 앞을 지나는 입자는 화면 절반만큼 커져 엉뚱한 색 판처럼 보였다: 크기를 화면 높이의 4%로 막고, 렌즈 가까이에서는 사라지게 한다
      vertexShader: 'attribute float psize; attribute vec4 color; varying vec4 vC; uniform float uScale; void main(){ vC = color; vec4 mv = modelViewMatrix * vec4(position, 1.0); float z = -mv.z; vC.a *= smoothstep(0.45, 1.1, z); gl_PointSize = min(psize * uScale / max(0.1, z), uScale * 0.04); gl_Position = projectionMatrix * mv; }',
      fragmentShader: 'varying vec4 vC; void main(){ vec2 d = gl_PointCoord - 0.5; float a = smoothstep(0.5, 0.15, length(d)); gl_FragColor = vec4(vC.rgb, vC.a * a); }' });
    this.points = new THREE.Points(g, this.mat); this.points.frustumCulled = false; this.points.renderOrder = 5; scene.add(this.points);
    for (let i = 0; i < max; i++) this.life[i] = -1;
    this.cursor = 0;
  }
  spawn(p, v, c, size, ttl, grav = 0, drag = 0, amb = 0) {
    let i = this.cursor; for (let k = 0; k < this.max; k++) { if (this.life[i] < 0) break; i = (i + 1) % this.max; }
    this.cursor = (i + 1) % this.max;
    this.pos.set(p, i * 3); this.vel.set(v, i * 3); this.col.set(c, i * 4); this.size[i] = size; this.life[i] = 0; this.ttl[i] = ttl; this.grav[i] = grav; this.drag[i] = drag; this.amb[i] = amb; this.col[i*4+3] = c[3];
    this.base[i] = c[3]; return i;
  }
  burst(p, n, o) { // o: {speed, spread:[x,y,z], color, size, ttl, grav, drag, dir:[x,y,z]}
    for (let k = 0; k < n; k++) {
      const th = Math.random() * 6.283, ph = Math.acos(2 * Math.random() - 1), sp = o.speed * (0.35 + Math.random() * 0.9), d = o.dir || [0, 0, 0];
      this.spawn([p.x + (Math.random() - .5) * (o.jit || 0), p.y + (Math.random() - .5) * (o.jit || 0), p.z + (Math.random() - .5) * (o.jit || 0)],
        [Math.sin(ph) * Math.cos(th) * sp + d[0], Math.abs(Math.cos(ph)) * sp * (o.up === undefined ? 1 : o.up) + d[1], Math.sin(ph) * Math.sin(th) * sp + d[2]],
        o.color, o.size * (0.6 + Math.random() * 0.8), o.ttl * (0.6 + Math.random() * 0.7), o.grav || 0, o.drag || 0);
    }
  }
  update(dt, wind = 0) {
    const P = this.pos, V = this.vel, C = this.col;
    for (let i = 0; i < this.max; i++) {
      if (this.life[i] < 0) continue;
      this.life[i] += dt; const k = this.life[i] / this.ttl[i];
      if (k >= 1) { this.life[i] = -1; C[i*4+3] = 0; P[i*3+1] = -99; continue; }
      V[i*3+1] -= this.grav[i] * dt; const dr = Math.exp(-this.drag[i] * dt); V[i*3] *= dr; V[i*3+1] *= dr; V[i*3+2] *= dr;
      P[i*3] += (V[i*3] + (this.amb[i] ? wind + Math.sin(this.life[i] * 2 + i) * 0.08 : 0)) * dt; P[i*3+1] += V[i*3+1] * dt; P[i*3+2] += V[i*3+2] * dt;
      C[i*4+3] = this.base[i] * (this.amb[i] ? Math.min(1, k * 6) * Math.min(1, (1 - k) * 6) : (1 - k * k));
    }
    this.points.geometry.attributes.position.needsUpdate = true; this.points.geometry.attributes.color.needsUpdate = true;
  }
  clear() { for (let i = 0; i < this.max; i++) { this.life[i] = -1; this.col[i*4+3] = 0; } }
}

export class Arcs {   // 검광: 휘두르는 칼끝 바로 뒤를 따라가는 가는 빛.
  // 동작을 미리 1/240초 간격으로 돌려 칼끝·칼날 70% 지점의 길을 인물(root) 좌표로 재 두고(battle.js arc()), 매 프레임 '지금 동작 시각'까지, 꼬리 tail초만 보여 준다.
  // 예전 검기는 닿는 순간 앞쪽 절반이 한꺼번에 나타나 흰 띠가 '찍힌' 것처럼 보였고, 칼이 이미 지나간 자리에 남았다.
  constructor(scene) {
    // 재질은 버리지 않고 다시 쓴다: 쓰던 재질을 모두 버리면 three.js가 셰이더 프로그램까지 지워, 다음 검광 때 다시 컴파일하며 휴대폰에서 한 박자 멈췄다
    this.scene = scene; this.items = []; this.pool = [];
    this.mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      uniforms: { uC: { value: new THREE.Color() }, uA: { value: 1 } },
      vertexShader: 'attribute vec2 uv2; varying vec2 vU; void main(){ vU = uv2; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      // 가로(vU.x): 0 꼬리 → 1 칼끝. 세로(vU.y): 0 칼날 안쪽 → 1 칼끝 바깥. 바깥 가장자리에 가는 심만 밝고 나머지는 인물 색으로 옅게
      fragmentShader: 'uniform vec3 uC; uniform float uA; varying vec2 vU; void main(){ float along = pow(clamp(vU.x, 0.0, 1.0), 1.6); float core = exp(-pow((vU.y - 0.86) / 0.07, 2.0)); float body = smoothstep(0.0, 0.8, vU.y) * (1.0 - smoothstep(0.95, 1.0, vU.y)); gl_FragColor = vec4(mix(uC, vec3(1.0), core * 0.45), along * (0.16 * body + 0.7 * core) * uA); }' });
  }
  // pts: 시간순 [{t: 동작 시각, o: 칼끝 바깥, i: 칼날 안쪽}] (인물 좌표), stop: 머리가 멈추는 동작 시각(막히면 닿는 순간)
  add(f, clip, pts, o = {}) {
    const n = pts.length + 2, g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 6), 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('uv2', new THREE.BufferAttribute(new Float32Array(n * 4), 2).setUsage(THREE.DynamicDrawUsage));
    const idx = []; for (let k = 0; k < n - 1; k++) { const a = k * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } g.setIndex(idx); g.setDrawRange(0, 0);
    const m = this.pool.pop() || this.mat.clone(); m.uniforms.uC.value.set(o.color === undefined ? 0xffffff : o.color); m.uniforms.uA.value = o.a || 0.9;
    const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = 5; this.scene.add(mesh);
    this.items.push({ f, clip, pts, mesh, stop: o.stop, tail: o.tail || 0.1, tau: pts[0].t, wo: new THREE.Vector3(), wi: new THREE.Vector3() });
  }
  update(dt) {
    for (let k = this.items.length - 1; k >= 0; k--) {
      const it = this.items[k], f = it.f, P = it.pts;
      // 지금 동작 시각. 다른 동작으로 바뀌었으면(밀려남 등) 시계만 흘려 꼬리가 줄어들며 사라지게
      it.tau = f.curName === it.clip && f.cur ? f.cur.time : it.tau + dt;
      const head = Math.min(it.tau, it.stop, P[P.length - 1].t);
      // 머리가 멈춘 뒤(막힘·맞음)에는 꼬리를 세 배 빠르게 거둔다: 칼은 이미 지나갔는데 빛이 허공에 남지 않게
      const start = Math.max(P[0].t, it.tau - it.tail, it.tau > head ? head - it.tail + (it.tau - head) * 3 : -1);
      if (start >= head - 1e-4) { if (it.tau > P[0].t + 0.01) { this.scene.remove(it.mesh); it.mesh.geometry.dispose(); this.pool.push(it.mesh.material); this.items.splice(k, 1); } else it.mesh.geometry.setDrawRange(0, 0); continue; }
      const at = t => { let j = 0; while (j < P.length - 2 && P[j + 1].t < t) j++; const a = P[j], b = P[j + 1], u = Math.max(0, Math.min(1, (t - a.t) / ((b.t - a.t) || 1))); return [a.o.clone().lerp(b.o, u), a.i.clone().lerp(b.i, u)]; };
      const list = [at(start)]; for (const p of P) if (p.t > start && p.t < head) list.push([p.o, p.i]); list.push(at(head));
      const M = f.root.matrixWorld, pos = it.mesh.geometry.attributes.position.array, uv = it.mesh.geometry.attributes.uv2.array, n = list.length;
      for (let j = 0; j < n; j++) {
        it.wo.copy(list[j][0]).applyMatrix4(M); it.wi.copy(list[j][1]).applyMatrix4(M);
        pos.set([it.wi.x, it.wi.y, it.wi.z, it.wo.x, it.wo.y, it.wo.z], j * 6); const u = j / (n - 1); uv.set([u, 0, u, 1], j * 4);
      }
      it.mesh.geometry.attributes.position.needsUpdate = true; it.mesh.geometry.attributes.uv2.needsUpdate = true; it.mesh.geometry.setDrawRange(0, (n - 1) * 6);
    }
  }
  clear() { for (const it of this.items) { this.scene.remove(it.mesh); it.mesh.geometry.dispose(); it.mesh.material.dispose(); } this.items.length = 0; this.pool.forEach(m => m.dispose()); this.pool.length = 0; }
  warm() { const m = this.pool.pop() || this.mat.clone(); this.pool.push(m); return [m]; }   // 미리 컴파일할 재질
}

function canvasTex(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }
const crescent = () => canvasTex(256, 256, (g, w, h) => {
  g.translate(w / 2, h / 2);
  for (let i = 0; i < 26; i++) { const r = 96 + i * 0.9, a = 0.05 + i * 0.012; g.strokeStyle = 'rgba(255,255,255,' + a + ')'; g.lineWidth = 26 - i; g.lineCap = 'round'; g.beginPath(); g.arc(-18 + i * 0.5, 0, r, -1.15, 1.15); g.stroke(); }
});
const splat = seed => canvasTex(256, 256, (g, w, h) => {
  let s = seed; const R = () => (s = (s * 9301 + 49297) % 233280) / 233280;
  g.fillStyle = '#0b0908'; g.translate(w / 2, h / 2);
  for (let i = 0; i < 26; i++) { const a = R() * 6.283, d = R() * R() * 86, r = 34 * (1 - d / 110) * (0.4 + R()); g.beginPath(); g.ellipse(Math.cos(a) * d, Math.sin(a) * d, r, r * (0.6 + R() * 0.5), a, 0, 6.283); g.fill(); }
  for (let i = 0; i < 40; i++) { const a = R() * 6.283, d = 60 + R() * 62; g.beginPath(); g.arc(Math.cos(a) * d, Math.sin(a) * d, 1 + R() * 5, 0, 6.283); g.fill(); }
  for (let i = 0; i < 9; i++) { const a = R() * 6.283; g.lineWidth = 2 + R() * 5; g.strokeStyle = '#0b0908'; g.beginPath(); g.moveTo(Math.cos(a) * 30, Math.sin(a) * 30); g.lineTo(Math.cos(a) * (80 + R() * 44), Math.sin(a) * (80 + R() * 44)); g.stroke(); }
});
const ringTex = () => canvasTex(256, 256, (g, w, h) => { const gr = g.createRadialGradient(w/2, h/2, 70, w/2, h/2, 126); gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(0.75, 'rgba(255,255,255,.95)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); });
const blobTex = () => canvasTex(128, 128, (g, w, h) => { const gr = g.createRadialGradient(w/2, h/2, 4, w/2, h/2, 62); gr.addColorStop(0, 'rgba(0,0,0,.62)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); });

export class Bursts {   // 카메라를 보는 납작한 그림들: 검기 초승달, 먹 얼룩, 바닥 충격파
  constructor(scene) {
    this.scene = scene; this.items = []; this.pool = {};
    this.tex = { crescent: crescent(), ring: ringTex(), blob: blobTex(), splat: [splat(7), splat(31), splat(113)] };
    this.plane = new THREE.PlaneGeometry(1, 1);
  }
  add(kind, p, o = {}) {
    const m = this.mat(kind, !!o.front); m.map = kind === 'splat' ? this.tex.splat[(Math.random() * 3) | 0] : this.tex[kind]; m.color.set(o.color === undefined ? 0xffffff : o.color); m.opacity = 1;
    const mesh = new THREE.Mesh(this.plane, m); mesh.position.copy(p); mesh.renderOrder = kind === 'splat' ? 3 : 6;
    if (kind === 'ring') mesh.rotation.x = -Math.PI / 2;
    this.scene.add(mesh);
    const fl = o.follow; this.items.push({ mesh, kind, follow: fl, fx0: fl ? fl.x + fl.kx : 0, px: p.x, t: 0, ttl: o.ttl || 0.3, s0: o.s0 || 0.3, s1: o.s1 || 1.2, roll: o.roll === undefined ? Math.random() * 6.283 : o.roll, a: o.a === undefined ? 1 : o.a, flat: kind === 'ring' });
  }
  mat(kind, front) {   // 종류(+앞에 그리기)마다 재질 묶음에서 꺼내고, 다 쓰면 돌려놓는다
    const key = kind + (front ? 'F' : ''), P = this.pool[key] || (this.pool[key] = []);
    const m = P.pop() || new THREE.MeshBasicMaterial({ map: kind === 'splat' ? this.tex.splat[0] : this.tex[kind], transparent: true, depthWrite: false, depthTest: kind !== 'splat' && !front,
      blending: kind === 'splat' ? THREE.NormalBlending : THREE.AdditiveBlending, side: THREE.DoubleSide });
    m.userData.key = key; return m;
  }
  give(m) { (this.pool[m.userData.key] || (this.pool[m.userData.key] = [])).push(m); }
  warm() { const out = []; for (const k of ['crescent', 'ring', 'splat']) for (const f of [false, true]) { const m = this.mat(k, f); this.give(m); out.push(m); } return out; }
  update(dt, cam) {
    for (let i = this.items.length - 1; i >= 0; i--) {
      const it = this.items[i]; it.t += dt; const k = it.t / it.ttl;
      if (k >= 1) { this.scene.remove(it.mesh); this.give(it.mesh.material); this.items.splice(i, 1); continue; }
      const e = 1 - Math.pow(1 - k, 3), s = it.s0 + (it.s1 - it.s0) * e; it.mesh.scale.setScalar(s);
      it.mesh.material.opacity = it.a * (it.kind === 'splat' ? Math.min(1, (1 - k) * 2.2) : 1 - k * k);
      if (it.follow) it.mesh.position.x = it.px + (it.follow.x + it.follow.kx - it.fx0);   // 맞고 밀려나는 사람을 따라간다(허공에 남지 않게)
      if (!it.flat) { it.mesh.quaternion.copy(cam.quaternion); it.mesh.rotateZ(it.roll); }
    }
  }
  clear() { for (const it of this.items) { this.scene.remove(it.mesh); it.mesh.material.dispose(); } this.items.length = 0; for (const k in this.pool) this.pool[k].forEach(m => m.dispose()); this.pool = {}; }
}
