/* ===== 5. 멈추는 연출(%이름): 대본의 %title, %battle 처럼 끝날 때까지 대사가 넘어가지 않는 장면 =====
   ACT[이름] = (node, done) => {...}  끝나면 done()을 한 번 부른다. actSkip 을 정해 두면 advance()가 그것을 부른다(자동 플레이·키보드). */
let actOn = false, actSkip = null, actNo = 0;
const ACT = {};
const ACT_PRE = {};   // 연출별 미리 받기: 엔진의 preload()가 지금 장·다음 장에 그 연출이 있으면 부른다
function runAct(node){
  actOn = true; actSkip = null;
  $("box").classList.add("hid"); hideFace(); hideBook(); clearTimeout(autoT);
  $("game").classList.add("acting");
  let fired = false; const my = ++actNo;
  const done = () => {
    if(fired) return; fired = true;
    if(my !== actNo) return;      // 그 사이 제목으로 나갔다가 다른 연출이 시작됐다: 늦게 온 끝 신호는 버린다
    actOn = false; actSkip = null; $("game").classList.remove("acting");
    if(view!=="play") return;
    st.i++; render();
  };
  const fn = ACT[node.act];
  if(!fn){ done(); return; }
  try{ fn(node, done); }catch(e){ console.error(e); done(); }
}

/* %title 큰 글씨 | 작은 글씨 : 먹빛 바탕에 붓글씨가 한 자씩 찍힌다 (초식 이름, 막의 제목) */
ACT.title = (node, done) => {
  const el = $("cal"), big = $("calBig"), sub = $("calSub");
  const chars = [...(node.a||"")];
  big.innerHTML = chars.map((c,i) => '<span style="animation-delay:'+(0.25+i*0.26).toFixed(2)+'s">'+esc(c)+'</span>').join("");
  big.classList.toggle("wide", chars.length <= 2);
  sub.textContent = node.b || ""; sub.style.animationDelay = (0.5 + chars.length*0.26).toFixed(2) + "s";
  $("calSeal").style.animationDelay = (0.8 + chars.length*0.26).toFixed(2) + "s";
  remember("", (node.a||"") + (node.b ? " — " + node.b : ""));
  Stage.hide(true);
  el.hidden = false; el.classList.remove("out"); void el.offsetWidth; el.classList.add("go");
  sfx("brush"); const g = setTimeout(() => sfx("chapter"), reduce ? 0 : 300 + chars.length*260);
  const ready = performance.now() + (reduce ? 0 : 700 + chars.length*260);
  let closed = false;
  const close = () => {
    if(closed) return; closed = true; clearTimeout(g); clearTimeout(at);
    el.classList.add("out"); el.removeEventListener("click", tap);
    setTimeout(() => { el.hidden = true; el.classList.remove("go","out"); Stage.hide(false); done(); }, reduce ? 0 : 420);
  };
  const tap = e => { e.stopPropagation(); if(performance.now() >= ready) close(); };
  el.addEventListener("click", tap);
  actSkip = () => { if(performance.now() >= ready || navigator.webdriver) close(); };
  const at = auto ? setTimeout(close, 3200 + chars.length*260) : 0;
};

/* %battle 전투id : 3D 전투. battle.js(게임마다 따로 만든 모듈)가 window.VNBattle 을 내놓는다.
   VNBattle.play(id, ctx) → Promise<{flags:[[이름,연산,값]…]}>. 모듈이 없거나 실패하면 그냥 넘어간다. */
let battleLoad = null;
function loadBattle(){
  if(window.VNBattle) return Promise.resolve(window.VNBattle);
  return battleLoad = battleLoad || new Promise((res, rej) => {
    const s = document.createElement("script"); s.src = "battle.js"; s.async = true;
    s.onload = () => window.VNBattle ? res(window.VNBattle) : rej(new Error("VNBattle 없음"));
    s.onerror = () => { battleLoad = null; rej(new Error("battle.js 를 불러오지 못함")); };
    document.head.appendChild(s);
  });
}
// 전투는 미리 받아 둔다: battle.js(three.js 포함)와 두 사람의 모델·그림·모션. 예전에는 전투가 시작돼야 받기 시작해 '숨을 고르는 중…'이 오래 걸렸다
ACT_PRE.battle = node => {
  const cfg = (CFG.battles||{})[node.a] || {};
  const go = () => { if(view !== "play") return void setTimeout(go, 3000); loadBattle().then(B => B.prefetch && B.prefetch(cfg)).catch(() => {}); };   // 타이틀 화면에서는 받지 않는다(구경만 하는 사람의 데이터)
  (window.requestIdleCallback || (f => setTimeout(f, 1500)))(go, {timeout: 4000});
};
ACT.battle = (node, done) => {
  const id = node.a, cfg = (CFG.battles||{})[id] || {}, root = $("battle");
  const back = () => { $("game").classList.remove("battling"); fx.pause(false); root.hidden = true; root.textContent = ""; Stage.hide(false); setBgm((SCENE_AUDIO[curBg]||[CFG.default_bgm])[0]); done(); };
  Stage.hide(true);
  const quick = !!navigator.webdriver && !window.__fullBattle;   // 자동 플레이는 전투를 건너뛴다(화면 검사는 __fullBattle 로 켠다)
  loadBattle().then(B => {
    root.hidden = false; $("game").classList.add("battling"); fx.pause(true);   // 가려지는 장면·입자는 쉬게 한다
    if(cfg.bgm) setBgm(cfg.bgm);
    let live = true;
    actSkip = quick ? () => { if(live){ live = false; B.stop(); back(); } } : null;
    return B.play(id, {root, cfg, bg: BG[cfg.arena] ? BG[cfg.arena].img : "", sfx, reduce, quick, wipe: Ink.wipe, lang: L,
                       away: () => away, sound: () => conf.sound && conf.volS > 0, vol: () => conf.volS/100})
      .then(r => { if(!live) return; live = false; if(r && r.flags) applyFlags(r.flags); back(); });
  }).catch(e => { console.warn("battle:", e); back(); });
};
