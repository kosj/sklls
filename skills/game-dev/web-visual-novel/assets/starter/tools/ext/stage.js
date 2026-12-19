/* ===== 3. 살아 있는 무대: 스탠딩 한 장을 격자로 휘어 숨·고개·머리카락·눈 깜박임을 만든다 (WebGL, 실패하면 2D) =====
   game.json: characters.<이름>.sprite = {set, ex:[가진 표정], side:"left|right", map:{표정:대신 쓸 표정}, blink:true, noblink:[눈 안 감는 표정], bex:[제 눈 감은 그림이 있는 표정]}
              stage_meta.<set> = {head:[cx,cy,r], neck, waist, eye:[x,y,w,h]}  (그림 높이·너비를 1로 본 좌표)
              scenes.<키>.stage = false 면 그 장면에서는 스탠딩을 숨긴다.
              sprite.mex = [입 벌린 그림이 있는 표정] → images/ch/<set>_<표정>_o.webp, stage_meta.<set>.mouth = [x,y,w,h]
              음성(v_*)이 나오는 동안 말하는 사람의 입 상자 안만 소리 크기에 따라 닫힌 입 ↔ 벌린 입으로 바꿔 그린다(립싱크).
   그림: images/ch/<set>_<표정>.webp, images/ch/<set>_blink.webp (중립 표정의 눈 감은 그림, 같은 크기), images/ch/<set>_<표정>_blink.webp (bex 표정)
   눈 감은 그림은 그 표정 그림에서 '눈만' 바꾼 것이어야 한다. 다른 표정의 눈 감은 그림을 쓰면 깜박일 때 눈썹이 그 표정으로 튄다. */
const Stage = (() => {
  let cv = $("stage"); const SPR = CFG.sprites || {}, META = CFG.stage_meta || {}, OFF = new Set(CFG.stage_off || []);
  const DEF = {head:[.5,.18,.07], neck:.26, waist:.6, eye:null};
  const FALL = {l:["s"], emb:["s"], smk:["s"], tsm:["sad","s"], cry:["sad"], wor:["sad","ser"], tir:["sad"], thk:["ser"], pan:["sur","ang"], pout:["ang","ser"], ser:["n"], sur:["n"], ang:["ser"], sad:["n"], s:["n"]};
  const pick = (sp, ex) => {
    let e = (sp.map && sp.map[ex]) || ex || "n";
    for(let g=0; g<5 && !sp.ex.includes(e); g++) e = (FALL[e]||[]).find(x=>sp.ex.includes(x)) || (FALL[e]||["n"])[0];
    return sp.ex.includes(e) ? e : "n";
  };
  const file = (set, e) => "images/ch/" + set + "_" + e + ".webp";
  let gl = null, c2 = null, prog = null, U_ = {}, nIdx = 0, raf = 0, last = 0, hidden = false, speaker = null, talker = null, lost = false;
  const tex = new Map();
  const mk = side => ({side, who:"", set:"", cur:"", a:0, ta:0, dim:1, tdim:1, A:null, B:null, K:null, mix:1, meta:DEF,
    yaw:0, vyaw:0, tyaw:0, pit:0, vpit:0, tpit:0, rol:0, vrol:0, trol:0, hair:0, vhair:0, nod:0, ph:Math.random()*4, per:3.7+Math.random()*.9,
    look:1+Math.random()*2, bl:0, blT:2+Math.random()*3, blink:false, M:null, mo:0, mt:0});
  const slots = {left: mk("left"), right: mk("right")};
  const VS = `attribute vec2 aUV; uniform vec4 uRect; uniform vec3 uHead; uniform vec2 uBody; uniform vec4 uMove; uniform vec3 uLife; uniform float uAsp; varying vec2 vUV;
void main(){ vec2 p = aUV; vUV = aUV; float neck = uBody.x, waist = uBody.y;
  float hw = 1.0 - smoothstep(neck - 0.015, neck + 0.05, p.y);
  float up = clamp((waist - p.y) / (waist - neck), 0.0, 1.0);
  p.y -= uLife.x * 0.0065 * up;
  p.x += (p.x - uHead.x) * uLife.x * 0.010 * up * (1.0 - up) * 4.0;
  p.x += uMove.x * 0.004 * up;
  vec2 d = (p - uHead.xy) * vec2(uAsp, 1.0) / uHead.z;
  float g = exp(-dot(d, d) * 0.9);
  float ang = uMove.z * hw;
  vec2 q = (p - vec2(uHead.x, neck)) * vec2(uAsp, 1.0);
  q = vec2(q.x * cos(ang) - q.y * sin(ang), q.x * sin(ang) + q.y * cos(ang));
  p = mix(p, q / vec2(uAsp, 1.0) + vec2(uHead.x, neck), hw);
  p.x += (uMove.x * 0.20 * g + uMove.x * 0.05) * uHead.z / uAsp * hw;
  p.y += (uMove.y * 0.14 * g - uLife.y * 0.05) * uHead.z * hw;
  float outer = smoothstep(0.75, 1.5, length(d)) * hw;
  float side = smoothstep(0.9, 1.8, abs(d.x)) * (1.0 - hw) * smoothstep(waist, neck, aUV.y);
  p.x += uMove.w * 0.16 * uHead.z / uAsp * (outer + side * 0.6);
  float low = smoothstep(waist, 1.0, aUV.y);
  p.x += sin(uLife.z * 1.1 + aUV.y * 7.0) * 0.0035 * low * (0.3 + abs(aUV.x - uHead.x) * 3.0);
  gl_Position = vec4(uRect.x + p.x * uRect.z, uRect.y - p.y * uRect.w, 0.0, 1.0); }`;
  const FS = `precision mediump float; varying vec2 vUV; uniform sampler2D uA, uB, uK, uM; uniform float uMix, uAlpha, uDim, uBlink, uTalk; uniform vec4 uEye, uMouth;
void main(){ vec4 c = mix(texture2D(uA, vUV), texture2D(uB, vUV), uMix);
  if(uBlink > 0.0){ vec2 e = (vUV - uEye.xy) / uEye.zw; float m = smoothstep(0.0, 0.2, e.x) * smoothstep(1.0, 0.8, e.x) * smoothstep(0.0, 0.25, e.y) * smoothstep(1.0, 0.75, e.y); c = mix(c, texture2D(uK, vUV), m * uBlink); }
  if(uTalk > 0.0){ vec2 e = (vUV - uMouth.xy) / uMouth.zw; float m = smoothstep(0.0, 0.3, e.x) * smoothstep(1.0, 0.7, e.x) * smoothstep(0.0, 0.3, e.y) * smoothstep(1.0, 0.7, e.y); c = mix(c, texture2D(uM, vUV), m * uTalk); }
  c.rgb *= uDim; gl_FragColor = c * uAlpha; }`;
  function init(){
    if(gl || c2 || !cv) return;
    try{ gl = cv.getContext("webgl", {premultipliedAlpha:true, alpha:true, antialias:true}); }catch(e){ gl = null; }
    if(!gl){ c2 = cv.getContext("2d"); return; }
    const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if(!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
    try{
      prog = gl.createProgram(); gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(prog);
      if(!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error("link");
    }catch(e){ console.warn("stage: 셰이더를 만들지 못해 스탠딩을 끕니다", e); gl = null; lost = true; return; }
    gl.useProgram(prog);
    ["uRect","uHead","uBody","uMove","uLife","uAsp","uA","uB","uK","uMix","uAlpha","uDim","uBlink","uEye","uM","uTalk","uMouth"].forEach(k => U_[k] = gl.getUniformLocation(prog, k));
    const GX = 28, GY = 38, v = [], ix = [];
    for(let y=0; y<=GY; y++) for(let x=0; x<=GX; x++) v.push(x/GX, y/GY);
    for(let y=0; y<GY; y++) for(let x=0; x<GX; x++){ const a = y*(GX+1)+x, b = a+1, c = a+GX+1, d = c+1; ix.push(a,c,b, b,c,d); }
    nIdx = ix.length;
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, "aUV"); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.STATIC_DRAW);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.uniform1i(U_.uA, 0); gl.uniform1i(U_.uB, 1); gl.uniform1i(U_.uK, 2); gl.uniform1i(U_.uM, 3);
  }
  if(cv){
    cv.addEventListener("webglcontextlost", e => { e.preventDefault(); lost = true; });
    cv.addEventListener("webglcontextrestored", () => { lost = false; gl = null; tex.forEach(o => { o.t = null; o.ready = false; o.im && up(o); }); init(); tex.forEach(o => o.im && up(o)); kick(); });
  }
  function up(o){
    if(!gl || !o.im) return;
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    try{ gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, o.im); }
    catch(e){ return to2d(); }   // file:// 로 열면 그림을 WebGL에 올릴 수 없다 → 움직임 없는 2D 그리기로
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    o.t = t; o.ready = true;
  }
  function to2d(){
    const n = cv.cloneNode(false); cv.replaceWith(n); cv = n; gl = null; c2 = cv.getContext("2d");
    tex.forEach(o => { o.t = null; if(o.im) o.ready = true; }); kick();
  }
  function T(src){
    let o = tex.get(src);
    if(o){ o.used = performance.now(); return o; }
    o = {src, t:null, im:null, ready:false, used:performance.now()}; tex.set(src, o);
    const im = new Image(); im.decoding = "async";
    im.onload = () => { o.im = im; if(gl) up(o); else o.ready = true; kick(); };
    im.onerror = () => { o.bad = true; };
    im.src = src;
    if(tex.size > 16){   // 오래 안 쓴 그림부터 버린다
      const live = new Set(); for(const k in slots){ const s = slots[k]; [s.A, s.B, s.K, s.M].forEach(x => x && live.add(x)); }
      [...tex.values()].filter(x => !live.has(x)).sort((a,b) => a.used - b.used).slice(0, tex.size - 12).forEach(x => { if(gl && x.t) gl.deleteTexture(x.t); tex.delete(x.src); });
    }
    return o;
  }
  function say(who, ex){
    if(!cv) return;
    const sp = SPR[who];
    for(const k in slots) slots[k].tdim = sp ? .5 : (who==="" ? .82 : .62);
    talker = null;
    if(!sp){ kick(); return; }
    init();
    const s = slots[sp.side==="left" ? "left" : "right"], e = pick(sp, ex), src = file(sp.set, e);
    if(s.who!==who){
      s.who = who; s.set = sp.set; s.a = 0; s.A = s.B = T(src); s.mix = 1; s.meta = Object.assign({}, DEF, META[sp.set]||{});
      s.blink = !!(sp.blink && s.meta.eye); s.noblink = sp.noblink || [];
    } else if(s.cur!==src){ s.A = s.B; s.B = T(src); s.mix = 0; }
    if(s.blink) s.K = s.noblink.includes(e) ? null : T(file(sp.set, (sp.bex||[]).includes(e) ? e + "_blink" : "blink"));   // 지금 표정의 눈 감은 그림
    s.M = (sp.mex||[]).includes(e) && s.meta.mouth ? T(file(sp.set, e + "_o")) : null;   // 이 표정의 입 벌린 그림
    s.cur = src; s.ex = e; s.ta = 1; s.tdim = 1; s.nod = 1; s.trol = (Math.random()-.5)*.03; speaker = s; talker = s; kick();
  }
  function clear(){ for(const k in slots){ slots[k].ta = 0; slots[k].gone = true; } speaker = null; kick(); }
  function hide(h){ hidden = !!h; kick(); }
  function kick(){ if(!raf && cv && view==="play") { last = performance.now(); raf = requestAnimationFrame(tick); } }
  function stop(){ cancelAnimationFrame(raf); raf = 0; }
  let cap = 2; const pf = {t: 0, n: 0};   // 해상도 상한(느리면 낮춤)과 프레임 시간 누적
  const spring = (s, x, v, t, w, dt) => { const a = w*w*(s[t]-s[x]) - 2*w*s[v]; s[v] += a*dt; s[x] += s[v]*dt; };
  function tick(now){
    raf = 0;
    const real = (now - last)/1000, dt = Math.min(.05, real); last = now;
    const W = cv.clientWidth, H = cv.clientHeight;
    if(!W || !H || view!=="play"){ return; }
    const portrait = W/H < .8, still = reduce;
    let alive = false;
    for(const k in slots){
      const s = slots[k]; if(!s.who) continue;
      const vis = hidden ? 0 : (portrait && speaker && s!==speaker ? 0 : s.ta);
      s.a += (vis - s.a) * Math.min(1, dt*7);
      if(s.gone && s.a < .01){ s.who = ""; s.gone = false; s.A = s.B = s.K = null; continue; }
      s.dim += (s.tdim - s.dim) * Math.min(1, dt*5);
      s.mix = Math.min(1, s.mix + dt*5.5);
      if(!still){
        s.look -= dt;
        if(s.look <= 0){ s.look = 2.5 + Math.random()*3.5; s.tyaw = (Math.random()-.5)*1.5 + (s.side==="left" ? .25 : -.25); s.tpit = (Math.random()-.5)*.9; s.trol = (Math.random()-.5)*.045; }
        const py = s.yaw; spring(s, "yaw", "vyaw", "tyaw", 3.2, dt); spring(s, "pit", "vpit", "tpit", 3.2, dt); spring(s, "rol", "vrol", "trol", 2.6, dt);
        const acc = (s.yaw - py)/Math.max(dt, .001);
        s.vhair += (-acc*.9 - s.hair*38 - s.vhair*5) * dt; s.hair += s.vhair*dt; s.hair = Math.max(-1.5, Math.min(1.5, s.hair));
        s.ph += dt; s.nod *= Math.exp(-dt*5);
      }
      if(s.blink){
        s.blT -= dt;
        if(s.blT <= 0){ s.blT = 2.4 + Math.random()*3.8; if(!s.noblink.includes(s.ex) && s.mix >= 1) s.blA = .15; }   // 표정이 바뀌는 중에는 깜박이지 않는다
        if(s.blA > 0){ s.blA -= dt; const t = .15 - s.blA; s.bl = t < .03 ? t/.03 : t < .10 ? 1 : Math.max(0, 1-(t-.10)/.05); } else s.bl = 0;
      }
      // 입: 소리가 커지면 열고 작아지면 닫는다(문턱을 둘로 두어 떨지 않게). 45ms 안에 바뀌어 두 입이 겹쳐 보이는 때가 짧다
      const lv = s===talker && s.M && window.voiceLevel ? window.voiceLevel() : 0;
      s.mt = lv > .3 ? 1 : lv < .16 ? 0 : s.mt;
      s.mo += (s.mt - s.mo) * Math.min(1, dt*22); if(s.mo < .01) s.mo = 0;
      if(s.a > .004 || vis > 0) alive = true;
    }
    draw(W, H, portrait, now/1000);
    // 느린 기기: 2초 평균 프레임이 24ms보다 길면 무대 해상도를 한 단계 낮춘다(2 → 1.5 → 1.25 → 1)
    pf.t += Math.min(real, .5); pf.n++;
    if(pf.t > 2){ if(pf.t/pf.n > .024 && cap > 1) cap = cap > 1.5 ? 1.5 : cap > 1.25 ? 1.25 : 1; pf.t = 0; pf.n = 0; }
    if(alive && !lost) raf = requestAnimationFrame(tick);
  }
  function rect(s, W, H, portrait){
    const h = H * (portrait ? 1.0 : 1.06), w = h * .75;
    const cx = portrait ? W*.5 : W*(s.side==="left" ? .255 : .745);
    const slide = (1 - Math.min(1, s.a)) * (s.side==="left" ? -34 : 34);
    return [cx - w/2 + slide, H - h*.985, w, h];
  }
  function draw(W, H, portrait, time){
    const dpr = Math.min(2, cap, window.devicePixelRatio || 1), pw = Math.round(W*dpr), ph = Math.round(H*dpr);
    if(cv.width!==pw || cv.height!==ph){ cv.width = pw; cv.height = ph; }
    const order = Object.values(slots).filter(s => s.who && s.a > .004 && s.B && s.B.ready).sort((a,b) => (a===speaker) - (b===speaker));
    if(c2){
      c2.clearRect(0, 0, pw, ph);
      for(const s of order){
        const r = rect(s, W, H, portrait); c2.globalAlpha = s.a; c2.filter = "brightness(" + s.dim.toFixed(2) + ")"; c2.drawImage(s.B.im, r[0]*dpr, r[1]*dpr, r[2]*dpr, r[3]*dpr);
        const mb = s.meta.mouth, M = s.M;   // 입 벌린 그림은 입 상자 안만 들어 있다
        if(M && M.ready && s.mo > .5 && mb){ const iw = M.im.naturalWidth, ih = M.im.naturalHeight; c2.drawImage(M.im, mb[0]*iw, mb[1]*ih, mb[2]*iw, mb[3]*ih, (r[0]+mb[0]*r[2])*dpr, (r[1]+mb[1]*r[3])*dpr, mb[2]*r[2]*dpr, mb[3]*r[3]*dpr); }
      }
      c2.globalAlpha = 1; c2.filter = "none"; return;
    }
    if(!gl || lost) return;
    gl.viewport(0, 0, pw, ph); gl.clearColor(0,0,0,0); gl.clear(gl.COLOR_BUFFER_BIT);
    for(const s of order){
      const r = rect(s, W, H, portrait), m = s.meta, A = s.A && s.A.ready ? s.A : s.B;
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, A.t);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, s.B.t);
      const bk = s.blink && s.K && s.K.ready && (s.bl > 0 || window.__blinkTest);
      if(bk && window.__blinkTest) s.bl = 1;   // 검사용: 눈 감은 그림을 그대로 보이게
      if(bk){ gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, s.K.t); gl.uniform4f(U_.uEye, m.eye[0], m.eye[1], m.eye[2], m.eye[3]); }
      gl.uniform1f(U_.uBlink, bk ? s.bl : 0);
      const tk = s.M && s.M.ready && s.mo > 0 && m.mouth && s.mix >= 1;
      if(tk){ gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, s.M.t); gl.uniform4f(U_.uMouth, m.mouth[0], m.mouth[1], m.mouth[2], m.mouth[3]); }
      gl.uniform1f(U_.uTalk, tk ? s.mo : 0);
      gl.uniform4f(U_.uRect, r[0]/W*2-1, 1 - r[1]/H*2, r[2]/W*2, r[3]/H*2);
      gl.uniform3f(U_.uHead, m.head[0], m.head[1], m.head[2]); gl.uniform2f(U_.uBody, m.neck, m.waist); gl.uniform1f(U_.uAsp, .75);
      const b = (s.ph % s.per)/s.per, breath = b < .4 ? .5 - .5*Math.cos(b/.4*Math.PI) : .5 + .5*Math.cos((b-.4)/.6*Math.PI);
      gl.uniform4f(U_.uMove, s.yaw*.5, s.pit*.5, s.rol, s.hair);
      gl.uniform3f(U_.uLife, reduce ? 0 : breath, s.nod, time);
      gl.uniform1f(U_.uMix, s.mix); gl.uniform1f(U_.uAlpha, Math.min(1, s.a)); gl.uniform1f(U_.uDim, s.dim);
      gl.drawElements(gl.TRIANGLES, nIdx, gl.UNSIGNED_SHORT, 0);
    }
  }
  const info = () => Object.values(slots).filter(s => s.who).map(s => ({who:s.who, ex:s.ex, a:+s.a.toFixed(2), side:s.side, mo:+s.mo.toFixed(2), mouth:!!(s.M && s.M.ready), talk:s===talker, run:!!raf, mt:s.mt}));
  const pre = who => { const sp = SPR[who]; if(sp) fetchImg(file(sp.set, "n")); };
  return {say, clear, hide, stop, kick, info, pre, off: k => OFF.has(k), has: who => !!SPR[who]};
})();
