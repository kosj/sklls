// 전투 효과: 입자(불티·먹물·눈·꽃잎), 검기 궤적, 검기 초승달, 먹 얼룩, 바닥 충격파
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

export class Trail {   // 칼끝이 지나간 자리를 띠로 남긴다
  constructor(scene, color, n = 12) {
    this.n = n; this.hist = []; this.on = 0;
    const g = new THREE.BufferGeometry(); this.pos = new Float32Array(n * 2 * 3); this.al = new Float32Array(n * 2);
    g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3)); g.setAttribute('al', new THREE.BufferAttribute(this.al, 1));
    const ed = new Float32Array(n * 2); for (let i = 0; i < n; i++) ed[i*2+1] = 1; g.setAttribute('edge', new THREE.BufferAttribute(ed, 1));
    const idx = []; for (let i = 0; i < n - 1; i++) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } g.setIndex(idx);
    this.mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uC: { value: new THREE.Color(color) }, uA: { value: 1 } },
      vertexShader: 'attribute float al; attribute float edge; varying float vA; varying float vE; void main(){ vA = al; vE = edge; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform vec3 uC; uniform float uA; varying float vA; varying float vE; void main(){ float e = smoothstep(0.0, 0.55, vE); gl_FragColor = vec4(mix(uC, vec3(1.0), e * e * 0.8), vA * uA * 0.6 * (0.1 + 0.9 * e * e)); }' });
    this.mesh = new THREE.Mesh(g, this.mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = 4; scene.add(this.mesh);
  }
  update(base, tip, dt) {
    this.on = Math.max(0, this.on - dt * 2.2);
    // 칼끝 쪽 18%만 가는 꼬리로 남긴다. 넓게 채우면 빠르게 휘두른 부채꼴 전체가 색 판처럼 보였다(맹주의 붉은 도에서 분홍 판, 백리현의 금빛 판).
    // 휘두른 길은 검기(Slashes)가 따로 그린다
    const k = 0.82, ix = base.x + (tip.x - base.x) * k, iy = base.y + (tip.y - base.y) * k, iz = base.z + (tip.z - base.z) * k;
    if (dt > 0 || !this.hist.length) { this.hist.unshift([ix, iy, iz, tip.x, tip.y, tip.z]); if (this.hist.length > this.n) this.hist.pop(); }   // 히트스톱(dt 0) 동안 같은 점을 쌓으면 띠가 줄어든다
    for (let i = 0; i < this.n; i++) {
      const h = this.hist[Math.min(i, this.hist.length - 1)]; this.pos.set(h, i * 6);
      const a = (1 - i / (this.n - 1)); this.al[i*2] = this.al[i*2+1] = a * a;
    }
    this.mat.uniforms.uA.value = Math.min(1, this.on);
    this.mesh.visible = this.on > 0.01;
    this.mesh.geometry.attributes.position.needsUpdate = true; this.mesh.geometry.attributes.al.needsUpdate = true;
  }
  reset() { this.hist.length = 0; this.on = 0; }
}

export class Slashes {   // 검기: 모션에서 잰 칼끝의 실제 길을 따라 그리는 빛 띠. 휘두른 방향으로 그려지며 펼쳐졌다가 바깥으로 번지며 사라진다
  constructor(scene) {
    this.scene = scene; this.items = [];
    this.mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      uniforms: { uC: { value: new THREE.Color() }, uHead: { value: 0 }, uA: { value: 1 } },
      vertexShader: 'attribute vec2 uv2; varying vec2 vU; void main(){ vU = uv2; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform vec3 uC; uniform float uHead; uniform float uA; varying vec2 vU; void main(){ if (vU.x > uHead) discard; float along = smoothstep(uHead - 0.75, uHead, vU.x); float core = exp(-pow((vU.y - 0.72) / 0.2, 2.0)); float a = along * (0.18 + 0.82 * core) * smoothstep(0.0, 0.15, vU.y) * smoothstep(1.0, 0.85, vU.y); gl_FragColor = vec4(mix(uC, vec3(1.0), core * 0.75), a * uA); }' });
  }
  // pts: 시간 순서대로 [{tip, hand}] (세계 좌표)
  add(pts, o = {}) {
    const n = pts.length; if (n < 3) return;
    const pos = new Float32Array(n * 6), uv = new Float32Array(n * 4), dir = new Float32Array(n * 6), idx = [], d = new THREE.Vector3();
    for (let i = 0; i < n; i++) {
      const { tip, hand } = pts[i]; d.subVectors(tip, hand); const L = d.length(); d.normalize();
      const inner = tip.clone().addScaledVector(d, -L * (o.inner || 0.4)), outer = tip.clone().addScaledVector(d, L * (o.over || 0.12));   // 칼끝 쪽 띠만(넓으면 휘두른 부채꼴 전체가 판처럼 보였다)
      pos.set([inner.x, inner.y, inner.z, outer.x, outer.y, outer.z], i * 6); dir.set([d.x, d.y, d.z, d.x, d.y, d.z], i * 6);
      uv.set([i / (n - 1), 0, i / (n - 1), 1], i * 4);
      if (i < n - 1) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv2', new THREE.BufferAttribute(uv, 2)); g.setIndex(idx);
    const m = this.mat.clone(); m.uniforms.uC.value = new THREE.Color(o.color === undefined ? 0xffffff : o.color);
    const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = 5; this.scene.add(mesh);
    this.items.push({ mesh, t: 0, ttl: o.ttl || (o.big ? 0.42 : 0.3), draw: o.draw || 0.06, grow: o.big ? 0.16 : 0.09, a: o.a || (o.big ? 1 : 0.85), base: pos.slice(), dir });
  }
  update(dt) {
    for (let i = this.items.length - 1; i >= 0; i--) {
      const it = this.items[i]; it.t += dt; const k = it.t / it.ttl;
      if (k >= 1) { this.scene.remove(it.mesh); it.mesh.geometry.dispose(); it.mesh.material.dispose(); this.items.splice(i, 1); continue; }
      const u = it.mesh.material.uniforms; u.uHead.value = Math.min(1, 0.5 + 0.5 * it.t / it.draw);   // 닿는 순간까지의 길(앞쪽 약 60%)은 바로, 그 뒤는 휘두르는 방향으로 이어 그린다
      u.uA.value = it.a * (1 - Math.pow(Math.max(0, (k - 0.25) / 0.75), 1.5));   // 서서히 사라진다(이 줄이 주석 뒤에 붙어 있어 검기가 끝까지 밝게 남았다가 뚝 끊겼다)
      const P = it.mesh.geometry.attributes.position.array, s = it.grow * (1 - Math.pow(1 - k, 2));
      for (let j = 0; j < P.length; j++) P[j] = it.base[j] + it.dir[j] * s;
      it.mesh.geometry.attributes.position.needsUpdate = true;
    }
  }
  clear() { for (const it of this.items) { this.scene.remove(it.mesh); it.mesh.geometry.dispose(); it.mesh.material.dispose(); } this.items.length = 0; }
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
    this.scene = scene; this.items = [];
    this.tex = { crescent: crescent(), ring: ringTex(), blob: blobTex(), splat: [splat(7), splat(31), splat(113)] };
    this.plane = new THREE.PlaneGeometry(1, 1);
  }
  add(kind, p, o = {}) {
    const m = new THREE.MeshBasicMaterial({ map: kind === 'splat' ? this.tex.splat[(Math.random() * 3) | 0] : this.tex[kind], transparent: true, depthWrite: false, depthTest: kind !== 'splat' && !o.front,
      blending: kind === 'splat' ? THREE.NormalBlending : THREE.AdditiveBlending, color: o.color === undefined ? 0xffffff : o.color, side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(this.plane, m); mesh.position.copy(p); mesh.renderOrder = kind === 'splat' ? 3 : 6;
    if (kind === 'ring') mesh.rotation.x = -Math.PI / 2;
    this.scene.add(mesh);
    const fl = o.follow; this.items.push({ mesh, kind, follow: fl, fx0: fl ? fl.x + fl.kx : 0, px: p.x, t: 0, ttl: o.ttl || 0.3, s0: o.s0 || 0.3, s1: o.s1 || 1.2, roll: o.roll === undefined ? Math.random() * 6.283 : o.roll, a: o.a === undefined ? 1 : o.a, flat: kind === 'ring' });
  }
  update(dt, cam) {
    for (let i = this.items.length - 1; i >= 0; i--) {
      const it = this.items[i]; it.t += dt; const k = it.t / it.ttl;
      if (k >= 1) { this.scene.remove(it.mesh); it.mesh.material.dispose(); this.items.splice(i, 1); continue; }
      const e = 1 - Math.pow(1 - k, 3), s = it.s0 + (it.s1 - it.s0) * e; it.mesh.scale.setScalar(s);
      it.mesh.material.opacity = it.a * (it.kind === 'splat' ? Math.min(1, (1 - k) * 2.2) : 1 - k * k);
      if (it.follow) it.mesh.position.x = it.px + (it.follow.x + it.follow.kx - it.fx0);   // 맞고 밀려나는 사람을 따라간다(허공에 남지 않게)
      if (!it.flat) { it.mesh.quaternion.copy(cam.quaternion); it.mesh.rotateZ(it.roll); }
    }
  }
  clear() { for (const it of this.items) { this.scene.remove(it.mesh); it.mesh.material.dispose(); } this.items.length = 0; }
}
