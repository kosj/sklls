/* film_run.mjs가 페이지 안에서 실행하는 설정. 게임마다 ready · open · step · canvas · resize 만 잇고, scenes에 장면을 적는다.
   step(ms, draw, camera): 게임을 ms만큼 넘긴다. draw가 거짓이면 그리지 않고 계산만 한다(장면 준비와 콘티가 빨라진다).
   camera가 있으면 계산이 끝난 뒤, 그리기 직전에 부른다. 먼저 부르면 카메라가 한 박자 늦게 따라온다. */
const game = window.demo;               // 게임이 내놓는 객체. 예: window.__game
const film = {
  fps: 60, events: [], time: 0,
  ready: () => !!window.demo,
  open: () => { game.running = false; },  // 게임의 자기 루프를 멈춘다. 안 멈추면 시간이 두 번 흐른다
  canvas: () => game.canvas,
  resize: (w, h) => game.resize(w, h),
  step: (ms, draw, camera) => { game.update(ms / 1000); if (draw) { camera?.(); game.draw(); } },
  scenes: {
    A: { seconds: 1, from: .2, setup: f => { game.x = 0; }, at: [[.5, f => { game.hit(); f.events.push([f.time, 'hit', 1, 0]); }]], camera: t => { game.zoom = 1 + .5 * t; } },
  },
};
return film;
