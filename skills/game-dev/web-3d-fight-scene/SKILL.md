---
name: web-3d-fight-scene
description: 웹 게임·비주얼 노벨 안에 실시간 3D 검술·격투 장면(컷신, 전투 연출)을 넣을 때 사용. VARCO 3D로 캐릭터 그림 한 장을 3D 모델·자동 리깅·모션(검 휘두르기·막기·피하기·맞기)으로 만들고, three.js로 그린 배경 그림 위에서 재생한다. 모션 구간 고르기, 히트스톱·검기 궤적·먹 튀김·카메라 흔들림 같은 타격감, 숨 맞추기·초식 고르기(QTE), 세로 화면 구도, 헤드리스 검사까지. 3D battle cutscene in browser, three.js skinned character, image to 3D, auto rig, sword fight choreography, hit stop, sword trail, wuxia action, visual novel battle, GLB too heavy for web.
metadata:
  category: game-dev
  tags: [three.js, webgl, 3d, battle, 전투, 검술, 무협, action, cutscene, varco, rigging, animation, 모션, hitstop, visual-novel, playwright, qa]
  version: 1.4.1
  status: stable
  source: "무명검(無名劍) — 무협 비주얼 노벨, 3D 전투 7회 (2026-12)"
---

# 웹 게임 안의 실시간 3D 검술 장면

무협 비주얼 노벨 '무명검'(서장+6장, 3D 전투 7회, 인물 3명 + 먹빛 자객)에서 만든 절차와 도구다.
캐릭터 시트 한 장에서 3D 모델·리깅·모션을 뽑아, 대화 장면에서 쓰던 배경 그림 위에 3D 인물을 올려 싸우게 한다.

```
캐릭터 시트(정면 전신, A자 자세) ─ VARCO Generate3D(tPose=1) ─ Rig ─ Animate × 클립
      └ export_model.mjs ─ 모델 JSON + 텍스처        └ export_model.mjs clip ─ 클립 JSON
motion_sheet.py(구간 고르기) ─ hit_points.py(칼끝으로 닿는 순간·위치 재기) ─ clip_table.json ─ pack_clips.py ─ clips.json
      └ pack_models.mjs ─ 모델·모션을 meshoptimizer로 압축해 게임 b3d/ 로(모델 1.2MB → 0.58MB)
runtime(fighter·fx·battle·scripts) ─ esbuild ─ battle.js ─ 게임의 %battle 연출
battle_qa.py(한 칸씩 돌려 수치 + 대조표 검사) · battle_check.py(실시간으로 끝까지 도는가) · battle_shots.py(구도 확인)
```

## 언제 쓰나

- 2D 비주얼 노벨·웹 게임에 '움직이는 액션'이 필요하다(전투, 대련, 수련, 결투 컷신).
- 그림 한 장으로 3D 캐릭터와 모션을 만들어 브라우저에서 돌리고 싶다.
- 3D 장면이 밋밋하다, 타격감이 없다, 검을 쥐고 있지 않다, 목이 돌아간다, 세로 화면에서 인물이 작다는 말을 들었다.

맞지 않는 경우: 플레이어가 직접 조작하는 액션 게임(이 스킬은 안무가 정해진, 조작 없는 연출 장면), Godot 프로젝트(`game-dev/godot-character-motion`).

## 준비물

- VARCO 3D 커넥터(`Generate3D`, `Rig`, `Animate`). 포인트는 '무명검' 기준 모델 1개 200, 리깅 0, 모션 1개 10(2026-12 확인). 잔액은 커넥터로 볼 수 없으니 사용자에게 묻는다.
- `npm i three esbuild @gltf-transform/core`, `pip install playwright pillow && playwright install chromium`
- 이 스킬의 `scripts/`: `export_model.mjs`, `pack_clips.py`, `pack_models.mjs`(`npm i meshoptimizer`), `motion_sheet.py`, `hit_points.py`, `battle_qa.py`, `battle_check.py`, `battle_shots.py`, `motion_probe.py`·`motion_jerk.py`(끊김 진단: 1/60초씩 기록해 전환 튐·떨림·셰이더 재컴파일을 전후 비교), `motion_pop_check.py`(그 기록에서 한 프레임 튐을 실패로)
- 이 스킬의 `assets/runtime/`: `fighter.js`(인물 만들기, 윤곽선, 주먹 쥐기), `sword.js`(칼 모델: 검·도, 수술), `assets.js`(모델·모션 불러오기와 압축 풀기), `fx.js`(입자·검광·먹 얼룩·충격파), `battle.js`(전투 엔진), `scripts.example.js`('무명검' 안무 7개), `preview.js`·`preview.html`(모션 미리 보기), `debug.js`·`debug.html`(손·검 클로즈업, 칼끝 궤적), `assets/clip_table.example.json`
- 게임 쪽 연결: `game-dev/web-visual-novel` 시작 키트의 `%battle` 연출(엔진이 `battle.js`를 불러 `window.VNBattle.play(id, ctx)`를 부른다)

## 작업 순서

### 1. 모델 만들기 (VARCO)

1. 캐릭터 시트를 **정면 전신, 팔을 몸에서 뗀 A자 자세, 빈손, 단색 바탕**으로 만든다. 긴 치마·바닥에 끌리는 옷은 다리 리깅이 어색해지니 무릎 길이 + 바지로 디자인한다.
2. `Generate3D`: `tPose` 1, `polygonCount` 40000, `textureSize` 2048, `usePbrTexture` 0. 뒤에 `Rig`(`humanoid`)를 간선으로 잇고 함께 실행한다(모델 약 4분, 리깅 약 2분).
3. `Animate`: `mesh`에 리깅 결과의 `taskId`를 intrinsic 값으로 바로 넣을 수 있다(간선 불필요). 대기·막기·맞기는 `inPlace` 1(제자리), **베며 나아가기·뛰기·구르기·숙여 피하기는 `inPlace` 0**(실제 걸음이 담긴다. 아래 '걸음'). 필요한 클립 키는 `get_animation_catalog`로 찾는다.
4. **모션은 인물 한 명에게만 입힌다.** 자동 리깅은 모든 인물에 같은 뼈 이름(Hips, Spine…, RightHand 등 22개)과 축을 주므로, 한 명에게서 뽑은 클립을 다른 인물에 그대로 쓴다('무명검': 모션 14개를 한 번만 만들어 3명이 공유).
5. 내려받기는 `get_output_downloads`에 **nodeId를 꼭 준다**(전체를 훑으면 큰 플로에서 502가 난다).

### 2. 웹용으로 가볍게

```bash
node scripts/export_model.mjs model mj_rig.glb out/mj        # out/mj.json(약 1.1MB) + out/mj.png
node scripts/export_model.mjs clip anim/slash.glb out/clips/slash.json 30
```

- GLB(모델마다 11MB, 모션마다 또 11MB)를 그대로 쓰지 않는다. 정점은 16비트로 줄여 JSON+base64로, 텍스처는 1024 WebP로, 모션은 뼈 회전만 뽑는다. '무명검': 모델 3개 + 모션 18개 = 4.3MB.
- JSON으로 두면 GLTFLoader가 필요 없고, 바이너리를 가려 받는 호스팅(아티팩트 등)에도 올라간다.

### 3. 모션 구간 고르기

카탈로그 클립은 2~36초짜리 '여러 동작 묶음'이다. 이름만 보고 쓰지 않는다.

```bash
npx esbuild assets/runtime/preview.js --bundle --format=iife --outfile=work/preview.bundle.js   # preview.html 과 같은 폴더에
python3 scripts/motion_sheet.py --dir work --model mj --clips slash,guard,dodge --step 0.2
```

- 대조표에서 쓸 구간(`t0`~`t1`)을 읽어 `clip_table.json`에 적는다. 예는 `assets/clip_table.example.json`.
- 대기 자세는 클립 속의 '가만히 선 구간'을 잘라 `loop: 2`(왔다 갔다)로 쓴다. 끝과 처음이 안 이어져도 튀지 않는다.
- `python3 scripts/pack_clips.py clip_table.json out/clips out/clips.json` — 구간이 원본을 벗어나거나 `hit`가 구간 밖이면 실패한다.

**검은 손에 쥐여 주고, 닿는 순간은 칼끝으로 잡는다.** 자동 리깅에는 손가락 뼈가 없어 손이 펴져 있고, '베기'라는 이름의 모션도 원본은 맨손 동작일 수 있다.

- `fighter.js`의 `makeFist`가 검 쥘 손(오른손)의 손가락 정점을 접어 주먹으로 만들고, 손잡이를 그 안에 넣는다. 칼날은 엄지 쪽으로 나가고 손끝 쪽으로 약 57°(`tilt` 1.0) 눕힌다. 손목 뼈에 검을 그냥 붙이면 편 손바닥에서 검이 솟은 것처럼 보인다.
- 방향은 큰 그림으로 확인한다: `debug.js`의 `shot()`으로 손 클로즈업(위·앞·아래)과 대기·치켜듦·내려침·막기 자세를 본다. 150픽셀 대조표로는 쥐었는지, 어느 쪽을 가리키는지 안 보인다.
- 눈으로 고른 `hit`는 검을 쥐면 어긋난다. 칼끝이 앞으로 나가는 순간을 찾아 다시 적고, 그 순간의 칼끝 위치를 재서 `pos`에 넣는다.

```bash
npx esbuild assets/runtime/debug.js --bundle --format=iife --outfile=work/debug.bundle.js    # debug.html 과 같은 폴더에
python3 scripts/hit_points.py --dir work --model mj --table clip_table.json --scan           # 클립마다 칼끝이 앞으로 나가는 순간(후보)
python3 scripts/hit_points.py --dir work --model mj --table clip_table.json                  # hit 마다 칼끝·손 위치를 pos 에 적는다 → 다시 pack_clips.py
```

### 4. 전투 엔진 붙이기

- `assets/runtime/`을 게임의 작업 폴더로 복사하고 `scripts.example.js`를 `scripts.js`로 바꿔 안무를 쓴다. `npx esbuild battle.js --bundle --minify --format=iife --outfile=게임/battle.js`
- `battle.js`의 `CHAR`(인물별 모델·크기·대기 자세·검·궤적 색), `ARENA`(장소별 빛·입자·바닥 색)를 작품에 맞게 고친다. 모델·텍스처·`clips.json`은 게임의 `b3d/`에 둔다.
- 압축: `node scripts/pack_models.mjs out ../game/b3d mj bh ng` — 원본 JSON(base64)을 meshopt로 줄여 같은 이름의 JSON 안에 base64로 넣는다(`.bin`을 내주지 않는 호스팅이 있다: Claude 아티팩트). 정점 순서도 그리는 순서로 다시 늘어놓아 더 줄인다. 런타임은 WebAssembly 해독기를 쓰고, 막혀 있으면 `meshopt_ref.js`(순수 JS)로 푼다. 원본은 `b3d_src/`에 둔다.
- 불러오기: 모델·텍스처·모션을 한꺼번에 받는다. 비주얼 노벨이 같은 장·다음 장에 전투가 있으면 `VNBattle.prefetch(cfg)`로 미리 받는다(시작 키트 `acts.js`의 `ACT_PRE.battle`). '무명검' 마지막 전투의 불러오기가 10.9초 → 2.2초(휴대폰 흉내).
- 느린 기기: 1.5초 평균 프레임이 24ms를 넘으면 그리는 해상도를 2 → 1.5 → 1.25 → 1로 낮춘다. 게임 시계(0.05초로 잘림)가 아니라 실제 걸린 시간으로 잰다.
- 배경은 3D로 만들지 않는다. **대화 장면의 배경 그림을 뒤에 깔고**, 카메라가 돌 때 그림을 조금 밀어 시차를 준다. 인물은 툰 셰이딩 + 먹선 윤곽(뒤집은 껍질)으로 그림과 섞는다.
- 안무는 `await b.attack(공격자, 수비자, {clip, res:'hit'|'block'|'dodge'|'stop'|'air', heavy, name, cam})`, `b.breath()`(조작 없는 숨 한 번), `b.caption()`, `b.frame(구도)`로 쓴다.
- 자막·초식 이름은 원문 언어로 적고, 다른 언어는 `scripts.js`의 `TR[언어]`에 같은 글을 키로 옮긴다. 노벨 엔진이 `lang`을 넘기면 `battle.js`의 `tx()`가 자막·이름·숨 고리·로딩·건너뛰기에 적용한다.
- `attack`은 `pos`에서 공격자가 **설 거리와 몸을 틀 각도**를 구해 칼날이 상대 몸을 지나가게 하고, 닿는 순간에 동작 시각을 맞춘 뒤 히트스톱을 건다(빠른 찌르기는 닿는 자세가 0.1초뿐이라 한 프레임만 어긋나도 지나간다). 맨손(장풍)은 닿지 않는 거리에서 친다. 자세한 것은 [references/choreography.md](references/choreography.md).

### 걸음: 발이 미끄러지지 않게 (2026-12-22)

제자리(`inPlace` 1) 동작을 엔진이 밀어서 옮기면 발이 바닥에서 미끄러지고, 다가가기 → 치기 → 멈추기가 따로 놀아 뻣뻣하다. '무명검'에서 다음처럼 바꿨다.

- `inPlace` 0 클립을 `clip_table.json`에 `rm: 1`로 적는다. `pack_clips.py`(네 번째 인자로 모델 JSON)가 앞으로 나간 거리를 `rm` 배열로 떼어 담고, 비스듬히 나가는 동작은 `yaw`(도)로 앞을 맞춘다. `hit`·`pos`는 `hit_points.py`로 다시 잰다.
- `battle.js`의 `drive()`가 매 프레임 그만큼 인물을 옮긴다. 상대에게 닿을 거리는 배율 `rmK`(0.55~1.6)로 맞추고, 그 밖이면 달려 들어간다. `rmGap`은 겹치지 않을 최소 간격.
- `fighter.js`의 `feet()`가 디딘 발을 그 자리에 붙든다(두 마디 IK). 뛰고 구르는 동작은 뺀다.
- 합은 `b.flow([[공격자, 수비자, 옵션], …])`로 끊지 않고 잇는다. 피한 쪽이 그 힘으로 바로 반격한다. 옆으로 베기, 돌려 베기, 뛰어 베기, 숙이기, 구르기를 섞는다.
- 카메라는 `follow()`가 두 사람의 자리·간격·도약 높이를 계속 따라가고, 닿는 순간 `punch()`로 훅 당겼다 놓는다. 옷자락은 셰이더가 움직임 반대로 늦게 끌고, 빠른 동작에는 `ghost()` 잔상을 남긴다.
- 한 번은 `battle_qa.py`와 함께 발 미끄러짐을 잰다: 디딘 발이 움직인 거리 ÷ 몸이 간 거리('무명검' 대련 1.43 → 0.41), 초당 합 수(0.46 → 0.73).

### 코드로 얹는 동작: 내딛기와 조준 (2026-12-29, '무광 수은 화가')

클립이 짧아 찌르기가 '하다 만 것'처럼 보이면 코드로 더 깊게 민다. 정지 화면으로는 안 보이는 튐이 생기기 쉬우니 `motion_pop_check.py`로 확인한다.

- 당기기 → 밀기 → 버티기 → 빼기로 나누고, 밀기는 시작 자세에서 0.22~0.29초짜리 S 곡선으로 한다. 지수 감쇠는 첫 프레임이 가장 빨라 순간 이동처럼 보인다.
- 버티는 동안 클립은 거의 멈추고(0.04배), 앞으로 간 거리는 뒤이은 걸음에서 조금씩 갚는다. 키 2.8m 보스 기준 깊이 2.6~3.3m, 버티기 0.3~0.6초.
- 무기 방향은 벡터를 직선으로 섞지 말고 두 방향의 회전축으로 돌리며 각속도에 상한을 둔다. 조준 비율은 당길 때부터 찌르기가 끝날 때까지 유지한다.
- 긴 무기는 몸뿐 아니라 덧입은 갑옷 겉면도 피하게 한다. 닿는 순간 곧바로 밀어내면 팔이 튀니, 목표 방향에서 미리 피하고 남은 접촉은 다음 프레임 목표에 조금씩 더한다. 관통 검사는 회피에 쓴 캡슐이 아니라 실제 메시로 한다.
- 얹는 자세의 모든 값에 같은 섞기 비율을 곱한다. 하나라도 빠지면 시작과 끝 프레임에 꺾인다.

### 5. 타격감

한 번의 '닿는 순간'에 여러 감각을 짧게 겹친다(`battle.js`의 `attack`이 한다): 히트스톱(0.075초, 큰 타격 0.15초) + 흰 번쩍임 + 카메라 흔들림 + 불티·먹물 입자 + 검기 + 먹 얼룩 + 수비자 밀림·기울어짐(스프링) + 소리 둘(베는 소리, 맞는 소리). 결정타는 느린 화면 + 집중선 + 초식 이름 붓글씨.
**검광은 휘두르는 칼끝 바로 뒤를 실시간으로 따라 자란다.** 타격 지점에 초승달 그림을 띄우거나(방향이 어긋남), 닿는 순간 띠를 한꺼번에 펼치면(흰 띠가 '찍힌' 듯 보임) 어색하다('무명검'에서 사용자가 두 번 지적).
`battle.js`의 `arc()`가 닿기 0.26초 전에 공격자 자신의 동작을 1/240초씩 돌려 칼끝과 칼날 70% 지점을 인물(root) 좌표로 재 두고, `fx.js`의 `Arcs`가 매 프레임 지금 동작 시각까지만 꼬리 0.11초를 그린다(인물이 움직여도 같이 감). 인물 색에 바깥 가장자리 심만 밝게. 막히면 닿는 데서 멈추고 세 배 빠르게 거둔다.
**칼은 모양을 갖춘다.** 상자 칼날은 싸구려로 보인다: `sword.js`가 검(마름모 단면, 끝이 좁아짐, 곡선 코등이, 끈 감은 손잡이, 수술)과 도(외날, 휨, 원반 코등이)를 만들고, 등줄 어둡게·날 밝게 칠한 Phong 재질이라 휘두를 때 번쩍인다. `CHAR.sword`의 `kind`, `len`, `w`, 색, `tassel`로 인물마다 다르게. `python3 dbg.py`에 `blade` 옵션으로 칼 전체를 눕혀 본다.
**소품은 이야기를 따라간다.** 대본에서 칼이 부러졌으면 그 장면에서 부러뜨리고(`b.breakSword(인물, 0.48)`: 톱니 자리로 끊고 칼끝이 날아가 바닥에 눕는다), 그 뒤 전투는 바뀐 소품으로(`CHAR`에 `mjb`(매화 가지), `mjh`(반 토막 검) 같은 변형을 두고 게임 설정 `battles.<id>.a`로 고른다). 칼이 짧아지면 `reachK`(새 손-칼끝 길이 ÷ 잰 길이)로 닿는 자리를 손 쪽으로 당겨 더 다가서게 한다. '무명검'은 대본에 '반 토막 난 검'이라 써 놓고 전투에서는 온전한 칼을 들고 있었다.
한 인물에서 미리 잰 길을 다른 인물에 옮겨 쓰면 팔·검 길이 차이로 어긋나므로(0.08) 그 자리에서 잰다. 맨손 공격은 칼끝 궤적·검기를 남기지 않는다.
**이펙트는 칼이 닿은 자리에 찍는다**('무명검'에서 "엉뚱한 데 찍히는 이펙트"를 지적받고 고침).
- 불꽃·먹은 `contact()`가 구한 자리: 맞으면 칼날이 지나간 높이의 몸 앞면, 막으면 들어온 칼날 위. 두 사람 사이 가슴 높이 고정은 머리·다리를 지나는 칼에서 허공에 찍힌다. 먹 얼룩은 밀려나는 사람을 따라가게(`follow`).
- 검광은 막히면 닿는 순간에서 멈추고, 맞으면 0.03초, 빗나가면 0.1초 더 간 뒤 거둔다(칼이 상대 몸을 지나 바닥까지 쓸고 가지 않게). 꼬리가 0.11초라 들어 올렸다 내려치는 V자나 넓은 부채꼴 판이 생기지 않는다.
- 예전 칼끝 꼬리(`Trail`)와 검기 띠(`Slashes`)는 없앴다: 꼬리는 닿은 뒤 칼이 상대 몸을 지나가는 길까지 그려 상대 뒤에 색 판이 남았고, 검기 띠는 닿는 순간 찍혔다. 마지막 일격처럼 동작을 직접 걸 때도 `b.arc(인물, 동작, 닿는 시각, 'air')`로 검광을 건다.
- 입자는 화면 높이의 4%보다 크게 그리지 않고 카메라 0.45 안에서는 사라지게 한다(카메라 앞을 지난 불티 하나가 화면 절반 크기의 색 판이 됐다).
- 검 동작 모션은 검을 쥔 인물에게만 쓴다. 맨손 인물에게 검 휘두르기를 시키면 빈손을 휘두른다(맹주에게 넓은 도를 쥐여 줌: `sword.w`로 칼날 폭).
수치는 '무명검' 기준 시작점이다. 박자의 원칙은 `game-dev/godot-character-motion`의 `references/fight-choreography.md`, 층을 겹치는 원칙은 `game-dev/web-rhythm-game`의 `references/feedback-juice.md`와 같다.

### 6. 전투에 조작을 넣지 않는다

- 비주얼 노벨의 전투는 **끝까지 저절로 흐르는 연출**로 만든다. '무명검'은 처음에 숨 맞추기(타이밍 누르기)와 초식 고르기(시간 제한 선택지)를 넣었다가 "이야기 맥락을 끊는다"는 말을 듣고 모두 뺐다.
- 주제는 화면으로 보여 준다: `b.breath()`는 둘레가 어두워지며 화면이 느려지는 박자일 뿐이고(고리 그림은 조작처럼 보여 뺐다), 인물의 고민과 실패(받아 내려다 밀림 → 비움)는 자막과 안무 순서로 쓴다.
- 건너뛰기 단추는 둔다. 전투 하나는 15~30초가 알맞다(공방 5~9번).
- **합을 끊지 않는다**('무명검'에서 "끊기는 느낌"을 지적받고 고침): 합마다 둘이 처음 자리로 미끄러져 돌아가고 자막 뒤 1초씩 서 있던 것이 원인이었다.
  `reset()`은 간격이 1.35~2.1을 벗어났을 때만 필요한 만큼 맞춘다. 반격은 앞 공격의 `keep: true, tail: 0.1~0.3`에 바로 잇는다. 멀면 서서 미끄러지지 않고 달려 들어간다(`run`). 자막 뒤 기다림은 0.3~0.5초.
  카메라가 0.75라디안 넘게 돌아야 하면 천천히 돌지 않고 끊어 붙인다(돌면 인물 몸을 뚫고 지나가 등판이 화면을 가림).

### 7. 검사

빌드 출력에 `error`가 없는지 먼저 본다. 마지막 줄만 보면 빌드가 실패한 채 옛 `battle.js`로 검사하게 된다.

```bash
python3 scripts/battle_qa.py --game 게임폴더 --out qa                         # 한 칸씩 돌리며 수치 검사 + 0.4초마다·타격마다 찍은 대조표
python3 scripts/battle_qa.py --game 게임폴더 --out qa_p --size 390x844        # 세로 화면
python3 scripts/battle_qa.py --game 게임폴더 --out qa --hit-sheet --no-shots   # 타격마다 [닿는 순간, 2칸 뒤, 4칸 뒤]를 크게: 검·검기 방향 보기
python3 scripts/battle_check.py --game 게임폴더                               # 실시간 루프로 모든 %battle 이 끝까지 도는가
python3 scripts/motion_pop_check.py 기록.json --height 1.7                    # motion_probe.py 기록에서 한 프레임에 튀는 곳을 실패로
```

- `battle_qa.py`는 `__bManual`로 실시간 루프를 세우고 `tick(1/30)`을 직접 불러, 전투를 처음부터 끝까지 같은 걸음으로 돌린다. 수치 기준: 목·머리 꺾임 75° 이하, 발이 뜨거나 꺼지지 않음, 두 인물 겹침 없음, 순간 이동 없음, **맞음·막힘에서 칼날이 상대 몸 0.45 안**, **타격 이펙트가 칼날 0.2 안**, **합 사이 둘 다 서 있는 시간 1.6초 이하**(끝맺는 장면 제외), **검 없는 인물의 검 동작 없음**, 페이지 오류 없음, 끝난 뒤 다음 대사로 넘어감.
- 대조표는 사람이 끝까지 본다: 검을 쥐고 있는가, 타격 순간(빨간 테두리)에 칼날이 상대에게 가 있는가, 검기가 칼이 지나간 길·방향과 같은가(`--hit-sheet`), 효과가 인물을 가리지 않는가, 마지막 장면에 두 사람이 다 보이는가.
- 엉뚱한 판·기둥이 보이면 그 타격에서 멈추고 효과 종류(검기·그림·칼끝 꼬리·입자)를 하나씩 끄며 찍어 범인을 찾는다. 꼬리는 `tick` 때마다 다시 켜지므로 `update`를 막아야 꺼진다.
- 화면 몇 장만 찍어 보는 검사로는 '멈춘 자세에서 목이 돌아가는' 것 같은, 시간이 쌓여야 드러나는 문제를 못 잡는다.
- 엔진의 테스트용 전역: `__fullBattle`(자동 플레이에서도 재생), `__bManual`(직접 한 칸씩), `__bFast`(실시간 배속).

## 관문

앞 단계의 관문을 통과하기 전에는 다음 단계로 넘어가지 않는다.

| 단계 | 통과 기준 | 확인 방법 |
|---|---|---|
| 1 모델 | 필요한 포인트 합계를 사용자에게 알리고 잔액을 확인했다. 가장 중요한 것(모델·모션)부터 실행했다 | 사용자 확인, `get_account_and_pricing` |
| 2 변환 | 모델이 미리 보기에서 보이고 텍스처가 맞게 입혀졌다 | `scripts/motion_sheet.py` (모델이 안 보이면 실패) |
| 3 구간 | 쓸 클립마다 대조표로 구간을 읽었다. 손 클로즈업에서 검을 쥐고 있고, 공격 클립마다 칼끝 기준 `hit`·`pos`가 있다 | `scripts/motion_sheet.py`, `scripts/hit_points.py`, `scripts/pack_clips.py` |
| 4 동작 | 전투 한 편의 기록에서 몸이 한 프레임에 튀는 곳이 없다 | `scripts/motion_probe.py`, `scripts/motion_pop_check.py` |
| 5 엔진 | 모든 전투가 가로·세로 화면에서 수치 기준을 통과하고, 실시간으로도 끝나 다음 대사로 넘어간다 | `scripts/battle_qa.py`, `scripts/battle_check.py` |
| 6 구도 | 전투마다 가로·세로 대조표를 끝까지 봤다: 검을 쥠, 타격이 닿음, 인물이 화면 안, 효과·앞사람이 가리지 않음 | `scripts/battle_qa.py` 대조표 (사람이 봄) |

## 확인 목록

- [ ] 모델·텍스처·모션 합계 용량이 목표(예: 5MB) 안
- [ ] 페이지가 숨겨지면 전투가 멈춘다(`ctx.away`)
- [ ] 전투에 조작(타이밍 누르기·시간 제한 선택)이 없고, 건너뛰기와 움직임 줄이기가 된다
- [ ] 전투가 끝나면 배경음과 대화 화면이 원래대로 돌아온다
- [ ] 끊김 점검: `motion_probe.py`로 전투 중 셰이더 프로그램 수가 바뀌지 않고, 동작이 바뀌는 프레임에 큰 튐이 없다(런타임은 동작을 불러올 때 다듬어 초당 120장으로 채우고, 동작 전환은 관성 전환이다)
- [ ] 크레딧에 3D 모델·모션 생성 도구를 적었다

## 참고 자료

- [references/pipeline.md](references/pipeline.md) — VARCO 노드 값, 모델 JSON 형식, 리그의 축, 용량
- [references/choreography.md](references/choreography.md) — 안무 API, 구도 이름, 세로 화면, 전투 설계 예
- `lessons.yaml` — 겪은 문제와 반영한 곳
