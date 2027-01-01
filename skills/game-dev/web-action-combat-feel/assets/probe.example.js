/* motion_check.mjs가 페이지 안에서 실행하는 설정. 게임마다 아래 다섯 가지만 잇는다. */
const G = window.__game;                                  // 게임이 내놓는 객체
const v = new THREE.Vector3();
return {
  ready: () => !!G?.hero,
  open: () => { G.manual = true; },                        // 게임의 자기 루프를 멈춘다
  step: ms => G.update(ms / 1000),                          // 그리지 않고 계산만
  bone: n => G.hero.getObjectByName(n).getWorldPosition(v).toArray(),
  ground: .06,                                              // 발끝 뼈가 이보다 낮으면 디딘 것으로 본다 (m). 굽 높이에 맞춘다
  frozen: () => G.hitStop > 0,                              // 히트스톱 중인지. 일부러 멈춘 시간은 '멈춘 프레임'에서 뺀다
  bones: { head: 'Head', neck: 'Neck', chest: 'Spine2', handL: 'LeftHand', handR: 'RightHand', kneeL: 'LeftLeg', kneeR: 'RightLeg', footL: 'LeftFoot', footR: 'RightFoot', toeL: 'LeftToeBase', toeR: 'RightToeBase' },
  actions: {
    // toesFrom: 착지한 뒤부터 잰다 (구르는 중에는 뒷발이 뒤를 보는 것이 정상)
    // limit에 적은 값만 검사한다. 숫자는 '수은 결투' 기준 시작점
    dodge: { seconds: .9, toesFrom: .45, at: [[.05, () => G.press('dodge')]], limit: { toes: 45 } },
    mash: { seconds: 4, at: Array.from({ length: 20 }, (_, i) => [i * .2, () => G.press('attack')]), limit: { still: 12, head: 45 } },
  },
};
