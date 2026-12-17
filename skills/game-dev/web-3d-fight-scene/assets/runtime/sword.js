// 칼 모델: 상자 세 개로 만들던 칼을 실제 모양으로 바꾼다(사용자 요청 "칼을 좀 더 퀄리티 있게").
//  - jian(검): 양날, 마름모 단면(가운데 등줄), 끝으로 갈수록 좁아지다 뾰족한 끝. 곡선 코등이, 끈을 감은 손잡이, 둥근 칼자루 끝, 수술.
//  - dao(도): 외날, 살짝 휜 넓은 칼날(끝 쪽이 더 넓다), 두꺼운 칼등, 원반 코등이. 남궁혁의 넓은 도.
// 좌표: 칼날은 -z 쪽으로 뻗고(코등이 z = -0.05), 날은 ±y(도는 +y가 날), 두께는 x. 예전 상자 칼과 같은 자리라 쥠새·칼끝 계산이 그대로다.
import * as THREE from 'three';

const C = v => new THREE.Color(v);
const mix = (a, b, k) => C(a).lerp(C(b), k);

// 먹선 윤곽: 매끈한 법선 쪽으로 조금 부풀린 뒷면(인물과 같은 방식)
function outline(geo, px = 0.0016, color = 0x120e0b) {
  const m = new THREE.MeshBasicMaterial({ color, side: THREE.BackSide });
  m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n transformed += normalize(normal) * ' + px.toFixed(4) + ';'); };
  return new THREE.Mesh(geo, m);
}

// 칼날 단면들: 단면 다각형을 길이 방향 여러 마디로 잇는다. 각 마디의 꼭짓점 [x, y, z]와 색 값(0 등줄 어두움 → 1 날 밝음).
// z 는 +L/2(코등이 쪽)에서 -L/2(칼끝 쪽)로. 마지막 마디는 칼끝 점으로 모인다.
function bladeRings(kind, L, w, t, N = 22) {
  const R = [], Cc = [];
  for (let i = 0; i <= N; i++) {
    const s = i / N, z = L / 2 - s * L;   // s 0 = 코등이 쪽, 1 = 칼끝
    if (kind === 'dao') {
      const sT = 0.82, wid = w * (1 + 0.28 * Math.min(1, s / sT)), th = t * (1 - 0.45 * s), bend = -0.05 * L * s * s;   // 끝이 넓어지고 칼등 쪽으로 휜다
      const k = s < sT ? 0 : Math.pow((s - sT) / (1 - sT), 1.35);   // 끝: 날이 칼등 쪽으로 둥글게 올라가 만난다
      const back = -wid * 0.5 + bend, edge = wid * 0.5 + bend - k * wid * 0.96, mid = back + (edge - back) * 0.62;
      const tt = th * (1 - k * 0.85);
      R.push([[0, edge, z], [tt * 0.5, mid, z], [tt * 0.5, back, z], [-tt * 0.5, back, z], [-tt * 0.5, mid, z]]);
      Cc.push([1, 0.35, 0.1, 0.1, 0.35]);
    } else {
      const sT = 0.9, k = s < sT ? 0 : (s - sT) / (1 - sT), wid = w * (1 - 0.2 * Math.min(s, sT)) * (1 - k), th = t * (1 - 0.35 * s) * (1 - k * 0.9);
      R.push([[0, wid * 0.5, z], [th * 0.5, 0, z], [0, -wid * 0.5, z], [-th * 0.5, 0, z]]);
      Cc.push([1, 0, 1, 0]);
    }
  }
  return { R, Cc, N };
}
// 단면들을 이어 기둥으로. start/end: 양 끝을 닫을 점([x,y,z]) 또는 null
function tube(R, Cc, start, end, endCol = 1) {
  const pos = [], col = [], idx = [], P = R[0].length, n = R.length;
  R.forEach((r, i) => r.forEach((p, j) => { pos.push(...p); col.push(Cc[i][j]); }));
  for (let i = 0; i < n - 1; i++) for (let j = 0; j < P; j++) {
    const a = i * P + j, b = i * P + (j + 1) % P, c = a + P, d = b + P; idx.push(a, b, c, b, d, c);   // 바깥을 보는 면
  }
  if (end) { const e = pos.length / 3; pos.push(...end); col.push(endCol); for (let j = 0; j < P; j++) idx.push((n - 1) * P + j, (n - 1) * P + (j + 1) % P, e); }
  if (start) { const e = pos.length / 3; pos.push(...start); col.push(endCol); for (let j = 0; j < P; j++) idx.push((j + 1) % P, j, e); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('edge', new THREE.Float32BufferAttribute(col, 1)); g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}
const mean = r => { let x = 0, y = 0, z = 0; r.forEach(p => { x += p[0]; y += p[1]; z += p[2]; }); return [x / r.length, y / r.length, z / r.length]; };
function bladeGeometry(kind, L, w, t) {
  const { R, Cc, N } = bladeRings(kind, L, w, t), m = mean(R[N]);
  return tube(R, Cc, null, [m[0], m[1], -L / 2 - 0.004]);
}
// 부러진 칼: frac(코등이 쪽에서 남는 비율)에서 톱니처럼 끊는다. 남는 쪽(코등이 쪽)과 떨어져 나간 칼끝 조각을 함께 만든다.
// 남는 쪽은 길이 frac·L 로 다시 가운데를 맞추고, 조각은 원래 칼 좌표에서의 가운데 z 를 함께 돌려준다(던질 자리)
export function brokenBlade(kind, L, w, t, frac) {
  const { R, Cc, N } = bladeRings(kind, L, w, t), k = Math.max(2, Math.min(N - 3, Math.round(frac * N)));
  const jag = [0.011, -0.004, 0.007, -0.009, 0.004];   // 꺾인 자리의 톱니: 꼭짓점마다 다르게 들쭉날쭉
  const cut = R[k].map((p, j) => [p[0], p[1], p[2] - jag[j % jag.length]]), cut2 = R[k].map((p, j) => [p[0], p[1], p[2] - jag[j % jag.length] + 0.0015]);
  const keepR = R.slice(0, k).concat([cut]), keepC = Cc.slice(0, k + 1);
  const keep = tube(keepR, keepC, null, mean(cut).map((v, i) => i === 2 ? v + 0.003 : v), 0.5);
  const Lk = L / 2 - R[k][0][2]; keep.translate(0, 0, (Lk / 2) - L / 2);   // 뿌리를 +Lk/2 에
  const fragR = [cut2].concat(R.slice(k + 1)), fragC = Cc.slice(k), m = mean(R[N]);
  const frag = tube(fragR, fragC, mean(cut2).map((v, i) => i === 2 ? v - 0.003 : v), [m[0], m[1], -L / 2 - 0.004], 0.5);
  const fz = (R[k][0][2] + (-L / 2)) / 2; frag.translate(0, 0, -fz);
  return { keep, Lk, frag, fragZ: fz };
}
// 코등이(검): 칼날 폭 방향으로 뻗은 날개가 칼날 쪽으로 휘는 모양. 2D 모양을 두께만큼 밀어 만든다.
function jianGuard(gw, depth) {
  const s = new THREE.Shape();
  s.moveTo(-gw, -0.010); s.quadraticCurveTo(-gw * 0.55, 0.004, 0, 0.012); s.quadraticCurveTo(gw * 0.55, 0.004, gw, -0.010);
  s.quadraticCurveTo(gw * 0.98, -0.019, gw * 0.82, -0.014); s.quadraticCurveTo(gw * 0.4, -0.004, 0, -0.012);
  s.quadraticCurveTo(-gw * 0.4, -0.004, -gw * 0.82, -0.014); s.quadraticCurveTo(-gw * 0.98, -0.019, -gw, -0.010);
  const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: true, bevelThickness: 0.002, bevelSize: 0.0015, bevelSegments: 2, curveSegments: 10 });
  // 모양의 (x, y, 밀기) → 칼의 (y, z, x)
  g.applyMatrix4(new THREE.Matrix4().set(0, 0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1)); g.translate(-depth / 2, 0, 0);
  return g;
}

// 끈을 비스듬히 감은 손잡이 무늬
function wrapTexture(base, cord) {
  const c = document.createElement('canvas'); c.width = 64; c.height = 128; const g = c.getContext('2d');
  g.fillStyle = '#' + C(base).getHexString(); g.fillRect(0, 0, 64, 128);
  g.strokeStyle = '#' + C(cord).getHexString(); g.lineWidth = 9;
  for (let y = -128; y < 256; y += 22) { g.beginPath(); g.moveTo(0, y); g.lineTo(64, y + 40); g.stroke(); g.beginPath(); g.moveTo(64, y); g.lineTo(0, y + 40); g.stroke(); }
  g.fillStyle = 'rgba(0,0,0,.35)'; for (let y = 0; y < 128; y += 22) g.fillRect(0, y + 9, 64, 2);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(2, 2.2); return t;
}

// c: { kind:'jian'|'dao', len, w, blade, guard, grip, tassel, ink }
export function makeSword(c = {}) {
  if (c.kind === 'branch') return plumBranch(c);
  const kind = c.kind || 'jian', len = c.len || 0.46, w = c.w || (kind === 'dao' ? 0.036 : 0.026), L = len + 0.045;
  const sw = new THREE.Group();
  const steel = c.blade || 0xdfe6ee, guardC = c.guard || 0x8a6a2e, gripC = c.grip || 0x3a1512;
  // 칼날: 등줄은 어둡고 날은 밝게(꼭짓점 색을 셰이더에서 섞는다). 면마다 빛을 받아 휘두를 때 번쩍인다
  const bg = bladeGeometry(kind, L, w, kind === 'dao' ? 0.0085 : 0.0065);
  const dark = mix(steel, 0x2a3038, c.ink ? 0.2 : 0.55), light = mix(steel, 0xffffff, c.ink ? 0.25 : 0.6);
  const bm = new THREE.MeshPhongMaterial({ color: 0xffffff, flatShading: true, shininess: 95, specular: c.ink ? 0x8070a0 : 0xe8f0ff, emissive: mix(steel, 0x000000, 0.82) });
  bm.onBeforeCompile = s => {
    s.uniforms.uDark = { value: dark }; s.uniforms.uLight = { value: light };
    s.vertexShader = 'attribute float edge; varying float vEdge;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vEdge = edge;');
    s.fragmentShader = 'uniform vec3 uDark; uniform vec3 uLight; varying float vEdge;\n' + s.fragmentShader.replace('vec4 diffuseColor = vec4( diffuse, opacity );', 'vec4 diffuseColor = vec4( mix(uDark, uLight, smoothstep(0.15, 0.95, vEdge)), opacity );');
  };
  const blade = new THREE.Mesh(bg, bm); blade.position.z = -(0.052 + L / 2);   // 칼날 뿌리 = 코등이 바로 앞(-0.052), 칼끝 = 예전 상자 칼의 칼끝 자리
  const bo = outline(bg, 0.0014); bo.position.copy(blade.position);
  sw.add(blade, bo);
  // 코등이
  let guard;
  if (kind === 'dao') {
    const gg = new THREE.CylinderGeometry(0.03, 0.03, 0.008, 28); gg.rotateX(Math.PI / 2); gg.scale(0.78, 1, 1);
    guard = new THREE.Mesh(gg, new THREE.MeshPhongMaterial({ color: guardC, shininess: 60, specular: 0x886655 }));
    const rim = new THREE.Mesh(new THREE.TorusGeometry(0.03, 0.0025, 6, 28), new THREE.MeshPhongMaterial({ color: mix(guardC, 0xd8b060, 0.6), shininess: 80 })); rim.scale.set(0.78, 1, 1);
    guard.add(rim); sw.add(outline(gg, 0.0012).translateZ(-0.05));
  } else {
    const gg = jianGuard(Math.max(0.034, w * 1.6), 0.016);
    guard = new THREE.Mesh(gg, new THREE.MeshPhongMaterial({ color: guardC, shininess: 70, specular: 0xffe0a0 }));
    sw.add(outline(gg, 0.0012).translateZ(-0.05));
  }
  guard.position.z = -0.05; sw.add(guard);
  // 손잡이: 타원 기둥에 끈 무늬, 양 끝에 쇠 테
  const gl = 0.105, hg = new THREE.CylinderGeometry(0.0098, 0.0108, gl, 14, 1); hg.rotateX(Math.PI / 2); hg.scale(0.82, 1, 1);
  const hilt = new THREE.Mesh(hg, new THREE.MeshPhongMaterial({ map: wrapTexture(gripC, mix(gripC, 0x000000, 0.45)), shininess: 12 }));
  sw.add(hilt);
  const fm = new THREE.MeshPhongMaterial({ color: mix(guardC, 0xd8b060, 0.4), shininess: 80, specular: 0xffe8b0 });
  for (const z of [-0.043, 0.048]) { const r = new THREE.Mesh(new THREE.CylinderGeometry(0.0118, 0.0118, 0.008, 14), fm); r.rotation.x = Math.PI / 2; r.scale.set(0.82, 1, 1); r.position.z = z; sw.add(r); }
  // 칼자루 끝: 둥근 머리(도는 고리)
  let pommel;
  if (kind === 'dao') { pommel = new THREE.Mesh(new THREE.TorusGeometry(0.014, 0.0035, 8, 20), fm); pommel.rotation.y = Math.PI / 2; pommel.position.z = 0.068; }
  else {
    const prof = [[0, 0], [0.011, 0.001], [0.0135, 0.007], [0.012, 0.013], [0.006, 0.018], [0, 0.019]].map(p => new THREE.Vector2(p[0], p[1]));
    const pg = new THREE.LatheGeometry(prof, 16); pg.rotateX(Math.PI / 2); pg.scale(0.85, 1, 1);
    pommel = new THREE.Mesh(pg, fm); pommel.position.z = 0.052;
  }
  sw.add(pommel);
  // 수술이 매달리는 자리(칼자루 끝)
  const anchor = new THREE.Object3D(); anchor.position.z = kind === 'dao' ? 0.082 : 0.072; sw.add(anchor);
  const th = kind === 'dao' ? 0.0085 : 0.0065;
  // 칼을 frac 에서 부러뜨린다: 남는 칼날로 바꾸고, 떨어져 나간 칼끝 조각(모양·원래 칼날 좌표의 가운데 z)을 돌려준다
  const snap = frac => {
    const b = brokenBlade(kind, L, w, th, frac);
    blade.geometry.dispose(); blade.geometry = b.keep; bo.geometry = b.keep;
    const z0 = blade.position.z; blade.position.z = bo.position.z = -(0.052 + b.Lk / 2);
    return { frag: b.frag, fragZ: b.fragZ, oldZ: z0, Lk: b.Lk, mat: bm };
  };
  return { group: sw, blade, len, L, anchor, snap, tassel: c.tassel === undefined ? (kind === 'jian' ? 0xa8261c : null) : c.tassel };
}

// 매화 가지(낙매무성 수련): 부러진 검 대신 든 가지. 굽은 줄기, 잔가지 둘, 매화 몇 송이와 봉오리.
// 칼끝 계산이 칼과 같게 되도록 보이지 않는 blade 를 칼날 자리에 둔다
function plumBranch(c) {
  const len = c.len || 0.5, L = len + 0.045, sw = new THREE.Group();
  const bark = new THREE.MeshPhongMaterial({ color: c.bark || 0x3b2a22, shininess: 6, flatShading: true });
  const pts = []; for (let i = 0; i <= 8; i++) { const s = i / 8; pts.push(new THREE.Vector3(Math.sin(s * 5.1) * 0.012 * s, Math.sin(s * 3.3 + 1) * 0.016 * s, 0.07 - s * (L + 0.12))); }
  const curve = new THREE.CatmullRomCurve3(pts);
  const branch = (cv, r0, r1, seg = 28) => {   // 굵기가 줄어드는 줄기
    const g = new THREE.TubeGeometry(cv, seg, 1, 6, false), P = g.attributes.position, tmp = new THREE.Vector3();
    for (let i = 0; i < P.count; i++) { const u = Math.floor(i / 7) / seg, c0 = cv.getPointAt(Math.min(1, u)); tmp.fromBufferAttribute(P, i).sub(c0).multiplyScalar(r0 + (r1 - r0) * u).add(c0); P.setXYZ(i, tmp.x, tmp.y, tmp.z); }
    g.computeVertexNormals(); return g;
  };
  const main = branch(curve, 0.013, 0.0035); sw.add(new THREE.Mesh(main, bark), outline(main, 0.0012));
  const flower = new THREE.MeshPhongMaterial({ color: c.petal || 0xf7c9d4, shininess: 4, side: THREE.DoubleSide, emissive: 0x3a1620 });
  const white = new THREE.MeshPhongMaterial({ color: 0xfff3f5, shininess: 4, side: THREE.DoubleSide, emissive: 0x2a1a1c });
  const stamen = new THREE.MeshBasicMaterial({ color: 0xf2c94c });
  const petalG = new THREE.CircleGeometry(0.0125, 12); petalG.scale(1, 0.85, 1); petalG.translate(0, 0.0125, 0);
  const bloom = (at, size, mat, face) => {   // 꽃 한 송이: 꽃잎 다섯 장 + 노란 꽃술
    const f = new THREE.Group(); for (let k = 0; k < 5; k++) { const m = new THREE.Mesh(petalG, mat); m.rotation.z = k * Math.PI * 0.4; f.add(m); }
    const d = new THREE.Mesh(new THREE.SphereGeometry(0.0045, 6, 4), stamen); d.position.z = 0.002; f.add(d);
    f.position.copy(at); f.scale.setScalar(size); f.lookAt(at.clone().add(face)); sw.add(f);
  };
  const bud = (at, mat) => { const m = new THREE.Mesh(new THREE.SphereGeometry(0.0075, 8, 6), mat); m.scale.set(1, 1, 1.3); m.position.copy(at); sw.add(m); };
  // 잔가지 둘
  for (const [u, dx, dy, l] of [[0.42, 1, 0.6, 0.11], [0.68, -0.8, 0.9, 0.09]]) {
    const o = curve.getPointAt(u), tw = new THREE.CatmullRomCurve3([o, o.clone().add(new THREE.Vector3(dx * l * 0.4, dy * l * 0.5, -l * 0.5)), o.clone().add(new THREE.Vector3(dx * l * 0.7, dy * l, -l))]);
    const tg = branch(tw, 0.005, 0.0016, 10); sw.add(new THREE.Mesh(tg, bark)); bloom(tw.getPointAt(1), 1.05, flower, new THREE.Vector3(dx, dy, 0.2)); bud(tw.getPointAt(0.55), flower);
  }
  for (const [u, sz, side, m] of [[0.24, 1.0, [0.9, -0.3], white], [0.38, 0.85, [-0.6, -0.7], flower], [0.55, 1.05, [-0.7, 0.6], flower], [0.66, 0.8, [0.8, -0.5], white], [0.8, 0.95, [0.6, 0.8], white], [0.93, 0.8, [-0.4, 0.9], flower]]) {
    const o = curve.getPointAt(u); bloom(o.clone().add(new THREE.Vector3(side[0] * 0.011, side[1] * 0.011, 0)), sz, m, new THREE.Vector3(side[0], side[1], 0.3));
  }
  bud(curve.getPointAt(0.18).add(new THREE.Vector3(0.006, 0.004, 0)), flower); bud(curve.getPointAt(0.99), flower);
  const blade = new THREE.Object3D(); blade.position.z = -(0.052 + L / 2); sw.add(blade);
  const anchor = new THREE.Object3D(); anchor.position.z = 0.072; sw.add(anchor);
  return { group: sw, blade, len, L, anchor, tassel: null, snap: null };
}

// 수술: 칼자루 끝에 매달려 칼을 따라 흔들리는 짧은 끈 + 술. 세계 좌표에서 늘어짐을 계산하고 인물(root) 좌표로 옮겨 그린다.
export class Tassel {
  constructor(root, anchor, color, scale = 1) {
    this.root = root; this.anchor = anchor; this.n = 4; this.seg = 0.026 * scale; this.p = []; this.q = []; this.init = false;
    this.g = new THREE.Group(); root.add(this.g);
    const cord = new THREE.MeshPhongMaterial({ color: mix(color, 0x000000, 0.25), shininess: 20 });
    this.links = []; const cg = new THREE.CylinderGeometry(0.0022, 0.0022, 1, 5);
    for (let i = 0; i < this.n; i++) { const m = new THREE.Mesh(cg, cord); this.g.add(m); this.links.push(m); }
    const knot = new THREE.Mesh(new THREE.SphereGeometry(0.0055, 8, 6), new THREE.MeshPhongMaterial({ color: 0xd8b060, shininess: 70 }));
    const tg = new THREE.ConeGeometry(0.011, 0.05, 10, 1, true); tg.translate(0, -0.025, 0);
    const fr = new THREE.Mesh(tg, new THREE.MeshPhongMaterial({ color, side: THREE.DoubleSide, shininess: 10 }));
    this.end = new THREE.Group(); this.end.add(knot, fr); this.g.add(this.end);
    this.tmp = new THREE.Vector3(); this.up = new THREE.Vector3(0, 1, 0); this.inv = new THREE.Matrix4();
  }
  update(dt, visible) {
    this.g.visible = visible; if (!visible) { this.init = false; return; }
    const a = this.anchor.getWorldPosition(this.tmp).clone();
    if (!this.init) { for (let i = 0; i <= this.n; i++) { this.p[i] = a.clone().add(new THREE.Vector3(0, -this.seg * i, 0)); this.q[i] = this.p[i].clone(); } this.init = true; }
    this.p[0].copy(a); this.q[0].copy(a);
    if (dt > 0) {
      const h = Math.min(dt, 1 / 30);
      for (let i = 1; i <= this.n; i++) { const p = this.p[i], v = p.clone().sub(this.q[i]).multiplyScalar(0.9); this.q[i].copy(p); p.add(v); p.y -= 9.8 * h * h; }   // 베를레: 지난 움직임 90% + 중력
    }
    for (let k = 0; k < 3; k++) for (let i = 1; i <= this.n; i++) {   // 마디 길이 지키기
      const A = this.p[i - 1], B = this.p[i], d = B.clone().sub(A), l = d.length() || 1e-6; B.copy(A).addScaledVector(d, this.seg / l);
    }
    // 인물 좌표로 옮겨 마디를 놓는다
    this.root.updateMatrixWorld(); this.inv.copy(this.root.matrixWorld).invert();
    const L = this.p.map(v => v.clone().applyMatrix4(this.inv));
    for (let i = 0; i < this.n; i++) {
      const A = L[i], B = L[i + 1], m = this.links[i], d = B.clone().sub(A), l = d.length();
      m.position.copy(A).add(B).multiplyScalar(0.5); m.scale.set(1, l, 1); m.quaternion.setFromUnitVectors(this.up, d.normalize());
    }
    const e = L[this.n], dir = e.clone().sub(L[this.n - 1]).normalize();
    this.end.position.copy(e); this.end.quaternion.setFromUnitVectors(this.up.clone().negate(), dir);
  }
}
