// 검사용 장면(battle-src/debug.html): 손·검 클로즈업(shot), 칼끝 궤적(tipTrace), 닿는 순간의 칼끝·손 위치(hitInfo).
// 저장소 맨 위를 서버로 띄우고 /battle-src/debug.html 을 연다. 모델·클립은 게임의 b3d/ 에서 읽는다.
import * as THREE from 'three';
import { Fighter } from './fighter.js';
import { loader } from './assets.js';
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x8a9096);
scene.add(new THREE.HemisphereLight(0xffffff, 0x777788, 2.2)); const dl = new THREE.DirectionalLight(0xffffff, 1.6); dl.position.set(1, 2, 2); scene.add(dl);
scene.add(new THREE.GridHelper(4, 16, 0x333333, 0x666666));
const cam = new THREE.PerspectiveCamera(30, 1, 0.01, 50);
let F = null, ax = null; const B = '../b3d/', L = loader(B);
window.load = async (id, opt = {}) => {
  const [model, tex, clips] = await Promise.all([L.model(id), L.texture(id), L.clips()]);
  if (F) scene.remove(F.root);
  F = new Fighter(model, tex, opt); F.setClips(clips); scene.add(F.root); F.face = 1; window.F = F;
  ax = new THREE.AxesHelper(0.12); F.bone.RightHand.add(ax); ax.visible = false;
  F.root.updateMatrixWorld(true);
  return Object.keys(F.actions);
};
window.snap = (frac, show = true) => {   // 칼을 부러뜨리고, 떨어진 조각을 칼 옆에 놓아 함께 본다
  const r = F.breakSword(frac); if (!r || !show) return !!r;
  const m = new THREE.Mesh(r.geo, r.mat); r.matrix.decompose(m.position, m.quaternion, m.scale); m.translateY(0.05); scene.add(m); return true;
};
window.shot = (o) => {
  const w = o.w || 360, h = o.h || 360; renderer.setSize(w, h); cam.aspect = w / h; cam.fov = o.fov || 30; cam.updateProjectionMatrix();
  if (o.snap && !F.__snapped) { F.__snapped = true; F.play(o.clip || 'idle', 0).time = o.t || 0; F.update(0); window.snap(o.snap); }
  if (o.clip) { const a = F.play(o.clip, 0); a.time = o.t || 0; a.paused = true; F.update(0); F.update(0); F.update(0); } else { F.mixer.stopAllAction(); F.skeleton.pose(); F.root.rotation.y = Math.PI / 2; F.root.updateMatrixWorld(true); }
  ax.visible = !!o.axes; F.sword.visible = o.sword !== false;
  let tg = new THREE.Vector3(...(o.target || [0, 0.5, 0]));
  if (o.bone) { F.bone[o.bone].getWorldPosition(tg); }
  if (o.blade) {   // 칼 전체를 칼날 면에 수직으로 본다: {blade: 비스듬함(0 = 정면, 1 = 날 쪽)}
    F.blade.getWorldPosition(tg); tg.lerp(F.sword.getWorldPosition(new THREE.Vector3()), 0.12);
    const q = F.blade.getWorldQuaternion(new THREE.Quaternion()), nx = new THREE.Vector3(1, 0, 0).applyQuaternion(q), ny = new THREE.Vector3(0, 1, 0).applyQuaternion(q);
    const d2 = nx.clone().multiplyScalar(Math.cos(o.blade)).addScaledVector(ny, Math.sin(o.blade)).normalize(), dist2 = o.dist || 0.8;
    cam.position.copy(tg).addScaledVector(d2, dist2); cam.up.copy(ny.clone().multiplyScalar(Math.cos(o.blade)).addScaledVector(nx, -Math.sin(o.blade))); cam.lookAt(tg);   // 칼날이 화면 가로로 눕게
    renderer.render(scene, cam); return renderer.domElement.toDataURL('image/jpeg', 0.85);
  }
  const d = o.dir || [0, 0, 1], dist = o.dist || 2.6;
  cam.position.set(tg.x + d[0] * dist, tg.y + d[1] * dist, tg.z + d[2] * dist); cam.up.set(...(o.up || [0, 1, 0])); cam.lookAt(tg);
  renderer.render(scene, cam); return renderer.domElement.toDataURL('image/jpeg', 0.85);
};
window.tipTrace = (clip, step = 1 / 60) => {
  const a = F.play(clip, 0), d = a.getClip().duration, out = []; a.paused = true;
  for (let t = 0; t <= d; t += step) { a.time = t; F.update(0); const h = new THREE.Vector3(); F.bone.RightHand.getWorldPosition(h); const fw = new THREE.Vector3(0, 0, 1).applyQuaternion(F.bone.Hips.getWorldQuaternion(new THREE.Quaternion())); const hp = new THREE.Vector3(); F.bone.Hips.getWorldPosition(hp); out.push([+t.toFixed(3), +F.tip.x.toFixed(3), +F.tip.y.toFixed(3), +F.tip.z.toFixed(3), +h.x.toFixed(3), +h.y.toFixed(3), +Math.atan2(-fw.z, fw.x).toFixed(2), +hp.x.toFixed(3), +hp.y.toFixed(3), +hp.z.toFixed(3)]); }
  return out;
};
window.hitInfo = (clip, times) => { const a = F.play(clip, 0); a.paused = true; return times.map(t => { a.time = t; F.update(0); const h = new THREE.Vector3(), p = new THREE.Vector3(); F.bone.RightHand.getWorldPosition(h); F.bone.Hips.getWorldPosition(p); return [F.tip.x, F.tip.y, F.tip.z, h.x, h.y, h.z, p.x, p.z].map(v => +v.toFixed(3)); }); };
