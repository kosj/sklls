// 검사용 장면: 손·검 클로즈업(shot), 칼끝 궤적(tipTrace), 닿는 순간의 칼끝·손 위치(hitInfo). scripts/hit_points.py 가 쓴다.
import * as THREE from 'three';
import { Fighter, buildClips } from './fighter.js';
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x8a9096);
scene.add(new THREE.HemisphereLight(0xffffff, 0x777788, 2.2)); const dl = new THREE.DirectionalLight(0xffffff, 1.6); dl.position.set(1, 2, 2); scene.add(dl);
scene.add(new THREE.GridHelper(4, 16, 0x333333, 0x666666));
const cam = new THREE.PerspectiveCamera(30, 1, 0.01, 50);
let F = null, ax = null;
window.load = async (id, opt = {}) => {
  const model = await (await fetch('out/' + id + '.json')).json();
  const tex = await new THREE.TextureLoader().loadAsync('out/' + id + '.webp');
  const pack = await (await fetch('out/clips.json')).json();
  const ref = (await (await fetch('out/' + (opt.ref || id) + '.json')).json()).rest[0];   // 모션을 입힌 인물(다르면 opt.ref)
  if (F) scene.remove(F.root);
  F = new Fighter(model, tex, opt); F.setClips(buildClips(pack, ref)); scene.add(F.root); F.face = 1; window.F = F;
  ax = new THREE.AxesHelper(0.12); F.bone.RightHand.add(ax); ax.visible = false;
  F.root.updateMatrixWorld(true);
  return Object.keys(F.actions);
};
window.shot = (o) => {
  const w = o.w || 360, h = o.h || 360; renderer.setSize(w, h); cam.aspect = w / h; cam.fov = o.fov || 30; cam.updateProjectionMatrix();
  if (o.clip) { const a = F.play(o.clip, 0); a.time = o.t || 0; a.paused = true; F.update(0); F.update(0); F.update(0); } else { F.mixer.stopAllAction(); F.skeleton.pose(); F.root.rotation.y = Math.PI / 2; F.root.updateMatrixWorld(true); }
  ax.visible = !!o.axes; F.sword.visible = o.sword !== false;
  let tg = new THREE.Vector3(...(o.target || [0, 0.5, 0]));
  if (o.bone) { F.bone[o.bone].getWorldPosition(tg); }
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
