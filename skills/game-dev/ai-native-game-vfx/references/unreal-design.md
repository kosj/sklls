# 레이어·Niagara 구성·게임 연결 계약

현재 효과의 기존 job 안에 설계를 짧게 기록한다. 큰 효과만 별도 문서로 나누고 job에서 연결한다. [네이티브 작업 경로](unreal.md)와 [채택 기준](acceptance.md)을 함께 적용한다.

## 레이어와 시간 단계

| 역할 | 목적 | 설계·검수 포인트 |
|---|---|---|
| Core | 주 형상과 가장 중요한 게임 정보 | 실제 피해 범위·방향·속도·접촉 위치에 연결. 실루엣·주목점·크기를 실제 카메라에서 확인. |
| Secondary | 주 형상을 받치는 흐름·질감·꼬리 | Core보다 주목도가 앞서지 않게 밀도·명암·수명을 조절. 독립 수명이나 품질 제어가 필요한지 확인. |
| Accent | 방출·접촉 등의 짧은 강조 | 실제 사건에 피크를 맞추고 중복 생성·과노출·섬광 반복을 확인. 빗나간 타격에 명중 강조를 만들지 않음. |
| Dissipation | 소멸·잔류·종료 전달 | 새 생성 종료와 기존 입자 소멸을 분리. 실제 위험이 끝난 뒤 잔류가 계속 피해를 암시하지 않게 설계. |

역할은 별도 시스템/이미터 개수 규칙이 아니다. 같은 시뮬레이션을 공유할 수 있으면 렌더러·재질·파라미터 제어로 묶고, 좌표계·수명·독립 컬링·Sim Target이 달라야 하면 분리한다. 모든 효과에서 네 역할을 똑같이 강조하거나 같은 명암·색 비율을 강제하지 않는다.

각 역할에 사용/생략 이유, 준비→방출→명중→잔여물 중 활성 구간, 실제 이벤트·데이터 원점, 종료 조건, 품질 축소 조건을 적는다. 빌드업·명중 피크·잔류 시간을 실제 애니메이션과 게임 사건에서 읽는다. 소멸은 무조건 준비보다 짧아야 한다는 식의 고정 공식으로 정하지 않는다. 높은 속도의 머리·꼬리는 실제 프레임에서 점멸·끊김을 확인하고 형태·방향·표현 길이를 조정한다.

## 구성 표

| 구성 | 기록할 계약 |
|---|---|
| Niagara System | 실제 경로, 포함 역할·이미터, Effect Type, 루프·전체 수명, 시작·정지·완료·컬링·풀링 방식 |
| Emitter·Modules | System 내 식별자, CPU/GPU Sim Target, local/world 좌표, Spawn/Update 단계·최종 모듈 순서와 덮어쓰기, 수명·Bounds |
| Renderer·Material | Sprite/Ribbon/Mesh 등 종류, 속성 바인딩, 마스터/인스턴스 경로, Blend·알파·색/강도·소멸 입력 |
| Texture·Mesh | 재사용/복제/신규 이유, 실제 참조, 메시 단위·축·피벗·UV/LOD 또는 텍스처 채널·색 공간·알파 방식 |
| Blueprint/C++ | 소유 타입·컴포넌트, 승인/방출/접촉/종료의 실제 호출 지점, 월드 위치·부착 소켓, 파라미터 공급자와 정리 책임 |

Emitter Spawn/Update와 Particle Spawn/Update를 구분하고 필요한 경우에만 Event Handler·Simulation Stage를 사용한다. 모듈은 같은 단계 안의 순서와 최종 바인딩까지 확인한다. 새 C++가 필요하면 프로젝트 명명 규칙과 실제 `Niagara` 모듈 의존성·include를 확인한다. 설계 문서 때문에 기존 타입·애셋 이름을 일괄 변경하지 않는다.

게임 외부 제어는 노출된 User 파라미터를 명시적 계약으로 사용한다. 이름(예: 실제 애셋의 `User.Radius`)·타입·단위·좌표계·기본값·공급자·공급 시점·소비 모듈/재질을 기록한다. 선언만 있고 사용하지 않는 입력이나 뒤 모듈이 덮어쓰는 값을 성공으로 취급하지 않는다. 반지름·속도·위험 구간은 게임 데이터에서 받고, Niagara가 피해 판정을 대신하지 않는다.

## 실행 가능한 API와 에디터 작업

작업별로 아래 정보를 기록하고 현재 도구 스키마·설치 헤더·반사 API를 대조한다.

| 항목 | 기록 |
|---|---|
| 수행할 작업 | 수정 애셋·그래프·프로퍼티·런타임 호출 |
| 실행 경로 | 지원 MCP 우선 → 미지원 작업만 네이티브 UI/노출 API·최소 보완 |
| 확인 근거 | 도구 이름·입력 스키마 또는 엔진 헤더/반사 함수와 버전 |
| 상태 | 호출 가능 확인 / 에디터 작업 필요 / 미확인 / 연결 실패 |
| 완료 증거 | 저장·컴파일·값 readback·소비 연결·실제 재생. 아직 없으면 미완료 |

설치 UE 5.8 `NiagaraFunctionLibrary.h`에서 `SpawnSystemAtLocation`/`SpawnSystemAttached`, `NiagaraComponent.h`에서 `SetVariableFloat`/`SetVariableLinearColor` 선언을 확인했다. 생성 함수는 actor construction에서 안전하지 않다고 표시되므로 지원되는 런타임 시점에 호출한다. 생성 실패·컬링의 null 결과를 처리하고, Spawn 때 필요한 입력은 auto-activation 전에 공급한 뒤 활성화하도록 현재 호출 계약을 확인한다. 함수 존재 확인은 컴파일·실행 성공의 증거가 아니다.

UE 5.8의 User parameter store에는 `User.` 없는 별칭을 리다이렉트하는 구현이 있다. 예제의 접두사 유무만으로 오류를 단정하지 말고 실제 전체 이름·타입·readback·소비 결과로 확인한다. 또한 일반 setter의 존재만으로 모든 내부 namespace가 게임 제어 계약으로 동작한다고 가정하지 않는다.

일반 C++ 그래프 편집 함수가 있다고 Python에 노출됐다고 가정하지 않는다. 반대로 Python으로 Niagara 작업 전체가 불가능하다고 단정하지 않는다. 필요한 그래프 편집이 현재 MCP/반사 API에 없으면 기존 템플릿의 제어 가능 범위를 먼저 쓰고, 남는 부분은 정확한 애셋·스택 단계·모듈·입력/연결·저장 검수 항목으로 에디터 작업을 지정한다. 외부 스킬의 `duplicate_template` 같은 전용 도우미를 Unreal 내장 함수로 호출하지 않는다. 필요한 에디터 도구가 없으면 가능한 제작을 진행하고 그 작업만 미완료로 남긴다.

## Bounds·수명·반복 생성

- GPU 이미터는 CPU용 동적 Bounds만 믿지 않는다. 현재 버전의 Fixed/Programmable 등 지원 모드와 Component/System/Emitter override를 확인한다. 이동 거리·입자 수명·확산·최대 크기를 포함해 실제 경계에서 화면 소실과 과도한 잔류 렌더를 확인한다. `속도×수명` 하나로 모든 크기를 확정하지 않는다.
- one-shot/loop, auto-destroy, pooling mode와 소유자를 명시한다. 수동 반환 모드는 완료 후 반환 경로를 둔다. 생성·재활성화·파라미터 초기화·해제 비용을 별도로 확인한다.
- 충돌 뒤 이동 소스를 파괴해 꼬리가 갑자기 사라지는 경우 기존 입자가 끝날 수 있는 종료/분리 구조를 선택한다. `Deactivate()` 또는 풀 반환만으로 원하는 잔류가 보장된다고 가정하지 않는다. 사망·취소·정지·장면 전환에서도 실제 정리를 확인한다.
- 높은 생성 빈도는 시스템 수·동시 입자·RT/GPU 비용을 함께 측정한 뒤 풀링, 기존 시스템 재사용, 지원되는 Data Channels·경량 이미터 중 적합한 수단을 선택한다. 기능 이름만으로 최적화를 완료했다고 쓰지 않는다.
- 파편의 시각 표현과 실제 Chaos 파괴는 구분한다. 실제 파괴가 요청된 경우에만 별도 물리·충돌·수명 예산을 정하고 현재 엔진 기능을 조사한다. VFX 제작에 파괴 파이프라인을 자동 추가하지 않는다.

## 선택적으로 통합한 출처

- [Scenario Unreal VFX 원본](https://github.com/scenario-labs/skills/blob/main/skills/game-engines/unreal/scenario-unreal-vfx/SKILL.md): 템플릿·파라미터 계약, 장면 전체 비용, 게임 정보와 품질 축소의 관계를 참고했다. 원문도 에디터 코드 미실행을 명시하므로 전용 도구·고정 예산·특정 시각 스타일을 기본값으로 복제하지 않았다.
- [Unreal Niagara 스킬 원본](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/main/skills/unreal/unreal-niagara/SKILL.md): 계층·모듈 순서·생성/제어와 수명 경계의 누락을 보완했다. 파라미터·Bounds의 절대 표현은 설치 소스로 좁혔다.
- [Epic Niagara 개요](https://dev.epicgames.com/documentation/en-us/unreal-engine/overview-of-niagara-effects-for-unreal-engine), [Scalability와 최적화](https://dev.epicgames.com/documentation/en-us/unreal-engine/scalability-and-best-practices-for-niagara): 구조·재사용·CPU/GPU 및 인스턴스/이미터 비용의 1차 근거다. 문서의 과거 버전 예시는 현재 기능 지원 확인을 대체하지 않는다.

Core/Secondary/Accent/Dissipation 구분은 이번 사용자 요구다. 외부 가이드의 규칙보다 현재 사용자 지시와 검증된 프로젝트 공정을 우선한다.
