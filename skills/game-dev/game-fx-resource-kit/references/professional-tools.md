# 전문가 툴 판단표 — 무엇이 지금 못 하는 일을 하게 해 주는가

조사일 2026-12-25. 설치된 것은 Blender 5.2.1과 UE 5.9뿐이다. 가격·약관은 요약 도구로 읽었으므로 **구매 전에 제공처 페이지와 EULA를 다시 읽는다.** 구매·설치·체험판·계정 생성은 매번 사용자 승인을 받는다. "2차"는 기사나 검색 요약만 본 값이다.

**결론: 지금 꼭 사야 할 툴은 없다.** 먼저 무료 경로를 시험하고, 게임 화면에서 9.5점에 못 미친 이유가 도구일 때만 산다.

| 툴 | 가격과 조건 | 자동화(에이전트 운용) | 지금 못 하는 것 |
|---|---|---|---|
| [Houdini Indie](https://www.sidefx.com/products/houdini-indie/) | $299/년, 매출 $100K 이하·24개월 투자 $1M 미만 | 가장 좋음(hython; Indie 허용 여부는 문서 간 표현이 달라 확인 필요) | 매 프레임 형태가 바뀌는 시뮬의 VAT, 제어되는 파괴·액체 |
| Houdini Apprentice | 무료, **비상업**·워터마크 | 학습용 | 출시물에 쓸 수 없음 |
| [IlluGen](https://jangafx.com/software/pricing) | $300 영구, 매출 $1M 미만 | 문서화된 것 없음 | 스타일 FX 메시를 빠르게 제작. 사람이 UI를 다뤄야 한다 |
| [EmberGen](https://jangafx.com/software/embergen) | IlluGen과 같음, 전체 묶음 $525 | 현재 없음(스크립트 API 2027년 1분기 목표, 2차) | 새 능력보다 속도: 모션벡터·6방향 조명 한 번에 출력 |
| [LiquiGen](https://jangafx.com/software/liquigen) | IlluGen과 같음 | 문서화된 것 없음 | 물 튀김 메시. 물이 핵심일 때만 |
| [Cascadeur](https://cascadeur.com/plans) | Indie $96/년($100K 이하), Pro $396/년. 무료판은 비상업 | 앱 안 Python, 헤드리스 미확인 | 물리로 보정한 무게·점프·균형 |
| [Marvelous Designer](https://www.marvelousdesigner.com/pricing) | 개인 $280/년 | Python API, 헤드리스 미확인 | 대화형 봉제와 자연스러운 주름 |
| [Substance Painter 2026](https://store.steampowered.com/app/4329260) | ₩210,000 영구 | 미확인 | 새 능력보다 갑옷 마모·손 채색 속도 |
| [ZBrush](https://www.maxon.net/en/zbrush) | 약 $479/년(2차) | 앱 실행 필요(2차) | 초고밀도 손 조각. 조각하는 사람이 있어야 가치가 있다 |
| Maya Indie | 약 $330/년(2차) | 미확인 | 필수적인 추가 능력 없음 |

## 순서

1. **무료·설치됨:** Blender 3D 연기 6방향 플립북 → Niagara Fluids + Baker 비교 → Blender 메시 플립북. 상세는 [텍스처·플립북](textures-and-flipbooks.md)의 마지막 절.
2. **무료 경로가 화면에서 실패하면:** Houdini Indie(에이전트 운용에 가장 맞음) → IlluGen(사람이 UI를 다룰 때) → Cascadeur(대검 타격·점프·착지의 무게가 모캡 리타깃과 Control Rig Physics로도 부족할 때).
3. **지금은 불필요:** LiquiGen, Marvelous Designer, Substance Painter, ZBrush, Maya Indie. 새 주인공 의상, 갑옷 마모처럼 해당 약점이 화면에서 확인되면 다시 본다.

구매 판단에는 최근 12개월 매출과 24개월 투자액이 필요하다. 체험판 결과물을 출시물에 쓸 수 있는지는 확인하지 못했다.
