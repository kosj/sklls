/* ===== 3. 살아 있는 무대: 스탠딩을 컷아웃(뒤 머리카락 → 몸 → 머리·앞 머리카락)으로 나눠 부위를 통째로 움직인다 (WebGL, 실패하면 2D) =====
   그림 한 장을 격자로 휘면 얼굴·옷 무늬가 늘었다 줄었다 해서 물결처럼 일렁여 보인다. 그래서 얼굴과 옷은 절대 휘지 않고(이동·회전만),
   휘는 것은 머리카락 층뿐이다. 머리카락이 비킨 자리에는 몸 판(머리카락을 걷은 그림)이 보인다.
   game.json: characters.<이름>.sprite = {set, ex:[가진 표정], side:"left|right", map:{표정:대신 쓸 표정}, blink:true, noblink:[눈 안 감는 표정], bex:[제 눈 감은 그림이 있는 표정]}
              stage_meta.<set> = {head:[cx,cy,r], neck, waist, eye:[x,y,w,h]}  (그림 높이·너비를 1로 본 좌표)
              scenes.<키>.stage = false 면 그 장면에서는 스탠딩을 숨긴다.
              sprite.mex = [입 벌린 그림이 있는 표정] → images/ch/<set>_<표정>_o.webp, stage_meta.<set>.mouth = [x,y,w,h]
              입 벌린 그림의 알파는 입 모양 가림이다(나머지는 투명). 음성(v_*)이 나오는 동안 소리 크기만큼 윗입술(입 상자 위에서 30%)을 기준으로
              아래로 펼쳐 덮어, 반쯤 연 입부터 다 연 입까지 이어진다(립싱크).
   sprite.hex = [웃는 눈 그림이 있는 표정] → images/ch/<set>_<표정>_happy.webp: 말하다 강세에서 가끔 0.45초 눈을 반달로 감는다(눈 상자만).
   sprite.cut = true → <set>_body.webp(머리와 늘어진 머리카락을 걷은 몸, 목은 턱 밑까지), <set>_cut.webp(흑백 두 칸: 왼쪽 = 몸 앞에 그릴 머리·머리카락 가림,
              오른쪽 = 몸 뒤에 그릴 머리카락 가림). VARCO 편집본에서 tools/make_cutout.py로 만든다. 없으면 한 장을 통째로 아주 조금만 움직인다.
   움직임: 대사가 시작될 때 표정에 맞는 자세(고개 기울기·숙임, 몸 기울기)로 한 번 옮겨 그대로 머물고(최소 저크 곡선), 말하는 중에는 가끔 끄덕인다.
           쉬는 동안은 숨과 5~9초에 한 번의 무게 옮기기뿐이다. 늘어진 머리카락은 머리를 따라 늦게 와서 넘쳤다 멈춘다(두 마디 진자, 왼쪽·오른쪽 따로).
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
    P:{x:0,y:0,r:0,t:0,b:0}, F:{x:0,y:0,r:0,t:0,b:0}, G:{x:0,y:0,r:0,t:0,b:0}, mT:1, mD:1, ph:Math.random()*4, per:3.9+Math.random()*.9,
    nod:0, n1:0, nA:0, nP:0, en:0, beatT:0, low:true, talkT:0, hr:null,
    look:4+Math.random()*4, bl:0, blT:2+Math.random()*3, blink:false, M:null, mo:0, Hp:null, hap:0, hapA:0, L:null});
  const slots = {left: mk("left"), right: mk("right")};
  /* 부위 움직임(그림 높이를 1로 본 단위, x는 가로세로비를 곱한 좌표라 회전해도 찌그러지지 않는다)
     uHd = (머리 옮김 x, y, 갸웃, 얼굴 돌림), uBd = (몸 기울기, 숨), uHr = (왼쪽 머리카락 가운데·끝, 오른쪽 가운데·끝이 뿌리에서 벗어난 거리)
     uPart: 0 몸 판, 1 머리·머리카락 층, 2 나누지 않은 한 장 */
  const VS = `attribute vec2 aUV; uniform vec4 uRect; uniform vec3 uHead; uniform vec2 uBody; uniform vec4 uHd; uniform vec2 uBd; uniform vec4 uHr; uniform float uAsp, uPart; varying vec2 vUV;
void main(){ vUV = aUV; vec2 P = vec2(aUV.x * uAsp, aUV.y); float neck = uBody.x, waist = uBody.y, r = uHead.z;
  vec2 piv = vec2(uHead.x * uAsp, neck);
  float up = 1.0 - smoothstep(neck + 0.03, waist, P.y);                 // 숨: 가슴 위만 통째로 오르내린다
  if(uPart > 0.5){
    vec2 q = vec2(P.x, min(P.y, neck)) - piv; float c = cos(uHd.z), s = sin(uHd.z);
    vec2 d = vec2(q.x * c - q.y * s, q.x * s + q.y * c) - q + uHd.xy;   // 머리: 이동 + 목을 축으로 한 회전(단단하게)
    vec2 e = (P - vec2(uHead.x * uAsp, uHead.y)) / r;
    d.x += uHd.w * 0.05 * r * exp(-(e.x * e.x * 1.6 + e.y * e.y * 1.6));  // 고개 돌리는 느낌: 이목구비만 아주 조금(3px 안쪽)
    float t = clamp((P.y - neck) / 0.46, 0.0, 1.0);                      // 목 아래로 늘어진 머리카락: 끝으로 갈수록 머리를 덜 따라가고 진자로 흔들린다
    if(uPart > 1.5) d *= 1.0 - smoothstep(neck - 0.03, neck + 0.07, P.y);
    else { d.x *= 1.0 - 0.6 * t; d.y *= 1.0 - smoothstep(0.0, 0.14, t);   // 어깨에 얹힌 머리카락은 고개를 숙여도 내려가지 않는다
      float sd = smoothstep(-0.4 * r, 0.4 * r, P.x - piv.x); vec2 ch = mix(uHr.xy, uHr.zw, sd);
      float w = ch.x * 2.0 * t * (1.0 - t) + ch.y * t * t; d.x += w; d.y -= w * w * 1.2; }
    P += d; }
  P.y -= uBd.y * 0.0048 * up;
  vec2 o = vec2(0.5 * uAsp, 1.12), m = P - o; float cb = cos(uBd.x), sb = sin(uBd.x);
  P = o + vec2(m.x * cb - m.y * sb, m.x * sb + m.y * cb);                // 몸 기울기: 화면 아래를 축으로 전체가 단단하게
  gl_Position = vec4(uRect.x + P.x / uAsp * uRect.z, uRect.y - P.y * uRect.w, 0.0, 1.0); }`;
  const FS = `precision mediump float; varying vec2 vUV; uniform sampler2D uA, uB, uK, uM, uH, uC, uP; uniform float uMix, uAlpha, uDim, uBlink, uTalk, uLip, uHappy, uMode; uniform vec4 uEye, uMouth;
void main(){
  // uMode: 0 그대로, 1 몸 판, 2 앞(머리 + 옷 위 머리카락), 3 뒤 머리카락
  if(uMode > 0.5 && uMode < 1.5){ vec4 t = texture2D(uP, vUV); t.rgb *= uDim; gl_FragColor = t * uAlpha; return; }
  float k = uMode < 0.5 ? 1.0 : texture2D(uC, vec2(vUV.x * 0.5 + (uMode > 2.5 ? 0.5 : 0.0), vUV.y)).r;
  if(k < 0.004) discard;
  vec4 c = mix(texture2D(uA, vUV), texture2D(uB, vUV), uMix);
  if(uBlink > 0.0){ vec2 e = (vUV - uEye.xy) / uEye.zw; float m = smoothstep(0.0, 0.2, e.x) * smoothstep(1.0, 0.8, e.x) * smoothstep(0.0, 0.25, e.y) * smoothstep(1.0, 0.75, e.y); c = mix(c, texture2D(uK, vUV), m * uBlink); }
  if(uHappy > 0.0){ vec2 e = (vUV - uEye.xy) / uEye.zw; float m = smoothstep(0.0, 0.2, e.x) * smoothstep(1.0, 0.8, e.x) * smoothstep(0.0, 0.25, e.y) * smoothstep(1.0, 0.75, e.y); c = mix(c, texture2D(uH, vUV), m * uHappy); }
  if(uTalk > 0.0){ float top = uLip; vec2 mu = vec2(vUV.x, top + (vUV.y - top) / (0.6 + 0.4 * uTalk));   // 다문 입술 선(uLip)을 축으로 접는다. 60% 아래로 접으면 위아래 입술이 겹쳐 보여 60~100%만 쓴다
    vec4 o = texture2D(uM, mu); float w = smoothstep(0.04, 0.12, uTalk); c = c * (1.0 - o.a * w) + o * w; }   // 반투명으로 겹치면 입이 두 겹으로 보여 거의 켜고 끄기만 한다
  c *= k;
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
    ["uRect","uHead","uBody","uHd","uBd","uHr","uAsp","uPart","uA","uB","uK","uMix","uAlpha","uDim","uBlink","uEye","uM","uTalk","uLip","uMouth","uH","uC","uP","uHappy","uMode"].forEach(k => U_[k] = gl.getUniformLocation(prog, k));
    const GX = 24, GY = 64, v = [], ix = [];   // 머리카락 층이 부드럽게 휠 만큼만
    for(let y=0; y<=GY; y++) for(let x=0; x<=GX; x++) v.push(x/GX, y/GY);
    for(let y=0; y<GY; y++) for(let x=0; x<GX; x++){ const a = y*(GX+1)+x, b = a+1, c = a+GX+1, d = c+1; ix.push(a,c,b, b,c,d); }
    nIdx = ix.length;
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, "aUV"); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.STATIC_DRAW);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.uniform1i(U_.uA, 0); gl.uniform1i(U_.uB, 1); gl.uniform1i(U_.uK, 2); gl.uniform1i(U_.uM, 3); gl.uniform1i(U_.uH, 4); gl.uniform1i(U_.uC, 5); gl.uniform1i(U_.uP, 6);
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
      const live = new Set(); for(const k in slots){ const s = slots[k]; [s.A, s.B, s.K, s.M, s.Hp].concat(s.L ? [s.L.body, s.L.cut] : []).forEach(x => x && live.add(x)); }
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
      s.L = sp.cut ? {body: T(file(sp.set, "body")), cut: T(file(sp.set, "cut"))} : null; s.fresh = true;
    } else if(s.cur!==src){ s.A = s.B; s.B = T(src); s.mix = 0; }
    if(s.blink) s.K = s.noblink.includes(e) ? null : T(file(sp.set, (sp.bex||[]).includes(e) ? e + "_blink" : "blink"));   // 지금 표정의 눈 감은 그림
    s.M = (sp.mex||[]).includes(e) && s.meta.mouth ? T(file(sp.set, e + "_o")) : null;   // 이 표정의 입 벌린 그림
    s.Hp = (sp.hex||[]).includes(e) && s.meta.eye ? T(file(sp.set, e + "_happy")) : null;   // 이 표정의 웃는 눈 그림
    act(s, e, s.fresh || s.ex!==e || Math.random() < .5); s.fresh = false;
    for(const k in slots){ const o = slots[k]; if(o!==s && o.who && speaker!==s) listen(o); }   // 말하는 사람이 바뀌면 듣는 사람이 그쪽으로 고개를 조금 돌린다
    s.cur = src; s.ex = e; s.ta = 1; s.tdim = 1; speaker = s; talker = s; kick();
  }
  function clear(){ for(const k in slots){ slots[k].ta = 0; slots[k].gone = true; } speaker = null; kick(); }
  function hide(h){ hidden = !!h; kick(); }
  let film = false, simT = 0;   // 검사용 촬영: 시계를 1/30초씩 직접 돌려 그린다(헤드리스 캡처는 실제 시간이 흘러 움직임이 빨라 보인다)
  function kick(){ if(film) return; if(!raf && cv && view==="play") { last = performance.now(); raf = requestAnimationFrame(tick); } }
  function stop(){ cancelAnimationFrame(raf); raf = 0; }
  let cap = 2; const pf = {t: 0, n: 0};   // 해상도 상한(느리면 낮춤)과 프레임 시간 누적
  const ea = s => { const a = Math.min(1, Math.max(0, s.a)); return a * a * (3 - 2 * a); };
  /* 자세: x,y = 머리 옮김(머리 반지름 단위), r = 갸웃(라디안), t = 얼굴 돌림(-1~1), b = 몸 기울기(라디안). 가운데(상대) 쪽이 + 다 */
  const POSE = {
    n:[.06,.03,.010,.25,.005], s:[.08,.02,.024,.35,.008], l:[.09,0,.028,.4,.010], smk:[.02,-.02,-.026,-.2,-.007], ser:[.07,.08,0,.3,.009], ang:[.12,.11,-.012,.5,.016],
    sad:[-.02,.17,.024,-.25,-.005], cry:[-.04,.20,.028,-.35,-.008], tsm:[.03,.12,.028,.15,.004], sur:[-.07,-.04,-.010,.1,-.015], emb:[-.05,.13,.030,-.45,-.007], pan:[-.06,0,-.014,.1,-.013]};
  function go(s, p, d){ const k = reduce ? .4 : 1; s.F = Object.assign({}, s.P); const m = s.side==="left" ? 1 : -1;
    s.G = {x:p[0]*m*k, y:p[1]*k, r:p[2]*m*k, t:p[3]*m*k, b:p[4]*m*k}; s.mT = 0;
    const far = Math.abs(s.G.x - s.F.x) * 2 + Math.abs(s.G.y - s.F.y) * 2 + Math.abs(s.G.r - s.F.r) * 12 + Math.abs(s.G.b - s.F.b) * 30;
    s.mD = d || Math.min(1.5, .75 + far * .55); s.look = s.mD + 4.5 + Math.random() * 4; }
  const jit = (p, a) => [p[0] + (Math.random()-.5)*.06*a, p[1] + (Math.random()-.5)*.06*a, p[2] + (Math.random()-.5)*.018*a, p[3] + (Math.random()-.5)*.4*a, p[4] + (Math.random()-.5)*.009*a];
  function act(s, e, move){ if(move) go(s, jit(POSE[e] || POSE.n, 1), e==="sur" || e==="pan" ? .5 : 0); s.nA = .11; s.nP = .16; }   // 대사 첫머리: 자세를 잡고 살짝 끄덕
  function listen(s){ const p = POSE[s.ex] || POSE.n; go(s, jit([p[0]*.5 + .05, p[1]*.6 + .03, p[2]*.6, .35, p[4]*.5], .5), 1.2); }
  /* 말하는 기운(0~1): 음성이 나오면 소리 크기, 음성 없이 글자가 찍히는 동안은 음절처럼 오르내리는 가짜 곡선(크기 절반) */
  function energy(s, t){
    if(s!==talker) return 0;
    const v = window.voiceLevel ? window.voiceLevel() : 0;
    if(v > 0) return v;
    return typeof typing!=="undefined" && typing ? .5 * Math.max(0, Math.sin(t*27) * .6 + Math.sin(t*11.3) * .4) : 0;
  }
  /* 한 사람의 움직임 한 단계. amp = 움직임 크기(움직임 줄이기 설정이면 1/3) */
  function move(s, dt, t){
    const talk = s===talker, e = energy(s, t);
    s.en += (e - s.en) * Math.min(1, dt * (e > s.en ? 25 : 8));
    if(talk && s.en > .05) s.talkT = .5; else s.talkT = Math.max(0, s.talkT - dt);
    // 쉬는 동안: 5~9초에 한 번, 지금 자세에서 조금만 무게를 옮긴다
    s.look -= dt; if(s.look <= 0 && s.talkT <= 0) go(s, jit(POSE[s.ex] || POSE.n, .9), 1.5);
    // 말하는 중: 강세에서 가끔 끄덕(1.5초에 한 번까지)
    s.beatT -= dt; if(s.en < .25) s.low = true;
    if(s.low && s.en > .5 && s.beatT <= 0){ s.low = false; s.beatT = 1.5; if(Math.random() < .55){ s.nA = .09; s.nP = .14; } if(s.Hp && s.hapA <= 0 && Math.random() < .3) s.hapA = .45; }
    // 최소 저크 곡선(10u³−15u⁴+6u⁵): 천천히 출발해 천천히 멈춘다
    s.mT += dt; const u = Math.min(1, s.mT / s.mD), ez = u * u * u * (10 - 15 * u + 6 * u * u);
    for(const k in s.P) s.P[k] = s.F[k] + (s.G[k] - s.F[k]) * ez;
    // 끄덕임: 짧은 펄스를 두 번 걸러 부드러운 혹으로
    s.nP -= dt; const kN = 1 - Math.exp(-dt * 11); s.n1 += ((s.nP > 0 ? s.nA : 0) - s.n1) * kN; s.nod += (s.n1 - s.nod) * kN;
    s.ph += dt;
    // 늘어진 머리카락: 뿌리(목 높이에서 머리가 옮긴 거리)를 가운데 마디가, 가운데를 끝 마디가 늦게 따라온다. 왼쪽·오른쪽은 길이가 달라 박자가 조금 다르다
    const R = s.P.x * s.meta.head[2] + s.P.b * (1.12 - s.meta.neck) + s.P.r * .06;
    if(!s.hr) s.hr = [0,1].map(() => ({m:R, vm:0, e:R, ve:0}));
    s.hr.forEach((h, i) => { const w1 = i ? 5.6 : 6.1, w2 = i ? 3.9 : 4.3, n = Math.max(1, Math.ceil(dt / .017)), q = dt / n;
      const air = (Math.sin(s.ph * .9 + i * .7) + .5 * Math.sin(s.ph * 1.55 + 2 + i)) * .0016;   // 공기: 느리고 한 덩어리로
      for(let k=0; k<n; k++){ h.vm += (w1*w1*(R - h.m) - 2*.42*w1*h.vm) * q; h.m += h.vm * q; h.ve += (w2*w2*(h.m + air - h.e) - 2*.34*w2*h.ve) * q; h.e += h.ve * q; } });
    s.hv = s.hr.map(h => { const g = reduce ? .6 : 1.7, c = v => Math.max(-.05, Math.min(.05, v * g)); return [c(h.m - R), c(h.e - R)]; });
    if(s.hapA > 0){ s.hapA -= dt; const u = .45 - s.hapA; s.hap = u < .06 ? u/.06 : u < .36 ? 1 : Math.max(0, 1 - (u - .36)/.09); } else s.hap = 0;
  }
  const cost = {t: 0, n: 0};   // 검사용: 한 프레임 계산·그리기 명령에 든 JS 시간
  function tick(now){
    raf = 0; const c0 = performance.now();
    const real = (now - last)/1000, dt = Math.min(.05, real); last = now;
    const W = cv.clientWidth, H = cv.clientHeight;
    if(!W || !H || view!=="play"){ return; }
    const portrait = W/H < .8;
    let alive = false;
    for(const k in slots){
      const s = slots[k]; if(!s.who) continue;
      const vis = hidden ? 0 : (portrait && speaker && s!==speaker ? 0 : s.ta);
      s.a += Math.max(-dt*3, Math.min(dt*3, vis - s.a));   // 들어오고 나가기 0.33초, 화면에는 부드러운 곡선(ea)으로
      if(s.gone && s.a < .01){ s.who = ""; s.gone = false; s.A = s.B = s.K = s.L = null; continue; }
      s.dim += (s.tdim - s.dim) * Math.min(1, dt*5);
      s.mix = Math.min(1, s.mix + dt*3);   // 표정 바꿈 0.33초(그림마다 이목구비 자리가 조금 달라 빨리 바꾸면 얼굴이 튀어 보인다)
      move(s, dt, now/1000);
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
      s.mo += (mt - s.mo) * Math.min(1, dt * (mt > s.mo ? 30 : 16)); if(s.mo < .02) s.mo = 0; if(window.__mouthTest != null) s.mo = window.__mouthTest;   // 검사용: 입 여는 정도를 고정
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
      gl.uniform1f(U_.uTalk, tk ? s.mo : 0); if(tk) gl.uniform1f(U_.uLip, (m.lip && m.lip[s.ex]) || m.mouth[1] + m.mouth[3] * .45);   // 다문 입술 선을 축으로 접어야 다문 선이 입 그림 밑으로 드러나지 않는다
      gl.uniform4f(U_.uRect, r[0]/W*2-1, 1 - r[1]/H*2, r[2]/W*2, r[3]/H*2);
      gl.uniform3f(U_.uHead, m.head[0], m.head[1], m.head[2]); gl.uniform2f(U_.uBody, m.neck, m.waist); gl.uniform1f(U_.uAsp, .75);
      const b = (s.ph % s.per)/s.per, breath = b < .4 ? .5 - .5*Math.cos(b/.4*Math.PI) : .5 + .5*Math.cos((b-.4)/.6*Math.PI);
      const T_ = window.__pose, p = T_ || s.P, hv = T_ ? [[(T_.swing||0)*.6, T_.swing||0], [(T_.swing||0)*.6, T_.swing||0]] : s.hv || [[0,0],[0,0]], R = m.head[2];   // __pose: 검사용으로 자세를 고정
      gl.uniform4f(U_.uHd, (p.x||0) * R, ((p.y||0) + (T_ ? 0 : s.nod)) * R, p.r||0, p.t||0); gl.uniform2f(U_.uBd, p.b||0, reduce ? 0 : breath);
      gl.uniform4f(U_.uHr, hv[0][0], hv[0][1], hv[1][0], hv[1][1]);
      gl.uniform1f(U_.uMix, s.mix * s.mix * (3 - 2 * s.mix)); gl.uniform1f(U_.uAlpha, ea(s)); gl.uniform1f(U_.uDim, s.dim);
      const hp = s.Hp && s.Hp.ready && s.hap > 0 && m.eye;
      if(hp){ gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, s.Hp.t); if(!bk) gl.uniform4f(U_.uEye, m.eye[0], m.eye[1], m.eye[2], m.eye[3]); }
      gl.uniform1f(U_.uHappy, hp ? s.hap : 0);
      const L = s.L, pass = (part, mode) => { gl.uniform1f(U_.uPart, part); gl.uniform1f(U_.uMode, mode); gl.drawElements(gl.TRIANGLES, nIdx, gl.UNSIGNED_SHORT, 0); };
      if(L && !(L.body.ready && L.cut.ready)){ pass(2, 0); continue; }
      if(!L){ pass(2, 0); continue; }
      gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, L.cut.t); gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, L.body.t);
      const al = ea(s); if(al < .999){ pass(2, 0); continue; }   // 들어오고 나가는 동안(반투명)은 층이 겹쳐 비치지 않게 한 장으로
      pass(1, 3); pass(0, 1); pass(1, 2);                        // 뒤 머리카락 → 몸 → 머리·앞 머리카락
    }
  }
  const info = () => Object.values(slots).filter(s => s.who).map(s => ({who:s.who, ex:s.ex, a:+s.a.toFixed(2), side:s.side, mo:+s.mo.toFixed(2), mouth:!!(s.M && s.M.ready), talk:s===talker, run:!!raf,
dx:+((s.P.x * s.meta.head[2] + s.P.b * (1.12 - s.meta.head[1]))).toFixed(5), dy:+((s.P.y + s.nod) * s.meta.head[2]).toFixed(5), pose:Object.values(s.P).map(v => +v.toFixed(4)), R:s.meta.head[2], nod:+s.nod.toFixed(3), hair:(s.hv||[]).map(h => h.map(v => +v.toFixed(4))), cut:!!(s.L && s.L.body.ready && s.L.cut.ready), en:+s.en.toFixed(2), bl:+s.bl.toFixed(2), hap:+s.hap.toFixed(2), happy:!!(s.Hp && s.Hp.ready)}));
  const pre = who => { const sp = SPR[who]; if(sp) fetchImg(file(sp.set, "n")); };
  const filmStep = dt => { if(!film){ film = true; stop(); simT = performance.now() / 1000; } last = simT * 1000; simT += dt; tick(simT * 1000); };
  return {say, clear, hide, stop, kick, info, pre, filmStep, cost: () => { const r = cost.n ? +(cost.t/cost.n).toFixed(3) : 0; cost.t = cost.n = 0; return r; }, off: k => OFF.has(k), has: who => !!SPR[who]};
})();
