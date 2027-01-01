---
name: web-action-combat-feel
description: 플레이어가 직접 조작하는 브라우저 3D 액션·소울류 전투의 손맛, 즉 연속 공격의 이어짐, 입력 반응, 타격감(히트스톱, 밀림, 카메라), 회피, 필살기 연출을 만들거나 고칠 때 사용. "동작이 끊긴다", "발이 미끄러진다", "관절이 꺾인다", "타격감이 약하다", "필살기가 밋밋하다", "이펙트 검이 싸구려 같다"를 뼈 위치로 재서 고치기까지. three.js action game, souls-like combat feel, combo chaining, input buffer, hit stop, inertialization, foot sliding, dodge, ultimate skill, AnimationMixer.
metadata:
  category: game-dev
  tags: [three.js, 액션, 소울류, 콤보, 타격감, 히트스톱, 회피, 필살기, 관성전환, 발미끄러짐, 입력버퍼, 애니메이션, playwright]
  version: 1.0.0
  status: stable
  source: "'수은 결투' 웹 보스전 — three.js r188, 주인공 동작과 전투 (2026-12~2027-01)"
---

# 직접 조작하는 웹 액션 전투의 손맛

정해진 안무를 보여 주는 전투는 `game-dev/web-3d-fight-scene`, 셰이더와 이펙트 층은 `game-dev/threejs-realtime-boss`를 쓴다.
이 스킬은 **버튼을 누른 사람이 느끼는 것**을 다룬다.

## 언제 쓰나

- "전투가 이어지지 않고 끊긴다", "타격감이 소울류보다 약하다"
- "이동 중 발목이 꺾인다", "회피할 때 발을 바깥으로 벌린다"
- "궁극기가 궁극기로 보기엔 약하다"

## 준비물

- three.js, Node와 playwright
- 게임이 밖에서 시계를 넘길 수 있는 창구(`update(초)`). 아래 검사와 자동 전투가 모두 이것을 쓴다
- [assets/inertia.js](assets/inertia.js): 관성 전환. Mixamo 식 뼈 이름(Hips, LeftUpLeg…)을 쓴다

## 작업 순서

1. **느린 것인지 끊긴 것인지 가른다.** 초당 120장이 나와도 전투가 끊겨 보일 수 있다. 프레임 기록과 함께 `멈춘 프레임`을 센다.
2. **버튼 하나에 한 번 벤다.** 긴 연속 동작을 통째로 틀지 말고 한 타씩 자른다. 베기 사이 간격은 0.25~0.3초부터 시작한다.
3. **입력을 기억한다.** 동작이 끝나기 전에 누른 것을 버리지 않고 이어질 수 있는 순간에 낸다. 소환처럼 준비가 긴 기술의 두 번째 누름도 마찬가지다.
4. **전환은 관성으로.** 새 동작을 바로 100%로 시작하고 남은 차이를 곡선으로 줄인다. 발목은 각도가 아니라 **바닥 위의 자리**로 섞는다(`assets/inertia.js`의 `plant`).
5. **재서 고친다.** [assets/probe.example.js](assets/probe.example.js)를 게임에 맞추고 돌린다. 고치기 전 판도 보관해 함께 잰다.
   ```bash
   node scripts/motion_check.mjs --root site --probe probe.js --query "?q=low"
   ```
6. **타격감을 쌓는다.** 순서와 값은 [references/impact-and-skills.md](references/impact-and-skills.md).
7. **자동 전투를 끝까지 돌린다.** 혼자 싸우는 모드를 넣으면 이어짐, 재시작, 오류를 사람 없이 확인할 수 있고, 사용자도 흐름을 본다.
8. **사용자의 기기에서 쓴 기록을 본다.** 무엇을 몇 번 썼는지까지 남겨야 "어떤 기술이 약하다"를 알 수 있다.

## 관문

앞 단계의 관문을 통과하기 전에는 다음 단계로 넘어가지 않는다.

| 단계 | 통과 기준 | 확인 방법 |
|---|---|---|
| 1 이어짐 | 4초 연타 중 멈춘 프레임 12 이하 | `scripts/motion_check.mjs` (still) |
| 2 몸 | 착지한 두 발의 벌어짐 45도 이하, 정한 발목·고개 한계 안 | `scripts/motion_check.mjs` (toes, ankle, head) |
| 3 타격 | 한 기술이 정한 횟수만큼만 맞고, 중간에 끊어도 이펙트와 카메라가 남지 않는다 | 거리 세 곳에서 기술마다 센 기록 |
| 4 전투 | 자동 전투가 오류 없이 끝나고 재시작된다 | 자동 전투 |
| 5 손 | 사용자가 직접 해 보고 어색한 순간을 말했다 | 사용자 플레이 기록 |

## 확인 목록

- [ ] PC 가로 화면과 휴대폰 세로 화면 모두에서 봤다
- [ ] 회피는 앞·뒤·좌·우가 따로 있고, 골반과 발끝은 가는 방향, 눈은 상대를 본다
- [ ] 함께 추가한 기술들의 완성도가 서로 비슷하다 (하나만 좋으면 나머지가 더 약해 보인다)
- [ ] 처음 쓰는 기술에서 새로 만들어지는 셰이더가 0이다
