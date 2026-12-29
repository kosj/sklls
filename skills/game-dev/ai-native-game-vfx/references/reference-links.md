# 참고 영상·자료·무료 소스 링크

스킬 종류별로 무엇을 보고 어디서 재료를 구할지 찾을 때 읽는다. 2026-11-11~12 ProjectN 원소 마도사 작업에서 모은 것이다. 프로젝트 원본 목록(상세·후보 클립 번호): `Docs/Characters/CHR_002_ElementalMage/AAA/PNMageReferencesV001.md`.

**규칙:** 게임 영상은 **보는 참고**로만 쓴다(자세·박자·형태 관찰). 다른 회사 게임 영상에서 동작을 추출하거나 영상을 내려받아 재료로 쓰지 않는다. 동작·텍스처는 아래 "상업 이용 가능" 소스나 직접 제작한 것만 쓴다.

검증 표시: `확인` = 당시 세션에서 페이지를 직접 열어 제목·주소 또는 라이선스 문구를 읽음. `미확인` = 검색 결과·기사에 실린 주소. 라이선스는 바뀔 수 있으니 쓰기 전에 제공처 페이지를 다시 읽는다.

## 1. 스킬 종류별 참고 영상

| 스킬 종류 | 먼저 볼 것 | 볼 점 |
|---|---|---|
| 기본 마법탄 | [Dragon's Dogma 2 — Mage All Skills](https://www.youtube.com/watch?v=EZwCir5UBKY) (확인), [Hogwarts Legacy 주문 검색](https://www.youtube.com/results?search_query=hogwarts+legacy+all+spells+showcase) (미확인) | 지팡이를 든 3인칭 뒤 카메라, 짧은 지시형 시전(손목 스냅) |
| 화염구·폭발 | [제우스: 오만의 신 — 엘리멘탈리스트 공식 소개](https://www.youtube.com/watch?v=cQf6iTbbuTw) (확인), [Dragon's Dogma 2 — ALL MAGE SKILLS](https://www.youtube.com/watch?v=-4OgPlkXkeU) (확인) | 투사체 머리·꼬리, 명중 폭발의 명도 구조와 지속 시간 |
| 서리·지면파 | 제우스(위), [Lost Ark Sorceress 검색](https://www.youtube.com/results?search_query=lost+ark+sorceress+all+skills+showcase) (미확인) | 원소 간 색·형태 분리 |
| 연쇄 번개 | [Diablo IV Sorcerer 검색](https://www.youtube.com/results?search_query=diablo+4+sorcerer+all+skills+showcase) (미확인), [Throne and Liberty Staff 검색](https://www.youtube.com/results?search_query=throne+and+liberty+staff+all+skills+showcase) (미확인) | 순차 연결, 접점 강조 |
| 폭풍·지속 영역 | 제우스(위), [Dragon's Dogma 2 — Sorcerer All Skills](https://www.youtube.com/watch?v=snT7PQ-er6w) (확인) | 긴 영창 뒤 광역, "상승 소환" 실루엣 |
| 시전 동작 전반 | [Dragon's Dogma 1 — 전체 주문 시연](https://www.youtube.com/watch?v=uCtARsbRjzM) (확인), [FFXIV Black Mage 검색](https://www.youtube.com/results?search_query=ffxiv+black+mage+all+actions+animations+dawntrail) (미확인), [Black Desert Witch/Wizard 각성 트레일러](https://www.youtube.com/watch?v=Rl8vumYCF3o) (미확인) | 주문별 전신 실루엣, 영창→방출 박자 |

제우스 영상의 스킬별 타임코드는 `Docs/Characters/CHR_002_ElementalMage/PNElementalMageFXZeusReference.md`.

### 지면에서 얼음·가시가 차례로 솟는 연출 (2026-11-14 조사, 서리 파동용)

| 자료 | 상태 | 얻은 것 |
|---|---|---|
| [80.lv — Ice Spikes VFX Production: Tips and Tricks](https://80.lv/articles/ice-spikes-vfx-production-tips-and-tricks) | 본문 확인(보조 에이전트 요약) | 가시마다 지연을 달리해 물결처럼, 바닥이 먼저 갈라져 올라온 뒤 가시가 솟음, 바닥이 밀릴 때마다 안개·눈 분출, 중심에 작은 얼음 조각, 본 분출에 맞춘 큰 데칼, 가시 메시마다 카메라 흔들림 |
| [RealTimeVFX — VFX Spike Attack (Riot Style)](https://realtimevfx.com/t/vfx-spike-attack-riot-style-using-popcorn-fx/802) | 본문 확인(보조 에이전트 요약) | 리뷰어 피드백: 가시가 지면을 "뚫고" 나와야 함, 지연을 길게 시작해 점점 짧게(가속하는 물결), 충돌 직전 과장된 한 프레임, 가시는 처음에 매우 밝다가 식어야 함, 대비는 판정과 관련된 끝에 몰기, 입자 수·형태 단순화. 영상: [V3](https://www.youtube.com/watch?v=pibaDnshhGQ), [V2](https://www.youtube.com/watch?v=IuzhRObV-Pw), [V1](https://www.youtube.com/watch?v=P_If_ECu-NY) (직접 재생해 보지는 못함) |
| [RealTimeVFX — Glacial Attack 피드백](https://realtimevfx.com/t/my-first-real-time-vfx-would-love-some-feedback-on-my-work/28523) | 본문 확인(보조 에이전트 요약) | 파편 크기·모양이 너무 고르면 약함, 연기는 지면과 만나는 곳에 뎁스 페이드, 끝에 얼음 조각이 지면을 뚫고 남는 문제 |
| [itch.io SFAS VFX 잼 피드백](https://itch.io/jam/sfasx-game-vfx/rate/554990) | 검색 요약만 | "지면 분출에는 밑동에 힘을 보여 주고 가시 아랫부분을 가리는 것이 필요", 가시가 솟을 때의 카메라 흔들림 호평 |
| 게임 속 유사 스킬(보는 참고) | 설명 글만 확인, 영상 미확인 | New World 얼음 건틀릿 [Ice Spikes](https://newworld.wiki.fextralife.com/Ice+Spikes)(시전자에서 직선 8m로 가시 줄이 뻗음), Palworld [Icicle Line](https://op.gg/palworld/skills/icicleline)(얼음 기둥이 세 방향 직선으로 전진), God of War Ragnarök [Fog of Fimbulwinter](https://godofwar.fandom.com/wiki/Fog_of_Fimbulwinter_(Runic_Attack))(전방 얼음 파도), Lost Ark 소서리스 얼음 스킬 |

공통 결론: ① 제자리에서 커지는 것이 아니라 **지면 아래에서 뚫고 올라온다** ② **줄 단위로 앞에서 뒤로**, 간격이 점점 짧아지며 ③ 솟는 순간 **밑동에서 눈·얼음 조각이 터진다** ④ 바닥 균열이 **먼저** 달린다 ⑤ 솟는 순간 밝았다가 식는다 ⑥ 카메라 흔들림.

## 2. 제작 참고 자료

| 주제 | 자료 |
|---|---|
| VFX 가독성·명도 위계·형태 언어 | [Riot — League VFX Style Guide](https://nexus.leagueoflegends.com/en-us/2017/10/dev-leagues-vfx-style-guide/), [VFX Apprentice — 10가지 요약](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips) |
| 투사체가 전달해야 할 것 | [Anatomy of a League of Legends missile (RealTimeVFX)](https://realtimevfx.com/t/anatomy-of-a-league-of-legends-missile-part-2-what-are-we-communicating-with-our-vfx/13062) |
| 판정과 이펙트의 관계 | [GDC — VFX as a Game Design Language](https://gdcvault.com/play/1027899/Visual-Effects-Summit-VFX-as) |
| 플립북 재생(SubUV) | [Niagara SubUV 설명](https://forums.unrealengine.com/t/community-tutorial-ue5-niagara-subuv-explained-quick-tutorial-for-realtimevfx/2843627), [플로맵·베이크 데이터로 Niagara 구동](https://80.lv/articles/tutorial-driving-niagara-with-flowmaps-and-baked-fluidsim-data) |
| 엔진 내 유체 시뮬 화염·폭발 | [Niagara Fluids 폭발 튜토리얼](https://forums.unrealengine.com/t/community-tutorial-how-to-make-a-realistic-niagara-fluid-explosion-in-unreal-engine-5/1197894), [Niagara Fluids 무료 강좌 소개](https://80.lv/articles/free-niagara-fluids-course-for-unreal-engine/), [베이크한 유체 시뮬을 런타임 FX로](https://forums.unrealengine.com/t/cached-baked-fluid-sim-as-in-game-triggered-fx/1304091) |
| 모캡 리타깃 | [Epic — IK Rig 리타깃 문서](https://dev.epicgames.com/documentation/unreal-engine/ik-rig-animation-retargeting-in-unreal-engine), [Rokoko — 리타깃 가이드](https://rokoko.com/insights/retargeting-made-easy-in-unreal-i-the-ultimate-retargeting-guide), [MoCap Online — UE5 리타깃 실전](https://mocaponline.com/blogs/mocap-news/ue5-animation-retargeting) |
| 게임 애니메이션 원칙 | [The 12 principles of animation in video games](https://gamedeveloper.com/production/the-12-principles-of-animation-in-video-games) |

이 표의 링크는 검색으로 찾은 것이며 본문 전체를 읽고 검증한 것은 아니다.

## 3. 상업 게임에 쓸 수 있는 무료 소스

| 종류 | 소스 | 라이선스 | 쓰임 |
|---|---|---|---|
| 불·폭발·연기 플립북 | Unity Labs VFX 이미지 시퀀스·플립북 | CC0 (확인) | 화염구 AAA001의 충전·머리·꼬리·폭발·연기 시트. 내려받은 주소·해시: `Docs/Characters/CHR_002_ElementalMage/AAA/PNMageFireballVfxSourcesV001.md` |
| 스프라이트(플레어·스파크·연기·원) | Kenney Particle Pack | CC0 (확인) | 섬광·불씨·링 대체 후보 |
| 노이즈·침식 소스 | ambientCG, Poly Haven | CC0 (확인) | 침식·디스토션 텍스처 |
| 볼륨(화염·폭발·연기) | JangaFX 무료 VDB | CC0 (확인) | 플립북으로 렌더. **EmberGen 체험판 출력은 상업 이용 불가** |
| 동작 | CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu) | "free for all uses", 상업 제품 포함 가능, 데이터 자체 재판매만 금지 (확인) | 시전 동작의 무게·박자 |
| 동작 | Quaternius Universal Animation Library | CC0 (확인) | 범용 휴머노이드 클립 |
| Niagara 예제 | Epic Niagara Examples Pack (Fab) | 무료, 라이선스 표기 미확인(UE 전용 추정), Epic 계정 필요 | 구조 참고 |

쓰면 안 되는 것(비상업): Bandai Namco Research Motion Dataset(CC BY-NC), LAFAN1(CC BY-NC-ND), CMU의 4TU FBX 변환본(CC BY-NC), GVHMR·WHAM·MocapNET·VideoPose3D, DeepMotion 무료 등급.

얼음·마법진·번개는 확인된 CC0 소스가 부족하다 → 직접 제작(Blender·절차 생성, [game-fx-resource-kit](../../../game-dev/game-fx-resource-kit/SKILL.md)).

계정이 필요한 소스(Fab, Mixamo, VARCO)는 사용자가 직접 로그인해 받아야 한다.
