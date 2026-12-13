---
name: godot-title-diorama
description: Godot 게임의 타이틀 화면을 메뉴 뒤에서 움직이는 3D 디오라마(성, 영웅, 작은 전투, 하늘)로 만들거나 연출 품질을 올릴 때 사용. 영웅이 버튼에 가림, 타이틀이 밋밋함, 시작하자마자 연출이 안 나옴, 웹에서 3D가 늦게 떠 빈 화면, 미리 렌더링한 그림과 3D가 어긋남, 하늘이 단색, 이펙트가 흰 안개처럼 번짐, 파티클 크기가 안 바뀜. title screen, main menu background, diorama, camera composition, lens shift, off-axis, backdrop crossfade, entrance animation, clouds, particle scale, keep_scale.
metadata:
  category: game-dev
  tags: [godot, godot4, title-screen, 타이틀, main-menu, 연출, camera, 카메라, composition, 구도, lens-shift, backdrop, web, vfx, particles, 파티클, sky, 구름]
  version: 1.0.0
  status: stable
  source: "https://github.com/kosj/rune-bastion-defence"
---

# Godot 3D 타이틀 디오라마 연출

'Rune Bastion'(Godot 4.7.2, 웹)의 타이틀을 세 번 고치며 정리했습니다: 성 앞 영웅과 보병, 몇 초마다 달려드는 고블린, 탑의 사격, 환호, 새 떼.
웹에서는 3D가 청크를 받은 뒤에야 지어지므로 그 전까지 같은 구도의 그림을 보여 주고 이어 붙입니다.
수치는 그 게임 기준입니다(카메라가 2m 영웅에서 약 7m).

## 언제 쓰나

- "타이틀 화면 연출 품질이 떨어져", "메뉴 뒤 배경을 3D로", "영웅이 버튼에 가려"
- "타이틀이 시작하자마자 연출이 안 나와", "웹에서 3D 뜨기 전 화면이 비어"
- "하늘이 밋밋해", "이펙트가 하얗게 번져", "파티클 크기를 바꿔도 그대로야"

## 준비물

- `assets/title_camera.gd`: 카메라 리그(영웅 축 궤도, 렌즈 시프트, 세로 화면, 입장 활강과 대기, 싸움 때 다가가기, 배경 그림 맞추기)
- `scripts/fx_scale_probe.gd`: 이 엔진이 빌보드 파티클 크기를 지키는지 검사(안 지키면 실패)
- `scripts/make_cloud.py`: 부드러운 뭉게구름 4개짜리 텍스처(1024x256)
- `assets/render_backdrops.example.sh`: 입장 첫 자세의 배경 그림을 2.4:1로 렌더링하는 예(테스트 러너 인자는 그 게임 것)
- 캐릭터 동작: `game-dev/godot-character-motion`, 녹화 검토: `game-dev/godot-movie-review`, 웹 로딩: `game-dev/godot-web-performance`

## 작업 순서

1. **지금 타이틀을 녹화해 문제를 적는다.** 정지 화면 말고 30초 녹화(20fps 고정)를 PC 가로·폰 세로 둘 다. 'Rune Bastion' 첫 점검에서 나온 것: 영웅이 버튼 뒤, 카메라가 멀어 영웅이 작음, 느린 궤도뿐, 단색 하늘, 흰 덩어리 이펙트, 앞쪽의 짙은 나무 그림자.
2. **구도: UI를 피해 주인공을 크게.** [references/composition.md](references/composition.md)
   - 가로 화면은 로고·버튼이 왼쪽 절반이다. 카메라를 돌리지 말고 **렌즈 시프트**(frustum offset)로 그림을 오른쪽으로 민다. 원근이 그대로라 어색하지 않다(0.3 화면 높이).
   - 카메라를 영웅 눈높이 가까이(약 7m) 두고, **리그 전체를 영웅 자리 축으로** 천천히 돌린다. 영웅은 화면 같은 자리에 크게 서 있고 성·탑이 뒤에서 미끄러진다.
   - 세로 화면은 시프트 없이 한 걸음 물러나 영웅을 가운데. 입장과 함께 그 자세로 옮겨 가 시작 자세는 가로와 같게.
3. **입장과 배경 그림 잇기.** [references/backdrop-handoff.md](references/backdrop-handoff.md)
   - 3D가 준비되기 전에는 **입장 첫 자세로 미리 렌더링한 그림**을 보여 준다(2.4:1, 가로 시프트로 렌더링, 세로는 그만큼 밀어 맞춤: `place_backdrop`).
   - 3D를 짓는 동안 카메라·궤도를 멈춰 두고(`hold`), 몇 프레임 그려 셰이더·텍스처를 올린 뒤 0.7초 교차 페이드, 그다음 활강(`start`, 3.2초 smoothstep).
   - 로고 등장 애니메이션은 짧은 프레임이 연달아 3번 나온 뒤에 시작한다(최대 2.5초 대기). 첫 프레임들이 길면 애니메이션이 이미 끝나 있다.
   - 디오라마를 바꿀 때마다 그림을 다시 렌더링한다.
4. **순간을 만든다.**
   - 활강이 78%쯤일 때 영웅이 무기를 들어 인사(`entrance_near_end`). 첫 습격은 그 뒤로 미룬다.
   - 싸움 중에는 카메라가 살짝 다가가고(1.1m), 환호가 끝나면 물러난다(`focus_wanted`).
   - 싸움·돌아서기·피격 반응은 `game-dev/godot-character-motion`의 박자와 스프링으로.
5. **하늘과 빛.** [references/sky-light-vfx.md](references/sky-light-vfx.md)
   - 카메라가 거의 수평이면 하늘 위쪽만 보인다. 하늘 그라데이션 곡선을 낮춰 파란색을 지평선 쪽으로 내리고, 성 뒤 멀리 구름 빌보드(`scripts/make_cloud.py`)를 천천히 흘린다.
   - 카메라 뒤 나무 그림자가 앞쪽에 검은 구멍을 내면 그림자 불투명도를 0.8로.
6. **이펙트는 가까운 카메라 기준으로 다시 본다.**
   - 먼저 `scripts/fx_scale_probe.gd`를 돌린다. Godot 4.7.2에서는 빌보드 파티클이 `billboard_keep_scale` 없이는 크기(`scale_amount`)를 버리고 모두 1m 사각형으로 그렸다. 멀리서 보는 전투에서는 티가 덜 났지만 타이틀에서는 불꽃 하나가 영웅을 덮는 흰 안개였다.
   - 타이틀은 `keep_scale`을 켜고 값 그대로 쓴다. 전투 이펙트가 1m 크기에 맞춰 눈으로 조정돼 있으면 전투도 켜되 바닥값을 둔다: 평균 크기가 1m보다 작은 버스트만 1m로 키운다(`size_floor`). 그러면 작은 불꽃은 예전 크기 그대로에 크기 곡선(톡 튐·줄어듦·부풂)이 살아나고, 크게 적어 둔 폭발은 적힌 크기가 된다. 배경 날씨(눈·낙엽)는 바닥값의 절반 아래로.
   - 밝은 발광체(마법 볼트)는 글로가 넓게 번진다. 발광 세기를 낮추고, 궤적은 가늘게, 위로 떠오르지 않게.
   - 타이틀에서 처음 쓰는 이펙트는 카메라에 가려지는 곳에서 한 번 터뜨려 셰이더를 미리 컴파일한다.
7. **녹화로 확인하고 배경 그림을 다시 렌더링한다.** 가로·세로 둘 다, 교차 페이드 앞뒤 프레임이 같은 구도인지 본다.

## 관문

앞 단계의 관문을 통과하기 전에는 다음 단계로 넘어가지 않는다.

| 단계 | 통과 기준 | 확인 방법 |
|---|---|---|
| 1 점검 | PC 가로·폰 세로 녹화로 문제 목록을 만들었다 | 녹화(godot-movie-review) |
| 2 구도 | 두 방향 모두 주인공이 버튼·로고와 겹치지 않고 화면 높이의 1/3 이상 | 스틸 (PC 1280x720, 폰 540x960) |
| 3 잇기 | 교차 페이드 직전(그림)과 직후(3D)가 같은 구도, 빈 띠가 없음 | 청크 도착을 흉내 낸 스틸 두 장 |
| 4 순간 | 입장 끝에 인사, 싸움 때 카메라가 다가갔다 물러남 | 녹화 |
| 5 이펙트 | 파티클 크기 검사를 알고 처리했고, 영웅을 덮는 흰 번짐이 없음 | `scripts/fx_scale_probe.gd`, 녹화 프레임 |
| 6 마무리 | 배경 그림을 다시 렌더링했고, 웹 빌드에서 타이틀이 그림 → 3D로 이어짐 | 렌더 스크립트, 브라우저 스모크 |

## 확인 목록

- [ ] 카메라를 돌려 구도를 피하지 않고 렌즈 시프트로 옮겼다(원근 유지)
- [ ] 배경 그림이 입장 첫 자세·같은 FOV·같은 시프트로 렌더링됐고, 세로에서 밀어 맞춘다
- [ ] 3D를 짓는 동안 궤도·입장·생명 연출이 멈춰 있다(그림과 어긋나지 않게)
- [ ] 로고 등장이 첫 긴 프레임들 뒤에 시작한다
- [ ] 타이틀 이펙트가 가까운 카메라에서 적당한 크기·밝기다
- [ ] 디오라마를 바꾼 뒤 배경 그림을 다시 렌더링했다

## 참고 자료

- [references/composition.md](references/composition.md): 렌즈 시프트, 영웅 축 궤도, 세로 화면, 다가가기
- [references/backdrop-handoff.md](references/backdrop-handoff.md): 미리 렌더링한 그림에서 3D로 잇기, 입장 타이밍
- [references/sky-light-vfx.md](references/sky-light-vfx.md): 하늘·구름·그림자·글로, 파티클 크기 함정, 가까운 카메라의 이펙트 값
