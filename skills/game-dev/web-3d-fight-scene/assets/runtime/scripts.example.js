// 전투별 안무. b = Battle, a = 무진, e = 상대. 조작은 없다: 숨 한 번(breath)은 화면이 느려지는 박자로만 쓰고, 고민은 자막으로 흘린다.
import * as THREE from 'three';
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const cutLine = async (b, dark = true) => {   // 화면이 하얗게 비고, 먹선 한 줄이 가로지른다
  b.white.style.opacity = 1; b.cut.style.transition = 'none'; b.cut.style.transform = 'rotate(-14deg) scaleX(0)'; b.cut.style.opacity = 1; void b.cut.offsetWidth;
  await b.real(0.28); b.sfx('slash'); b.cut.style.transition = 'transform .14s cubic-bezier(.3,0,.1,1)'; b.cut.style.transform = 'rotate(-14deg) scaleX(1)';
  await b.real(0.75); b.cut.style.transition = 'opacity .5s'; b.cut.style.opacity = 0; b.white.style.opacity = 0;
};
const split = (b, p, col) => {   // 낙엽·눈송이가 둘로 갈라진다
  b.hitstop(0.09); b.flashNow(0.3, 0.2);   // (흰 초승달 그림은 뺐다: 칼이 지나간 길과 상관없이 찍혀 어색했다. 베는 길은 검광이 그린다)
  for (const s of [-1, 1]) b.parts.spawn([p.x, p.y, p.z], [0.25 * s, 0.25, 0.1 * s], col, 0.075, 2.4, 0.7, 0.6);
  b.parts.burst(p, 10, { speed: 0.9, color: col, size: 0.025, ttl: 0.6, grav: 1, drag: 1 });
};
const solo = async (b, a, o) => {
  a.idleName = 'focus'; a.play('focus', 0.3); b.frame('solo', { cut: true }); b.cine(true);
  await b.real(0.3); b.caption(o.open, 3.2); b.frame('soloB', { k: 0.9 }); await b.wait(0.45);   // 카메라가 천천히 돌며 다가간다
  const clips = ['chop', 'whirl', 'lunge'], cams = ['solo', 'soloB', 'hero'];
  for (let i = 0; i < 3; i++) {
    b.frame(cams[i], { k: 2.5 });
    const p = b.strikePoint(a, clips[i]);
    const tgt = b.parts.spawn([p.x, p.y + 0.4, p.z], [0, -0.22, 0], o.col, 0.085, 4, 0, 0);
    await b.breath({ dur: 1.0 - i * 0.12 });
    b.parts.life[tgt] = -1; b.parts.col[tgt * 4 + 3] = 0;
    if (o.slow) b.slow(0.55, 1.4);
    await b.attack(a, null, { clip: clips[i], res: 'air', speed: 1.2, tail: 0.6, fly: i === 1, keep: i === 2, onHit: () => { split(b, p, o.col); b.sfx('clash2'); } });
    if (i < 2) { b.caption(o.lines[i], 2); a.face = 1; if (Math.abs(a.x) > 0.9) { b.flashNow(0.25, 0.3); b.warp(a, -0.4); } }
    await b.wait(0.12);
  }
  b.frame('hero', { k: 1.6, zoom: 0.9 }); b.title(o.big, o.sub); b.flashNow(0.5, 0.6); await b.wait(2.0); b.cine(false);
};

export const SCRIPTS = {
  train: (b, a) => solo(b, a, { open: '숨이 다 나갔을 때, 딱 그때 벤다.', lines: ['하나.', '둘.'], col: [0.9, 0.5, 0.18, 1], big: '淸風拂塵', sub: '청풍불진' }),
  awaken: (b, a) => solo(b, a, { open: '받지 않는다. 맞서지 않는다. 그저, 놓는다.', lines: ['버티지 않는다.', '눈이 얹히면, 놓는다.'], col: [1, 1, 1, 1], big: '落梅無聲', sub: '낙매무성', slow: true }),

  async bamboo(b, a, e) {
    await b.intro('연무진', '흑의인'); b.cine(true);
    b.caption('팔 년 전 그 밤과 같은 복면. 손이 떨린다.', 2.4); await b.wait(0.6);
    // 복면이 뛰어올라 내려찍는다 → 물러서며 피하고, 쉴 틈 없이 두 번 더
    await b.flow([
      [e, a, { clip: 'leap', res: 'dodge', dodge: 'hop', fly: true, cam: 'low', speed: 1.1 }],
      [e, a, { clip: 'cross', res: 'dodge', dodge: 'duck', cam: 'wide', speed: 1.2 }],
      [e, a, { clip: 'cleave', res: 'block', cam: 'chaseA', speed: 1.2, tail: 0.25 }]]);
    b.frame('closeA', { k: 3 }); await b.breath({ text: '하나, 둘, 셋. 길게 내쉰다.' });
    await b.flow([
      [a, e, { clip: 'chop', res: 'block', cam: 'low', speed: 1.25 }],
      [e, a, { clip: 'cross', res: 'dodge', dodge: 'weave', speed: 1.25, tail: 0.02 }],
      [a, e, { clip: 'lunge', res: 'hit', speed: 1.3, cam: 'wide', name: '淸風拂塵', sub: '청풍불진', tail: 0.35 }]]);
    await b.reset(0.3);
    await b.flow([
      [e, a, { clip: 'twin', res: ['block', 'dodge'], dodge: 'side', cam: 'chaseB', speed: 1.35, tail: 0.02 }],
      [a, e, { clip: 'cross', res: 'block', cam: 'low', speed: 1.3 }]]);
    await b.attack(a, e, { clip: 'rising', res: 'hit', heavy: true, cam: 'wideR', speed: 1.3 });
    b.caption('복면이 대숲 너머로 몸을 뺀다.', 2.4); await b.wait(0.35);
    e.face = 1; b.frame('wide', { k: 2 }); b.shotSpec = null; await b.run(e, 4.2, 3.4); await b.wait(0.3); b.cine(false);
  },

  async spar(b, a, e) {
    await b.intro('연무진', '백리현'); b.cine(true);
    b.caption('"내공은 삼 할만 쓰마. 마음껏 들어오너라."', 2.4); await b.wait(0.6);
    // 무진이 먼저 들어간다: 막고, 흘리고, 되받아치는 합이 끊기지 않는다
    await b.flow([
      [a, e, { clip: 'cross', res: 'block', cam: 'wide', speed: 1.2 }],
      [a, e, { clip: 'chop', res: 'block', speed: 1.25 }],
      [e, a, { clip: 'cleave', res: 'dodge', dodge: 'side', cam: 'chaseA', speed: 1.25, tail: 0.02 }],
      [a, e, { clip: 'cross', res: 'dodge', dodge: 'duck', speed: 1.3, tail: 0.02 }],
      [e, a, { clip: 'chop', res: 'block', cam: 'low', speed: 1.3, tail: 0.3 }]]);
    b.caption('사형의 검에는 빈틈이 없다. 숨이 들고 나는 그 사이만 빼면.', 3); await b.reset(0.35);
    b.frame('closeA', { k: 3 }); await b.breath();
    await b.flow([
      [a, e, { clip: 'leap', res: 'block', fly: true, heavy: true, cam: 'low', speed: 1.15 }],
      [e, a, { clip: 'cross', res: 'dodge', dodge: 'weave', cam: 'wideR', speed: 1.3, tail: 0.02 }],
      [a, e, { clip: 'twin', res: ['block', 'block'], cam: 'chaseB', speed: 1.4, tail: 0.02 }],
      [e, a, { clip: 'sweep', res: 'dodge', dodge: 'hop', cam: 'wide', speed: 1.25, tail: 0.2 }]]);
    b.frame('closeA', { k: 3 }); await b.breath({ dur: 0.9 });
    await b.attack(e, a, { clip: 'lunge', res: 'dodge', dodge: 'side', cam: 'wideR', speed: 1.35, tail: 0.02, keep: true });
    await b.attack(a, e, { clip: 'slash', res: 'stop', cam: 'wide', camO: { k: 6, zoom: 0.7, ty: 0.62 }, name: '淸風拂塵', sub: '청풍불진', hold: 0.4, keep: true, speed: 1.35 });
    b.caption('검 끝이, 목 한 치 앞에서 멈췄다.', 3); await b.real(2.4); b.cine(false);
  },

  async betray(b, a, e) {
    await b.intro('연무진', '백리현'); b.cine(true);
    b.caption('"백리현—!!"', 1.6);
    await b.flow([
      [a, e, { clip: 'leap', res: 'block', fly: true, cam: 'low', speed: 1.2 }],
      [a, e, { clip: 'cleave', res: 'block', cam: 'chaseB', speed: 1.4, tail: 0.02 }],
      [a, e, { clip: 'cross', res: 'dodge', dodge: 'side', speed: 1.4, tail: 0.02 }]]);
    await b.attack(a, e, { clip: 'chop', speed: 1.4, res: 'block', heavy: true, repel: true, cam: 'wide' });
    b.caption('삼 할이 아니었다. 검을 댄 손목부터 어깨까지 얼어붙는다.', 3); await b.wait(0.3); await b.reset();
    for (let k = 0; k < 14; k++) b.aura(e, [1, 0.85, 0.45, 0.9], 1);
    b.frame('closeA', { k: 3 }); await b.breath({ text: '숨으로 받아 낸다. 스승에게 배운 대로.' });
    await b.flow([
      [e, a, { clip: 'leap', res: 'block', fly: true, heavy: true, cam: 'low', name: '白虹貫日', sub: '백홍관일', speed: 1.2, onHit: () => b.caption('받아 낼 수 있는 무게가 아니었다.', 2.4) }],
      [e, a, { clip: 'cross', res: 'hit', cam: 'chaseA', speed: 1.3, tail: 0.05 }],
      [e, a, { clip: 'cleave', res: 'hit', heavy: true, noslow: true, cam: 'wide', speed: 1.25, tail: 0.5,
        onHit: () => { b.breakSword(a, 0.48); b.flashNow(0.9, 0.5); b.sfx('clash2'); b.slow(0.3, 1.0); /* 아버지의 검이 반으로 부러지고 칼끝이 날아간다 */ } }]]);
    b.caption('검이 부러졌다. 아버지의 검이.', 2.8); b.frame('closeA', { k: 1.5 }); await b.wait(0.9); await b.reset(0.3);
    await b.attack(e, a, { clip: 'lunge', res: 'hit', heavy: true, down: true, cam: 'wideR', keep: true, tail: 0.8, speed: 1.3 });
    b.frame('wide', { k: 1.6, zoom: 0.9 }); e.play('stand', 0.6); b.unaim(e, 0.6);
    b.caption('"숨으로 치는 검이라. 허나 강호는 내공이다, 무진아."', 3); await b.real(2.6); b.cine(false);
  },

  async hyun(b, a, e) {
    await b.intro('연무진', '백리현'); b.cine(true);
    b.caption('"이번엔 십 할로 간다."', 2); await b.wait(0.5);
    // 먼저 예전처럼 받아 내려다 밀린다 → 비우기로 한다
    for (let k = 0; k < 14; k++) b.aura(e, [1, 0.85, 0.45, 0.9], 1);
    await b.flow([
      [e, a, { clip: 'cross', res: 'block', cam: 'wide', speed: 1.3 }],
      [e, a, { clip: 'chop', res: 'block', cam: 'chaseA', speed: 1.35 }],
      [e, a, { clip: 'cleave', res: 'hit', heavy: true, cam: 'low', speed: 1.3, tail: 0.5 }]]);
    b.caption('받는 것도, 맞서는 것도 힘이다. 힘으로는 이길 수 없다.', 2.8); await b.wait(0.3); await b.reset();
    b.frame('closeA', { k: 3 }); await b.breath({ text: '…비운다. 스승의 매화 가지를 떠올린다.' });
    const glow = () => { for (let k = 0; k < 14; k++) b.aura(e, [1, 0.85, 0.45, 0.9], 1); };
    glow();
    await b.flow([
      [e, a, { clip: 'leap', res: 'dodge', dodge: 'hop', fly: true, cam: 'low', speed: 1.2, name: '白虹貫日', sub: '백홍관일' }],
      [e, a, { clip: 'cross', res: 'dodge', dodge: 'weave', cam: 'wideR', speed: 1.35, tail: 0.0 }],
      [a, e, { clip: 'cross', res: 'hit', cam: 'chaseB', speed: 1.35, tail: 0.3 }]]);
    b.caption('검이 닿지 않는다.', 2.2); await b.reset(0.3); glow();
    await b.flow([
      [e, a, { clip: 'twin', res: ['dodge', 'dodge'], dodge: ['duck', 'side'], cam: 'chaseA', speed: 1.45, tail: 0.0 }],
      [a, e, { clip: 'rising', res: 'hit', cam: 'wide', speed: 1.35, tail: 0.3 }]]);
    b.caption('십 할의 내공이, 허공만 가른다.', 2.2); await b.reset(0.3); glow();
    await b.attack(e, a, { clip: 'lunge', speed: 1.45, res: 'dodge', dodge: 'side', cam: 'wideR', keep: true, tail: 0.0 });
    b.slow(0.4, 1.3); b.speed(true, true);
    await b.attack(a, e, { clip: 'spin', res: 'hit', heavy: true, down: true, noslow: true, cam: 'low', name: '落梅無聲', sub: '낙매무성', speed: 1.3, keep: true, tail: 0.9 });
    b.speed(false); e.sword.visible = false;   // 쓰러지며 검을 놓친다
    b.frame('wide', { k: 1.5, zoom: 0.85 }); b.caption('사형의 검이 눈 위에 떨어졌다.', 3); await b.real(2.4); b.cine(false);
  },

  async final(b, a, e) {
    await b.intro('연무진', '남궁혁'); b.cine(true);
    b.caption('걸음마다 눈이 녹아 김이 오른다. 내공 이 갑자.', 2.6); b.frame('closeB', { k: 2 }); await b.wait(0.9);
    // 강기는 칼끝이 떨어진 땅에서 퍼진다(예전에는 피한 사람 발밑에 찍혔다)
    const ring = (f, big) => b.bursts.add('ring', V(f.tip.x, 0.01, 0), { s0: 0.4, s1: big ? 4.2 : 2.8, ttl: 0.6, color: 0xff4a2a, a: 0.85 });
    await b.flow([
      [e, a, { clip: 'leap', res: 'dodge', dodge: 'hop', fly: true, cam: 'low', name: '覇天罡氣', sub: '패천강기', speed: 1.1, tail: 0.15, onHit: () => { ring(e, true); b.shake(0.08); b.sfx('thud'); b.flashNow(0.5, 0.3, '#ffb09a'); } }],
      [a, e, { clip: 'cross', res: 'block', cam: 'chaseA', speed: 1.35 }],
      [a, e, { clip: 'chop', res: 'block', speed: 1.4 }],
      [e, a, { clip: 'cleave', res: 'dodge', dodge: 'duck', cam: 'wideR', speed: 1.2, tail: 0.02, onHit: () => ring(e) }]]);
    await b.attack(a, e, { clip: 'cleave', res: 'block', repel: true, heavy: true, cam: 'wide', keep: true, tail: 0.3, speed: 1.35 });
    b.caption('베이지 않는다. 강기가 벽처럼 서 있다.', 2.4); b.toIdle(e, 0.3);
    for (let k = 0; k < 20; k++) b.aura(e, [1, 0.3, 0.15, 0.9], 1);
    await b.wait(0.2);
    await b.flow([
      [e, a, { clip: 'chop', res: 'block', heavy: true, cam: 'chaseA', speed: 1.2, onHit: () => ring(e) }],
      [e, a, { clip: 'cleave', res: 'hit', heavy: true, cam: 'low', speed: 1.2, tail: 0.5, onHit: () => ring(e, true) }]]);
    b.caption('힘으로는 이 갑자를 넘을 수 없다.', 2.6); await b.wait(0.35); await b.reset();
    b.frame('closeA', { k: 3 }); await b.breath({ text: '…숨을 센다. 하나. 둘. 셋.' });
    await b.flow([
      [e, a, { clip: 'twin', res: ['dodge', 'dodge'], dodge: ['weave', 'duck'], cam: 'wideR', speed: 1.3, tail: 0.02, onHit: () => ring(e) }],
      [a, e, { clip: 'cross', res: 'hit', cam: 'chaseB', speed: 1.4, tail: 0.02 }],
      [e, a, { clip: 'chop', res: 'dodge', dodge: 'side', cam: 'low', speed: 1.3, tail: 0.0, onHit: () => ring(e) }]]);
    await b.attack(a, e, { clip: 'lunge', res: 'hit', heavy: true, cam: 'wide', name: '落梅無聲', sub: '낙매무성', speed: 1.45 });
    b.caption('"이, 이놈이…!"', 1.8); await b.wait(0.25); await b.reset();
    // 마지막 한 수: 맹주가 내공을 끌어모으고, 무진은 숨 한 번을 기다린다
    b.frame('closeB', { k: 2.5, zoom: 1.25 }); b.caption('맹주가 이 갑자의 내공을 남김없이 끌어올린다.', 2.6);
    e.play('charge', 0.2, 0.9); e.gather = true;
    await b.wait(1.4); b.frame('hero', { k: 2.5 }); a.play('focus', 0.3);
    await b.breath({ dur: 1.7, text: '눈 속에 이름은 없다. 다 내쉰다.' });
    e.gather = false; b.speed(true, true); b.slow(0.3, 1.2);
    b.title('雪裏無名', '설리무명'); b.frame('wide', { k: 7 }); a.play('chop', 0.1, 1.5); a.rmK = 0; a.trailT = 0.6; b.arc(a, 'chop', 0.62, 'air'); b.move(a, e.x - 0.5, 0.45);
    await b.wait(0.5); b.speed(false); await cutLine(b);
    b.warp(a, e.x + 0.95); a.play('stand', 0); e.play('stagger', 0.1, 0.7); e.kv -= 1.2;
    b.impact(V(e.x, 0.65, 0.02), { big: true, ring: true, n: 60 }); b.shake(0.07); b.sfx('hit'); b.sfx('thud'); b.frame('wideR', { cut: true });
    for (let k = 0; k < 60; k++) b.parts.spawn([e.x + (Math.random() - .5) * 2.4, 0.2 + Math.random() * 1.4, (Math.random() - .5) * 1.4], [(Math.random() - .5) * 0.6, 0.3 + Math.random() * 0.6, 0], [1, 1, 1, 0.95], 0.03, 2.6, 0.3, 0.5);
    await b.wait(1.1); e.cur.paused = true; b.frame('closeB', { k: 1.2 });
    b.caption('이 갑자의 내공이, 숨 한 번에 베였다.', 3.2); await b.real(3.0); b.cine(false);
  },
};

// 다른 언어: 안무에 쓴 한국어 글(자막·초식 이름·숨 고리 글자·로딩·건너뛰기)을 그대로 키로 두고 옮긴다.
// 비주얼 노벨이 battle 호출에 lang을 넘기면(ctx.lang) battle.js의 tx()가 이 표를 찾는다. 없는 글은 한국어로 나온다.
export const TR = {
  en: {
      "\"내공은 삼 할만 쓰마. 마음껏 들어오너라.\"": "\"I'll use only thirty percent. Come at me with everything.\"",
      "\"백리현—!!\"": "\"Baekri Hyeon—!!\"",
      "\"숨으로 치는 검이라. 허나 강호는 내공이다, 무진아.\"": "\"A sword that strikes with breath. But the martial world runs on inner energy, Mujin.\"",
      "\"이, 이놈이…!\"": "\"You... you little...!\"",
      "\"이번엔 십 할로 간다.\"": "\"This time, I hold nothing back.\"",
      "…비운다. 스승의 매화 가지를 떠올린다.": "...Empty yourself. Remember Master's plum branch.",
      "…숨을 센다. 하나. 둘. 셋.": "...Count your breaths. One. Two. Three.",
      "걸음마다 눈이 녹아 김이 오른다. 내공 이 갑자.": "Snow melts to steam with every step. Two cycles of inner energy.",
      "검 끝이, 목 한 치 앞에서 멈췄다.": "The blade stopped an inch from his throat.",
      "검이 닿지 않는다.": "The blade never reaches me.",
      "검이 부러졌다. 아버지의 검이.": "The sword broke. My father's sword.",
      "낙매무성": "Falling Plum, No Sound",
      "남궁혁": "Namgung Hyeok",
      "눈 속에 이름은 없다. 다 내쉰다.": "In the snow there are no names. Breathe all the way out.",
      "눈이 얹히면, 놓는다.": "When the snow settles, let go.",
      "둘.": "Two.",
      "맹주가 이 갑자의 내공을 남김없이 끌어올린다.": "The Alliance Leader draws up every drop of two cycles of inner energy.",
      "받는 것도, 맞서는 것도 힘이다. 힘으로는 이길 수 없다.": "Withstanding is force. Meeting it is force. Force cannot win this.",
      "받아 낼 수 있는 무게가 아니었다.": "It was not a weight anyone could withstand.",
      "받지 않는다. 맞서지 않는다. 그저, 놓는다.": "Don't withstand it. Don't meet it. Just let go.",
      "백리현": "Baekri Hyeon",
      "백홍관일": "White Rainbow Pierces the Sun",
      "버티지 않는다.": "Don't hold on.",
      "베이지 않는다. 강기가 벽처럼 서 있다.": "It won't cut. His qi stands like a wall.",
      "복면이 대숲 너머로 몸을 뺀다.": "The mask slips away beyond the bamboo.",
      "사형의 검에는 빈틈이 없다. 숨이 들고 나는 그 사이만 빼면.": "My brother's sword has no openings. Except between one breath and the next.",
      "사형의 검이 눈 위에 떨어졌다.": "My brother's sword fell into the snow.",
      "삼 할이 아니었다. 검을 댄 손목부터 어깨까지 얼어붙는다.": "That was not thirty percent. From wrist to shoulder, my arm goes numb.",
      "설리무명": "Nameless in the Snow",
      "숨으로 받아 낸다. 스승에게 배운 대로.": "Take it with breath, the way Master taught.",
      "숨이 다 나갔을 때, 딱 그때 벤다.": "Cut when your breath is all the way out. Exactly then.",
      "십 할의 내공이, 허공만 가른다.": "All his inner energy, cutting only air.",
      "연무진": "Yeon Mujin",
      "이 갑자의 내공이, 숨 한 번에 베였다.": "Two cycles of inner energy, cut through in a single breath.",
      "청풍불진": "Clear Wind Sweeps the Dust",
      "팔 년 전 그 밤과 같은 복면. 손이 떨린다.": "The same mask as that night eight years ago. My hands shake.",
      "패천강기": "Heaven-Conquering Qi",
      "하나, 둘, 셋. 길게 내쉰다.": "One, two, three. A long breath out.",
      "하나.": "One.",
      "흑의인": "Man in Black",
      "힘으로는 이 갑자를 넘을 수 없다.": "Force alone cannot overcome two cycles of inner energy.",
      "숨": "breath",
      "건너뛰기": "Skip",
      "숨을 고르는 중…": "Steadying the breath…"
  },
};
