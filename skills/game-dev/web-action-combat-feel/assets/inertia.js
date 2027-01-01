// Inertial transitions: a new motion starts at once at full weight, and what is left of the old pose and its speed fades out on one smooth curve shared by all bones.
import * as THREE from 'three';
const A = new THREE.Quaternion(), B = new THREE.Quaternion(), V = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0), [P0, P1, P2, P3, P4, P5, P6] = Array.from({ length: 7 }, () => new THREE.Vector3()), [Q1, Q2, Q3] = Array.from({ length: 3 }, () => new THREE.Quaternion());
const log = (q, o) => { const s = q.w < 0 ? -1 : 1, l = Math.hypot(q.x, q.y, q.z); if (l < 1e-7) return o.set(0, 0, 0); return o.set(q.x, q.y, q.z).multiplyScalar(s * 2 * Math.atan2(l, q.w * s) / l); }, exp = (v, q) => { const a = v.length(); if (a < 1e-7) return q.identity(); return q.setFromAxisAngle(V.copy(v).divideScalar(a), a); };
export class Inertia {
  constructor(bones) { this.b = bones.map(o => ({ o, q0: o.quaternion.clone(), q1: o.quaternion.clone(), p0: o.position.clone(), p1: o.position.clone(), c: o.quaternion.clone(), cp: o.position.clone(), v: new THREE.Vector3(), leg: /leg|foot|toe/i.test(o.name), w: new THREE.Vector3(), r: new THREE.Vector3(), t: new THREE.Vector3() })); this.t = 1; this.T = 0; this.k = 0; this.dt = 1 / 60; this.want = 0;
    const at = n => this.b.find(x => x.o.name === n), leg = s => ({ c: [at('Hips'), at(s + 'UpLeg'), at(s + 'Leg'), at(s + 'Foot')], p: new THREE.Vector3(), q: new THREE.Quaternion(), lp: new THREE.Vector3(), lq: new THREE.Quaternion(), dp: new THREE.Vector3(), dr: new THREE.Vector3() }); this.legs = [leg('Left'), leg('Right')].filter(l => l.c.every(Boolean)); this.J = [0, 1, 2, 3].map(() => ({ p: new THREE.Vector3(), q: new THREE.Quaternion() })); }
  /** hip, thigh, knee and ankle in the space the hips live in */
  fk(l) { const J = this.J; l.c.forEach((x, i) => { if (!i) { J[0].p.copy(x.o.position); J[0].q.copy(x.o.quaternion); } else { J[i].p.copy(x.o.position).applyQuaternion(J[i - 1].q).add(J[i - 1].p); J[i].q.copy(J[i - 1].q).multiply(x.o.quaternion); } }); return J; }
  /** Blending joint angles while the hips turn would swing the feet about. So the ankles are blended as places on the floor, and the legs are bent to reach them. */
  plant(l, g, s) {
    const J = this.fk(l), T = P0.copy(l.p).addScaledVector(l.dp, g), d = Math.hypot(l.dp.x, l.dp.y, l.dp.z); if (d > .03) T.addScaledVector(UP, Math.min(.07, .22 * d) * Math.sin(Math.PI * Math.min(1, s)));
    const a = J[1].p, k = J[2].p, f = J[3].p, L1 = a.distanceTo(k), L2 = k.distanceTo(f), to = P1.copy(T).sub(a), D = Math.min(to.length(), (L1 + L2) * .999); to.normalize(); const pole = P2.copy(k).sub(a); pole.addScaledVector(to, -pole.dot(to)); if (pole.lengthSq() < 1e-10) return; pole.normalize();
    const c = Math.max(-1, Math.min(1, (L1 * L1 + D * D - L2 * L2) / (2 * L1 * D))), K = P3.copy(a).addScaledVector(to, L1 * c).addScaledVector(pole, L1 * Math.sqrt(1 - c * c)), F = P4.copy(a).addScaledVector(to, D);
    A.setFromUnitVectors(P5.copy(k).sub(a).normalize(), P6.copy(K).sub(a).normalize()); const q1 = Q1.copy(A).multiply(J[1].q), q2 = Q2.copy(A).multiply(J[2].q), shin = P5.copy(f).sub(k).normalize().applyQuaternion(A); A.setFromUnitVectors(shin, P6.copy(F).sub(K).normalize()); q2.premultiply(A);
    const q3 = exp(P5.copy(l.dr).multiplyScalar(g), Q3).multiply(l.q); l.c[1].o.quaternion.copy(B.copy(J[0].q).invert().multiply(q1)); l.c[2].o.quaternion.copy(B.copy(q1).invert().multiply(q2)); l.c[3].o.quaternion.copy(B.copy(q2).invert().multiply(q3));
  }
  start(T) { this.want = T; }
  /** before the mixer runs: it skips bones whose value did not change, so give it back the pose it wrote last */
  clean() { for (const x of this.b) { x.o.quaternion.copy(x.c); x.o.position.copy(x.cp); } }
  /** right after the mixer has written the pose of the new motion */
  step(dt) {
    for (const x of this.b) { x.c.copy(x.o.quaternion); x.cp.copy(x.o.position); } for (const l of this.legs) { const J = this.fk(l); l.p.copy(J[3].p); l.q.copy(J[3].q); } if (dt <= 0) return; const L = V.clone(), d = new THREE.Vector3();
    if (this.want) { for (const l of this.legs) { l.dp.copy(l.lp).sub(l.p); log(A.copy(l.lq).multiply(B.copy(l.q).invert()), l.dr); } let a = 1e-9, c = 0, ap = 1e-9, cp = 0; for (const x of this.b) { log(A.copy(x.q1).multiply(B.copy(x.o.quaternion).invert()), x.r); x.t.copy(x.p1).sub(x.o.position); log(A.copy(x.q1).multiply(B.copy(x.q0).invert()), L); x.w.copy(L).divideScalar(this.dt); if (x.leg) { a += x.r.lengthSq(); c += L.dot(x.r); } ap += x.t.lengthSq(); cp += d.copy(x.p1).sub(x.p0).dot(x.t); x.v.copy(x.p1).sub(x.p0).divideScalar(this.dt); } this.T = this.want; this.k = Math.max(-5, Math.min(1.5, c / a / this.dt * this.T)); this.t = 0; this.want = 0; }
    if (this.t < this.T) { this.t += dt; const s = Math.min(1, this.t / this.T), k = this.k, f = s >= 1 ? 0 : 1 + k * s + s * s * s * (-10 - 6 * k + s * (15 + 8 * k + s * (-6 - 3 * k))); const g0 = s >= 1 ? 0 : 1 + s * s * s * (-10 + s * (15 - 6 * s)), h0 = s >= 1 ? 0 : s + s * s * s * (-6 + s * (8 - 3 * s)); for (const x of this.b) { d.copy(x.r); if (x.leg) d.multiplyScalar(f); else d.multiplyScalar(g0).addScaledVector(x.w, h0 * this.T); x.o.quaternion.premultiply(exp(d, A)); /* legs share one curve so the feet stay down */ const g = s >= 1 ? 0 : 1 + s * s * s * (-10 + s * (15 - 6 * s)), h = s >= 1 ? 0 : s + s * s * s * (-6 + s * (8 - 3 * s)); x.o.position.addScaledVector(x.t, g).addScaledVector(x.v, h * this.T); /* the hips keep their own speed in every direction */ } for (const l of this.legs) this.plant(l, g0, s); }
    for (const l of this.legs) { const J = this.fk(l); l.lp.copy(J[3].p); l.lq.copy(J[3].q); }
    for (const x of this.b) { x.q0.copy(x.q1); x.q1.copy(x.o.quaternion); x.p0.copy(x.p1); x.p1.copy(x.o.position); } this.dt = dt;
  }
}
