// 무명검 3D 전투. window.VNBattle = {play(id, ctx) → Promise<{flags}>, stop(), pause(bool)}
// ctx: {root, cfg:{arena,a,b}, bg:배경 그림, sfx(id), reduce, quick, away(), sound()}
import * as THREE from 'three';
import { Fighter, buildClips } from './fighter.js';
import { Particles, Bursts, Arcs } from './fx.js';
import { SCRIPTS, TR } from './scripts.js';
import { loader } from './assets.js';

const BASE = 'b3d/';
const CHAR = {
  mj:  { model: 'mj', scale: 1.0,  idle: 'idleG', hem: 0.33, trail: 0x9fd8ff, sword: { kind: 'jian', len: 0.44, blade: 0xd8e2ec, guard: 0x5e5240, grip: 0x3a1512, tassel: 0x2c4f7a } },   // 아버지의 수수한 검: 쇠 코등이, 쪽빛 수술
  bh:  { model: 'bh', scale: 1.05, idle: 'idleH', trail: 0xffd98a, sword: { kind: 'jian', len: 0.5, blade: 0xf2ecde, guard: 0xc9a45c, grip: 0xece2cc, tassel: 0xf0e6d0 } },   // 금 장식에 흰 수술
  ng:  { model: 'ng', scale: 1.12, idle: 'idleC', trail: 0xff5a3c, sword: { kind: 'dao', len: 0.56, w: 0.036, blade: 0xc9c2ba, guard: 0x8e1e14, grip: 0x221410, tassel: null }, aura: 0xff4a2a },   // 맹주의 넓은 도(외날, 살짝 휨). 검 동작을 맨손으로 하면 어색하다
  ink: { model: 'bh', scale: 1.0,  idle: 'idleH', trail: 0xb48cff, ink: true, sword: { kind: 'jian', len: 0.48, blade: 0x8f7cc0, guard: 0x2a2030, grip: 0x1a1420, tassel: 0x3a2050, ink: true } },
};
// 무진의 칼은 이야기를 따라 바뀐다: 배신 전투에서 부러지고(breakSword), 깨달음 수련은 매화 가지, 그 뒤는 반으로 다시 벼린 짧은 검.
// 동작의 닿는 자리(clip_table pos)는 0.44 칼로 쟀으므로 칼이 짧으면 reachK 만큼 손 쪽으로 당겨 더 다가선다
const REF_REACH = 0.44 + 0.097;   // 손에서 칼끝까지(칼날 + 칼날 뿌리까지)
CHAR.mjb = Object.assign({}, CHAR.mj, { trail: 0xffc6d4, sword: { kind: 'branch', len: 0.5 } });
CHAR.mjh = Object.assign({}, CHAR.mj, { sword: Object.assign({}, CHAR.mj.sword, { len: 0.27 }), reachK: (0.27 + 0.097) / REF_REACH });
// 전투마다 무진이 든 것은 game.json 의 battles.<id>.a 로 고른다: awaken 'mjb', hyun·final 'mjh'
const ARENA = {
  peak:     { sky: 0xf2d9b0, amb: 2.3, sun: 1.5, sunC: 0xffe2b0, fx: 'leaf',  ground: 'rgba(60,44,30,.5)' },
  bamboo:   { sky: 0x1b2c3a, amb: 1.5, sun: 1.2, sunC: 0x9fc4ff, fx: 'fly',   ground: 'rgba(6,14,18,.62)' },
  arena:    { sky: 0xf0e2d0, amb: 2.4, sun: 1.5, sunC: 0xfff2dc, fx: 'petal', ground: 'rgba(70,56,44,.42)' },
  pavilion: { sky: 0x14182a, amb: 1.4, sun: 1.5, sunC: 0xa8c0ff, fx: 'none',  ground: 'rgba(4,6,14,.66)' },
  valley:   { sky: 0xdfe6ee, amb: 2.5, sun: 1.2, sunC: 0xffffff, fx: 'snow',  ground: 'rgba(120,130,150,.34)' },
  hall:     { sky: 0xcfd4dc, amb: 2.3, sun: 1.2, sunC: 0xffffff, fx: 'snow',  ground: 'rgba(110,116,132,.36)' },
};
const ease = { out: t => 1 - Math.pow(1 - t, 3), io: t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2, lin: t => t };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const s_spin = (o, name) => o.spin !== undefined ? o.spin : ({ wide: 0.05, wideR: -0.05, low: 0.07, otsA: 0.05, otsB: -0.05, chaseA: 0.06, chaseB: -0.06 })[name] || 0;   // 구도를 잡은 뒤에도 천천히 돈다(라디안/초)
const h = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt !== undefined) e.textContent = txt; return e; };

const CSS = `
.b3{position:absolute;inset:0;overflow:hidden;font-family:"Gowun Batang","Noto Serif KR",serif;color:#f4ecdc;user-select:none;-webkit-user-select:none;touch-action:manipulation}
.b3 .bg{position:absolute;inset:-9%;background-size:cover;background-position:50% 62%;will-change:transform}   /* filter 를 걸면 매 프레임 움직이는 이 큰 판(화면의 1.2배)을 프레임마다 다시 계산한다: saturate(.92)는 빼도 거의 같다 */
.b3 .shade{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 55%,transparent 42%,rgba(6,5,4,.62)),linear-gradient(180deg,rgba(6,5,4,.25),transparent 30%,transparent 62%,rgba(6,5,4,.5))}
.b3 canvas{position:absolute;inset:0;width:100%;height:100%}
.b3 .shade::after{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,transparent 30%,rgba(4,4,6,.78));opacity:0;transition:opacity .35s}.b3.hush .shade::after{opacity:1}
.b3 .bar{position:absolute;left:0;right:0;height:7.5%;background:#070605;z-index:3;transition:transform .5s cubic-bezier(.2,.8,.2,1)}
.b3 .bar.t{top:0;transform:translateY(-100%)}.b3 .bar.b{bottom:0;transform:translateY(100%)}
.b3.cine .bar{transform:none}
.b3 .flash{position:absolute;inset:0;background:#fff;opacity:0;pointer-events:none;z-index:6}
.b3 .lines{position:absolute;inset:-25%;pointer-events:none;z-index:4;opacity:0;background:repeating-conic-gradient(from 0deg,rgba(255,255,255,0) 0 4deg,rgba(255,255,255,.8) 4.3deg 4.9deg,rgba(255,255,255,0) 5.2deg 9deg);-webkit-mask-image:radial-gradient(circle,transparent 26%,#000 60%);mask-image:radial-gradient(circle,transparent 26%,#000 60%)}
.b3 .lines.dark{background:repeating-conic-gradient(from 2deg,rgba(0,0,0,0) 0 5deg,rgba(10,8,6,.85) 5.3deg 6.2deg,rgba(0,0,0,0) 6.6deg 11deg)}
.b3 .cap{position:absolute;left:50%;bottom:calc(11% + env(safe-area-inset-bottom,0px));transform:translateX(-50%);width:min(760px,92%);text-align:center;font-size:clamp(16px,2.3vh,20px);line-height:1.6;text-shadow:0 2px 6px #000,0 0 14px #000;z-index:5;opacity:0;transition:opacity .35s;pointer-events:none}
.b3 .cap.on{opacity:1}
.b3 .name{position:absolute;right:7%;top:12%;z-index:5;writing-mode:vertical-rl;text-orientation:upright;font-family:"Noto Serif KR",serif;font-weight:900;font-size:clamp(44px,9.5vh,96px);letter-spacing:.08em;line-height:1;color:#f8f0e0;text-shadow:0 0 22px rgba(0,0,0,.95),3px 3px 0 rgba(0,0,0,.7);filter:url(#rough);pointer-events:none;opacity:0}
.b3 .name i{display:inline-block;font-style:normal;opacity:0;transform:scale(2);filter:blur(12px)}
.b3 .name.on{opacity:1}.b3 .name.on i{animation:b3stamp .34s cubic-bezier(.15,.9,.25,1) forwards}
.b3 .name small{position:absolute;right:calc(100% + 10px);top:6px;writing-mode:vertical-rl;font-family:"Nanum Brush Script","Gowun Batang",cursive;font-weight:400;font-size:clamp(20px,3.6vh,34px);letter-spacing:.04em;color:#e8d9bb;white-space:nowrap;opacity:0;transition:opacity .4s .5s}
.b3 .name.on small{opacity:1}
.b3 .name.left{right:auto;left:7%}.b3 .name.left small{right:auto;left:calc(100% + 10px)}
.b3 .name.red{color:#ffd9c8;text-shadow:0 0 22px rgba(120,10,0,.95),3px 3px 0 rgba(60,0,0,.8)}
@keyframes b3stamp{60%{opacity:1;filter:blur(0)}100%{opacity:1;transform:none;filter:blur(0)}}
.b3 .vs{position:absolute;inset:0;z-index:7;display:flex;align-items:center;justify-content:center;gap:clamp(14px,4vw,46px);background:radial-gradient(ellipse at 50% 50%,rgba(20,16,12,.55),rgba(6,5,4,.9));opacity:0;pointer-events:none;transition:opacity .35s}
.b3 .vs.on{opacity:1}
.b3 .vs b{font-family:"Nanum Brush Script",cursive;font-weight:400;font-size:clamp(46px,11vw,110px);line-height:1;text-shadow:0 0 24px #000;opacity:0}
.b3 .vs.on b{animation:b3in .5s cubic-bezier(.2,.9,.3,1) forwards}.b3 .vs.on b:last-child{animation-delay:.25s}
.b3 .vs em{font-style:normal;font-family:"Noto Serif KR",serif;font-weight:900;font-size:clamp(20px,4vw,34px);color:#f4ecdc;background:#b02a20;padding:6px 12px;border-radius:2px;opacity:0;transform:scale(2)}
.b3 .vs.on em{animation:b3stamp .3s .5s forwards}
.b3 .vs.solo em{display:none}
@keyframes b3in{from{opacity:0;transform:translateY(24px) scale(1.2);filter:blur(8px)}to{opacity:1;transform:none;filter:blur(0)}}
.b3 .skip{position:absolute;right:12px;top:calc(12px + env(safe-area-inset-top,0px));z-index:9;font:inherit;font-size:13px;color:#e8d9bb;background:rgba(10,9,8,.55);border:1px solid rgba(201,164,92,.55);border-radius:2px;padding:7px 12px;cursor:pointer}
.b3 .qte{position:absolute;inset:0;z-index:8;display:none;align-items:center;justify-content:center;flex-direction:column;gap:16px;pointer-events:none}
.b3 .qte.on{display:flex}
.b3 .ring{position:relative;width:min(34vmin,220px);aspect-ratio:1;display:grid;place-items:center}
.b3 .ring::before{content:"";position:absolute;inset:0;border-radius:50%;border:3px solid rgba(244,236,220,.9);box-shadow:0 0 18px rgba(0,0,0,.8),inset 0 0 18px rgba(0,0,0,.6)}
.b3 .ring i{position:absolute;inset:0;border-radius:50%;border:5px solid #c9a45c;transform:scale(2.6);opacity:.0;box-shadow:0 0 22px rgba(201,164,92,.7)}
.b3 .ring span{font-family:"Nanum Brush Script",cursive;font-size:clamp(34px,7vmin,56px);text-shadow:0 0 12px #000}
.b3 .ring.hit::before{border-color:#fff;box-shadow:0 0 40px #fff}.b3 .ring.bad::before{border-color:#b02a20;box-shadow:0 0 30px #b02a20}
.b3 .load{position:absolute;inset:0;z-index:10;display:grid;place-items:center;background:#0a0908;font-family:"Nanum Brush Script",cursive;font-size:34px;color:#cbbfa6;transition:opacity .4s}
.b3 .white{position:absolute;inset:0;background:#f6f3ee;opacity:0;z-index:5;pointer-events:none;transition:opacity .25s}
.b3 .cut{position:absolute;left:-10%;right:-10%;top:50%;height:3px;background:#0b0908;z-index:6;transform:rotate(-14deg) scaleX(0);transform-origin:left;box-shadow:0 0 0 1px rgba(0,0,0,.2);pointer-events:none}
@media (max-aspect-ratio:4/5){.b3 .name{font-size:clamp(40px,7vh,72px);top:14%}.b3 .bar{height:7%}}
`;

let R = null;   // 한 번 만든 렌더러·모델·클립을 계속 쓴다
const { model, texture, clips } = loader(BASE);
const cache = { clips: null };
// 전투가 나오기 전에 미리 받아 둔다(이야기 엔진이 같은 장·다음 장에 전투가 있으면 부른다)
function prefetch(cfg = {}) {
  const ids = [cfg.a || 'mj', cfg.b].filter(Boolean);
  return Promise.all([clips(), ...ids.flatMap(id => [model(CHAR[id].model), CHAR[id].ink ? null : texture(CHAR[id].model)])]).catch(() => {});
}
async function loadChar(id) {
  const c = CHAR[id], m = c.model;
  const [mod, tex, cl] = await Promise.all([model(m), c.ink ? null : texture(m), clips()]);
  cache.clips = cl;
  const f = new Fighter(mod, c.ink ? null : tex, { ink: c.ink, sword: c.sword || { len: 0.01 }, hem: c.hem, ghost: c.trail });
  f.setClips(cl); f.id = id; f.conf = c; f.root.scale.setScalar(c.scale);
  if (!c.sword) f.sword.visible = false;
  return f;
}

class Battle {
  constructor(id, ctx) {
    this.id = id; this.ctx = ctx; this.lang = ctx.lang || 'ko'; this.dead = false; this.paused = false; this.t = 0; this.scale = 1; this.freeze = 0; this.waits = []; this.tweens = [];
    this.result = { flags: [] }; this.events = []; this.rt = 0; this.capEnd = 0; this.nameEnd = 0;
    this.shakeAmp = 0; this.camS = { yaw: 0, pitch: 0.08, dist: 3, tx: 0, ty: 0.52, tz: 0, fov: 34 }; this.camT = Object.assign({}, this.camS); this.camK = 4;
    this.punchF = 0; this.punchV = 0; this.camSpin = 0; this.shotSpec = null;
  }
  // ---- 화면
  build() {
    const root = this.ctx.root; root.textContent = '';
    if (!document.getElementById('b3css')) { const st = h('style'); st.id = 'b3css'; st.textContent = CSS; document.head.appendChild(st); }
    const el = this.el = h('div', 'b3'); root.appendChild(el);
    this.bg = h('div', 'bg'); this.bg.style.backgroundImage = "url('" + this.ctx.bg + "')"; el.appendChild(this.bg);
    el.appendChild(h('div', 'shade'));
    if (!R) { R = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' }); R.setClearColor(0x000000, 0); }
    el.appendChild(R.domElement);
    this.white = h('div', 'white'); this.lines = h('div', 'lines'); this.flash = h('div', 'flash'); this.cut = h('div', 'cut');
    this.cap = h('div', 'cap'); this.name = h('div', 'name');
    this.vs = h('div', 'vs'); this.qte = h('div', 'qte'); this.loadEl = h('div', 'load', this.tx('숨을 고르는 중…'));
    const skip = this.skipBtn = h('button', 'skip', this.tx('건너뛰기')); skip.type = 'button'; skip.onclick = e => { e.stopPropagation(); this.finish(true); };
    [h('div', 'bar t'), h('div', 'bar b'), this.white, this.lines, this.cut, this.flash, this.cap, this.name, this.vs, this.qte, skip, this.loadEl].forEach(x => el.appendChild(x));
    this.scene = new THREE.Scene();
    this.cam = new THREE.PerspectiveCamera(34, 1, 0.05, 60);
    const A = this.arena = ARENA[this.ctx.cfg.arena] || ARENA.arena;
    this.scene.add(new THREE.HemisphereLight(0xffffff, A.sky, A.amb));
    const sun = new THREE.DirectionalLight(A.sunC, A.sun); sun.position.set(-1.2, 2.4, 1.6); this.scene.add(sun);
    this.parts = new Particles(this.scene); this.bursts = new Bursts(this.scene); this.arcs = new Arcs(this.scene); this.debris = [];
    // 바닥: 먹이 번진 듯한 둥근 그늘 + 인물 그림자
    const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); const gr = g.createRadialGradient(128, 128, 10, 128, 128, 126); gr.addColorStop(0, A.ground); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, 256, 256);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(7, 4.4), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false })); floor.rotation.x = -Math.PI / 2; floor.position.y = 0.001; this.scene.add(floor);
    this.fighters = [];
    this.onResize = () => this.resize(); addEventListener('resize', this.onResize);
    this.resize();
  }
  resize() {
    const w = this.el.clientWidth || 2, hh = this.el.clientHeight || 2, dpr = Math.min(window.devicePixelRatio || 1, w * hh > 1.2e6 ? 1.5 : 2, this.dprCap || 9);
    R.setPixelRatio(dpr); R.setSize(w, hh, false); this.cam.aspect = w / hh; this.cam.updateProjectionMatrix(); this.portrait = w / hh < 0.8; this.parts.mat.uniforms.uScale.value = hh * dpr * 0.9;
  }
  async addFighter(id, x, face) {
    const f = await loadChar(id); f.x = f.home = x; f.face = face; f.play(f.conf.idle, 0); f.idleName = f.conf.idle;
    const sh = new THREE.Mesh(this.bursts.plane, new THREE.MeshBasicMaterial({ map: this.bursts.tex.blob, transparent: true, depthWrite: false })); sh.rotation.x = -Math.PI / 2; sh.scale.set(0.62, 0.42, 1); sh.position.y = 0.002; this.scene.add(sh); f.shadow = sh;
    this.scene.add(f.root); this.fighters.push(f); f.update(0); return f;
  }
  // ---- 시간: 전투 시계(느린 화면·멈춤 반영)로 기다린다
  wait(d) { return new Promise((res, rej) => this.waits.push({ at: this.t + d, res, rej })); }
  real(d) { return new Promise((res, rej) => { const o = { real: d, res, rej }; this.waits.push(o); }); }
  tween(d, fn, e = ease.out) { return new Promise((res, rej) => this.tweens.push({ t: 0, d: Math.max(0.001, d), fn, e, res, rej })); }
  rtween(d, fn, e = ease.lin) { return new Promise((res, rej) => this.tweens.push({ t: 0, d: Math.max(0.001, d), fn, e, res, rej, real: true })); }
  after(d, fn) { this.real(d).then(fn, () => {}); }
  hitstop(d) { if (!this.ctx.reduce) this.freeze = Math.max(this.freeze, d); }
  slow(scale, d) { this.scale = scale; this.slowT = d; }
  shake(a) { if (!this.ctx.reduce) this.shakeAmp = Math.max(this.shakeAmp, a); }
  sfx(id) { try { this.ctx.sfx(id); } catch (e) {} }
  // ---- 카메라
  shot(o, k) { Object.assign(this.camT, o); if (k) this.camK = k; if (o.cut) Object.assign(this.camS, this.camT); }
  frame(name, o = {}) {   // 미리 정한 구도. 세로 화면에서는 비스듬히 잡아 두 사람이 겹쳐 보이게 한다
    const a = this.fighters[0], b = this.fighters[1], mid = b ? (a.x + b.x) / 2 : a.x, span = b ? Math.abs(b.x - a.x) : 0, P = this.portrait;
    const S = {
      wide:   { yaw: P ? 1.15 : 0.12, pitch: 0.07, tx: mid, ty: 0.52, w: span + (P ? 0.55 : 0.8), hgt: 1.38 },
      wideR:  { yaw: P ? -1.15 : -0.3, pitch: 0.1, tx: mid, ty: 0.52, w: span + (P ? 0.55 : 0.8), hgt: 1.38 },
      low:    { yaw: P ? 1.05 : 0.35, pitch: -0.1, tx: mid, ty: 0.44, w: span + (P ? 0.45 : 0.6), hgt: 1.22 },
      top:    { yaw: 0.5, pitch: 0.75, tx: mid, ty: 0.3, w: span + 1.2, hgt: 2.0 },
      otsA:   { yaw: -1.15, pitch: 0.1, tx: mid + 0.1, ty: 0.6, w: span * 0.55 + 0.9, hgt: 1.25 },
      otsB:   { yaw: 1.15, pitch: 0.1, tx: mid - 0.1, ty: 0.6, w: span * 0.55 + 0.9, hgt: 1.25 },
      closeA: { yaw: 0.55, pitch: 0.04, tx: a.x + 0.05, ty: 0.72, w: 0.75, hgt: 0.8 },
      closeB: { yaw: -0.55, pitch: 0.04, tx: b ? b.x - 0.05 : mid, ty: 0.76, w: 0.75, hgt: 0.8 },
      solo:   { yaw: P ? 0.5 : 0.35, pitch: 0.08, tx: a.x, ty: 0.52, w: 1.5, hgt: 1.45 },
      chaseA: { yaw: -0.95, pitch: 0.02, tx: mid + 0.05, ty: 0.52, w: span * 0.6 + 0.8, hgt: 1.2 },   // 무진 어깨 너머 낮게
      chaseB: { yaw: 0.95, pitch: 0.02, tx: mid - 0.05, ty: 0.52, w: span * 0.6 + 0.8, hgt: 1.2 },
      soloB:  { yaw: -0.9, pitch: 0.22, tx: a.x, ty: 0.5, w: 1.5, hgt: 1.5 },
      hero:   { yaw: 0.2, pitch: -0.16, tx: a.x, ty: 0.55, w: 1.1, hgt: 1.2 },
    }[name] || {};
    this.shotSpec = [name, Object.assign({}, o)]; this.camSpin = s_spin(o, name);
    const s = Object.assign({}, S, o), fov = s.fov || 34, vf = fov * Math.PI / 360, hf = Math.atan(Math.tan(vf) * this.cam.aspect);
    const wNeed = (s.w || 2) * (0.35 + 0.65 * Math.abs(Math.cos(s.yaw))) , dist = Math.max(wNeed / (2 * Math.tan(hf)), (s.hgt || 1.4) / (2 * Math.tan(vf)));
    // 카메라가 크게 돌아야 하면 돌지 않고 끊어 붙인다: 천천히 돌면 인물 몸을 뚫고 지나가며 화면이 등판으로 가려졌다
    const cut = s.cut !== undefined ? s.cut : Math.abs(s.yaw - this.camS.yaw) > 0.75;
    this.shot({ yaw: s.yaw, pitch: s.pitch, tx: s.tx, ty: s.ty, tz: 0, dist: dist * (P ? Math.max(0.9, s.zoom || 1) : (s.zoom || 1)), fov, cut }, s.k || 4);
  }
  // 구도는 그대로 두고 두 사람을 계속 따라간다(위치·거리·도약 높이). 예전에는 구도를 잡은 순간의 자리에 멈춰 있어 인물이 화면 밖으로 밀렸다
  follow() {
    const sp = this.shotSpec; if (!sp || !this.fighters.length) return; const [name, o] = sp, ots = /^ots|^chase/.test(name), base = { wide: 0.8, wideR: 0.8, low: 0.6 }[name];
    if (!ots && !base) { if (this.fighters.length === 1) this.camT.tx = this.fighters[0].x; return; }
    const a = this.fighters[0], b = this.fighters[1], X = f => f.x + f.kx, mid = b ? (X(a) + X(b)) / 2 : X(a), span = b ? Math.min(3.4, Math.abs(X(b) - X(a))) : 0, P = this.portrait, T = this.camT;
    let hip = 0; this.fighters.forEach(f => { hip = Math.max(hip, f.bone.Hips.matrixWorld.elements[13] / f.conf.scale); }); const lift = Math.max(0, hip - 0.55);
    T.tx = mid + (ots ? (/A$/.test(name) ? 0.07 : -0.07) : 0); T.ty = (o.ty || (ots ? 0.52 : name === 'low' ? 0.44 : 0.5)) + lift * 0.75; this.camFast = lift > 0.02 ? 9 : 0;
    const w = ots ? span * 0.6 + 0.8 : span + (P ? 0.5 : base), hg = (ots ? 1.36 : name === 'low' ? 1.4 : 1.5) + lift * 1.5, vf = T.fov * Math.PI / 360, hf = Math.atan(Math.tan(vf) * this.cam.aspect);
    T.dist = Math.max(w * (0.35 + 0.65 * Math.abs(Math.cos(T.yaw))) / (2 * Math.tan(hf)), hg / (2 * Math.tan(vf))) * (P ? Math.max(0.9, o.zoom || 1) : o.zoom || 1);
  }
  punch(v) { if (!this.ctx.reduce) this.punchV -= v; }   // 닿는 순간 화면이 훅 당겨졌다 돌아온다
  // 실제 걸음: 동작이 앞으로 나간 만큼(rm) 인물을 옮긴다. rmK = 거리 맞추기 배율(공격이 닿는 자리에 서도록), rmGap = 상대와 이보다 가까워지지 않게
  drive(f) {
    const a = f.cur, m = a && a.getClip().meta; if (!m || !m.rm) { f.rmA = null; return; }
    const at = t => { const q = clamp(t * m.fps, 0, m.rm.length - 1), i = Math.floor(q), j = Math.min(m.rm.length - 1, i + 1); return m.rm[i] + (m.rm[j] - m.rm[i]) * (q - i); };
    const v = at(a.time); if (f.rmA !== a || a.time < f.rmT && m.loop !== 1) { f.rmA = a; f.rmV = 0; }
    let d = v - f.rmV; if (m.loop === 1 && d < -0.5) d += m.rm[m.rm.length - 1]; f.rmV = v; f.rmT = a.time; d *= f.conf.scale * (f.rmK === undefined ? 1 : f.rmK);
    const o = this.fighters.find(q => q !== f);
    if (o && f.rmGap && d > 0) { const gap = (o.x + o.kx - f.x - f.kx) * f.face; if (gap > 0) d = Math.min(d, Math.max(0, gap - f.rmGap)); }
    f.x += f.face * d;
  }
  // ---- 연출 조각
  tx(s) { return (s && this.lang !== 'ko' && (TR[this.lang] || {})[s]) || s; }   // 안무에 쓴 한국어 글을 고른 언어로
  caption(t, d = 2.2) { t = this.tx(t); this.cap.textContent = t || ''; this.cap.classList.toggle('on', !!t); this.capEnd = t && d ? this.rt + d : 0; }
  title(big, small, cls = '') {
    this.name.className = 'name ' + cls; this.name.innerHTML = [...big].map((c, i) => '<i style="animation-delay:' + (i * 0.11).toFixed(2) + 's">' + c + '</i>').join('') + (small ? '<small></small>' : '');
    if (small) this.name.querySelector('small').textContent = this.tx(small);
    void this.name.offsetWidth; this.name.classList.add('on'); this.sfx('brush');
    this.nameEnd = this.rt + 2.3;
  }
  flashNow(a = 0.8, d = 0.25, color = '#fff') { if (this.ctx.reduce) a *= 0.35; const f = this.flash; f.style.transition = 'none'; f.style.background = color; f.style.opacity = a; void f.offsetWidth; f.style.transition = 'opacity ' + d + 's ease-out'; f.style.opacity = 0; }
  speed(on, dark) { if (this.ctx.reduce) return; this.lines.classList.toggle('dark', !!dark); this.lines.style.transition = 'opacity ' + (on ? .08 : .4) + 's'; this.lines.style.opacity = on ? (dark ? .8 : .5) : 0; }
  cine(on) { this.el.classList.toggle('cine', !!on); }
  impact(p, o = {}) {
    const col = o.color || [1, 0.92, 0.7, 1];
    this.parts.burst(p, o.n || 26, { speed: o.speed || 2.6, color: col, size: 0.03, ttl: 0.45, grav: 5, drag: 1.5, up: 0.8 });
    if (o.ink !== false) this.parts.burst(p, 10, { speed: 1.4, color: [0.04, 0.03, 0.03, 0.95], size: 0.05, ttl: 0.7, grav: 6, drag: 0.8 });   // 먹 방울은 맞았을 때만(막을 때 검은 점이 허공에 튀었다)
    if (o.crescent) this.bursts.add('crescent', p, { s0: 0.5, s1: o.big ? 2.0 : 1.3, ttl: o.big ? 0.36 : 0.24, color: o.tint || 0xffffff, roll: o.roll });   // 검기는 slash()가 칼끝의 실제 길로 그린다
    if (o.ink !== false) this.bursts.add('splat', p, { s0: 0.15, s1: o.big ? 0.6 : 0.36, ttl: 0.36, a: 0.5, follow: o.follow });
    if (o.ring) this.bursts.add('ring', new THREE.Vector3(p.x, 0.01, p.z), { s0: 0.3, s1: 2.6, ttl: 0.5, color: o.tint || 0xffffff, a: 0.7 });
  }
  dust(f, n = 10) { this.parts.burst(new THREE.Vector3(f.x, 0.03, f.z), n, { speed: 0.7, color: this.arena.fx === 'snow' ? [1, 1, 1, 0.8] : [0.5, 0.45, 0.4, 0.5], size: 0.07, ttl: 0.7, grav: 0.2, drag: 2, up: 0.5 }); }
  aura(f, color = [1, 0.3, 0.15, 0.9], n = 4) { for (let i = 0; i < n; i++) this.parts.spawn([f.x + (Math.random() - .5) * 0.4, Math.random() * 0.3, f.z + (Math.random() - .5) * 0.3], [0, 0.6 + Math.random() * 0.8, 0], color, 0.035 + Math.random() * 0.04, 0.9, -0.2, 0.4); }
  mid(a, b, y = 0.62) { return new THREE.Vector3((a.x + a.kx + b.x + b.kx) / 2, y, 0.02); }
  toIdle(f, fade = 0.3) { if (f.down) return; f.play(f.idleName, fade); }
  move(f, x, d = 0.4, e = ease.io) { const x0 = f.x; return this.tween(d, k => { f.x = x0 + (x - x0) * k; }, e); }
  async run(f, x, speed = 3.2) { const d = Math.abs(x - f.x) / speed; f.play('dash', 0.14, speed / 3.4); f.rmK = 0; f.trailT = d * 0.6; await this.move(f, x, d, ease.lin); this.dust(f, 6); this.toIdle(f, 0.18); }
  // 공격 한 번: 다가가며 휘두르고, 닿는 순간 결과(맞음·막힘·피함·멈춤)를 낸다
  async attack(att, def, o = {}) {
    const clip = cache.clips[o.clip || 'slash'], hits = (o.hits || clip.meta.hit).length ? (o.hits || clip.meta.hit) : [0.5], sp = o.speed || 1.15;
    const res = Array.isArray(o.res) ? o.res : hits.map(() => o.res || 'hit');
    // 닿는 순간의 칼끝(맨손은 손) 위치에서, 공격자가 설 거리와 몸을 틀 각도를 구한다: 칼날이 상대 몸을 지나가게
    const P = clip.meta.pos || [], sc = att.conf.scale, armed = !!att.conf.sword;
    const stance = i => {
      const q = P[Math.min(i, P.length - 1)], r = res[i] || 'hit'; if (!q) return { d: 0.6 * sc, a: 0 };
      const k = att.conf.reachK || 1, x = (armed ? q[3] + (q[0] - q[3]) * k : q[3]) * sc, z = (armed ? q[5] + (q[2] - q[5]) * k : q[5]) * sc;   // 짧은 칼은 손 쪽으로 당긴 자리
      // 맨손(장풍)은 닿지 않는 거리에서 친다: 두 몸이 겹쳐 보이지 않게
      return { d: armed ? Math.max(0.56 * sc, Math.hypot(x, z) + (r === 'hit' ? -0.1 : r === 'block' ? 0.14 : r === 'stop' ? 0.12 : -0.04)) : Math.max(0.82 * sc, Math.hypot(x, z) + 0.5), a: Math.atan2(z, x) };
    };
    const M = clip.meta, rmAt = t => M.rm ? M.rm[clamp(Math.round(t * M.fps), 0, M.rm.length - 1)] * sc : 0;
    // 닿는 순간 서 있어야 할 자리까지: 동작에 걸음이 있으면 걸음 폭을 0.55~1.6배로 맞추고, 남는 거리만 살짝 민다(발이 미끄러지지 않게)
    const step = (i, d) => {
      if (!def) return; const st = stance(i), x1 = o.still ? att.x : def.x - att.face * st.d, a0 = att.aim, D = (x1 - att.x) * att.face, w = rmAt(hits[i]) - rmAt(i ? hits[i - 1] : 0);
      const K = w > 0.12 ? clamp(D / w, 0.55, 1.6) : 0, E = D - w * K; let was = 0; att.rmK = K; att.rmGap = 0;
      this.tween(Math.max(0.05, d), k => { att.x += att.face * E * (k - was); was = k; att.aim = a0 + (st.a - a0) * k; }, ease.io).catch(() => {}); };
    // 멀면 달려 들어간다(경공): 동작의 걸음으로 못 미치는 거리만큼 실제 달리기로
    const need = def && !o.still ? (def.x - att.face * stance(0).d - att.x) * att.face : 0, far = Math.max(0, need - rmAt(hits[0]) * 1.3 - 0.25);
    const lead = def && !o.still ? Math.max(0, 0.3 - hits[0] / sp, far > 0.15 ? clamp(far / 3.2, 0.16, 0.55) : 0) : 0;
    if (o.cam) this.frame(o.cam, o.camO);
    if (far > 0.15) { att.play('dash', 0.1, 1.15); att.rmK = 0; att.trailT = lead + 0.05; this.sfx('whoosh'); const x0 = att.x; this.dust(att, 6); await this.tween(lead, k => { att.x = x0 + att.face * far * k; }, ease.lin); }
    else if (lead) await this.wait(lead);
    const t0 = this.t; att.play(o.clip || 'slash', far > 0.15 ? 0.16 : 0.13, sp); att.busy = true; if (def) step(0, hits[0] / sp * 0.96); else { att.rmK = 1; att.rmGap = 0; }
    if (o.fly) { att.trailT = hits[0] / sp; this.sfx('whoosh'); this.dust(att, 10); } this.events.push([this.rt, 'attack', o.clip || 'slash', this.fighters.indexOf(att)]);
    const until = async s => { const d = t0 + s / sp - this.t; if (d > 0) await this.wait(d); };
    if (o.name) this.title(o.name, o.sub, att === this.fighters[0] ? '' : 'left red');
    for (let i = 0; i < hits.length; i++) {
      const r = res[i] || 'hit', last = i === hits.length - 1, big = last && o.heavy;
      const room = hits[i] - (i ? hits[i - 1] : 0) - 0.04;   // 받는 동작이 앞 타격보다 먼저 시작하지 않게
      if (def && r === 'block') { this.nPar = (this.nPar || 0) + 1; const g = big || this.nPar % 2 ? 'guard' : 'parry', gs = 1.15; await until(hits[i] - Math.min(room, cache.clips[g].meta.hit[0] / gs * sp)); def.play(g, 0.12, gs); def.rmK = 1; }
      else if (def && r === 'dodge') {
        const dn = Array.isArray(o.dodge) ? o.dodge[i % o.dodge.length] : o.dodge || ['duck', 'side', 'weave'][this.nDg = ((this.nDg || 0) + 1) % 3], ds = o.dspeed || 1.2;
        await until(hits[i] - Math.min(room, cache.clips[dn].meta.hit[0] / ds * sp)); def.play(dn, 0.12, ds); def.rmK = dn === 'hop' ? 0.8 : 1; def.rmGap = dn === 'roll' ? 0 : 0.5; this.sfx('whoosh'); this.dust(def, 5);
        if (dn === 'roll' || dn === 'hop') def.trailT = 0.45;
        if (dn !== 'hop') this.tween(0.3, k => { def.z = (dn === 'roll' ? 0.42 : 0.26) * k; }, ease.io).catch(() => {}); }
      if (armed) { await until(hits[i] - 0.26); this.arc(att, o.clip || 'slash', hits[i], r); }   // 검광: 휘두르기 시작부터 칼끝을 따라 자란다
      await until(hits[i] - 0.16); this.sfx('slash');   // 칼끝 꼬리(Trail)는 쓰지 않는다: 닿은 뒤 칼이 상대 몸을 지나가는 길까지 그려 상대 뒤 엉뚱한 곳에 색 기둥·V자가 찍혔다. 휘두른 길은 slash()의 검기가 닿는 순간까지 그린다
      await until(hits[i]);
      // 닿는 자세는 한순간이라 프레임이 어긋나면 지나가 버린다: 동작 시각을 닿는 순간에 맞춘 뒤 멈춘다(히트스톱이 이 자세를 잡는다)
      if (att.curName === (o.clip || 'slash')) { att.cur.time = Math.min(hits[i], clip.duration); att.update(0); }
      att.rmK = last ? 0.55 : att.rmK; att.rmGap = def ? 0.62 : 0; if (o.fly) { this.dust(att, 16); this.bursts.add('ring', new THREE.Vector3(att.x + att.kx, 0.01, 0), { s0: 0.3, s1: 2.4, ttl: 0.45, color: att.conf.trail, a: 0.6 }); this.shake(0.05); this.sfx('thud'); }
      this.events.push([this.rt, def ? r : 'air', o.clip || 'slash', this.fighters.indexOf(att)]);
      // (검광은 위에서 휘두르기 시작할 때 이미 걸었다: 막히면 닿는 순간에서 멈추고, 맞거나 빗나가면 조금 더 가다 사라진다)   // 막히면 닿은 자리에서, 아니면 조금 뒤에서 끊는다(검기가 바닥까지 쓸고 가지 않게)
      if (!def || r === 'air') { this.shake(0.012); }
      else if (r === 'hit') {
        const p = this.contact(att, def, 'hit');
        def.play(big ? (o.down ? 'fall' : 'heavy') : (this.nHit = (this.nHit || 0) + 1) % 2 ? 'reel' : 'hit', 0.08, big ? 1 : 1.25); def.rmK = 1; this.punch(big ? 26 : 13); if (big && o.down) def.down = true;
        def.kv += att.face * (big ? 3.4 : 1.7); def.tiltV += big ? 3.4 : 1.8;
        this.impact(p, { big, ring: big, tint: att.conf.trail, n: big ? 46 : 26, follow: def }); this.fxCheck(att, p, 'hit'); this.hitstop(big ? 0.11 : 0.06); if (big && !o.noslow) this.after(0.12, () => { if (this.scale === 1) this.slow(0.38, 0.32); }); this.shake(big ? 0.06 : 0.028); this.flashNow(big ? 0.7 : 0.3, big ? 0.35 : 0.18);
        this.sfx('hit'); if (big) { this.sfx('thud'); this.speed(true); this.after(0.26, () => this.speed(false)); }
      } else if (r === 'block') {
        const p = this.contact(att, def, 'block');
        def.kv += att.face * 1.1; att.kv -= att.face * 0.7; def.tiltV += 1.0;   // 막힌 칼의 검광은 닿는 순간에서 멈춘다(동작은 계속 휘둘러 지나가므로 궤적이 상대 몸을 지나 색 판처럼 남았다)
        this.impact(p, { ink: false, n: 34, speed: 3.2, big: o.heavy }); this.fxCheck(att, p, 'block'); this.hitstop(0.045); this.punch(o.heavy ? 18 : 9); this.shake(o.heavy ? 0.045 : 0.022); this.flashNow(0.35, 0.15); this.sfx(i % 2 ? 'clash2' : 'clash');
        if (o.repel) { att.play('heavy', 0.06, 1); att.kv -= att.face * 3.2; this.bursts.add('ring', new THREE.Vector3(def.x, 0.01, 0), { s0: 0.4, s1: 3.4, ttl: 0.6, color: def.conf.trail, a: 0.8 }); this.sfx('thud'); }
      } else if (r === 'dodge') { this.shake(0.01); const z0 = def.z; this.tween(0.5, k => { def.z = z0 * (1 - k); }, ease.io).catch(() => {}); }
      else if (r === 'stop') { this.hitstop(0.1); this.flashNow(0.5, 0.3); this.sfx('clash2'); att.cur.paused = true; att.frozen = true; }
      if (o.onHit) o.onHit(i, r);
      if (!last && r !== 'stop') step(i + 1, (hits[i + 1] - hits[i]) / sp * 0.7);
    }
    if (o.hold) { await this.wait(o.hold); }
    else await until(Math.min(clip.duration - 0.25, hits[hits.length - 1] + (o.tail === undefined ? 0.55 : o.tail)));
    att.busy = false;
    if (!o.keep) { if (!att.frozen) { this.toIdle(att, 0.36); this.unaim(att, 0.4); } if (def && !def.down) this.toIdle(def, 0.36); }
  }
  // 검광: 휘두르는 동작을 닿는 순간 앞 0.26초 ~ 뒤 0.12초로 1/240초씩 돌려 보며 칼끝과 칼날 70% 지점을 인물(root) 좌표로 잰다.
  // 그리기(fx.js Arcs)는 매 프레임 지금 동작 시각까지만 보여 주므로 칼끝 바로 뒤를 따라 자라고, 인물이 움직이거나 돌아도 같이 간다.
  arc(f, clipName, hit, res) {
    const a = f.cur; if (!a || f.curName !== clipName || !f.conf.sword) return;
    const d = a.getClip().duration, h0 = a.time, st = 1 / 240, pts = [], inv = new THREE.Matrix4(), V3 = THREE.Vector3;
    f.root.updateMatrixWorld(true); inv.copy(f.root.matrixWorld).invert(); f.sampling = true; const tip0 = f.tip.clone();
    for (let t = Math.max(0, hit - 0.26); t <= Math.min(d, hit + 0.12) + 1e-6; t += st) {
      a.time = t; f.sampleIt = f.it.t + (t - h0) / (a.getEffectiveTimeScale() || 1); f.update(0);
      const root = new V3(0, 0, f.swordLen / 2).applyMatrix4(f.blade.matrixWorld);   // 칼날 뿌리
      pts.push({ t, o: f.tip.clone().lerp(root, -0.03).applyMatrix4(inv), i: root.lerp(f.tip, 0.7).applyMatrix4(inv) });
    }
    a.time = h0; f.sampling = false; f.sampleIt = undefined; f.update(0);   // 되돌린 자세에는 전환 오프셋도 다시 얹는다
    this.events.push([this.rt, 'slash', +tip0.distanceTo(f.tip).toFixed(3), this.fighters.indexOf(f), clipName]);   // 검사용: 돌려 본 뒤 자세가 제자리로 돌아왔나
    if (pts.length < 3) return;
    const stop = res === 'block' || res === 'stop' ? hit : res === 'hit' ? hit + 0.03 : hit + 0.1;   // 막히면 닿는 데서 멈춤, 맞으면 거의 바로, 빗나가면 조금 더
    this.arcs.add(f, clipName, pts, { stop, color: f.conf.trail, tail: 0.11, a: f.conf.arcA || 0.9 });
  }
  // 타격 이펙트 자리: 공격자의 칼날(맨손이면 손)이 실제로 닿은 곳. 막으면 두 칼이 만나는 곳, 맞으면 칼날이 지나간 높이의 몸 앞면.
  // 예전에는 두 사람 사이 가슴 높이에 고정해, 칼이 머리나 다리 쪽을 지날 때 엉뚱한 허공에 불꽃·먹이 찍혔다
  contact(att, def, r) {
    const V3 = THREE.Vector3, sc = def.conf.scale, armed = !!att.conf.sword;
    const A = armed ? att.base.clone() : att.bone.RightHand.getWorldPosition(new V3()), B = armed ? att.tip.clone() : A.clone();
    const bx = def.x + def.kx, useBlade = r === 'block' && def.conf.sword && def.sword.visible, C = def.base, D = def.tip, CD = useBlade ? D.clone().sub(C) : null;
    let best = null, bd = 1e9;
    for (let s = 0; s <= 16; s++) {
      const p = A.clone().lerp(B, s / 16);
      const q = useBlade ? C.clone().addScaledVector(CD, clamp(p.clone().sub(C).dot(CD) / (CD.lengthSq() || 1), 0, 1)) : new V3(bx, clamp(p.y, 0.3 * sc, 1.45 * sc), def.z);
      const d = useBlade ? p.distanceTo(q) : Math.hypot(p.x - q.x, p.z - q.z) + Math.abs(p.y - q.y) * 2;
      if (d < bd) { bd = d; best = [p, q]; }
    }
    const [p, q] = best;
    if (r === 'block') { const o = q.clone().sub(p).multiplyScalar(useBlade ? 0.25 : 0).clampLength(0, 0.12); return p.clone().add(o); }           // 막으면 들어온 칼날 위, 막는 칼 쪽으로 조금(두 칼이 딱 맞물리지 않아 가운데는 허공이 된다)
    const front = bx - att.face * 0.1 * sc;                                      // 몸 앞면(공격자 쪽)
    const x = att.face > 0 ? Math.max(Math.min(p.x, bx), front) : Math.min(Math.max(p.x, bx), front);
    return new V3(x, q.y, def.z + clamp(p.z - def.z, -0.12, 0.12));
  }
  fxCheck(att, p, kind) {   // 검사용: 이펙트가 칼날(맨손은 손)에서 얼마나 떨어졌나
    const A = att.conf.sword ? att.base : att.bone.RightHand.getWorldPosition(new THREE.Vector3()), B = att.conf.sword ? att.tip : A;
    const ab = B.clone().sub(A), t = clamp(p.clone().sub(A).dot(ab) / (ab.lengthSq() || 1), 0, 1);
    this.events.push([this.rt, 'fx', +p.distanceTo(A.clone().addScaledVector(ab, t)).toFixed(3), kind]);
  }
  // 칼이 부러진다: 칼날을 반 토막으로 바꾸고 떨어져 나간 칼끝을 공중으로 날린다
  breakSword(f, frac = 0.48) {
    const r = f.breakSword(frac); if (!r) return;
    const m = new THREE.Mesh(r.geo, r.mat); r.matrix.decompose(m.position, m.quaternion, m.scale);
    const ol = new THREE.Mesh(r.geo, new THREE.MeshBasicMaterial({ color: 0x120e0b, side: THREE.BackSide })); ol.scale.setScalar(1.06); m.add(ol);
    this.scene.add(m);
    // 내리친 힘에 밀려 부러진 사람 뒤쪽 위로 튀어 오른다(상대 얼굴 쪽으로 날아가지 않게)
    this.debris.push({ m, v: new THREE.Vector3(-f.face * (0.9 + Math.random() * 0.4), 2.9 + Math.random() * 0.5, 0.35 + Math.random() * 0.3), w: new THREE.Vector3(9 + Math.random() * 6, (Math.random() - 0.5) * 6, 7 + Math.random() * 5) });
    this.parts.burst(m.position, 26, { speed: 2.8, color: [1, 0.95, 0.8, 1], size: 0.025, ttl: 0.6, grav: 6, drag: 0.8 });
    this.events.push([this.rt, 'break', f.id]);
  }
  strikePoint(f, clip, i = 0) { const q = (cache.clips[clip].meta.pos || [])[i] || [0.6, 0.8, 0], sc = f.conf.scale; const M = cache.clips[clip].meta, r = M.rm ? M.rm[Math.round((M.hit[i] || 0) * M.fps)] * sc : 0; return new THREE.Vector3(f.x + f.face * (q[0] * sc + r), q[1] * sc, f.z + f.face * q[2] * sc); }   // 그 동작에서 칼끝이 지나갈 자리
  warp(f, x) { f.x = x; f.kx = 0; f.kv = 0; f.warped = true; }   // 화면이 가려진 사이 자리를 옮긴다
  unaim(f, d = 0.3) { const a0 = f.aim; if (a0) this.tween(d, k => { f.aim = a0 * (1 - k); }).catch(() => {}); }
  // 다음 합을 위해 자세를 푼다. 예전에는 둘 다 처음 자리로 미끄러져 돌아가 합이 끊겼다: 이제는 너무 붙었거나 벌어졌을 때만, 필요한 만큼만 간격을 맞춘다
  async reset(d = 0.4) {
    const F = this.fighters.filter(f => !f.down), mv = [];
    this.fighters.forEach(f => { if (f.frozen) f.frozen = false; this.unaim(f, d); if (Math.abs(f.z) > 0.01) { const z0 = f.z; mv.push(this.tween(d, k => { f.z = z0 * (1 - k); }, ease.io)); } });
    F.forEach(f => this.toIdle(f, 0.3));
    if (F.length === 2) {
      const [A, B] = F, s = Math.sign(B.x - A.x) || 1, gap = Math.abs(B.x + B.kx - A.x - A.kx), want = clamp(gap, 1.3, 2.3), mid = (A.x + B.x) / 2 * 0.6;   // 가운데로 조금씩 돌아와 화면에서 벗어나지 않게
      for (const [f, x] of [[A, mid - s * want / 2], [B, mid + s * want / 2]]) if (Math.abs(x - f.x) > 0.05) mv.push(this.move(f, x, clamp(Math.abs(x - f.x) / 1.4, 0.25, d + 0.15)));
    } else if (F.length === 1 && Math.abs(F[0].x - F[0].home) > 0.05) mv.push(this.move(F[0], F[0].home, d));
    await Promise.all(mv);
  }
  // ---- 숨 한 번: 화면이 느려지고 가장자리가 어두워진다. 예전의 줄어드는 고리는 눌러야 하는 버튼처럼 보이고 싸움을 끊어서 뺐다
  async breath(o = {}) {
    if (this.ctx.quick) return;
    const dur = (o.dur || 1.0) * 0.72; if (o.text) this.caption(o.text, dur + 1.2);
    this.el.classList.add('hush'); this.sfx('breath'); this.scale = 0.22; this.slowT = 99;
    try { await this.real(dur); } finally { this.el.classList.remove('hush'); this.scale = 1; this.slowT = 0; }
  }
  // 쉬지 않고 이어지는 합: 한 사람이 거두기 전에 다음 공격이 들어간다. list = [[공격자, 받는 이, 공격 옵션], …]
  async flow(list) { for (const [x, y, o] of list) await this.attack(x, y, Object.assign({ keep: true, tail: 0.1 }, o)); }
  // ---- 시작과 끝
  async intro(a, b) {
    a = this.tx(a); b = this.tx(b);
    const v = this.vs; v.innerHTML = ''; v.classList.toggle('solo', !b); v.appendChild(h('b', '', a)); if (b) { v.appendChild(h('em', '', '對')); v.appendChild(h('b', '', b)); }
    v.classList.add('on'); this.sfx('draw'); await this.real(this.ctx.reduce ? 0.9 : 1.5); v.classList.remove('on'); await this.real(0.3);
  }
  loop(now) {
    if (this.dead) return; this.raf = requestAnimationFrame(t => this.loop(t));
    if (window.__bManual) return;      // 검사 도구가 tick()을 직접 부른다
    const fast = window.__bFast || 0, real = (now - (this.last || now)) / 1000, rdt = Math.min(fast ? 0.5 : 0.05, real) * (fast || 1); this.last = now;
    if (this.paused || (this.ctx.away && this.ctx.away())) return;
    this.tick(rdt);
    // 느린 기기: 1.5초 평균 프레임이 24ms(약 42fps)보다 길면 그리는 해상도를 한 단계 낮춘다(2 → 1.5 → 1.25 → 1). 빠른 기기는 그대로
    if (!fast && this.rt > 1.2) {
      const P = this.pf || (this.pf = { t: 0, n: 0 }); P.t += Math.min(real, 0.5); P.n++;   // 실제 걸린 시간(게임 시계는 0.05초로 잘려 느린 기기를 못 알아챔)
      if (P.t > 1.5) {
        const cur = R.getPixelRatio();
        if (P.t / P.n > 0.024 && cur > 1.01) { this.dprCap = cur > 1.5 ? 1.5 : cur > 1.25 ? 1.25 : 1; this.resize(); this.events.push([this.rt, 'dpr', this.dprCap]); }
        this.pf = { t: 0, n: 0 };
      }
    }
  }
  tick(rdt, draw = true) {
    if (this.dead) return; this.rt += rdt;
    if (this.capEnd && this.rt >= this.capEnd) { this.capEnd = 0; this.cap.classList.remove('on'); }
    if (this.nameEnd && this.rt >= this.nameEnd) { this.nameEnd = 0; this.name.classList.remove('on'); }
    // 실제 시간으로 기다리는 것
    for (let i = this.waits.length - 1; i >= 0; i--) { const w = this.waits[i]; if (w.real !== undefined) { w.real -= rdt; if (w.real <= 0) { this.waits.splice(i, 1); w.res(); } } }
    if (this.slowT > 0) { this.slowT -= rdt; if (this.slowT <= 0) this.scale = 1; }
    let dt = rdt * this.scale; if (this.freeze > 0) { this.freeze -= rdt; dt = 0; }
    this.t += dt;
    for (let i = this.waits.length - 1; i >= 0; i--) { const w = this.waits[i]; if (w.at !== undefined && this.t >= w.at) { this.waits.splice(i, 1); w.res(); } }
    for (let i = this.tweens.length - 1; i >= 0; i--) { const w = this.tweens[i]; w.t += w.real ? rdt : dt; const k = Math.min(1, w.t / w.d); w.fn(w.e(k)); if (k >= 1) { this.tweens.splice(i, 1); w.res(); } }
    for (const f of this.fighters) {
      if (dt > 0) this.drive(f); f.update(dt);
      if (f.trailT > 0 && dt > 0) { f.trailT -= dt; f.gT = (f.gT || 0) - dt; if (f.gT <= 0 && !this.ctx.reduce) { f.gT = 0.045; f.ghost(this.scene); } }
      f.shadow.position.set(f.x + f.kx, 0.002, f.z);
      if (f.conf.aura && !f.down && Math.random() < 0.5 && dt > 0) this.aura(f, [1, 0.32, 0.16, 0.8], 1);
      if (f.gather && dt > 0) for (let k = 0; k < 2; k++) this.aura(f, [1, 0.25, 0.1, 0.95], 1);
    }
    this.ambient(dt);
    this.parts.update(dt, 0.12); this.bursts.update(dt, this.cam); this.arcs.update(dt);
    for (const d of this.debris) {   // 부러져 날아간 칼끝: 돌며 떨어져 바닥에 눕는다
      if (d.rest || !dt) continue;
      d.v.y -= 9.8 * dt; d.m.position.addScaledVector(d.v, dt); d.m.rotation.x += d.w.x * dt; d.m.rotation.y += d.w.y * dt; d.m.rotation.z += d.w.z * dt;
      if (d.m.position.y < 0.02 && d.v.y < 0) {
        if (d.bounce) { d.rest = true; d.m.position.y = 0.012; d.m.rotation.set(0, d.m.rotation.y, 0); d.m.rotateZ(Math.PI / 2); d.m.rotateX(Math.PI / 2); this.dust({ x: d.m.position.x, z: d.m.position.z }, 5); }
        else { d.bounce = true; d.v.multiplyScalar(0.35); d.v.y = Math.abs(d.v.y) * 0.4 + 0.6; d.w.multiplyScalar(0.5); this.sfx('clash'); }
      }
    }
    // 카메라: 목표 구도로 부드럽게, 흔들림은 금방 가라앉게
    this.follow(); this.camT.yaw += this.camSpin * rdt;
    const c = this.camS, T = this.camT, k = 1 - Math.exp(-Math.max(this.camK, this.camFast || 0) * rdt);
    for (const key of ['yaw', 'pitch', 'dist', 'tx', 'ty', 'tz', 'fov']) c[key] += (T[key] - c[key]) * k;
    this.shakeAmp *= Math.exp(-13 * rdt); this.punchV += (-260 * this.punchF - 26 * this.punchV) * rdt; this.punchF += this.punchV * rdt;
    const hh = this.ctx.reduce ? 0 : 0.006, ht = this.rt, hx = (Math.sin(ht * 1.1) + Math.sin(ht * 2.3 + 1)) * hh, hy = (Math.sin(ht * 1.4 + 2) + Math.sin(ht * 2.9)) * hh * 0.6;   // 손에 든 카메라처럼 아주 조금
    const sx = (Math.random() - .5) * this.shakeAmp + hx, sy = (Math.random() - .5) * this.shakeAmp + hy;
    this.cam.position.set(c.tx + Math.sin(c.yaw) * Math.cos(c.pitch) * c.dist + sx, c.ty + Math.sin(c.pitch) * c.dist + sy, c.tz + Math.cos(c.yaw) * Math.cos(c.pitch) * c.dist);
    this.cam.lookAt(c.tx + sx, c.ty + sy, c.tz);
    const fv = c.fov + clamp(this.punchF, -5, 3); if (Math.abs(this.cam.fov - fv) > 0.01) { this.cam.fov = fv; this.cam.updateProjectionMatrix(); }
    this.bg.style.transform = 'translate(' + (-c.yaw * 4.2 - (c.tx) * 1.6).toFixed(2) + '%,' + (c.pitch * 14 - 1).toFixed(2) + '%) scale(' + (1.04 + 0.5 / Math.max(1.2, c.dist)).toFixed(3) + ')';
    if (draw) R.render(this.scene, this.cam);
  }
  ambient(dt) {
    const k = this.arena.fx; if (k === 'none' || !dt) return;
    this.ambT = (this.ambT || 0) + dt; const rate = k === 'snow' ? 0.035 : k === 'fly' ? 0.14 : 0.09;
    while (this.ambT > rate) {
      this.ambT -= rate; const x = this.camS.tx + (Math.random() - .5) * 5, z = (Math.random() - .5) * 3.2;
      if (k === 'snow') this.parts.spawn([x, 2.1, z], [0, -0.32 - Math.random() * 0.2, 0], [1, 1, 1, 0.9], 0.016 + Math.random() * 0.02, 7, 0, 0, 1);
      else if (k === 'petal') this.parts.spawn([x, 2.0, z], [0.2, -0.3, 0], [1, 0.72, 0.78, 0.9], 0.03, 7, 0, 0, 1);
      else if (k === 'leaf') this.parts.spawn([x, 2.0, z], [0.35, -0.34, 0], [0.86, 0.5, 0.2, 0.9], 0.032, 7, 0, 0, 1);
      else if (k === 'fly') this.parts.spawn([x, 0.2 + Math.random() * 1.2, z], [(Math.random() - .5) * 0.1, (Math.random() - .5) * 0.06, 0], [0.8, 1, 0.5, 0.9], 0.022, 4, 0, 0, 1);
    }
  }
  async start() {
    this.build(); this.raf = requestAnimationFrame(t => this.loop(t));
    const cfg = this.ctx.cfg;
    await prefetch(cfg);   // 두 사람의 모델·그림·모션을 한꺼번에 받는다(순서는 아래에서 지킨다: fighters[0]이 무진)
    const a = await this.addFighter(cfg.a || 'mj', cfg.b ? -1.05 : 0, 1);
    const b = cfg.b ? await this.addFighter(cfg.b, 1.05, -1) : null;
    if (this.dead) return this.result;
    // 셰이더를 불러오는 화면 뒤에서 미리 컴파일하고 한 번 그려 둔다: 첫 검광·첫 타격·첫 프레임에 휴대폰이 0.1~0.3초 멈추던 것
    const warm = [...this.arcs.warm(), ...this.bursts.warm()].map(m => { const w = new THREE.Mesh(this.bursts.plane, m); w.frustumCulled = false; w.position.set(0, -5, 0); this.scene.add(w); return w; });
    try { if (R.compileAsync) await R.compileAsync(this.scene, this.cam); else R.compile(this.scene, this.cam); } catch (e) { R.compile(this.scene, this.cam); }
    R.render(this.scene, this.cam); warm.forEach(w => this.scene.remove(w));
    if (this.dead) return this.result;
    this.loadEl.style.opacity = 0; setTimeout(() => this.loadEl.remove(), 420);
    this.frame(b ? 'wide' : 'solo', { cut: true });
    try { await SCRIPTS[this.id](this, a, b); await this.real(0.2); }
    catch (e) { if (e !== 'stop') console.error('battle script', e); }
    return this.result;
  }
  finish(skipped) { if (this.done) return; this.done = true; if (skipped && SCRIPTS[this.id].flags) this.result.flags = SCRIPTS[this.id].flags(this); this.kill(); this.onEnd && this.onEnd(); }
  kill() {
    if (this.dead) return; this.dead = true; cancelAnimationFrame(this.raf);
    this.waits.splice(0).forEach(w => w.rej('stop')); this.tweens.splice(0).forEach(w => w.rej('stop')); 
    removeEventListener('resize', this.onResize);
    this.fighters.forEach(f => { f.mixer.stopAllAction(); f.mesh.geometry.dispose(); f.mat.dispose(); });
    this.parts.points.geometry.dispose(); this.bursts.clear(); this.arcs.clear(); this.debris.forEach(d => { this.scene.remove(d.m); d.m.geometry.dispose(); }); this.debris.length = 0;
  }
}

let current = null;
window.VNBattle = {
  play(id, ctx) {
    if (current) current.kill();
    const b = current = new Battle(id, ctx);
    if (!SCRIPTS[id]) return Promise.resolve({ flags: [] });
    return new Promise(res => {
      let ended = false; const end = () => { if (ended) return; ended = true; if (current === b) current = null; b.kill(); res(b.result); };
      b.onEnd = () => { if (ctx.wipe && !b.ctx.quick) ctx.wipe(end); else end(); };
      b.start().then(() => { if (!b.done) { b.done = true; b.onEnd(); } }).catch(e => { console.error(e); end(); });
    });
  },
  prefetch,
  stop() { if (current) { current.kill(); current = null; } },
  pause(p) { if (current) current.paused = !!p; },
  get current() { return current; },
  get renderer() { return R; },   // 검사 도구용(그리기 호출 수·삼각형 수)
};
