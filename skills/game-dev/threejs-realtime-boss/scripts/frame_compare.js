#!/usr/bin/env node
// 속도 비교: 같은 장면을 이전 판과 지금 판에서 번갈아 그려 한 장 시간(중앙값)을 잰다. 정한 비율보다 느려지면 실패한다.
// 사용: node frame_compare.js --root 새판 --base 이전판 --page probe.html --scenes "idle,1 sweep,1.6" [--max 1.10] [--rounds 2]
// 다른 무거운 일과 함께 돌리지 않는다. 소프트웨어 렌더러의 수치는 실제 기기의 속도가 아니라 셰이더 부담의 비교값이다.
const { open, opt } = require('./probe.js');
async function one(root, q) { const { p, log, close } = await open(root, opt('page', 'probe.html')); if (log.length) { await close(); throw new Error(log[0]); } const [id, t] = q.split(','); const v = await p.evaluate(async ([id, t]) => { const P = window.__probe, g = P.renderer.getContext(), px = new Uint8Array(4), o = []; await P.show(id, t, {}); for (let i = 0; i < 9; i++) { const a = performance.now(); await P.step(.03); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); o.push(performance.now() - a); } return o.slice(2); }, [id, +t]); await close(); return v; }
const med = a => a.sort((x, y) => x - y)[a.length >> 1];
(async () => { const base = opt('base'), max = +opt('max', 1.10), rounds = +opt('rounds', 2); if (!base) { console.error('--base 이전 판 폴더가 필요하다'); process.exit(2); } let ok = true;
  for (const q of opt('scenes', '').split(/\s+/).filter(Boolean)) { const A = [], B = []; for (let r = 0; r < rounds; r++) { B.push(...await one(base, q)); A.push(...await one(opt('root', '.'), q)); } const a = med(A), b = med(B), k = a / b; if (k > max) ok = false; console.log(`${q}  이전 ${b.toFixed(0)}ms → 지금 ${a.toFixed(0)}ms  (${k.toFixed(2)}배)${k > max ? '  ← 느려짐' : ''}`); }
  console.log(JSON.stringify({ ok, max })); process.exit(ok ? 0 : 1); })().catch(e => { console.error(e.message); process.exit(1); });
