import * as THREE from 'three';
import { Fighter, buildClips } from './fighter.js';
const W = 200, H = 220;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, alpha: false });
renderer.setSize(W, H); document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x8a9096);
scene.add(new THREE.HemisphereLight(0xffffff, 0x777788, 2.2)); const dl = new THREE.DirectionalLight(0xffffff, 1.6); dl.position.set(1, 2, 2); scene.add(dl);
const grid = new THREE.GridHelper(4, 16, 0x333333, 0x666666); scene.add(grid);
const cam = new THREE.PerspectiveCamera(30, W / H, 0.1, 50);
let F = null, clips = null;
window.load = async (id, names) => {
  const model = await (await fetch('out/' + id + '.json')).json();
  const tex = await new THREE.TextureLoader().loadAsync('out/' + id + '.webp');
  const pack = {}; for (const n of names) pack[n] = await (await fetch('out/clips/' + n + '.json')).json();
  const ref = (await (await fetch('out/mj.json')).json()).rest[0];
  clips = buildClips(pack, ref);
  F = new Fighter(model, tex); F.setClips(clips); scene.add(F.root); F.face = 1;
  return Object.fromEntries(Object.entries(clips).map(([k, c]) => [k, c.duration]));
};
window.shot = (clip, t, yaw = 0.5, dist = 2.6) => {
  const a = F.play(clip, 0); a.time = t; a.paused = true; F.update(0);
  cam.position.set(Math.sin(yaw) * dist, 0.62, Math.cos(yaw) * dist); cam.lookAt(0, 0.5, 0);
  renderer.render(scene, cam); return renderer.domElement.toDataURL('image/jpeg', 0.8);
};
