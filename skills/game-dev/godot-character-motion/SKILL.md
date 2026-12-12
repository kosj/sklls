---
name: godot-character-motion
description: Godot 4에서 가져온 캐릭터 애니메이션(VARCO 3D, Mixamo 같은 휴머노이드 GLB)이 어색할 때 사용. 공격 전에 굳었다 휘두름, 쓰러진 적이 다시 일어섬, 동작 끝에 T자 자세로 튐, 달릴 때 발이 미끄러짐, 제자리에서 돌 때 발바닥째 회전, 대기 자세가 동상 같음, 발이 바닥에서 뜸, 공격·피격 반응이 끊김. character animation polish, foot sliding, turn in place, idle breathing, IK foot planting, hit reaction, knockback, death animation stands up, rest pose pop, attack hold, stride speed.
metadata:
  category: game-dev
  tags: [godot, godot4, animation, 애니메이션, character, 캐릭터, varco, mixamo, ik, foot-sliding, 발미끄러짐, turn-in-place, idle, hit-reaction, 피격, combat, 연출, skeleton-modifier]
  version: 1.0.0
  status: stable
  source: "https://github.com/kosj/rune-bastion-defence"
---

# Godot 캐릭터 동작 다듬기 (가져온 클립 + 절차적 레이어)

'Rune Bastion'(Godot 4.7.2)의 VARCO 3D 캐릭터들을 타이틀 연출과 전투에서 자연스럽게 만들며 정리했습니다.
가져온 클립은 그대로 두고, ① 클립 자체의 결함을 불러올 때 고치고 ② 재생 방법을 바꾸고 ③ 스켈레톤 모디파이어로 그 위에 움직임을 더합니다.
수치는 그 게임 기준이며(본문에 표시), 캐릭터 크기·카메라 거리가 다르면 녹화를 보며 조정합니다.

## 언제 쓰나

- "공격할 때 멈췄다가 휘둘러", "죽은 적이 다시 일어나", "동작이 끝날 때 팔 벌린 자세가 번쩍 보여"
- "달릴 때 발이 미끄러져", "돌아설 때 발바닥째 빙글 돌아", "턴이 어색해"
- "대기 자세가 동상 같아", "발이 땅에서 떠 보여"
- "공격과 피격 반응이 자연스럽게 안 이어져", "맞는 반응이 없어"

## 준비물

- Godot 4 프로젝트와 같은 버전 에디터(헤드리스·Xvfb)
- `scripts/clip_audit.gd`: 클립 검사. 공격의 정지된 시작, 사망 클립이 끝에서 일어서는지와 자를 시각, 달리기 보폭(m/s)
- `scripts/pose_sheet.gd`: 클립의 특정 시각 자세를 격자로 렌더링(눈으로 확인)
- `assets/clip_fixes.gd`: 클립 고치기·재생 도우미(`hold`, `shift_motion`, `trim_fall`, `play_from_motion`, `hold_last`, `locomotion_speed`)
- `assets/idle_life.gd`: 스켈레톤 모디파이어. 숨쉬기·체중 이동·둘러보기, 두 마디 다리 IK로 발 고정, 제자리 돌기 발걸음(`step_turns`), 고개·가슴이 앞장서는 회전(`turn_lead`), 쉬는 칼 손목
- 녹화·프레임 검토: `game-dev/godot-movie-review` 스킬

## 작업 순서

1. **클립을 검사한다.** 눈으로 보기 전에 숫자로 본다.
   ```bash
   godot --headless --path . -s <skill>/scripts/clip_audit.gd -- res://assets/characters
   ```
   애매하면 그 시각들을 렌더링해 본다(`scripts/pose_sheet.gd`). VARCO 클립에서 나온 것: [references/imported-clips.md](references/imported-clips.md).
2. **불러올 때 고친다(GLB 공유 리소스라 모델당 한 번).**
   - 사망 클립이 끝에서 일어서면 `ClipFixes.trim_fall`로 마지막으로 누워 있는 키에서 자른다(VARCO 휴머노이드 전부: 끝 0.06초).
   - 공격의 움직임이 너무 늦게 시작하면(정지 5초 초과 같은 잘못 자른 클립) `shift_motion`으로 당긴다.
   - 한 번 재생하는 클립이 끝나면 마지막 프레임에 멈춰 두게 `hold_last`를 연결한다. 그냥 끝나면 스켈레톤이 휴지 자세(팔 벌림)로 돌아간다.
3. **재생 방법을 바꾼다.**
   - 공격은 움직임 시작 직전부터(`play_from_motion`, 앞 0.06초만 남겨 블렌드가 풀려 나올 거리를 둠). 칠 시각 = (임팩트 − 시작 시각) / 속도.
   - 달리기·걷기 속도는 이동 속도에서 계산한다(`locomotion_speed`, 보폭은 1번에서 잰 값). 'Rune Bastion' 타이틀 고블린은 클립 1.15배로 초속 2.6m를 움직여 보폭의 약 3배로 미끄러졌다.
   - 블렌드 시간을 상태마다 정한다: 맞기 0.08, 반격 0.15, 다음 공격 0.2, 대기로 돌아가기 0.25~0.45, 환호 0.3. 기본값(−1)에 맡기면 곳곳이 튄다.
   - 길 모퉁이에서 방향을 한 프레임에 꺾지 않는다. 경로 위 점을 조금 뒤에서 쫓게 하고(지수 감쇠) 실제 속도 방향을 보게 한다.
4. **대기에 생명을 더한다.** `assets/idle_life.gd`를 캐릭터의 Skeleton3D 자식으로 붙이고, 대기 클립을 재생할 때만 켠다(`set_idle(on, blend)`에 클립의 블렌드 시간을 넘김).
   숨쉬기·체중 이동·둘러보기를 더하고, 골반을 움직인 만큼 다리를 IK로 다시 굽혀 발을 클립 자리에 둔다(발이 뜨거나 묻히지 않음). 자세한 값: [references/idle-life.md](references/idle-life.md).
5. **제자리 돌기를 사람처럼 만든다.** [references/turning.md](references/turning.md)
   - 몸(루트) 회전은 원하는 방향으로 임계 감쇠 스프링(ω 4.5, 최대 2 rad/s): 천천히 출발해 부드럽게 멈춘다.
   - 남은 각도를 `idle_life.turn_lead`로 넘긴다: 고개가 먼저, 가슴이 따라가고, 골반과 발이 마지막.
   - `idle_life.step_turns = true`: 발이 땅에 붙어 있다가 너무 비틀리면(18도·다리 길이의 14%) 한 발씩, 몸이 돌아가 있을 자리를 내다보고 디딘다.
6. **싸움을 박자로 짠다.** [references/fight-choreography.md](references/fight-choreography.md)
   - 달려든 채로 휘두름 → 막힘(불꽃, 공격자 튕김, 수비자 밀림 + 피격 클립 앞부분으로 움찔) → 반격 → 맞은 쪽 비틀거림(밀림 + 뒤로 기울어짐) → 다음 공격은 피격 클립이 끝나기 전에.
   - 밀림과 기울어짐은 속도를 걷어차는 임계 감쇠 스프링으로. 위치를 바로 옮기면 순간이동처럼 보인다.
   - 쓰러질 때도 밀려나며 넘어지고, 수비자는 휘두름을 마친 뒤 천천히 자세로 돌아간다(클립 끝까지 재생하면 칼을 다시 드는 빈 휘두름이 보임).
7. **녹화해서 프레임으로 본다.** 정지 화면 몇 장으로는 미끄러짐·튐이 안 보인다. 20fps 고정 녹화로 한 프레임씩 넘겨 발, 손목, 전환 순간을 확대해 본다(`game-dev/godot-movie-review`).

## 관문

앞 단계의 관문을 통과하기 전에는 다음 단계로 넘어가지 않는다.

| 단계 | 통과 기준 | 확인 방법 |
|---|---|---|
| 1 클립 검사 | 정지된 시작·사망 클립 일어섬 경고를 모두 처리(고치거나 재생 방법으로 피함)했고, 달리기 보폭을 쟀다 | `scripts/clip_audit.gd` |
| 2 불러오기 | 사망 클립 끝 자세가 누워 있고, 한 번 재생 클립이 끝난 뒤 휴지 자세가 보이지 않는다 | `scripts/pose_sheet.gd`, 녹화 프레임 |
| 3 재생 | 달리는 발이 앞뒤로 미끄러지지 않고, 상태가 바뀌는 프레임에 튀는 자세가 없다 | 녹화 프레임(발 확대) |
| 4 대기 | 대기 중 발이 뜨거나 묻히지 않고, 손목·칼이 블렌드와 함께 움직인다 | 녹화 프레임 |
| 5 돌기 | 돌 때 고개가 먼저 돌고, 발이 미끄러지지 않고 디딘다. 90도에 0.5초 이상 | 녹화 프레임(머리·발 확대) |
| 6 싸움 | 공격마다 맞는 쪽 반응(밀림·움찔·기울어짐)이 있고, 쓰러진 적이 다시 서지 않는다 | 녹화 프레임 |

## 확인 목록

- [ ] 클립 고치기는 GLB 공유 리소스에 모델당 한 번만 했다(인스턴스마다 하면 두 번 잘림)
- [ ] 무기를 따로 붙이는 캐릭터는 모든 생성 위치(타이틀, 전투, 아이콘 렌더)에서 무기를 넘기고, 무기 쥔 손이 주먹이며 그 에셋이 그 화면의 청크에 있다
- [ ] 대기 자세의 팔이 몸에서 벌어져 있지 않다(마네킹 A자)
- [ ] 모든 `play()`에 블렌드 시간을 정했다
- [ ] 이동 속도를 바꾸면 클립 속도도 같이 계산된다(숫자 두 개를 따로 맞추지 않음)
- [ ] 위치·회전을 순간 대입하지 않고 스프링이나 보간으로 바꿨다
- [ ] 피격 번쩍임이 가까운 카메라에서 흰 유령처럼 보이지 않는다(세기를 낮추고 서서히 사라지게)
- [ ] 수비자가 화면 밖 적을 오래 쳐다보지 않는다(가까워졌을 때 돌아섬)
- [ ] 헤드리스 디버그 출력은 애니메이션이 멈춰 있을 수 있음을 알고 읽었다(화면 밖 비활성화: godot-movie-review)

## 참고 자료

- [references/imported-clips.md](references/imported-clips.md): VARCO 클립에서 나온 결함과 대처
- [references/idle-life.md](references/idle-life.md): 대기 모디파이어의 구성과 값
- [references/turning.md](references/turning.md): 제자리 돌기(몸 스프링, 고개 앞장, 발걸음)
- [references/fight-choreography.md](references/fight-choreography.md): 한 번의 공방을 박자로 짜는 법과 값
