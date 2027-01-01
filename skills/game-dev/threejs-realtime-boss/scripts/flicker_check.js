#!/usr/bin/env node
// 깜박임 검사: 장면을 조금씩 넘기며 한 장만 튀었다 돌아오는 점의 양을 재고, 재생 중에 셰이더를 새로 만들면 실패한다.
// 사용: node flicker_check.js --root site --page probe.html --scenes "idle,1 sweep,0.4" [--base 이전판폴더] [--ratio 1.35] [--size 640x360]
// --base 를 주면 이전 판보다 ratio배 넘게 나빠졌을 때 실패한다. 절대값은 장면마다 달라서 비교로만 판단한다.
// 작은 화면에서는 가는 머리카락·금테의 반짝임이 묻힌다. 그런 곳은 isolated_dots.py 로 따로 센다.
const { open, opt } = require('./probe.js');
async function run(root) {
  const [w, h] = opt('size', '640x360').split('x').map(Number), { p, log, close } = await open(root, opt('page', 'probe.html'), { w, h }), R = {};
  if (!log.length) for (const q of opt('scenes', '').split(/\s+/).filter(Boolean)) { const [id, t] = q.split(','); R[q] = await p.evaluate(async ([id, t]) => {
    const P = window.__probe, g = P.renderer.getContext(); await P.show(id, t, {}); const n0 = P.renderer.info.programs.length, F = [];
    for (let i = 0; i < 12; i++) { await P.step(.08); const W = g.drawingBufferWidth, H = g.drawingBufferHeight, a = new Uint8Array(W * H * 4); g.bindFramebuffer(g.FRAMEBUFFER, null); g.readPixels(0, 0, W, H, g.RGBA, g.UNSIGNED_BYTE, a); const l = new Float32Array(W * H); for (let k = 0; k < l.length; k++) l[k] = a[k * 4] * .3 + a[k * 4 + 1] * .59 + a[k * 4 + 2] * .11; F.push(l); }
    let s = 0, n = 0; for (let i = 1; i < F.length - 2; i++) { const [A, B, C, D] = F.slice(i - 1, i + 3); let e = 0; for (let k = 0; k < B.length; k++) { const u = B[k] - A[k], v = C[k] - B[k], x = D[k] - C[k]; if (u * v < 0 && v * x < 0) { const m = Math.min(Math.abs(u), Math.abs(v), Math.abs(x)); if (m > 5) e += m; } } s += e / B.length; n++; }
    return { flicker: s / n, shaders: P.renderer.info.programs.length - n0 }; }, [id, +t]); }
  await close(); if (log.length) { console.log('오류:', log[0]); process.exit(1); } return R;
}
(async () => { const A = await run(opt('root', '.')), base = opt('base'), B = base ? await run(base) : null, k = +opt('ratio', 1.35); let ok = Object.keys(A).length > 0;
  for (const q in A) { const a = A[q], b = B?.[q], worse = b && a.flicker > b.flicker * k + .03; if (a.shaders > 0 || worse) ok = false; console.log(`${q}  깜박임 ${a.flicker.toFixed(3)}${b ? ` (이전 ${b.flicker.toFixed(3)})` : ''}  새 셰이더 ${a.shaders}${a.shaders ? '  ← 재생 중 컴파일' : ''}${worse ? '  ← 나빠짐' : ''}`); }
  console.log(JSON.stringify({ ok })); process.exit(ok ? 0 : 1); })().catch(e => { console.error(e.message); process.exit(1); });
