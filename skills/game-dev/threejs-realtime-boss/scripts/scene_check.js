#!/usr/bin/env node
// 장면마다 한 장씩 찍고, 셰이더 컴파일 오류·페이지 오류·검은 화면이 있으면 실패한다.
// 사용: node scene_check.js --root site --page probe.html --scenes "idle,1 sweep,1.6 idle,1,0,-9,7,0,0,7,30" --out shots [--size 960x540]
// 장면 = id,초[,눈x,눈y,눈z,보는곳x,보는곳y,보는곳z,화각]
const fs = require('fs'), path = require('path'), { open, opt } = require('./probe.js');
(async () => {
  const [w, h] = opt('size', '960x540').split('x').map(Number), out = opt('out', 'shots'), L = opt('scenes', '').split(/\s+/).filter(Boolean); if (!L.length) { console.error('--scenes 가 비었다'); process.exit(2); }
  fs.mkdirSync(out, { recursive: true }); const { p, log, close } = await open(opt('root', '.'), opt('page', 'probe.html'), { w, h }); let bad = 0;
  if (!log.length) for (let i = 0; i < L.length; i++) {
    const [id, t, ...c] = L[i].split(','); const lum = await p.evaluate(async ([id, t, c]) => { const P = window.__probe; await P.show(id, t, c.length === 7 ? { cam: c } : {}); const g = P.renderer.getContext(), W = g.drawingBufferWidth, H = g.drawingBufferHeight, a = new Uint8Array(W * H * 4); await P.step(0); g.bindFramebuffer(g.FRAMEBUFFER, null); g.readPixels(0, 0, W, H, g.RGBA, g.UNSIGNED_BYTE, a); let s = 0; for (let k = 0; k < a.length; k += 4) s += a[k] + a[k + 1] + a[k + 2]; return s / (W * H * 3); }, [id, +t, c.map(Number)]).catch(e => { log.push(L[i] + ': ' + e.message.split('\n')[0]); return -1; });
    const f = path.join(out, String(i).padStart(2, '0') + '_' + id + '.png'); await p.screenshot({ path: f }); const dark = lum >= 0 && lum < 2; if (dark) bad++; console.log(`${f}  평균 밝기 ${lum.toFixed(1)}${dark ? '  ← 검은 화면' : ''}`);
  }
  const u = [...new Set(log)]; u.slice(0, 12).forEach(x => console.log('오류:', x)); await close(); const ok = !u.length && !bad; console.log(JSON.stringify({ ok, scenes: L.length, errors: u.length, black: bad })); process.exit(ok ? 0 : 1);
})().catch(e => { console.error(e.message); process.exit(1); });
