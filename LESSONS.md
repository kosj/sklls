# 교훈 장부 (LESSONS)

> 이 파일은 `scripts/build_index.py`가 각 스킬의 `lessons.yaml`을 모아 만듭니다. 직접 고치지 마세요.
> 새 작품을 시작할 때는 `python3 scripts/lessons.py premortem <카테고리 또는 스킬>`로 필요한 부분만 뽑아 보세요.

교훈 69개 · 스킬 8개

| 단계 | 뜻 | 개수 |
|---|---|---|
| 구조 `structure` | 템플릿·도구가 그 실수를 못 하게 막음 | 20 |
| 자동 검사 `check` | 스크립트가 실패로 알려 줌 | 10 |
| 확인 목록 `checklist` | 관문·확인 목록에 있어 사람이 봐야 잡힘 | 18 |
| 지침 `guide` | 글을 읽고 기억해야 지켜짐 | 21 |

## 다시 겪은 것

| 스킬 | 겪은 문제 | 횟수 | 단계 | 사람 손에 둔 이유 |
|---|---|---|---|---|
| game-dev/godot-character-motion | 돌아설 때 몸 전체가 발바닥째 빙글 돌아 발이 미끄러짐. 발걸음을 넣은 뒤에도 0.25초 만에 머리·어깨·골반·칼이 한 덩어리로 돌아 어색함(사용자가 두 번 지적) | 2 | 구조 |  |
| game-dev/godot-movie-review | 녹화 폴더에 프레임이 1장뿐이고 Unable to create DisplayServer | 2 | 구조 |  |
| game-dev/godot-movie-review | 정지 화면으로는 돌기·미끄러짐이 괜찮아 보였는데 사용자는 어색하다고 함(두 번) | 2 | 구조 |  |

## game-dev/godot-character-motion

검증한 작품: Rune Bastion (https://github.com/kosj/rune-bastion-defence, Godot 4.7.2, VARCO 3D 캐릭터)

| 겪은 문제 | 원인 | 다음엔 | 단계 | 반영한 곳 | 범위 | 횟수 |
|---|---|---|---|---|---|---|
| 돌아설 때 몸 전체가 발바닥째 빙글 돌아 발이 미끄러짐. 발걸음을 넣은 뒤에도 0.25초 만에 머리·어깨·골반·칼이 한 덩어리로 돌아 어색함(사용자가 두 번 지적) | 루트를 목표 방향으로 빠르게 보간만 함. 발은 몸과 함께 돌고, 상체가 앞장서지 않음 | 몸은 임계 감쇠 스프링(상한 2 rad/s), 남은 각을 turn_lead로 넘겨 고개·가슴이 앞장, step_turns로 발을 고정했다가 내다보고 디딤 | 구조 | `assets/idle_life.gd` | 공통 | 2 |
| 공격과 피격 반응이 자연스럽게 이어지지 않음(사용자 지적). 막힌 공격에 수비자가 반응 없고 반격이 갑자기 나옴 | 막힘에 반응 박자가 없고 위치·자세 변화가 없음 | 막힘(튕김·밀림·움찔) → 반격 → 맞음(밀림·기울어짐) 박자, 스프링 걷어차기 | 지침 | `references/fight-choreography.md` | 공통 | 1 |
| 반격 뒤 칼을 다시 머리 위로 드는 빈 휘두름이 보이고 대기로 툭 돌아감 | 공격 클립을 끝까지 재생(마지막 0.3초가 다음 휘두름 준비) | 임팩트 0.12초 뒤 0.45초 블렌드로 대기 | 지침 | `references/fight-choreography.md` | 공통 | 1 |
| 맞은 고블린이 흰 유령처럼 보임 | 흰 오버레이 0.55를 0.12초 켰다 끔, 카메라가 가까움 | 세기를 낮추고(0.2) 서서히 사라지게 | 지침 | `references/fight-choreography.md` | 공통 | 1 |
| 길 모퉁이에서 달리던 적의 방향이 한 프레임에 꺾임 | 경로 구간 방향을 그대로 대입 | 경로 위 점을 조금 뒤에서 쫓고 실제 속도 방향을 봄 | 지침 | `SKILL.md` | 공통 | 1 |
| 수비자가 화면 밖 적을 몇 초씩 옆으로 서서 쳐다봄 | 적이 멀리 있을 때부터 돌아섬 | 3.5m 안에 들어오면 돌아섬 | 지침 | `references/fight-choreography.md` | 그 작품만 | 1 |
| 궁수 탑 궁수가 활 없이 시위를 당김(타이틀과 전투 모두) | 활은 캐릭터 메시에 없고 따로 붙이는데, 궁수 유닛 생성 코드가 무기를 넘기지 않음. 손도 쥔 손이 아니었음 | 활을 붙이고, 원본 GLB에서 왼손을 쥔 손으로 다시 만들어 손잡이 위치를 활 쥠 표에 넣음. 활을 첫 판 청크로 | 확인 목록 | `SKILL.md` | 공통 | 1 |
| 쓰러진 적이 환호하는 영웅 앞에서 팔을 벌리고 다시 섬(전투에서도 가라앉는 동안) | VARCO 사망 클립의 끝 0.06초가 첫(선) 자세로 돌아감 | 불러올 때 마지막으로 누운 키에서 자름(trim_fall). clip_audit가 일어서는 사망 클립을 실패로 알림 | 자동 검사 | `scripts/clip_audit.gd` | 공통 | 1 |
| 적이 달려와 멈춘 뒤에야 휘두르고, 수비자는 칠 때마다 굳었다가 움직임 | VARCO 공격 클립이 첫 자세로 0.43초(유닛에 따라 0.9~19.6초) 정지 | 움직임 직전부터 재생(play_from_motion), 오래 정지하는 클립은 shift_motion. clip_audit가 경고 | 구조 | `assets/clip_fixes.gd` | 공통 | 1 |
| 공격이 끝나고 다음 동작 전 한두 프레임 팔 벌린 휴지 자세가 보임 | 반복하지 않는 클립이 끝나면 플레이어가 멈추고 스켈레톤이 휴지 자세로 돌아감 | animation_finished에서 지연 호출로 마지막 프레임에 멈춰 둠(hold_last) | 구조 | `assets/clip_fixes.gd` | 공통 | 1 |
| 달리는 고블린의 발이 땅에서 미끄러짐 | 클립을 1.15배로 재생하며 초속 2.6m 이동(보폭의 약 3배) | 보폭을 재고(clip_audit) 이동 속도에서 클립 속도를 계산(locomotion_speed) | 구조 | `assets/clip_fixes.gd` | 공통 | 1 |
| 대기 자세가 동상 같고, 움직임을 더하자 발이 바닥에서 떠 보임 | VARCO 대기 클립이 10초 동안 몇 도만 움직임. 골반을 움직이면 발이 같이 움직임 | 대기 모디파이어로 숨쉬기·체중 이동을 더하고 두 마디 IK로 발을 클립 자리에 되돌림 | 구조 | `assets/idle_life.gd` | 공통 | 1 |
| 대기로 천천히 돌아갈 때 칼날이 팔보다 먼저 뒤집힘 | 손목 자세가 고정 0.14초로 들어옴(클립 블렌드는 0.45초) | set_idle에 클립의 블렌드 시간을 넘겨 같은 속도로 | 구조 | `assets/idle_life.gd` | 공통 | 1 |
| 주인공 대기 동작에서 팔이 부자연스러움(사용자 지적). 팔이 몸에서 20~25도 벌어져 뻣뻣함 | VARCO 대기 클립이 팔을 마네킹 A자처럼 벌리고, 대기 모디파이어는 팔꿈치만 굽혔음 | 위팔을 몸 쪽으로 14도(칼 든 팔 70%) 모으는 회전을 대기 모디파이어에 넣음 | 구조 | `assets/idle_life.gd` | 공통 | 1 |
| 리깅 안 된 날짐승(가고일)의 날갯짓을 모델 크기 맥동으로 흉내 내서 날개가 움직이지 않고 몸 전체가 부풀었다 줄었다 함 | 자동 리깅이 사람·4족만 지원해 날개 뼈가 없음 | wing_rig.py로 날개 뼈 다섯 개와 부드러운 가중치를 넣고 코드로 뼈를 돌림(경첩 축은 몸의 앞 방향) | 구조 | `scripts/wing_rig.py` | 공통 | 1 |
| 이미지로 만든 와이번이 정면을 보고 선 자세(꼬리가 아래로)라 위에서 보면 날개만 보이고 몸이 서 있음 | 생성용 컨셉 그림을 정면 호버링으로 그림 | wing_rig.py pitch=로 수평 비행 쪽으로 기울이고 게임의 경첩 축도 같은 각만큼 기울임 | 구조 | `scripts/wing_rig.py` | 공통 | 1 |

## game-dev/godot-movie-review

검증한 작품: Rune Bastion (https://github.com/kosj/rune-bastion-defence, 타이틀 동작 검토)

| 겪은 문제 | 원인 | 다음엔 | 단계 | 반영한 곳 | 범위 | 횟수 |
|---|---|---|---|---|---|---|
| 녹화 폴더에 프레임이 1장뿐이고 Unable to create DisplayServer | 세션이 다시 시작되며 Xvfb가 죽음 | 녹화 스크립트가 화면 서버가 없으면 띄움 | 구조 | `scripts/record.sh` | 공통 | 2 |
| 정지 화면으로는 돌기·미끄러짐이 괜찮아 보였는데 사용자는 어색하다고 함(두 번) | 동작 문제는 프레임 사이에 있음 | 고정 fps 녹화를 한 프레임씩, 부위를 잘라 봄 | 구조 | `scripts/strip.py` | 공통 | 2 |
| 디버그 출력에서 사망 클립 재생 위치가 계속 0이라 원인을 잘못 짚음 | 헤드리스에서는 화면 밖 비활성화 노드가 늘 화면 밖이라 애니메이션이 멈춤 | 동작 디버그 출력은 Xvfb 화면이 있는 실행에서 찍음 | 확인 목록 | `SKILL.md` | 공통 | 1 |
| 발이 그늘이라 디딤·미끄러짐이 안 보임 | 화면 아래쪽, 성 그림자 | 잘라서 밝기 보정(--bright) | 구조 | `scripts/strip.py` | 공통 | 1 |
| 20초 녹화에 15분, 기다리는 동안 아무것도 못 함 | 소프트웨어 GL | 배경으로 녹화(--bg)하고 그동안 다른 검사를 돌림. 해상도를 목적에 맞게 | 구조 | `scripts/record.sh` | 공통 | 1 |

## game-dev/godot-title-diorama

검증한 작품: Rune Bastion (https://github.com/kosj/rune-bastion-defence, Godot 4.7.2 웹 타이틀)

| 겪은 문제 | 원인 | 다음엔 | 단계 | 반영한 곳 | 범위 | 횟수 |
|---|---|---|---|---|---|---|
| 타이틀이 시작하자마자 연출이 재생되지 않음(사용자 지적) | 웹 첫 프레임들이 셰이더 컴파일로 길어, 보기 전에 애니메이션이 끝남. 3D 입장은 짓는 중에 진행됨 | 짧은 프레임 3번 뒤에 로고 등장, 3D는 그림 아래에서 멈춰 짓고 몇 프레임 그린 뒤 교차 페이드·활강 | 지침 | `references/backdrop-handoff.md` | 공통 | 1 |
| 마법 볼트가 날아가며 1m 넘는 흰 공으로 번짐 | 가까운 카메라 + 발광 2.2 + 글로 | 발광을 0.6으로, 궤적을 가늘게, 위로 떠오르지 않게 | 지침 | `references/sky-light-vfx.md` | 공통 | 1 |
| 타이틀 애니메이션·연출 품질이 떨어짐(사용자 지적). 느린 궤도뿐, 단색 하늘, 작은 영웅 | 넓고 먼 고정 구도, 사건 없음 | 영웅 눈높이 근접 구도, 입장 인사, 싸움 때 다가가기, 하늘 곡선·구름, 그림자 옅게 | 확인 목록 | `SKILL.md` | 공통 | 1 |
| 디오라마를 바꿨는데 웹에서 옛 배경 그림이 나옴 | 그림을 다시 렌더링하지 않았거나 JPG를 바꾸고 다시 임포트하지 않음 | 디오라마를 바꾸면 렌더 스크립트 → 임포트. 관문 6 | 확인 목록 | `SKILL.md` | 공통 | 1 |
| 타이틀에서 불꽃·마법 폭발이 영웅을 덮는 흰 안개가 됨. 파티클 크기를 바꿔도 그대로 | Godot 4.7.2 빌보드 파티클이 billboard_keep_scale 없이는 scale_amount를 버리고 1m 쿼드로 그림 | fx_scale_probe로 확인. 타이틀 FX는 keep_scale을 켜고 값을 다시 맞춤. 전투도 keep_scale + size_floor 1.0(작은 버스트만 1m로)으로 바꿔 예전 크기는 지키고 크기 곡선을 살림 | 자동 검사 | `scripts/fx_scale_probe.gd` | 공통 | 1 |
| 해상도에 따라 영웅이 게임 시작 버튼 뒤에 가림 | 카메라가 장면 가운데를 봄. 로고·버튼이 왼쪽 절반을 덮음 | 렌즈 시프트(화면 높이의 0.3)로 장면을 오른쪽으로, 리그를 영웅 축으로 돌려 영웅이 화면 같은 자리에 머물게 | 구조 | `assets/title_camera.gd` | 공통 | 1 |
| 폰 세로에서 배경 그림 오른쪽에 검은 띠, 그림과 3D가 어긋남 | 그림은 가로 시프트로 렌더링. rect를 옮기자 덮을 영역이 비었음 | 시프트 차이만큼 rect를 왼쪽으로 넓힘(place_backdrop) | 구조 | `assets/title_camera.gd` | 공통 | 1 |
| 배경 그림을 다시 렌더링했는데 한 주인공 그림만 옛 장면(활 없는 궁수) | 그 렌더가 실패했는데 스크립트가 지난번 임시 PNG를 그대로 변환함 | 렌더 전에 임시 PNG를 지워, 실패하면 스크립트가 멈추게 함 | 구조 | `assets/render_backdrops.example.sh` | 공통 | 1 |

## game-dev/godot-web-performance

검증한 작품: Rune Bastion (https://github.com/kosj/rune-bastion-defence, Godot 4.7.2 웹)

| 겪은 문제 | 원인 | 다음엔 | 단계 | 반영한 곳 | 범위 | 횟수 |
|---|---|---|---|---|---|---|
| 화면에 보이는 것보다 삼각형이 훨씬 많음(나무 40그루가 184만 중 126만, 그림자 패스 83만) | MultiMesh 하나의 경계 상자가 맵 전체라 카메라·모든 캐스케이드에 늘 전부 들어감 | 큰 소품은 20m 칸마다 MultiMesh를 나눔. 무엇이 삼각형을 쓰는지 그룹별로 숨겨 재고 고침 | 지침 | `references/quality.md` | 공통 | 1 |
| 헤드리스로 잰 프레임 시간 대부분이 대기 시간이었음 | 창이 없으면 Godot가 매 프레임 low_processor_usage_mode_sleep_usec만큼 쉼 | --fixed-fps와 함께 대기를 끄고 잼. 삼각형·드로우는 Xvfb에서 잼 | 지침 | `references/measurement.md` | 공통 | 1 |
| 테마 맵 10개 중 6개의 소품이 평평하고 잎 뒷면이 비어 보임 | 테마별 재질을 새로 만들며 노멀맵·ORM·양면 설정을 옮기지 않음 | 재질을 바꿀 때 원래 재질의 맵과 양면 여부를 그대로 씀 | 지침 | `references/quality.md` | 그 작품만 | 1 |
| 노멀·ORM·건물 albedo를 절반으로 줄이자 금장식 하이라이트가 뭉개짐 | 용량만 보고 줄임 | 가장 가까운 줌·고해상도에서 전후를 찍어 50dB, 8단계 변화 0.1% 기준으로 판단 | 확인 목록 | `SKILL.md` | 공통 | 1 |
| 회선을 제한했는데 청크가 비현실적으로 빨리 옴 | 서비스 워커가 보낸 요청은 CDP 회선 제한을 받지 않음 | 회선 제한 측정은 서비스 워커를 끄고 함 | 확인 목록 | `SKILL.md` | 공통 | 1 |
| 비동기로 짓는 중 다른 화면으로 가면 오류를 수십만 번 찍으며 멈춤 | await 뒤 get_tree()가 null | await 뒤에 is_inside_tree()와 씬 전환 중 플래그를 확인하고 그만둠 | 확인 목록 | `SKILL.md` | 공통 | 1 |
| 폰 브라우저에서 불투명 메시를 두 번 그림 | WebGL이 GPU 이름을 가려 Godot가 모바일 GPU를 못 알아보고 깊이 프리패스를 켬 | project.godot에서 depth_prepass enable.web_android, .web_ios를 false로 | 확인 목록 | `SKILL.md` | 공통 | 1 |
| 첫 타워를 지을 때, 적이 처음 나올 때마다 화면이 멈칫함(2레벨 판 중 GL 프로그램 108개 컴파일) | WebGL2에는 프로그램 바이너리 캐시가 없어 처음 그리는 순간 컴파일함 | 로딩 화면 뒤에서 조명을 켠 프레임·끈 프레임으로 모두 한 번씩 그리는 워밍업. 판 중 컴파일 수를 세어 0인지 확인(워밍업 뒤에 하나라도 있으면 스크립트가 실패) | 자동 검사 | `scripts/shader_compiles.sh` | 공통 | 1 |
| 경량 템플릿으로 낸 웹 빌드에서 오디오 스크립트가 컴파일되지 않음 | 뺀 모듈의 클래스(AudioStreamMP3)를 스크립트가 이름으로만 참조함 | 빌드 전에 뺀 기능의 클래스를 쓰는 곳을 검사해 있으면 멈춤 | 자동 검사 | `scripts/check_classes.py` | 공통 | 1 |
| 폰용 팩에서 일부 모델의 텍스처가 빠짐 | 데스크톱과 내용이 같은 GLB는 임포트 해시가 같아 다시 추출되지 않음 | .godot/imported/<이름>.glb-* 까지 지우고 다시 임포트. 두 팩의 텍스처 목록을 비교해 다르면 빌드를 멈춤(split_pck.py --texture-gaps) | 자동 검사 | `assets/chunked-loader/split_pck.py` | 공통 | 1 |
| 워밍업이 길고, 워밍업에 없는 재질이 처음 나올 때 멈춤이 큼 | Godot 4.7.2 GLES3가 셰이더를 처음 쓸 때 쓰이지 않는 기본 특수화 4개를 먼저 컴파일함(컴파일 시간의 74%) | 엔진 패치로 웹에서 건너뜀. 웹 셰이더 캐시 설정(enabled.web=false)도 함께 꺼야 효과가 있음 | 구조 | `assets/engine/patches/gles3-lazy-shader-variants.patch` | 공통 | 1 |

## game-dev/itch-io-html5-release

검증한 작품: 가위바위비트 (https://github.com/kosj/gawibawi-beat), 우리 아빠 (https://github.com/kosj/novel-farther, https://cozyloop.itch.io/my-dad), Rune Bastion (https://github.com/kosj/rune-bastion-defence, Godot 웹 청크 빌드)

| 겪은 문제 | 원인 | 다음엔 | 단계 | 반영한 곳 | 범위 | 횟수 |
|---|---|---|---|---|---|---|
| 예약 글꼴 이름(RFN)이 있는 글꼴을 WOFF로 바꾸거나 글자를 줄이면 그 이름을 쓸 수 없음 | 형식 변환·글자 줄이기도 '수정'에 해당 | RFN 글꼴은 원본 파일을 그대로 쓰거나 이름을 바꿈 | 지침 | `references/license-audit.md` | 공통 | 1 |
| 표지·배너에만 쓴 글꼴이 크레딧에서 빠짐 | 이미지로만 들어간 글꼴은 파일 목록에 안 보임 | 표지·배너를 만들 때 쓴 글꼴도 크레딧에 적음 | 지침 | `references/license-audit.md` | 공통 | 1 |
| 자가진단용 손 사진 같은 숨은 에셋이 라이선스 목록에서 빠짐 | 화면에 잘 안 보이는 에셋은 목록을 만들 때 놓침 | 숨은 에셋도 목록에 넣음. 실존 인물 사진이면 초상권 확인 | 지침 | `references/license-audit.md` | 공통 | 1 |
| AI 음원 라이선스를 예전 약관 기억으로 판단하다 틀림 | 약관이 바뀌었는데 다시 읽지 않음 | 출시 직전에 약관 원문을 다시 읽음 | 지침 | `references/license-audit.md` | 공통 | 1 |
| Claude 브라우저 도구로 itch.io를 쓸 수 없음 | 사이트 정책 | 입력과 클릭은 사람이 하고, Claude는 클립보드·화면 확인·파일 넣기로 도움 | 지침 | `SKILL.md` | 공통 | 1 |
| CI가 만든 빌드 아티팩트를 작업 환경에서 받을 수 없음(blob 호스트 막힘) | 네트워크 허용 목록 | 배포 브랜치(gh-pages)를 git archive로 받아 zip을 만듦 | 지침 | `SKILL.md` | 공통 | 1 |
| 사용자 PC 폴더의 기존 zip을 새 zip으로 덮어쓰지 못함 | 읽지 않은 파일은 덮어쓰기를 거부함 | 날짜를 붙인 새 이름으로 넣음 | 지침 | `SKILL.md` | 공통 | 1 |
| 공개 폴더에 기획서·프롬프트·메모 같은 내부 자료가 들어감 | 개발용 파일을 가려내지 않고 올림 | zip_check.py folder가 내부 자료처럼 보이는 파일이 있으면 실패함. 확인한 파일만 --allow로 받아들임. index.html 안에 들어간 자료는 따로 봄 | 자동 검사 | `scripts/zip_check.py` | 공통 | 1 |
| 고친 빌드를 올렸는데 지운 파일이 zip에 남거나 새 파일이 빠짐 | 폴더와 zip이 같은지 확인하지 않음 (그림 형식을 바꾸면 옛 파일이 남음) | zip_check.py diff가 same인지 확인한 뒤 올림 | 자동 검사 | `scripts/zip_check.py` | 공통 | 1 |
| gzip 파트로 나눈 Godot 웹 빌드를 itch에 올리면 엔진이 시작하지 않을 수 있음 | itch CDN이 gzip처럼 생긴 파일에 Content-Encoding gzip을 붙여 브라우저가 먼저 풂. iframe 안에서는 서비스 워커도 맞지 않음 | 엔진·팩은 원래 파일로, 서비스 워커는 빼고 zip을 만들고, 다른 출처 iframe + CDN gzip 흉내로 시험 | 자동 검사 | `skills/game-dev/godot-web-performance/scripts/itch_frame_test.py` | 공통 | 1 |
| 원본 그림·녹음(WAV 등)이 배포 zip에 들어감 | 게임 폴더 전체를 그대로 묶음 | --include에 적은 파일·폴더만 담는 스크립트로 zip을 만들고, 원본은 개발 폴더에 둠 | 구조 | `scripts/build_itch_zip.py` | 공통 | 1 |

## game-dev/web-rhythm-game

검증한 작품: 가위바위비트 (https://github.com/kosj/gawibawi-beat)

| 겪은 문제 | 원인 | 다음엔 | 단계 | 반영한 곳 | 범위 | 횟수 |
|---|---|---|---|---|---|---|
| 인식이 느린 폰에서 카메라 프레임을 640 → 480px로 줄였더니 손 인식이 아예 안 됨 | 폰을 손에 들고 찍으면 손이 너무 작아지는데, 입력 품질을 낮추는 최적화를 실제 기기 확인 없이 넣음 | 입력 품질을 떨어뜨리는 최적화는 실제 기기에서 확인하기 전에는 넣지 않음 | 지침 | `references/performance-mobile.md` | 공통 | 1 |
| 카메라 모드에서 FPS가 크게 떨어지고 손 인식도 늦음(폰 흉내에서 6.5~17fps, 촬영→인식 결과 109~258ms) | 배경 사진·카메라 영상·스포트라이트·가장자리 발광·흰 섬광을 매 프레임 화면 전체 크기로 캔버스에 다시 그림. 메인 스레드가 꽉 차 워커의 인식 결과도 늦게 받음 | 화면 전체 그림은 DOM 레이어(배경 div, video, CSS 애니메이션 캔버스, 불투명도만 바뀌는 번쩍임 div)로 옮기고 게임 캔버스는 투명하게. juice.js의 overlay·shakeLayer 옵션 | 지침 | `references/performance-mobile.md` | 공통 | 1 |

## game-dev/web-visual-novel

검증한 작품: 우리 아빠 (https://github.com/kosj/novel-farther)

| 겪은 문제 | 원인 | 다음엔 | 단계 | 반영한 곳 | 범위 | 횟수 |
|---|---|---|---|---|---|---|
| 한 그림으로 대사가 너무 오래 이어짐 | 장면당 그림 1장 | 대사 10~15줄마다 컷이나 표정 변형으로 화면을 바꿈 (컷 115장 추가) | 지침 | `references/script-grammar.md` | 공통 | 1 |
| 왼팔 끝에 오른손 모양 | 손 방향 오류 | 화면 기준으로 쓴 편집 프롬프트 두 개를 동시에 돌려 고르고 그 영역만 합성 | 지침 | `skills/art-animation/ai-character-consistency/references/prompts.md` | 공통 | 1 |
| 장면마다 인물이 달라 보임 | 레퍼런스 없이 생성 | 인물 × 나이대 캐릭터 시트를 모든 생성·편집에 레퍼런스로 연결 | 확인 목록 | `skills/art-animation/ai-character-consistency/SKILL.md` | 공통 | 1 |
| 30대 장면의 아빠가 너무 늙음 | 나이를 말로만 적음 | 해당 나이 시트를 레퍼런스로 다시 그림. 나이는 숫자로 적음 | 확인 목록 | `skills/art-animation/ai-character-consistency/SKILL.md` | 공통 | 1 |
| 5장 이후 아빠가 젊어졌다 늙었다 함 (47장) | 대화 컷을 30대 기준 장면에서 만들어 30대 모습이 옮겨 감 | 장 순서 대조표를 그 장의 캐릭터 시트와 나란히 보고, 40대 시트로 머리·얼굴만 편집해 합성 | 확인 목록 | `scripts/scene_sheet.py` | 공통 | 1 |
| 젊은 얼굴에 흰머리만 있음, 장면마다 나이가 흔들림 | 흰머리로만 나이를 표현하고 장 범위마다 단계를 다르게 줌 | 나이대마다 시트 하나(얼굴형·피부·머리색 명시), 모든 장면에 같은 시트·같은 문장 | 확인 목록 | `skills/art-animation/ai-character-consistency/SKILL.md` | 공통 | 1 |
| 연인보다 지나치게 늙어 보임 | 한 인물만 보고 나이를 정함 | 상대역과 함께 나오는 장면으로 시험한 뒤 시트 확정 | 확인 목록 | `skills/art-animation/ai-character-consistency/SKILL.md` | 공통 | 1 |
| 거울에 비친 인물만 안 고쳐짐 | 합성이 가장 큰 변화 한 곳만 잡음 | 전후 비교표의 전체 그림에서 빠진 곳을 찾고, 두 번째 곳은 상자 합성 | 확인 목록 | `skills/art-animation/ai-character-consistency/scripts/review_pairs.py` | 공통 | 1 |
| 화풍 두 가지를 같이 유지 | 처음에 결정을 미룸 | 화풍 하나로 정리하고 쓰지 않는 그림 삭제. 시작할 때 화풍·해상도를 먼저 확정 | 확인 목록 | `SKILL.md` | 공통 | 1 |
| 손잡이 두 개인 컵, 뒤에서 화면이 보이는 노트북 | 생성 그림의 소품 오류 | 그림 검수 목록으로 확인하고 부분 수정 | 확인 목록 | `skills/art-animation/ai-character-consistency/SKILL.md` | 공통 | 1 |
| 실제 브랜드 로고가 그림에 들어감 | 생성 그림에 섞여 나옴 | 검수 항목에 넣고 지워서 수정 | 확인 목록 | `skills/art-animation/ai-character-consistency/SKILL.md` | 공통 | 1 |
| 공개 게임에 제작 자료 메뉴(기획서·프롬프트)가 있음 | 개발용 화면을 그대로 둠 | 출시 전 화면과 그 화면만 쓰던 데이터를 함께 뺌 | 확인 목록 | `SKILL.md` | 공통 | 1 |
| 내려받은 그림 합성 실패 | 다운로드가 중간에 끊김 | 받은 그림을 끝까지 열어 보고 잘렸으면 다시 받는 스크립트로 내려받음 | 자동 검사 | `skills/art-animation/ai-character-consistency/scripts/varco_results.py` | 공통 | 1 |
| 말하는 사람이 바뀔 때 얼굴 창 흐림이 늦게 켜지며 깜박임 | 얼굴 창의 조상에 opacity 애니메이션 | 시작 키트 엔진에 고친 구조(조상은 transform만, 페이드는 흐림 요소 자신이)가 들어 있음. 엔진을 고쳤으면 web-game-mobile-polish의 check_blur_flicker.py로 확인 | 구조 | `assets/starter/tools/engine.html` | 공통 | 1 |
| 휴대폰에서 백그라운드로 가도 소리가 계속 남 | 숨겨진 페이지 처리 없음 | 시작 키트 엔진에 숨김·복귀 처리가 들어 있음. 엔진을 고쳤으면 web-game-mobile-polish의 check_background_audio.py로 확인 | 구조 | `assets/starter/tools/engine.html` | 공통 | 1 |

## web-frontend/webcam-hand-gesture

검증한 작품: 가위바위비트 (https://github.com/kosj/gawibawi-beat)

| 겪은 문제 | 원인 | 다음엔 | 단계 | 반영한 곳 | 범위 | 횟수 |
|---|---|---|---|---|---|---|
| 폰에서 GPU 방식이 손을 못 찾아도 CPU로 바뀌지 않음(전환이 늘 실패, 오류 문구도 안 보임). 모델 바꾸기도 실패 | tasks-vision은 인식기를 만들 때마다 전역 ModuleFactory를 쓰고 지우는데, 모듈 워커 우회에서 wasm 로더를 처음 한 번만 실행함. 가짜 인식기가 이 동작을 흉내 내지 않아 시험에서 안 보임 | 워커 make()에서 ModuleFactory가 없으면 보관한 로더 본문을 다시 실행. 가짜 인식기가 ModuleFactory를 쓰고 지우게 하고 recreate_test.py로 전환·모델 바꾸기를 검사 | 자동 검사 | `scripts/test/recreate_test.py` | 공통 | 1 |
