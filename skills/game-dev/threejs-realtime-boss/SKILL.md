---
name: threejs-realtime-boss
description: 브라우저에서 플레이어가 직접 조작하는 실시간 3D 보스전·전투 장면을 three.js로 만들거나 화질·이펙트·속도를 끌어올릴 때 사용. 돌·금·천 셰이더(onBeforeCompile), 젖은 바닥 반사, 예고선과 판정선, 검 궤적·빛기둥·광선·연기·불티, 가장자리 계단과 반짝이는 점, 재생 중 깜박임과 끊김, 노트북 내장 그래픽 최적화, 헤드리스 화면 검사까지. three.js boss fight, webgl shader, realtime vfx, telegraph, flicker, aliasing, FXAA, shader warmup, integrated GPU, AAA look in browser.
metadata:
  category: game-dev
  tags: [three.js, webgl, shader, glsl, vfx, 이펙트, 보스전, 셰이더, 깜박임, 안티에일리어싱, 최적화, 내장그래픽, telegraph, playwright, qa]
  version: 1.1.0
  status: stable
  source: "'트리베리아' 보스 기획서 — three.js 0.178, 2페이즈 보스전과 조작 모드 (2026-12~2027-01)"
---

# 브라우저 실시간 3D 보스전 (three.js)

기획서 페이지 안에서 바로 싸워 볼 수 있는 보스전을 만들며 쓴 절차, 검사 도구, 셰이더·이펙트 지식이다.
안무가 정해진 컷신이면 `game-dev/web-3d-fight-scene`, 조작감과 타격감은 `game-dev/web-action-combat-feel`, 모델을 깎는 일은 `art-animation/blender-code-sculpt`를 쓴다.

## 언제 쓰나

- "브라우저에서 직접 싸워 보고 싶다", "이펙트가 단조롭다/약하다", "메시는 좋은데 게임처럼 안 보인다"
- "애니메이션할 때마다 깜박인다", "처음 스킬을 쓸 때 끊긴다", "노트북에서 느리다"
- "가장자리가 지글거린다", "가는 선이 점선처럼 보인다"

## 준비물

- three.js, Node, `npm i playwright`, Python 3와 numpy·Pillow
- 검사용 페이지: [assets/probe_page.html](assets/probe_page.html)을 복사해 `window.__probe`의 `ready`·`show`·`step`을 게임의 장면 객체에 잇는다.
  모든 검사 도구가 이 창구 하나만 쓴다.

## 작업 순서

1. **창구부터 만든다.** 아무 장면이나 `id, 초, 카메라`로 같은 모습을 다시 그릴 수 있어야 비교도 검사도 된다. 난수와 시간은 밖에서 정한다.
2. **셰이더를 고칠 때마다 `scripts/scene_check.js`를 돌린다.** GLSL 오류는 물체가 조용히 사라지는 모습으로만 나타난다.
   ```bash
   node scripts/scene_check.js --root site --page probe.html --scenes "idle,1 sweep,1.6 idle,1,0,-9,7,0,0,7,30" --out shots
   ```
3. **재질.** [references/shading.md](references/shading.md)에서 고른다. 고친 부위는 반드시 같은 시점으로 확대해 본다.
4. **이펙트.** [references/vfx-recipes.md](references/vfx-recipes.md)의 층 구성으로 만든다. 밝기를 올리기 전에 층이 빠졌는지 본다.
5. **예고와 판정을 나눈다.** 금색 예고는 가는 선, 흰 판정은 굵은 선, 공격 궤적은 다른 색. 이펙트를 다듬다가 판정선이 묻히는 일이 가장 잦다.
6. **이전 판을 따로 보관하고 비교한다.** 아래 세 검사를 이전 판과 나란히 돌린다.
   ```bash
   node scripts/flicker_check.js --root site --base site_prev --scenes "idle,1 sweep,0.4"
   node scripts/frame_compare.js --root site --base site_prev --scenes "sweep,1.6" --max 1.10
   python3 scripts/isolated_dots.py prev/01.png now/01.png --box 700,40,880,170
   ```
7. **속도.** 느리면 [references/performance.md](references/performance.md)의 순서로 줄인다. 추측으로 고치지 말고 잰 값으로 되돌릴지 정한다.
8. **채점.** 혼자 보면 점수가 후해진다. `dev-coding/blind-visual-review`로 이름을 가려 받는다.

## 관문

앞 단계의 관문을 통과하기 전에는 다음 단계로 넘어가지 않는다.

| 단계 | 통과 기준 | 확인 방법 |
|---|---|---|
| 1 창구 | 같은 장면·초·카메라를 두 번 그리면 같은 그림이 나온다 | `scripts/scene_check.js` |
| 2 셰이더 | 오류 0, 검은 화면 0 | `scripts/scene_check.js` |
| 3 재질 | 얼굴·몸통·손을 확대한 그림에서 점선·줄무늬·뒤집힌 면이 없다 | 확대 그림을 사람이 봄 |
| 4 이펙트 | 예고(금색)와 판정(흰색)이 정지 그림에서 바로 갈리고, 이펙트가 보스와 주인공을 덮지 않는다 | `scripts/scene_check.js` 그림을 사람이 봄 |
| 5 깜박임 | 이전 판보다 나빠지지 않았고 재생 중 새 셰이더가 0이다 | `scripts/flicker_check.js`, `scripts/isolated_dots.py` |
| 6 속도 | 대기·가장 무거운 스킬 모두 이전 판의 1.1배 안 | `scripts/frame_compare.js` |
| 7 실기 | 쓰는 기기에서 1분 이상 플레이한 기록이 있다 | 페이지에 넣은 성능 기록 (`web-frontend/claude-artifact-heavy-page`) |

## 확인 목록

- [ ] 고쳤다고 말하기 전에 같은 시점으로 확대해 봤다
- [ ] '가볍게' 화질에서도 새 재질이 나온다 (텍스처 이름표를 재질보다 먼저 만든다)
- [ ] 이펙트를 다듬은 뒤 예고·판정 시각이 그대로다
- [ ] 휴대폰 터치, 자동 전투(봇) 끝까지 돌려 봤다
- [ ] 소프트웨어 렌더러의 수치를 실제 기기 속도라고 말하지 않았다

## 참고 자료

- [references/shading.md](references/shading.md): 돌·금·천·젖은 바닥·안티에일리어싱
- [references/vfx-recipes.md](references/vfx-recipes.md): 궤적, 예고선, 빛기둥, 광선, 연기, 물보라
- [references/performance.md](references/performance.md): 예열, LOD, 자동 화질, 불러오기
