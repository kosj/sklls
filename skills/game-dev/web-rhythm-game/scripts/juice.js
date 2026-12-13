// juice.js — 캔버스 2D 리듬 게임용 타격감·축하 연출 모듈(의존성 없음).
// 가위바위비트(kosj/gawibawi-beat)에서 쓰던 연출을 게임 상태와 떼어 낸 것입니다.
//
// 쓰는 법
//   import { Juice } from './juice.js';
//   const fx = new Juice(ctx, { unit: 40 });          // unit: 판정 링 반지름(px). 모든 크기가 이것에 비례한다
//   fx.resize(W, H);                                   // CSS 픽셀 기준 화면 크기(캔버스 setTransform(DPR,…) 뒤)
//   // 매 프레임: 배경·노트를 그리기 전에 fx.begin(dt), 다 그린 뒤 fx.draw(dt, time), 마지막에 fx.end()
//   fx.hit(x, y, '#35e0ff', 'perfect', { combo, laneTop: 0, laneW: 120 });   // 노트를 맞혔을 때
//   fx.milestone(x, y, 50);                            // 콤보 고지(10·25·50·100…)
//   fx.streak(30, lanes);                              // PERFECT 연속 고지
//   fx.comboBreak(x, y, lost);                         // 긴 콤보가 끊겼을 때
//   fx.flyScore(x, y, '+5,128', color, target)         // 점수가 점수판으로 날아간다(target: {x, y}, 도착하면 onArrive)
//   fx.finale(kind)                                    // 'allperfect' | 'fullcombo' | 'clear' | 'fail'
//
//   (권장) 화면 전체를 덮는 번쩍임은 캔버스 위 DOM 레이어로: 매 프레임 화면 전체를 다시 칠하지 않고 불투명도만 바꾼다.
//   new Juice(ctx, { overlay: { white: elW, gold: elG, red: elR }, shakeLayer: elLayers })
//     elW = 흰 배경 div, elG/elR = radial-gradient(가운데 투명 → 가장자리 색) div. 모두 position:fixed; inset:0; pointer-events:none; opacity:0
//     shakeLayer = 캔버스 아래의 배경·카메라 레이어를 감싼 요소(흔들림·확대를 같이 받는다)
//   가위바위비트에서 배경·카메라·스포트라이트·번쩍임을 레이어로 옮겨 콤보 연출 중 프레임당 28ms → 11.5ms(폰 흉내 측정)
// 설계 원칙(레퍼런스: 리듬 게임 타격감)
//   - 한 번의 타격 = 흰 섬광(0.16s) → 충격파 링 → 방사형 불꽃 + 튀는 파편 → 레인 빛기둥 + 흔들림·확대·진동
//   - 판정이 좋을수록, 콤보 단계(피버)가 높을수록 입자 수·크기·흔들림이 커진다(feverTier)
//   - 느린 기기는 quality(0.3~1)를 낮춰 입자 수를 줄인다. shadowBlur·filter는 쓰지 않는다(폰에서 매우 느림)
//   - 화면 테두리 색 번쩍임(흰/빨강/금)은 overlay 레이어가 있으면 그 불투명도만, 없으면 미리 만든 비네트 캔버스를 drawImage로 겹친다
//   - prefers-reduced-motion이면 흔들림·확대를 끈다(reduceMotion 옵션)

export const PALETTE = ['#ff5c7a', '#ffd23f', '#35e0ff', '#8b5cff', '#5dffa9', '#ffffff'];
export const TIER_COLOR = ['#ffffff', '#35e0ff', '#ffd23f', '#ff8a3d', '#ff5ccf'];
export const feverTier = (combo) => (combo >= 100 ? 4 : combo >= 50 ? 3 : combo >= 25 ? 2 : combo >= 10 ? 1 : 0);
export const MILESTONES = [10, 25, 50, 75, 100, 150, 200, 250, 300, 400, 500];
export const easeOutBack = (p) => { const c = 2.2; p = Math.min(1, p); return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2; };

export class Juice {
  constructor(ctx, opts = {}) {
    this.ctx = ctx;
    this.unit = opts.unit || 40;
    this.quality = opts.quality || 1;
    this.reduceMotion = opts.reduceMotion ?? (typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches);
    this.vibrate = opts.vibrate ?? true;
    this.font = opts.font || '"Russo One","Black Han Sans",sans-serif';
    this.onArrive = opts.onArrive || null; // 날아간 점수가 도착했을 때(점수판을 튕기는 데 쓴다)
    this.overlay = opts.overlay || null;     // { white, gold, red }: 번쩍임을 그릴 DOM 요소(없으면 캔버스에 그린다)
    this.shakeLayer = opts.shakeLayer || null; // 흔들림·확대를 같이 받을 DOM 요소(캔버스 아래 레이어)
    this._st = new Map();
    this.W = 800; this.H = 600;
    this.reset();
  }
  reset() {
    this.rings = []; this.parts = []; this.texts = []; this.pillars = []; this.bursts = []; this.flies = [];
    this.banner = null; this.callout = null;
    this.shakeAmp = 0; this.zoom = 0; this.white = 0; this.red = 0; this.gold = 0; this.sun = 0; this.sunAt = null;
    this._vig = {};
  }
  resize(W, H) { this.W = W; this.H = H; this._vig = {}; }

  // ── 기본 재료 ──────────────────────────────────────────
  qn(n) { return Math.max(1, Math.round(n * this.quality)); }
  part(type, x, y, vx, vy, life, color, r, grav = 500) {
    this.parts.push({ type, x, y, vx, vy, life, age: 0, color, r, grav, rot: Math.random() * 6.28, vr: (Math.random() - 0.5) * 14 });
    const cap = Math.round(650 * this.quality);
    if (this.parts.length > cap) this.parts.splice(0, this.parts.length - cap);
  }
  sparks(x, y, color, n, speed = 1) { // 방사형 불꽃 줄기
    n = this.qn(n);
    for (let i = 0; i < n; i++) {
      const a = (i / n) * 6.283 + Math.random() * 0.5, v = (380 + Math.random() * 520) * speed;
      this.part('spark', x, y, Math.cos(a) * v, Math.sin(a) * v, 0.22 + Math.random() * 0.22, color, 2 + Math.random() * 2.5, 0);
    }
  }
  shards(x, y, color, n, speed = 1) { // 깨져 튀는 조각(중력)
    n = this.qn(n);
    for (let i = 0; i < n; i++) {
      const a = Math.random() * 6.283, v = (160 + Math.random() * 380) * speed;
      this.part('shard', x, y, Math.cos(a) * v, Math.sin(a) * v - 220, 0.55 + Math.random() * 0.4, color, 5 + Math.random() * 7, 1500);
    }
  }
  dots(x, y, color, n, power = 1) { // 작은 점·별
    n = this.qn(n);
    for (let i = 0; i < n; i++) {
      const a = Math.random() * 6.283, v = (120 + Math.random() * 320) * power;
      this.part(Math.random() < 0.35 ? 'star' : 'dot', x, y, Math.cos(a) * v, Math.sin(a) * v - 80, 0.45 + Math.random() * 0.4, color, 2 + Math.random() * 4);
    }
  }
  ring(x, y, color, size = 1, life = 0.45, fill = false) { this.rings.push({ x, y, color, age: 0, life, size, fill }); }
  confetti(n = 90) {
    n = this.qn(n);
    for (let i = 0; i < n; i++) {
      const left = i % 2 === 0;
      this.part('conf', left ? -10 : this.W + 10, this.H * (0.55 + Math.random() * 0.25), (left ? 1 : -1) * (250 + Math.random() * 650), -500 - Math.random() * 600, 1.8 + Math.random() * 1.2, PALETTE[i % 5], 4 + Math.random() * 5, 800);
    }
  }
  firework(x, y, color) { this.ring(x, y, color, 1.3, 0.55); this.ring(x, y, '#ffffff', 1.1, 0.25, true); this.sparks(x, y, color, 22, 1.1); this.dots(x, y, '#ffffff', 10, 1.3); }
  fireworks(n, delay = 0.15) { for (let i = 0; i < n; i++) this.bursts.push({ at: delay + i * 0.14, x: this.W * (0.1 + Math.random() * 0.8), y: this.H * (0.1 + Math.random() * 0.36), color: PALETTE[i % 5] }); }
  shake(amp) { if (!this.reduceMotion) this.shakeAmp = Math.max(this.shakeAmp, amp); }
  punchZoom(z) { if (!this.reduceMotion) this.zoom = Math.max(this.zoom, z); }
  vib(p) { if (this.vibrate && typeof navigator !== 'undefined' && navigator.vibrate) { try { navigator.vibrate(p); } catch (e) {} } }
  text(x, y, txt, color, opts = {}) { // 판정 글자: 튀어나오며 커졌다가 올라가며 사라진다
    this.texts.push({ x, y, txt, color, age: 0, life: opts.life || 0.75, size: opts.size || 1, sub: opts.sub || '', shine: !!opts.shine, chain: opts.chain || 0, rot: (Math.random() - 0.5) * 0.14 });
  }

  // ── 묶음 연출 ──────────────────────────────────────────
  // judge: 'perfect' | 'great' | 'good'. o.combo로 피버 단계를 정하고, o.laneW가 있으면 레인 빛기둥을 세운다
  hit(x, y, color, judge, o = {}) {
    const tier = feverTier(o.combo || 0), k = 1 + tier * 0.18, rk = 1 + tier * 0.08;
    const perfect = judge === 'perfect', great = judge === 'great';
    this.ring(x, y, '#ffffff', perfect ? 1.3 : 0.9, 0.16, true);
    this.ring(x, y, color, (perfect ? 1.15 : great ? 0.9 : 0.7) * rk, 0.42);
    if (perfect) this.ring(x, y, '#ffffff', 1.45 * rk, 0.5);
    this.sparks(x, y, color, perfect ? 16 : great ? 10 : 5, perfect ? 1.15 * k : 0.85);
    this.shards(x, y, color, perfect ? 9 : great ? 6 : 3, k);
    if (perfect) { this.dots(x, y, '#ffffff', 8, 1.5); this.white = Math.max(this.white, 0.07 + tier * 0.015); this.punchZoom(0.012 + tier * 0.003); }
    if (o.laneW) this.pillars.push({ x, w: o.laneW, y1: y, color, age: 0, life: perfect ? 0.4 : 0.28, a: perfect ? 0.55 : great ? 0.38 : 0.2 });
    this.shake((perfect ? 5 : great ? 3 : 1.5) * k);
    this.vib(perfect ? 18 : great ? 12 : 7);
  }
  miss(small = true) { this.red = Math.max(this.red, small ? 0.14 : 0.38); this.shake(small ? 2.5 : 8); this.vib(small ? 25 : 80); }
  milestone(x, y, combo) {
    const tier = feverTier(combo);
    const sub = combo >= 100 ? 'MAX FEVER!!!' : combo >= 50 ? 'SUPER FEVER!!' : combo >= 25 ? 'FEVER!' : 'NICE!';
    this.banner = { txt: `${combo} COMBO`, sub, age: 0, life: 1.5, tier };
    this.sun = 1; this.sunAt = { x, y }; this.white = Math.max(this.white, 0.32); this.punchZoom(0.035); this.shake(10 + tier * 3);
    this.confetti(60 + tier * 25); this.fireworks(2 + tier, 0.06);
    this.vib([30, 40, 30, 40, 70]);
  }
  streak(n, lanes = [], word) { // lanes: [{x, y, w}] 레인마다 금빛 기둥
    const lv = n >= 100 ? 3 : n >= 50 ? 2 : n >= 25 ? 1 : 0;
    this.callout = { txt: word || ['EXCELLENT!', 'AMAZING!', 'INCREDIBLE!', 'UNSTOPPABLE!'][lv], sub: `${n} PERFECTS IN A ROW`, age: 0, life: 1.25, lv };
    this.gold = Math.max(this.gold, 0.7 + lv * 0.1);
    for (const l of lanes) { this.pillars.push({ x: l.x, w: l.w, y1: l.y, color: '#ffd23f', age: 0, life: 0.7, a: 0.75 }); this.sparks(l.x, l.y, '#ffe27a', 18, 1.3); this.ring(l.x, l.y, '#ffd23f', 1.8, 0.55); }
    this.punchZoom(0.025); this.shake(7 + lv * 2); this.vib([20, 30, 20, 30, 40]);
    return lv;
  }
  comboBreak(x, y, lost) {
    this.shards(x, y, '#b9b0d9', 16, 1.2); this.dots(x, y, '#ff8fa3', 8, 1);
    this.text(x, y, 'COMBO BREAK', '#ff8fa3', { size: 0.8, sub: `${lost} combo lost` });
    this.miss(false);
  }
  flyScore(x, y, txt, color, target, big = false) { this.flies.push({ x, y, txt, color, target, big, age: 0 }); if (this.flies.length > 14) this.flies.shift(); }
  finale(kind) {
    const ap = kind === 'allperfect', fc = ap || kind === 'fullcombo', clear = fc || kind === 'clear';
    this.banner = { txt: ap ? 'ALL PERFECT!!' : fc ? 'FULL COMBO!!' : clear ? 'CLEAR!' : 'TOO BAD...', age: 0, life: 1.9, big: true, tier: fc ? 4 : clear ? 2 : 0, rainbow: ap };
    if (!clear) return;
    this.confetti(ap ? 220 : fc ? 160 : 100); this.sun = 1; this.sunAt = { x: this.W / 2, y: this.H * 0.4 };
    this.white = ap ? 0.5 : 0.3; if (fc) this.gold = 1; this.shake(fc ? 12 : 8); this.fireworks(ap ? 10 : fc ? 7 : 4);
    this.vib([40, 50, 40, 50, 90]);
  }

  // ── 매 프레임 ──────────────────────────────────────────
  // 화면 흔들림·확대를 적용한다(배경·노트를 그리기 전에). end()와 짝으로 부른다
  _css(el, prop, v) { // 값이 바뀔 때만 스타일을 쓴다
    const m = this._st.get(el) || {}; if (m[prop] === v) return;
    m[prop] = v; this._st.set(el, m); el.style[prop] = v;
  }
  begin(dt) {
    const c = this.ctx; c.save();
    let dx = 0, dy = 0, z = 1;
    if (this.shakeAmp > 0.2) { dx = (Math.random() - 0.5) * this.shakeAmp; dy = (Math.random() - 0.5) * this.shakeAmp; c.translate(dx, dy); }
    if (this.zoom > 0.0005) { z = 1 + this.zoom; c.translate(this.W / 2, this.H / 2); c.scale(z, z); c.translate(-this.W / 2, -this.H / 2); }
    if (this.shakeLayer) this._css(this.shakeLayer, 'transform', dx || dy || z !== 1 ? `translate(${dx.toFixed(1)}px,${dy.toFixed(1)}px) scale(${z.toFixed(4)})` : 'none');
    this.shakeAmp *= Math.exp(-dt * 14); this.zoom *= Math.exp(-dt * 9);
  }
  end() { this.ctx.restore(); }
  vignette(color) { // 가장자리만 색이 도는 캔버스(크기·색별로 한 번만 만든다)
    const key = color + this.W + 'x' + this.H;
    if (this._vig[key]) return this._vig[key];
    const cv = document.createElement('canvas'); cv.width = Math.max(1, this.W / 2); cv.height = Math.max(1, this.H / 2);
    const g = cv.getContext('2d'), r = Math.hypot(cv.width, cv.height) / 2;
    const gr = g.createRadialGradient(cv.width / 2, cv.height / 2, r * 0.45, cv.width / 2, cv.height / 2, r);
    gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, color);
    g.fillStyle = gr; g.fillRect(0, 0, cv.width, cv.height);
    return (this._vig[key] = cv);
  }
  draw(dt, time = 0) {
    const c = this.ctx, R = this.unit, W = this.W, H = this.H;
    for (const b of this.bursts) { b.at -= dt; if (b.at <= 0 && !b.done) { b.done = true; this.firework(b.x, b.y, b.color); } }
    this.bursts = this.bursts.filter((b) => !b.done);
    c.save(); c.globalCompositeOperation = 'lighter';
    if (this.sun > 0) { // 방사형 햇살
      const o = this.sunAt || { x: W / 2, y: H * 0.3 }, len = Math.max(W, H) * 1.2, n = 14;
      c.fillStyle = `rgba(255,220,120,${0.16 * this.sun})`; c.beginPath();
      for (let i = 0; i < n; i++) { const a = (i / n) * 6.283 + time * 0.9, w = 0.1; c.moveTo(o.x, o.y); c.lineTo(o.x + Math.cos(a - w) * len, o.y + Math.sin(a - w) * len); c.lineTo(o.x + Math.cos(a + w) * len, o.y + Math.sin(a + w) * len); c.closePath(); }
      c.fill(); this.sun = Math.max(0, this.sun - dt * 1.1);
    }
    for (const p of this.pillars) { // 레인 빛기둥
      p.age += dt; const k = 1 - p.age / p.life; if (k <= 0) continue;
      const w = p.w * (0.55 + 0.45 * k), g = c.createLinearGradient(0, 0, 0, p.y1);
      g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(1, p.color);
      c.globalAlpha = p.a * k * k; c.fillStyle = g; c.fillRect(p.x - w / 2, 0, w, p.y1);
    }
    this.pillars = this.pillars.filter((p) => p.age < p.life);
    for (const r of this.rings) { // 충격파·섬광
      r.age += dt; const p = r.age / r.life; if (p >= 1) continue;
      if (r.fill) { c.globalAlpha = (1 - p) ** 2 * 0.85; c.fillStyle = r.color; c.beginPath(); c.arc(r.x, r.y, R * (0.7 + p * 1.1) * r.size, 0, 7); c.fill(); }
      else { const e = 1 - (1 - p) ** 3; c.globalAlpha = 1 - p; c.strokeStyle = r.color; c.lineWidth = R * 0.26 * (1 - p) + 1; c.beginPath(); c.arc(r.x, r.y, R * (1 + e * 2 * r.size), 0, 7); c.stroke(); }
    }
    this.rings = this.rings.filter((r) => r.age < r.life);
    c.lineCap = 'round';
    for (const p of this.parts) { // 입자
      p.age += dt; if (p.age >= p.life) continue;
      p.vy += p.grav * dt; p.x += p.vx * dt; p.y += p.vy * dt;
      const a = Math.max(0, 1 - p.age / p.life); c.globalAlpha = a; c.fillStyle = p.color;
      if (p.type === 'spark') { p.vx *= 1 - dt * 3.5; p.vy *= 1 - dt * 3.5; c.strokeStyle = p.color; c.lineWidth = p.r * a + 0.5; c.beginPath(); c.moveTo(p.x, p.y); c.lineTo(p.x - p.vx * 0.045, p.y - p.vy * 0.045); c.stroke(); }
      else if (p.type === 'shard') { p.rot += p.vr * dt; c.save(); c.translate(p.x, p.y); c.rotate(p.rot); c.beginPath(); c.moveTo(-p.r, -p.r * 0.6); c.lineTo(p.r, 0); c.lineTo(-p.r * 0.5, p.r * 0.8); c.closePath(); c.fill(); c.restore(); }
      else if (p.type === 'conf') { p.vx *= 1 - dt * 1.2; p.rot += p.vr * dt; c.save(); c.translate(p.x, p.y); c.rotate(p.rot); c.scale(1, Math.cos(p.age * 9 + p.rot)); c.fillRect(-p.r, -p.r * 0.5, p.r * 2, p.r); c.restore(); }
      else if (p.type === 'star') { p.vx *= 0.985; c.save(); c.translate(p.x, p.y); c.rotate(p.age * 9); c.fillRect(-p.r, -p.r * 0.35, p.r * 2, p.r * 0.7); c.fillRect(-p.r * 0.35, -p.r, p.r * 0.7, p.r * 2); c.restore(); }
      else { p.vx *= 0.985; c.beginPath(); c.arc(p.x, p.y, p.r * (0.5 + a * 0.5), 0, 7); c.fill(); }
    }
    this.parts = this.parts.filter((p) => p.age < p.life && p.y < H + 40);
    c.restore();

    c.save(); c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round';
    for (const f of this.texts) { // 판정 글자
      f.age += dt; const p = f.age / f.life, sc = f.size * easeOutBack(f.age / 0.13);
      c.save(); c.translate(f.x, f.y - p * R * 0.8); c.rotate(f.rot * (1 - Math.min(1, f.age / 0.2)));
      c.globalAlpha = p < 0.6 ? 1 : Math.max(0, 1 - (p - 0.6) / 0.4);
      const fs = R * 0.66 * sc; c.font = `${fs}px ${this.font}`; c.lineWidth = R * 0.16; c.strokeStyle = 'rgba(20,8,50,.92)'; c.strokeText(f.txt, 0, 0);
      if (f.shine) { const g = c.createLinearGradient(-fs * 2, 0, fs * 2, 0), o = (time * 1.6) % 1; g.addColorStop(0, '#ffe27a'); g.addColorStop(Math.max(0.01, Math.min(0.99, o)), '#ffffff'); g.addColorStop(1, '#ff9be3'); c.fillStyle = g; } else c.fillStyle = f.color;
      c.fillText(f.txt, 0, 0);
      if (f.sub) { c.font = `${R * (f.chain ? 0.5 + Math.min(0.25, f.chain * 0.008) : 0.36)}px ${this.font}`; c.lineWidth = R * 0.11; c.strokeText(f.sub, 0, R * 0.64); c.fillStyle = f.chain >= 10 ? '#ffd23f' : '#fff3b0'; c.fillText(f.sub, 0, R * 0.64); }
      c.restore();
    }
    this.texts = this.texts.filter((f) => f.age < f.life);
    for (const f of this.flies) { // 점수: 잠깐 떠 있다가 곡선을 그리며 점수판으로
      f.age += dt; const hold = 0.16, fly = 0.38, t = f.target || { x: W - 60, y: 30 };
      let x = f.x, y = f.y - Math.min(1, f.age / hold) * R * 0.4, a = 1, fs = (f.big ? 0.5 : 0.42) * R * easeOutBack(f.age / 0.12);
      if (f.age > hold) {
        const k = Math.min(1, (f.age - hold) / fly), e = k * k, sx = f.x, sy = f.y - R * 0.4, cx = sx + (t.x - sx) * 0.2, cy = t.y + (sy - t.y) * 0.1;
        x = (1 - e) ** 2 * sx + 2 * (1 - e) * e * cx + e * e * t.x; y = (1 - e) ** 2 * sy + 2 * (1 - e) * e * cy + e * e * t.y; fs *= 1 - 0.45 * e; a = 1 - 0.3 * e;
        if (k >= 1 && !f.done) { f.done = true; if (this.onArrive) this.onArrive(f); }
      }
      c.globalAlpha = a; c.font = `${fs}px ${this.font}`; c.lineWidth = R * 0.09; c.strokeStyle = 'rgba(20,8,50,.85)'; c.strokeText(f.txt, x, y); c.fillStyle = f.color; c.fillText(f.txt, x, y);
    }
    c.globalAlpha = 1; this.flies = this.flies.filter((f) => !f.done);
    if (this.banner) { // 콤보 고지·곡 끝 배너
      const b = this.banner; b.age += dt; const p = b.age / b.life, inn = easeOutBack(b.age / 0.25), out = Math.max(0, (p - 0.8) / 0.2);
      const fs = R * (b.big ? 1.5 : 1.1) * inn, y = b.big ? H * 0.46 : H * 0.135;
      c.globalAlpha = 1 - out; c.font = `${fs}px ${this.font}`; c.lineWidth = R * 0.22; c.strokeStyle = '#2a0d5c'; c.strokeText(b.txt, W / 2, y);
      if (b.rainbow) { const tw = c.measureText(b.txt).width, g = c.createLinearGradient(W / 2 - tw / 2, 0, W / 2 + tw / 2, 0); for (let i = 0; i <= 6; i++) g.addColorStop(i / 6, `hsl(${(time * 220 + i * 55) % 360},100%,70%)`); c.fillStyle = g; }
      else c.fillStyle = TIER_COLOR[b.tier] === '#ffffff' ? '#ffe27a' : TIER_COLOR[b.tier];
      c.fillText(b.txt, W / 2, y);
      if (b.sub) { c.font = `${R * 0.55}px ${this.font}`; c.lineWidth = R * 0.12; c.strokeText(b.sub, W / 2, y + fs * 0.75); c.fillStyle = '#fff'; c.fillText(b.sub, W / 2, y + fs * 0.75); }
      c.globalAlpha = 1; if (b.age >= b.life) this.banner = null;
    }
    if (this.callout) { // PERFECT 연속 외침: 비스듬히 날아 들어왔다가 반대로 빠진다
      const o = this.callout; o.age += dt; const p = o.age / o.life, inn = Math.min(1, o.age / 0.14), out = Math.max(0, (p - 0.8) / 0.2);
      const fs = R * (1.05 + o.lv * 0.12), x = W / 2 + (1 - easeOutBack(inn)) * -W * 0.6 + out * out * W * 0.8, y = H * 0.5;
      c.save(); c.translate(x, y); c.transform(1, 0, -0.18, 1, 0, 0); c.globalAlpha = 1 - out; c.font = `${fs}px ${this.font}`;
      const tw = c.measureText(o.txt).width, g = c.createLinearGradient(0, -fs / 2, 0, fs / 2); g.addColorStop(0, '#ffffff'); g.addColorStop(0.5, '#ffe27a'); g.addColorStop(1, '#ff9a3d');
      c.fillStyle = 'rgba(40,14,80,.75)'; c.fillRect(-tw / 2 - fs * 0.5, -fs * 0.62, tw + fs, fs * 1.24 + R * 0.5);
      c.lineWidth = R * 0.2; c.strokeStyle = '#2a0d5c'; c.strokeText(o.txt, 0, 0); c.fillStyle = g; c.fillText(o.txt, 0, 0);
      c.font = `${R * 0.4}px ${this.font}`; c.lineWidth = R * 0.1; c.strokeText(o.sub, 0, fs * 0.62); c.fillStyle = '#fff3b0'; c.fillText(o.sub, 0, fs * 0.62);
      c.restore(); if (o.age >= o.life) this.callout = null;
    }
    c.restore();
    // 화면 번쩍임(흰: 좋은 판정·고지, 금: PERFECT 연속·신기록, 빨강: 미스)
    const O = this.overlay || {};
    const flash = (kind, a, paint) => { // DOM 레이어가 있으면 불투명도만, 없으면 캔버스에 칠한다
      const el = O[kind];
      if (el) this._css(el, 'opacity', a > 0.004 ? Math.min(1, a).toFixed(3) : '0');
      else if (a > 0.004) { c.globalAlpha = Math.min(1, a); paint(); }
    };
    flash('white', this.white, () => { c.fillStyle = '#fff'; c.fillRect(0, 0, W, H); });
    flash('gold', this.gold * 0.8, () => c.drawImage(this.vignette('#ffc23f'), 0, 0, W, H));
    flash('red', this.red, () => c.drawImage(this.vignette('#ff2a55'), 0, 0, W, H));
    if (this.white > 0.004) this.white *= Math.exp(-dt * 10);
    if (this.gold > 0.004) this.gold *= Math.exp(-dt * 3.2);
    if (this.red > 0.004) this.red *= Math.exp(-dt * 4);
    c.globalAlpha = 1;
  }
}
