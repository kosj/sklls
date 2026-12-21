/* ===== 3. 살아 있는 무대: 스탠딩 한 장을 격자로 휘어 숨·고개·머리카락·눈 깜박임을 만든다 (WebGL, 실패하면 2D) =====
   game.json: characters.<이름>.sprite = {set, ex:[가진 표정], side:"left|right", map:{표정:대신 쓸 표정}, blink:true, noblink:[눈 안 감는 표정], bex:[제 눈 감은 그림이 있는 표정]}
              stage_meta.<set> = {head:[cx,cy,r], neck, waist, eye:[x,y,w,h]}  (그림 높이·너비를 1로 본 좌표)
              scenes.<키>.stage = false 면 그 장면에서는 스탠딩을 숨긴다.
              sprite.mex = [입 벌린 그림이 있는 표정] → images/ch/<set>_<표정>_o.webp, stage_meta.<set>.mouth = [x,y,w,h]
              입 벌린 그림의 알파는 입 모양 가림이다(나머지는 투명). 음성(v_*)이 나오는 동안 소리 크기만큼 윗입술(입 상자 위에서 30%)을 기준으로
              아래로 펼쳐 덮어, 반쯤 연 입부터 다 연 입까지 이어진다(립싱크).
   sprite.hex = [웃는 눈 그림이 있는 표정] → images/ch/<set>_<표정>_happy.webp: 말하다 강세에서 가끔 0.45초 눈을 반달로 감는다(눈 상자만).
   sprite.layers = true → 파츠 셋으로 나눠 그린다(Live2D 방식, VARCO 편집으로 만든 그림):
              <set>_back.webp(얼굴·앞머리 자리를 뒷머리로 채운 몸), <set>_face.webp(rgb = 앞머리를 걷은 얼굴, 알파 = 얼굴 가림), <set>_hair.webp(앞머리만)
              얼굴은 지금 표정 그림을 얼굴 가림으로 잘라 그리고 앞머리 밑은 걷은 얼굴로 채운다. 고개를 돌리면 앞머리 > 얼굴 > 뒷머리 순으로 많이 움직여
              가려졌던 뒷머리가 드러난다.
   sprite.hw = true → images/ch/<set>_hw.webp(머리카락 지도, 흰색 = 머리카락, 작게 192×256): 앞머리는 이마보다 조금 더 돌고, 목 아래로 늘어진 머리는
              고개를 늦게 따라가며 끝으로 갈수록 크게 흔들린다. 지도는 VARCO로 머리카락만 자홍으로 칠한 편집본에서 tools/make_hairmap.py로 만든다.
   움직임: 말하는 기운(음성 소리 크기, 음성 없으면 글자 찍히는 동안의 가짜 곡선)에 맞춰 끄덕·갸웃하고, 1~3.6초마다 새 자세로
           부드럽게 옮겨 잠시 머물고, 몸은 고개를 늦게 따라가고, 머리카락은 세 갈래(앞·옆·아래)가 따로 흔들린다.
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
  let locW = -1, zeroW = null, UVS = null; const HW = new Map();   // 머리카락 무게: 인물(set)마다 격자 꼭짓점 값
  let gl = null, c2 = null, prog = null, U_ = {}, nIdx = 0, raf = 0, last = 0, hidden = false, speaker = null, talker = null, lost = false;
  const tex = new Map();
  const mk = side => ({side, who:"", set:"", cur:"", a:0, ta:0, dim:1, tdim:1, A:null, B:null, K:null, mix:1, meta:DEF,
    yaw:0, tyaw:0, pit:0, tpit:0, rol:0, vrol:0, trol:0, grol:0, lean:0, vlean:0, nod:0, ph:Math.random()*4, per:3.7+Math.random()*.9,
    hf:0, vhf:0, hs:0, vhs:0, hb:0, vhb:0, hx:0, vhx:0, hpt:0, vhpt:0, H:null, c1:0, v1:0, c2:0, v2:0, rootP:0, y0:0, p0:0, mT:1, mD:1, n1:0, nA:0, nP:0, px:0, pv:0, nz:Math.random()*50, en:0, beatT:0, low:true, talkT:0,
    look:1+Math.random()*2, bl:0, blT:2+Math.random()*3, blink:false, M:null, mo:0, Hp:null, hap:0, hapA:0, L:null});
  const slots = {left: mk("left"), right: mk("right")};
  /* 고개 돌림은 머리를 공으로 보고 휜다: 얼굴 가운데(이목구비)는 많이, 윤곽은 덜, 머리 밖(옆·뒷머리)은 더 덜 움직여 입체로 보인다.
     uMove = (좌우 yaw, 상하 pitch, 갸웃 roll, 몸 기울기 lean), uHair = (앞머리, 옆머리, 아래 머리·옷자락) 흔들림, uLife = (숨, 끄덕임, 시각) */
  const VS = `attribute vec2 aUV; attribute float aW; uniform vec4 uFol; uniform vec2 uChain; uniform vec4 uRect; uniform vec3 uHead; uniform vec2 uBody; uniform vec4 uMove; uniform vec3 uHair; uniform vec3 uLife; uniform float uAsp; uniform vec4 uDepth; varying vec2 vUV;
void main(){ vec2 p = aUV; vUV = aUV; float neck = uBody.x, waist = uBody.y, r = uHead.z;
  float hw = 1.0 - smoothstep(neck - 0.02, neck + 0.08, p.y);   // 목이 길게 휘어 턱과 목선이 끊기지 않게
  float up = clamp((waist - p.y) / (waist - neck), 0.0, 1.0);
  p.y -= uLife.x * 0.0065 * up;
  p.x += (p.x - uHead.x) * uLife.x * 0.010 * up * (1.0 - up) * 4.0;
  p.x += uMove.w * 0.10 * r / uAsp * up;
  vec2 d = (p - uHead.xy) * vec2(uAsp, 1.0) / r;
  float z = exp(-(d.x * d.x * 2.2 + d.y * d.y * 3.0));   // 이목구비 깊이: 눈·코에서 크고 윤곽·턱에서 거의 0 → 턱이 목 위에서 미끄러지지 않는다
  float top = smoothstep(uHead.y + 0.3 * r, uHead.y - 0.8 * r, p.y);   // 머리 윗부분(뒤 몸 층은 여기서 덜 움직여 옆머리가 드러난다)
  float ang = uMove.z * hw;
  vec2 q = (p - vec2(uHead.x, neck)) * vec2(uAsp, 1.0);
  q = vec2(q.x * cos(ang) - q.y * sin(ang), q.x * sin(ang) + q.y * cos(ang));
  p = mix(p, q / vec2(uAsp, 1.0) + vec2(uHead.x, neck), hw);
  float k0 = uDepth.x * mix(1.0, uDepth.w, top);
  p.x += uMove.x * (k0 + uDepth.y * z) * r / uAsp * hw + uHair.x * uDepth.z * r / uAsp * hw;
  p.y += (uMove.y * (k0 * .5 + uDepth.y * .55 * z) + uLife.y * (0.03 + 0.04 * z)) * r * hw;
  float rad = length(d), hh = aW * uFol.y;   // hh = 머리카락 무게(머리카락 지도가 없으면 0 → 머리 반지름으로 짐작)
  float outer = mix(smoothstep(0.75, 1.6, rad), hh * smoothstep(0.5, 1.3, rad), uFol.y) * hw;
  float side = smoothstep(0.9, 1.8, abs(d.x)) * (1.0 - hw) * smoothstep(waist, neck, aUV.y) * (1.0 - uFol.y);
  float low = smoothstep(waist, 1.0, aUV.y);
  p.x += (uHair.x * (1.0 - smoothstep(1.1, 1.7, rad)) + uHair.y * smoothstep(1.1, 1.7, rad)) * 0.16 * r / uAsp * outer;
  p.x += (uHair.y * 0.3 + uHair.z * 0.3 * smoothstep(neck, waist, aUV.y)) * 0.16 * r / uAsp * side;   // 어깨선까지 흔들리지 않게 작게
  // 머리카락 지도: 앞머리는 이마보다 조금 더 돌고, 목 아래로 늘어진 머리는 고개를 늦게 따라가며(uFol.x = 늦은 고개) 끝으로 갈수록 크게 흔들린다
  float L = smoothstep(neck, waist + 0.1, aUV.y), below = hh * (1.0 - hw);
  p.x += (uMove.x * 0.07 * z + uHair.x * 0.05) * hh * hw * r / uAsp;
  // 늘어진 머리카락은 세 마디 사슬(뿌리 → 가운데 uChain.x → 끝 uChain.y)로 한 덩어리처럼 휜다: 가닥 전체가 같은 때에 움직이고 끝으로 갈수록 늦고 크다.
  // (자리마다 위상이 다른 사인 물결은 아지랑이처럼 일렁여 보여 쓰지 않는다) 끝이 옆으로 가면 호를 그리며 살짝 올라간다
  float dyn = uChain.x * 2.0 * L * (1.0 - L) + uChain.y * L * L;
  p.x += below * (uFol.x * uDepth.x * (1.0 - 0.35 * L) + dyn) * r / uAsp;
  p.y -= below * dyn * dyn * 0.6 * r;
  p.x += hh * hw * smoothstep(0.5, 1.3, rad) * uChain.x * 0.5 * r / uAsp;   // 얼굴 옆 머리 가닥도 사슬 첫 마디를 따라
  p.y += below * uFol.w * uDepth.x * 0.5 * (1.0 - 0.5 * L) * r;
  p.x += uHair.z * 0.08 * r / uAsp * low * (0.3 + abs(aUV.x - uHead.x) * 3.0) * (1.0 - hh);
  gl_Position = vec4(uRect.x + p.x * uRect.z, uRect.y - p.y * uRect.w, 0.0, 1.0); }`;
  const FS = `precision mediump float; varying vec2 vUV; uniform sampler2D uA, uB, uK, uM, uH, uF, uP; uniform float uMix, uAlpha, uDim, uBlink, uTalk, uHappy, uMode; uniform vec4 uEye, uMouth;
void main(){
  if(uMode > 1.5){ vec4 t = texture2D(uP, vUV); t.rgb *= uDim; gl_FragColor = t * uAlpha; return; }   // 파츠(뒤 몸·앞머리) 그대로
  vec4 c = mix(texture2D(uA, vUV), texture2D(uB, vUV), uMix);
  if(uBlink > 0.0){ vec2 e = (vUV - uEye.xy) / uEye.zw; float m = smoothstep(0.0, 0.2, e.x) * smoothstep(1.0, 0.8, e.x) * smoothstep(0.0, 0.25, e.y) * smoothstep(1.0, 0.75, e.y); c = mix(c, texture2D(uK, vUV), m * uBlink); }
  if(uHappy > 0.0){ vec2 e = (vUV - uEye.xy) / uEye.zw; float m = smoothstep(0.0, 0.2, e.x) * smoothstep(1.0, 0.8, e.x) * smoothstep(0.0, 0.25, e.y) * smoothstep(1.0, 0.75, e.y); c = mix(c, texture2D(uH, vUV), m * uHappy); }
  if(uTalk > 0.0){ float top = uMouth.y + uMouth.w * 0.3; vec2 mu = vec2(vUV.x, top + (vUV.y - top) / (0.6 + 0.4 * uTalk));   // 60% 아래로 접으면 위아래 입술이 겹쳐 보여 60~100%만 쓴다
    vec4 o = texture2D(uM, mu); float w = smoothstep(0.04, 0.12, uTalk); c = c * (1.0 - o.a * w) + o * w; }   // 반투명으로 겹치면 입이 두 겹으로 보여 거의 켜고 끄기만 한다
  if(uMode > 0.5){ vec4 f = texture2D(uF, vUV); float hb = texture2D(uP, vUV).a;   // 얼굴 층: 얼굴 가림으로 자르고 앞머리 밑은 걷은 얼굴로
    vec3 under = f.rgb / max(f.a, 0.001), col = c.rgb / max(c.a, 0.001); c = vec4(mix(col, under, hb) * f.a, f.a); }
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
    ["uRect","uHead","uBody","uMove","uHair","uLife","uAsp","uA","uB","uK","uMix","uAlpha","uDim","uBlink","uEye","uM","uTalk","uMouth","uDepth","uH","uF","uP","uHappy","uMode","uFol","uChain"].forEach(k => U_[k] = gl.getUniformLocation(prog, k));
    const GX = 72, GY = 96, v = [], ix = [];   // 머리카락 가닥을 따라 휘도록 촘촘히(꼭짓점 사이 약 11px)
    for(let y=0; y<=GY; y++) for(let x=0; x<=GX; x++) v.push(x/GX, y/GY);
    for(let y=0; y<GY; y++) for(let x=0; x<GX; x++){ const a = y*(GX+1)+x, b = a+1, c = a+GX+1, d = c+1; ix.push(a,c,b, b,c,d); }
    nIdx = ix.length;
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, "aUV"); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    UVS = new Float32Array(v); zeroW = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, zeroW); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(UVS.length / 2), gl.STATIC_DRAW);
    locW = gl.getAttribLocation(prog, "aW"); gl.enableVertexAttribArray(locW); gl.vertexAttribPointer(locW, 1, gl.FLOAT, false, 0, 0);
    HW.forEach(o => o.buf = null);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.STATIC_DRAW);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.uniform1i(U_.uA, 0); gl.uniform1i(U_.uB, 1); gl.uniform1i(U_.uK, 2); gl.uniform1i(U_.uM, 3); gl.uniform1i(U_.uH, 4); gl.uniform1i(U_.uF, 5); gl.uniform1i(U_.uP, 6);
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
      const live = new Set(); for(const k in slots){ const s = slots[k]; [s.A, s.B, s.K, s.M, s.Hp].concat(s.L ? [s.L.back, s.L.face, s.L.hair] : []).forEach(x => x && live.add(x)); }
      [...tex.values()].filter(x => !live.has(x)).sort((a,b) => a.used - b.used).slice(0, tex.size - 12).forEach(x => { if(gl && x.t) gl.deleteTexture(x.t); tex.delete(x.src); });
    }
    return o;
  }
  /* 머리카락 지도 images/ch/<set>_hw.webp(흰색 = 머리카락)를 격자 꼭짓점마다 읽어 둔다. 못 읽으면(file:// 등) 머리 반지름으로 짐작하는 옛 방식 */
  function hairW(set){
    let o = HW.get(set); if(o) return o;
    o = {w:null, buf:null}; HW.set(set, o);
    const im = new Image();
    im.onload = () => { try{
      const c = document.createElement("canvas"), W = c.width = im.width, H = c.height = im.height, x = c.getContext("2d"); x.drawImage(im, 0, 0);
      const d = x.getImageData(0, 0, W, H).data, n = UVS.length / 2, w = new Float32Array(n), g = (i, j) => d[(Math.min(H-1, j) * W + Math.min(W-1, i)) * 4] / 255;
      for(let k=0; k<n; k++){ const u = UVS[k*2] * (W-1), v = UVS[k*2+1] * (H-1), i = Math.floor(u), j = Math.floor(v), fu = u - i, fv = v - j;
        w[k] = (g(i,j) * (1-fu) + g(i+1,j) * fu) * (1-fv) + (g(i,j+1) * (1-fu) + g(i+1,j+1) * fu) * fv; }
      o.w = w; kick(); }catch(e){} };
    im.src = "images/ch/" + set + "_hw.webp";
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
      s.H = sp.hw && gl && UVS ? hairW(sp.set) : null;
      s.L = sp.layers ? {back: T(file(sp.set, "back")), face: T(file(sp.set, "face")), hair: T(file(sp.set, "hair"))} : null;
    } else if(s.cur!==src){ s.A = s.B; s.B = T(src); s.mix = 0; }
    if(s.blink) s.K = s.noblink.includes(e) ? null : T(file(sp.set, (sp.bex||[]).includes(e) ? e + "_blink" : "blink"));   // 지금 표정의 눈 감은 그림
    s.M = (sp.mex||[]).includes(e) && s.meta.mouth ? T(file(sp.set, e + "_o")) : null;   // 이 표정의 입 벌린 그림
    s.Hp = (sp.hex||[]).includes(e) && s.meta.eye ? T(file(sp.set, e + "_happy")) : null;   // 이 표정의 웃는 눈 그림
    s.cur = src; s.ex = e; s.ta = 1; s.tdim = 1; s.nA = .45; s.nP = .14; s.trol = (Math.random()-.5)*.03; speaker = s; talker = s; kick();
  }
  function clear(){ for(const k in slots){ slots[k].ta = 0; slots[k].gone = true; } speaker = null; kick(); }
  function hide(h){ hidden = !!h; kick(); }
  let film = false, simT = 0;   // 검사용 촬영: 시계를 1/30초씩 직접 돌려 그린다(헤드리스 캡처는 실제 시간이 흘러 움직임이 빨라 보인다)
  function kick(){ if(film) return; if(!raf && cv && view==="play") { last = performance.now(); raf = requestAnimationFrame(tick); } }
  function stop(){ cancelAnimationFrame(raf); raf = 0; }
  let cap = 2; const pf = {t: 0, n: 0};   // 해상도 상한(느리면 낮춤)과 프레임 시간 누적
  const ea = s => { const a = Math.min(1, Math.max(0, s.a)); return a * a * (3 - 2 * a); };
  const spring = (s, x, v, t, w, dt, z = 1) => { const a = w*w*(s[t]-s[x]) - 2*z*w*s[v]; s[v] += a*dt; s[x] += s[v]*dt; };
  const pend = (s, x, v, w, z, f, dt) => { s[v] += (f - w*w*s[x] - 2*z*w*s[v]) * dt; s[x] += s[v]*dt; s[x] = Math.max(-1.6, Math.min(1.6, s[x])); };
  const noise = t => Math.sin(t*0.83) * .55 + Math.sin(t*1.97 + 1.3) * .3 + Math.sin(t*3.71 + 4.1) * .15;   // 쉬지 않는 잔움직임(주기가 맞지 않는 사인 셋)
  /* 말하는 기운(0~1): 음성이 나오면 소리 크기, 음성 없이 글자가 찍히는 동안은 음절처럼 오르내리는 가짜 곡선(크기 절반) */
  function energy(s, t){
    if(s!==talker) return 0;
    const v = window.voiceLevel ? window.voiceLevel() : 0;
    if(v > 0) return v;
    return typeof typing!=="undefined" && typing ? .5 * Math.max(0, Math.sin(t*27) * .6 + Math.sin(t*11.3) * .4) : 0;
  }
  /* 한 사람의 움직임 한 단계. amp = 움직임 크기(움직임 줄이기 설정이면 1/3) */
  function move(s, dt, t, amp){
    const talk = s===talker, e = energy(s, t);
    s.en += (e - s.en) * Math.min(1, dt * (e > s.en ? 25 : 8));
    if(talk && s.en > .05) s.talkT = .5; else s.talkT = Math.max(0, s.talkT - dt);
    const busy = s.talkT > 0;
    // 새 자세: 크게 옮길수록 오래(0.9~1.6초) 걸려 옮기고, 옮긴 뒤 잠시 머문다. 화면 가운데(상대 쪽)를 조금 더 본다
    s.look -= dt;
    if(s.look <= 0){
      const span = busy ? 1.2 : .8, bias = s.side==="left" ? .15 : -.15, old = s.tyaw;
      const flip = Math.random() < .7 ? -Math.sign(old - bias * amp || 1) : Math.sign(Math.random() - .5);   // 대개 반대쪽으로 고개를 옮긴다
      s.tyaw = (bias + flip * (.2 + Math.random() * .45) * span * .8) * amp;
      s.tpit = (Math.random() - .5) * (busy ? .5 : .3) * amp;
      s.trol = (Math.random() - .5) * (busy ? .07 : .04) * amp;
      s.y0 = s.yaw; s.p0 = s.pit; s.mT = 0; s.mD = Math.min(1.6, .9 + Math.abs(s.tyaw - s.yaw) * .8);
      s.look = s.mD + (busy ? .4 + Math.random() * .9 : 1.0 + Math.random() * 1.6);
      if(Math.abs(s.tyaw - old) > .5 * amp && Math.random() < .5 && s.bl === 0 && (s.blT > .3)) s.blT = .05;   // 고개를 크게 돌릴 때 같이 깜박인다
    }
    // 음절 강세: 기운이 낮았다가 올라가면 가끔 끄덕(0.5초에 한 번까지), 가끔 갸웃
    s.beatT -= dt;
    if(s.en < .25) s.low = true;
    if(s.low && s.en > .5 && s.beatT <= 0){ s.low = false; s.beatT = .5; if(Math.random() < .6){ s.nA = .3 * amp * (.6 + s.en * .6); s.nP = .12; } if(Math.random() < .25) s.trol = (Math.random() - .5) * .08 * amp; if(s.Hp && s.hapA <= 0 && Math.random() < .3) s.hapA = .45; }
    // 말이 끝나면(기운이 0이 된 지 0.5초) 고개를 바로 세운다
    if(!busy && Math.abs(s.tpit) > .15 * amp) s.tpit *= Math.exp(-dt * 2);
    const px = s.yaw + s.lean;
    // 최소 저크 곡선(10u³−15u⁴+6u⁵): 출발과 도착에서 속도·가속도가 0이라 툭 튀지 않는다. 용수철에 목표를 바로 주면 출발이 갑작스럽다
    s.mT += dt; const u = Math.min(1, s.mT / s.mD), ez = u * u * u * (10 - 15 * u + 6 * u * u);
    s.yaw = Math.max(-.85, Math.min(.85, s.y0 + (s.tyaw - s.y0) * ez)); s.pit = s.p0 + (s.tpit - s.p0) * ez;
    s.grol += (s.trol - s.grol) * (1 - Math.exp(-dt * 4)); spring(s, "rol", "vrol", "grol", 5, dt, 1);
    spring(s, "hx", "vhx", "yaw", 3.6, dt, .55); spring(s, "hpt", "vhpt", "pit", 4.2, dt, .5);   // 늘어진 머리카락이 따라가는 고개(늦고 살짝 넘침)
    // 끄덕임: 짧은 펄스를 두 번 걸러 출발·멈춤이 부드러운 혹으로(속도를 순간에 넣으면 머리가 툭 튄다)
    s.nP -= dt; const kN = 1 - Math.exp(-dt * 14); s.n1 += ((s.nP > 0 ? s.nA : 0) - s.n1) * kN; s.nod += (s.n1 - s.nod) * kN;
    s.tlean = s.yaw * .35; spring(s, "lean", "vlean", "tlean", 3.5, dt, .9);   // 몸은 고개를 0.2초쯤 늦게 1/3만큼 따라간다
    // 머리카락 세 갈래: 고개·몸이 움직인 가속도의 반대로 밀리고, 짧은 앞머리는 빨리, 긴 아래 머리·옷자락은 느리게 흔들리다 멈춘다
    const hv = ((s.yaw + s.lean) - px) / Math.max(dt, .001), acc = (hv - s.pv) / Math.max(dt, .001); s.pv = hv;
    const f = Math.max(-40, Math.min(40, -acc * .9 - s.vrol * 3));
    pend(s, "hf", "vhf", 9, .25, f, dt); pend(s, "hs", "vhs", 6, .18, f * .8, dt); pend(s, "hb", "vhb", 3.5, .22, f * .4, dt);   // 긴 머리는 느리게, 너무 오래 출렁이지 않게
    // 머리카락 사슬: 뿌리(고개를 따라 움직인 목 높이 자리)의 움직임을 6배로 키워 흔들림만 크게 보이게 하고, 가운데·끝 마디가 차례로 늦게 따라와 넘친다
    { const R = s.yaw * .06 * 6, vR = (R - s.rootP) / Math.max(dt, .001); s.rootP = R;
      const breeze = (Math.sin(s.ph * 1.3) * .6 + Math.sin(s.ph * .71 + 2) * .4) * .35;   // 바람·숨처럼 느리고 한 덩어리로
      const a1 = -25 * s.c1 - 2 * .35 * 5 * s.v1, a2 = -12 * s.c2 - 2 * .4 * 3.5 * s.v2 + breeze;
      // 마디 좌표는 '앞 마디에서 떨어진 정도': 앞 마디가 움직인 만큼 뒤 마디는 반대로 남는다
      const d1 = -vR * dt, d2 = -s.v1 * dt;
      s.v1 += a1 * dt; s.c1 += s.v1 * dt + d1; s.v2 += a2 * dt; s.c2 += s.v2 * dt + d2;
      s.c1 = Math.max(-.25, Math.min(.25, s.c1)); s.c2 = Math.max(-.3, Math.min(.3, s.c2)); }
    if(s.hapA > 0){ s.hapA -= dt; const u = .45 - s.hapA; s.hap = u < .06 ? u/.06 : u < .36 ? 1 : Math.max(0, 1 - (u - .36)/.09); } else s.hap = 0;
    s.ph += dt; s.nz += dt * (busy ? 1.4 : .8);
  }
  const cost = {t: 0, n: 0};   // 검사용: 한 프레임 계산·그리기 명령에 든 JS 시간
  function tick(now){
    raf = 0; const c0 = performance.now();
    const real = (now - last)/1000, dt = Math.min(.05, real); last = now;
    const W = cv.clientWidth, H = cv.clientHeight;
    if(!W || !H || view!=="play"){ return; }
    const portrait = W/H < .8, still = reduce;
    let alive = false;
    for(const k in slots){
      const s = slots[k]; if(!s.who) continue;
      const vis = hidden ? 0 : (portrait && speaker && s!==speaker ? 0 : s.ta);
      s.a += Math.max(-dt*3, Math.min(dt*3, vis - s.a));   // 들어오고 나가기 0.33초, 화면에는 부드러운 곡선(ea)으로
      if(s.gone && s.a < .01){ s.who = ""; s.gone = false; s.A = s.B = s.K = s.L = null; continue; }
      s.dim += (s.tdim - s.dim) * Math.min(1, dt*5);
      s.mix = Math.min(1, s.mix + dt*3);   // 표정 바꿈 0.33초(그림마다 이목구비 자리가 조금 달라 빨리 바꾸면 얼굴이 튀어 보인다)
      move(s, dt, now/1000, still ? 1/3 : (s===speaker ? 1 : .7));
      if(s.blink){
        s.blT -= dt;
        if(s.blT <= 0){ s.blT = Math.random() < .15 ? .3 : 2 + Math.random()*2.5; if(!s.noblink.includes(s.ex) && s.mix >= 1) s.blA = .15; }   // 가끔 두 번 깜박임. 표정이 바뀌는 중에는 깜박이지 않는다
        if(s.blA > 0){ s.blA -= dt; const t = .15 - s.blA; s.bl = t < .03 ? t/.03 : t < .10 ? 1 : Math.max(0, 1-(t-.10)/.05); } else s.bl = 0;
      }
      // 입: 음성 소리 크기만큼 연다(0~1, 반쯤 연 입도 된다). 열 때는 빠르게, 닫을 때는 조금 천천히
      // 음성이 없는 대사는 글자가 찍히는 동안 음절처럼 입을 여닫는다(초당 약 4번, 크기도 오르내림)
      const vo = s===talker && s.M && window.voiceLevel && typeof voice!=="undefined" && voice, tt = now/1000;
      const lv = !(s===talker && s.M) ? 0 : vo ? window.voiceLevel() : (typeof typing!=="undefined" && typing ? .55 * Math.max(0, Math.sin(tt*24) * .75 + Math.sin(tt*9.1 + 1) * .35) : 0);
      const mt = Math.min(1, Math.max(0, (lv - .1) / .45));
      s.mo += (mt - s.mo) * Math.min(1, dt * (mt > s.mo ? 30 : 16)); if(s.mo < .02) s.mo = 0;
      if(s.a > .004 || vis > 0) alive = true;
    }
    draw(W, H, portrait, now/1000); cost.t += performance.now() - c0; cost.n++;
    // 느린 기기: 2초 평균 프레임이 24ms보다 길면 무대 해상도를 한 단계 낮춘다(2 → 1.5 → 1.25 → 1)
    pf.t += Math.min(real, .5); pf.n++;
    if(pf.t > 2){ if(pf.t/pf.n > .024 && cap > 1) cap = cap > 1.5 ? 1.5 : cap > 1.25 ? 1.25 : 1; pf.t = 0; pf.n = 0; }
    if(alive && !lost && !film) raf = requestAnimationFrame(tick);
  }
  function rect(s, W, H, portrait){
    const h = H * (portrait ? 1.0 : 1.06), w = h * .75;
    const cx = portrait ? W*.5 : W*(s.side==="left" ? .255 : .745);
    const slide = (1 - ea(s)) * (s.side==="left" ? -34 : 34);
    return [cx - w/2 + slide, H - h*.985, w, h];
  }
  function draw(W, H, portrait, time){
    const dpr = Math.min(2, cap, window.devicePixelRatio || 1), pw = Math.round(W*dpr), ph = Math.round(H*dpr);
    if(cv.width!==pw || cv.height!==ph){ cv.width = pw; cv.height = ph; }
    const order = Object.values(slots).filter(s => s.who && s.a > .004 && s.B && s.B.ready).sort((a,b) => (a===speaker) - (b===speaker));
    if(c2){
      c2.clearRect(0, 0, pw, ph);
      for(const s of order){
        const r = rect(s, W, H, portrait); c2.globalAlpha = ea(s); c2.filter = "brightness(" + s.dim.toFixed(2) + ")"; c2.drawImage(s.B.im, r[0]*dpr, r[1]*dpr, r[2]*dpr, r[3]*dpr);
        const M = s.M;   // 입 벌린 그림은 입 부분만 불투명(알파 = 입 모양)
        if(M && M.ready && s.mo > .5) c2.drawImage(M.im, r[0]*dpr, r[1]*dpr, r[2]*dpr, r[3]*dpr);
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
      const n1 = noise(s.nz) * .04 * (reduce ? 1/3 : 1), n2 = noise(s.nz * 1.3 + 17) * .035 * (reduce ? 1/3 : 1);
      const P = window.__pose;   // 검사용: 자세를 고정해 끝 자세 화면을 찍는다
      if(P) gl.uniform4f(U_.uMove, P.yaw||0, P.pit||0, P.rol||0, P.lean||0); else gl.uniform4f(U_.uMove, s.yaw + n1, s.pit + n2, s.rol + n1 * .15, s.lean);
      gl.uniform3f(U_.uHair, s.hf, s.hs, s.hb);
      const Hw = s.H && s.H.w;
      if(Hw){ if(!s.H.buf){ s.H.buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, s.H.buf); gl.bufferData(gl.ARRAY_BUFFER, s.H.w, gl.STATIC_DRAW); } else gl.bindBuffer(gl.ARRAY_BUFFER, s.H.buf); }
      else gl.bindBuffer(gl.ARRAY_BUFFER, zeroW);
      gl.vertexAttribPointer(locW, 1, gl.FLOAT, false, 0, 0);
      gl.uniform4f(U_.uFol, P ? (P.yaw||0) : s.hx, Hw ? 1 : 0, 0, P ? (P.pit||0) : s.hpt);
      { const k = P ? 0 : reduce ? 1/3 : 1, c1 = P ? (P.swing||0) * .12 : s.c1 * k, c2 = P ? (P.swing||0) * .2 : s.c2 * k; gl.uniform2f(U_.uChain, c1, c1 + c2); }
      gl.uniform3f(U_.uLife, reduce ? 0 : breath, s.nod, time);
      gl.uniform1f(U_.uMix, s.mix * s.mix * (3 - 2 * s.mix)); gl.uniform1f(U_.uAlpha, ea(s)); gl.uniform1f(U_.uDim, s.dim);
      const hp = s.Hp && s.Hp.ready && s.hap > 0 && m.eye;
      if(hp){ gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, s.Hp.t); if(!bk) gl.uniform4f(U_.uEye, m.eye[0], m.eye[1], m.eye[2], m.eye[3]); }
      gl.uniform1f(U_.uHappy, hp ? s.hap : 0);
      const L = s.L, lay = L && L.back.ready && L.face.ready && L.hair.ready;
      if(!lay){ gl.uniform4f(U_.uDepth, .06, .22, 0, 1); gl.uniform1f(U_.uMode, 0); gl.drawElements(gl.TRIANGLES, nIdx, gl.UNSIGNED_SHORT, 0); continue; }
      // 파츠 셋: 뒤 몸(턱 높이는 얼굴과 같이, 머리 윗부분은 절반만) → 얼굴(윤곽은 덜, 이목구비는 더) → 앞머리(통째로 가장 많이, 앞머리 흔들림도 실음)
      gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, L.back.t); gl.uniform1f(U_.uMode, 2); gl.uniform4f(U_.uDepth, .06, 0, 0, .45); gl.drawElements(gl.TRIANGLES, nIdx, gl.UNSIGNED_SHORT, 0);
      gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, L.face.t); gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, L.hair.t);
      gl.uniform1f(U_.uMode, 1); gl.uniform4f(U_.uDepth, .06, .24, 0, 1); gl.drawElements(gl.TRIANGLES, nIdx, gl.UNSIGNED_SHORT, 0);
      gl.uniform1f(U_.uMode, 2); gl.uniform4f(U_.uDepth, .20, 0, .10, 1); gl.drawElements(gl.TRIANGLES, nIdx, gl.UNSIGNED_SHORT, 0);
    }
  }
  const info = () => Object.values(slots).filter(s => s.who).map(s => ({who:s.who, ex:s.ex, a:+s.a.toFixed(2), side:s.side, mo:+s.mo.toFixed(2), mouth:!!(s.M && s.M.ready), talk:s===talker, run:!!raf,
    yaw:+s.yaw.toFixed(3), pit:+s.pit.toFixed(3), rol:+s.rol.toFixed(3), lean:+s.lean.toFixed(3), nod:+s.nod.toFixed(3), hair:[+s.hf.toFixed(3), +s.hs.toFixed(3), +s.hb.toFixed(3)], hx:+s.hx.toFixed(3), chain:[+s.c1.toFixed(3), +s.c2.toFixed(3)], hw:!!(s.H && s.H.w), en:+s.en.toFixed(2), bl:+s.bl.toFixed(2), hap:+s.hap.toFixed(2), happy:!!(s.Hp && s.Hp.ready)}));
  const pre = who => { const sp = SPR[who]; if(sp) fetchImg(file(sp.set, "n")); };
  const filmStep = dt => { if(!film){ film = true; stop(); simT = performance.now() / 1000; } last = simT * 1000; simT += dt; tick(simT * 1000); };
  return {say, clear, hide, stop, kick, info, pre, filmStep, cost: () => { const r = cost.n ? +(cost.t/cost.n).toFixed(3) : 0; cost.t = cost.n = 0; return r; }, off: k => OFF.has(k), has: who => !!SPR[who]};
})();
