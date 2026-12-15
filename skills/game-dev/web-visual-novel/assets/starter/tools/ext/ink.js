/* ===== 4. 먹 번짐 전환: 장면이 바뀔 때 먹이 번져 화면을 덮고, 다시 걷힌다 ===== */
const Ink = (() => {
  const cv = $("ink"); let gl = null, prog = null, U_ = {}, raf = 0, bad = false, job = null;
  const FS = `precision mediump float; uniform vec2 uRes; uniform float uT, uSeed, uMode;
float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
float fbm(vec2 p){ float a = 0.5, s = 0.0; for(int i=0;i<5;i++){ s += a*n(p); p = p*2.03 + 7.1; a *= 0.5; } return s; }
void main(){ vec2 uv = gl_FragCoord.xy / uRes; vec2 p = (uv - 0.5) * vec2(uRes.x/uRes.y, 1.0);
  float f = length(p)*0.62 + fbm(p*2.4 + uSeed)*0.62 + fbm(p*11.0 - uSeed)*0.07;
  float e = uT*1.55 - 0.12;
  float cover = smoothstep(e, e - 0.09, f);
  float a = uMode < 0.5 ? cover : 1.0 - cover;
  float fr = a * (1.0 - a) * 4.0;
  vec3 col = mix(vec3(0.035, 0.03, 0.027), vec3(0.2, 0.18, 0.16), fr * 0.7);
  gl_FragColor = vec4(col * a, a); }`;
  function init(){
    if(gl || bad || !cv) return;
    try{
      gl = cv.getContext("webgl", {premultipliedAlpha:true, alpha:true});
      const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if(!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
      prog = gl.createProgram(); gl.attachShader(prog, sh(gl.VERTEX_SHADER, "attribute vec2 a; void main(){ gl_Position = vec4(a, 0.0, 1.0); }")); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(prog); gl.useProgram(prog);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 3,-1, -1,3]), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0); gl.bindAttribLocation(prog, 0, "a"); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      ["uRes","uT","uSeed","uMode"].forEach(k => U_[k] = gl.getUniformLocation(prog, k));
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    }catch(e){ bad = true; gl = null; }
  }
  function frame(now){
    raf = 0; if(!job) return;
    const j = job, t = (now - j.t0)/1000;
    let mode = 0, k = 0;
    if(t < j.cover){ mode = 0; k = t/j.cover; }
    else if(t < j.cover + j.hold){ mode = 0; k = 1; if(!j.mid){ j.mid = true; j.fn && j.fn(); } }
    else { if(!j.mid){ j.mid = true; j.fn && j.fn(); } mode = 1; k = (t - j.cover - j.hold)/j.reveal; }
    if(k >= 1 && mode===1){ cv.style.display = "none"; job = null; j.done && j.done(); return; }
    const w = cv.clientWidth, hh = cv.clientHeight, s = Math.min(1, 720/Math.max(w, hh));   // 낮은 해상도로 그려 번짐이 부드럽고 가볍다
    const pw = Math.max(2, Math.round(w*s)), ph = Math.max(2, Math.round(hh*s));
    if(cv.width!==pw || cv.height!==ph){ cv.width = pw; cv.height = ph; }
    gl.viewport(0, 0, pw, ph); gl.clearColor(0,0,0,0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.uniform2f(U_.uRes, pw, ph); gl.uniform1f(U_.uT, mode===0 ? k*k*(3-2*k) : k); gl.uniform1f(U_.uSeed, j.seed + mode*3.7); gl.uniform1f(U_.uMode, mode);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    raf = requestAnimationFrame(frame);
  }
  /* wipe(가운데에서 할 일, 끝나고 할 일): 덮기 → fn → 걷기. 움직임 줄이기나 WebGL 실패면 바로 fn. */
  function wipe(fn, done, o){
    init();
    if(reduce || bad || !gl || !conf.emo){ fn && fn(); done && done(); return; }
    if(job && !job.mid && job.fn) job.fn();
    job = Object.assign({t0: performance.now(), cover:.36, hold:.1, reveal:.6, seed: Math.random()*40, fn, done, mid:false}, o||{});
    cv.style.display = "block";
    if(!raf) raf = requestAnimationFrame(frame);
  }
  return {wipe, busy: () => !!job};
})();
