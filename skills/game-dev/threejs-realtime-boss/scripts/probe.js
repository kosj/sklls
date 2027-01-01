// 화면 없는 브라우저로 three.js 페이지를 띄우는 공통 도구. 다른 검사 스크립트가 함께 쓴다.
// 페이지는 assets/probe_page.html 처럼 window.__probe 를 내놓아야 한다:
//   ready        준비가 끝나면 이행되는 Promise
//   show(id,t,o) 장면 id를 t초 모습으로 그린다. o.cam = [눈 x,y,z, 보는 곳 x,y,z, 화각]
//   step(dt)     dt초만큼 진행해 한 장 그린다
//   renderer     THREE.WebGLRenderer
const http = require('http'), fs = require('fs'), path = require('path');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.mp3': 'audio/mpeg', '.glb': 'model/gltf-binary', '.wasm': 'application/wasm' };
function serve(root) {
  const base = path.resolve(root);
  return new Promise(ok => { const s = http.createServer((q, r) => { const f = path.join(base, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(base)) { r.writeHead(403); return r.end(); } fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }); s.listen(0, '127.0.0.1', () => ok(s)); });
}
// 그래픽 카드가 없는 곳에서도 WebGL2가 켜지게 하는 옵션(SwiftShader). 속도는 실제 기기와 다르니 '이전과 지금의 비교'에만 쓴다.
const ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];
async function open(root, page, { w = 960, h = 540, timeout = 90000 } = {}) {
  const { chromium } = require('playwright'); const srv = await serve(root), b = await chromium.launch({ args: ARGS }), p = await (await b.newContext({ viewport: { width: w, height: h } })).newPage(), log = [];
  p.on('pageerror', e => log.push('페이지 오류: ' + e.message)); p.on('console', m => { if (m.type() === 'error' || /Shader Error|ERROR: \d+:\d+|program not valid/.test(m.text())) log.push(m.text().slice(0, 600)); });
  const close = async () => { await b.close(); srv.close(); };
  try { await p.goto(`http://127.0.0.1:${srv.address().port}/${page}`, { timeout }); await p.waitForFunction(() => window.__probe, null, { timeout }); await p.evaluate(ms => Promise.race([window.__probe.ready, new Promise((_, no) => setTimeout(() => no(new Error('준비 시간 초과')), ms))]), timeout); } catch (e) { log.push('준비 실패: ' + e.message.split('\n')[0]); }
  return { p, log, close };
}
const opt = (name, def) => { const i = process.argv.indexOf('--' + name); return i < 0 ? def : process.argv[i + 1]; };
module.exports = { open, opt, serve };
