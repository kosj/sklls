# Unreal 네이티브 제작 경로

먼저 프로젝트 규칙, 설치 엔진 버전·헤더, 실제 로드된 모듈과 활성 에디터/프로젝트를 확인한다. 사용 가능한 Unreal MCP 도구의 이름·입력 스키마를 조회한다. 과거 프로젝트의 포트·PID·API를 복사하지 않는다.

신규 제작이나 구조 변경은 [레이어·Niagara 구성·게임 연결 계약](unreal-design.md)을 먼저 정한다. API와 에디터 작업의 경계, Bounds와 수명·풀링의 판단도 해당 문서를 따른다. 아래의 프로젝트별 진단 사례를 모든 효과의 필수 작업으로 확대하지 않는다.

| 작업 | 우선 경로 | 필요한 확인 |
|---|---|---|
| 조사·애셋 참조·저장 | MCP 애셋/오브젝트 도구 | 실제 경로·클래스·참조·패키지 저장 결과 |
| 재질 | MCP 재질 노드/연결/컴파일 | Blend/Shading/TwoSided/용도 플래그, 파라미터·채널·컴파일 오류 |
| 파티클·빔·리본 | MCP가 지원하는 Niagara 편집 | 시스템/이미터/렌더러, 사용자 파라미터, Bounds·수명·Effect Type |
| 베이크 | 지원되는 Baker 도구, 없으면 네이티브 UI/API | 실제 시뮬레이션, 구도·시간·타일·출력과 샘플링 |
| 게임 연결 | 기존 게임 이벤트·엔진 컴포넌트 | 월드/소켓 원점, 실제 충돌, 체인 접촉 좌표, 영역 틱과 정리 |
| 검수·성능 | MCP 플레이/캡처·엔진 진단 | 실행 모듈·맵·카메라·설정·비교 조건·결과 파일 |

지원되지 않는 작업은 설치 엔진 헤더와 Python API를 읽고 최소 범위로 보완한다. MCP 연결 실패는 재연결/진단 대상으로 남기며, 그 사실만으로 API가 없다고 단정하지 않는다. 같은 에디터의 변이 작업은 한 담당이 수행한다. 다른 에디터·빌드가 있으면 정확한 프로젝트·PID·모듈 조합을 식별하고 일괄 종료/전체 저장을 피한다.

다른 세션을 유지한 코드 검증이나 탈락 후보의 실제 삭제가 필요하면 [Unreal 공통 작업](../../../art-animation/pn-character-parts/references/unreal-operations.md)의 해당 항목을 따른다. 독립 빌드 환경을 모든 VFX 수정의 필수 단계로 늘리지 않는다.

### 새 재질이 기본 재질로 대체될 때

Niagara 시스템과 재질의 컴파일 성공만으로 해당 렌더러용 셰이더가 유효하다고 판단하지 않는다. 로그에 `missing usage flag NiagaraSprites! Default Material will be used in game`가 있으면 실제 재질의 해당 용도 플래그를 읽고, Sprite 용도만 설정·컴파일·저장한 뒤 새 컴포넌트의 화면을 확인한다. Mesh/Ribbon 등 다른 용도를 일괄 켜지 않는다. `bAutomaticallySetUsageInEditor=true`도 실제 사용 플래그를 대신하지 않았다. UE5.8 ProjectN V053에서는 이 누락이 청색 체크 사각형을 만들었고, 수정 후 검토 프레임에서 사각형이 사라졌다. 원본 경고와 전후 근거는 `Saved/PNElementalMagePilot/FrostV053/PNFrostUsageFixV053.json`, `PNObservedCorrectedV053.json`이다. 별도 Decal의 첫 사용 흰 사각형까지 같은 원인으로 확정하지 않는다.

### Decal 준비와 지연 readback의 종료 경계

Niagara 준비 완료는 별도 Deferred Decal 재질의 셰이더 완료를 보증하지 않는다. UE5.8은 미완성 Decal 셰이더에 fallback을 사용할 수 있다. 실제 base material의 `IsComplete()`와 첫 시전 픽셀을 대조하고, 필요한 경우 기존 로딩 단계에서 `EnsureIsComplete()`를 사용한다. 시전 도중 동기 컴파일·임의 프레임 대기·전역 timeout 변경을 추가하지 않는다. V054 준비 로그의 `complete_before=0 → complete_after=1`은 대기 완료 증거이며 자체로 전체 미술 합격은 아니다.

촬영 최적화는 정상 종료까지 확인한 작은 실험으로 다룬다. UE5.8 `framegrabber.framelatency`의 0이 CPU/GPU 동기화를 유발한다는 도움말만으로 1/2를 채택하지 않는다. ProjectN의 `Capture->Close()` 즉시 Finalize 경로에서는 마지막 미완료 Surface를 배출하지 못해 `FFrameGrabber::Shutdown()`의 무기한 대기에 걸릴 수 있었다. V054의 latency2 실험은 실패 자료를 보존하고 철회했으며 이 경로는 기본값0을 유지한다. 다른 캡처 경로의 지연 readback까지 불가하다는 일반 규칙은 아니다.

### 중첩 Transform을 쓰는 경우

확인한 UE 5.8 ToolsetRegistry의 `TransformConverter.h/.cpp`는 `location`, FRotator인 `rotation`, `scale`을 사용한다. 아래는 문법 예시이며 특정 장비의 피팅값이 아니다.

```json
{"location":{"x":0,"y":0,"z":40},"rotation":{"pitch":0,"yaw":0,"roll":0},"scale":{"x":1,"y":1,"z":1}}
```

raw FTransform의 `translation`·쿼터니언·`scale3D`를 이 codec에 그대로 넣지 않는다. 현재 설치 버전의 스키마/변환기를 읽고, setter·저장 응답이 true여도 위치·회전·스케일의 숫자를 readback한다. 예컨대 지팡이/효과 원점 offset이면 기대한 상대 위치와 단위 스케일이 유지되는지 확인하고 필요한 패키지만 저장한 뒤 새 런타임의 부모/소켓·최종 월드 위치·보이는 결과를 대조한다. 이 사례는 Transform 변환의 오류를 찾는 방법이며 모든 애셋 작업에 별도 검수 단계를 늘리는 규칙은 아니다.

UE5.8 ActorTools의 부분 transform은 실제 두 제작 에디터에서 생략한 위치/회전을 보존하지 않았다. 회전만 전달한 촬영 카메라가 원점으로 이동해 검은 영상이 나왔고, 위치만 전달한 다른 카메라는 회전이0으로 바뀌었다. 해당 setter를 쓸 때는 먼저 전체 transform을 읽고 바꿀 축만 수정한 뒤 세 항목을 모두 전달한다. 스키마의 '생략하면 유지' 설명과 현재 실행 결과가 다르면 실제 결과를 기준으로 한다.

### Python 회전·참조 호출

UE5.8 Python `unreal.Rotator`는 native MakeRotator의 roll/pitch/yaw 계약을 사용한다. C++ FRotator 순서를 그대로 옮기지 말고 `unreal.Rotator(pitch=…, yaw=…, roll=…)`처럼 이름을 명시한다. 다른 회전 API의 순서를 대신 정의하는 규칙은 아니다.

MCP 참조 필드에서는 입력 경로 문자열과 출력 `{"refPath": 같은경로}`가 같은 대상을 뜻할 수 있다. 관측된 참조 필드만 구조를 인식해 비교하고 원본 응답은 보존한다. 임의 문자열·배열·null까지 느슨하게 정규화하거나 참조 일치만으로 실제 재생을 승인하지 않는다.

### Thin Translucent 표면의 소멸

UE5.8 `ThinTranslucentCommon.ush`는 MP_Opacity에 해당하는 표면 피복과 custom output의 `SurfaceCoverage`를 별도로 처리한다. 후자를 1로 고정하면 MP_Opacity가 0이어도 반사·흡수 기여가 남을 수 있다. 입자 수명으로 전체 표면이 사라져야 할 때는 custom `SurfaceCoverage`에도 해당 알파를 연결한다. 회색 높이 마스크는 노멀 벡터가 아니며, 투영 좌표가 UV0와 다르면 해당 좌표계에 맞는 네이티브 높이→노멀 변환을 사용한다. 이 사례의 연결·셰이더 근거는 ProjectN V041 기록에 있으며 실제 소멸 검수와 아트 채택은 별개다.

### Niagara 설정과 실제 입자값이 다를 때

마도사 문양에서는 MCP `GetSystemCompileState`가 UpToDate이고 컴포넌트가 active여도 목표 크기700이 실제 입자의 SpriteSize50으로 남았다. 설정값/override와 실행 중 입자 속성을 구분한다. 이런 불일치가 있으면 해당 렌더러의 속성 바인딩과 실제 입자 크기·방향·색을 네이티브 SimCache 등으로 읽는다. 이 사례는 네이티브 `RequestCompile(true)`와 `WaitForCompilationComplete(true,false)` 후 새 PIE에서700×700·Facing Up·Alignment X를 확인했다. 모든 효과에 강제 컴파일이나 캐시를 요구하는 절차는 아니다.

이번 CPU 이미터의 정지된 컴포넌트는 즉시 캡처에서0프레임을 반환했다. 이를 입자 없음으로 단정하지 않았다. 필요 시 명시적 캐시를 먼저 만들고, 동기 호출 안에서 컴포넌트 정지만 잠시 해제해 시뮬레이션을 전진시키지 않고 읽은 뒤 원래 상태로 복원한다. 설치 버전의 함수 인자를 확인한다.

```python
lib = unreal.NiagaraSimCacheFunctionLibrary
params = unreal.NiagaraSimCacheCreateParameters()
cache = lib.create_niagara_sim_cache(component)
was_paused = component.is_paused()
try:
    component.set_paused(False)
    lib.capture_niagara_sim_cache_immediate(cache, params, component, False)  # advance_simulation=False
finally:
    component.set_paused(was_paused)
assert cache.get_num_frames() > 0
```

컴파일·SimCache·고해상도 캡처가 끼어든 진단 실행의 hitch는 게임 FX의 정상 비용과 분리한다. 화면/데이터 검수 뒤의 별도 반복 실행에서 실제 성능을 측정한다.

InitializeParticle의 초기 범위와 Particle Update 이후의 값도 구분한다. 예를 들어 `ScaleMeshSize`가 `Particles.Initial.Scale`에 성장 곡선을 곱하면 재생 중 `Particles.Scale`은 초기 최대값보다 클 수 있다. 초기값 검사는 해당 입력/초기 속성에, 재생값 검사는 최종 모듈과 관측 시점의 곡선에 맞춘다. 컴포넌트 나이만 있고 개별 `NormalizedAge`·초기 난수값이 없으면 정확한 순간 배율을 역산했다고 주장하지 않는다.

방향을 가진 스프라이트는 이미터의 `bLocalSpace`, 속성 작성 좌표계, 렌더러의 Facing/Alignment 바인딩을 함께 읽는다. UE5.8의 `Engine.Owner.SystemXAxis`는 월드 축이며, local-space 렌더러가 이를 다시 월드 변환하면 회전이 중복될 수 있다. 확인한 화염 후보는 local-space 머리 불꽃에 로컬 X 상수, world-space 꼬리에 Owner X를 적용했다. 뒤쪽 SetParameters 모듈이 초기 SpriteSize를 덮어쓰는지도 최종 스택에서 확인한다. 프로젝트의 의도에 맞는 좌표계를 사용하며 다른 효과에 X축이나90도를 일괄 적용하지 않는다.

### 임시 Niagara 정지 프리뷰

UE5.8의 `EditorActorSubsystem.get_all_level_actors()`는 `RF_Transient` 액터를 제외한다. 목록에 없다는 이유로 소멸·교체를 판정하지 말고, 생성 시 보관한 핸들 또는 기록된 정확한 UObject 경로로 클래스·소유 컴포넌트·시스템을 확인한다.

관측한 활성 컴포넌트의 `Activate(true)` 재사용은 시스템 나이를 되돌려도 살아 있는 이미터 입자를 남겼다. 독립 시점의 정지 프리뷰에서 입자 중복이 보이면 해당 버전의 재초기화 계약을 확인하거나, 시점마다 새 임시 컴포넌트를 한 번씩 사용하고 이전 소유 객체만 정리한다. 시스템 나이만으로 초기화를 인정하지 않는다. 이 절차는 정지 프리뷰용이며 게임 런타임의 풀링을 바꾸는 규칙이 아니다. 설치 소스와 수정 전후 관측은 V042 사례(프로젝트 내부 파일)에 있다.

### 짧은 실제 촬영

연속 녹화 전에 실제 폰·ViewTarget·카메라 전체 transform과 한 장의 픽셀, 실제 viewport 크기를 확인한다. 모션 프리뷰는 실제 재생 위치가 전진하는지도 읽는다. 요청한 playing·해상도와 실행 상태/창/AVI가 일치한다는 가정으로 긴 녹화를 시작하지 않는다. 검은 영상이나 작은 창이 나오면 해당 원인을 고친다. 촬영 경로를 계속 바꾸느라 제작이 멈추면 다른 독립 애셋 제작을 먼저 진행하고, 이미 정상 작동하는 통합 에디터에서 묶어 촬영한다.

변환 시 원본 AVI를 보존하고 실제 파일의 FPS·크기·프레임 수를 읽는다. 애니메이션 제작60fps와 실제 캡처24fps 등을 혼동해 재생 속도를 바꾸지 않는다. 프리롤을 자르면 원본 기준과 잘린 출력 기준 시각을 구분한다. 아트 비교용 임시 단일 애니메이션 프리뷰와 실제 게임 입력·권한을 통과한 시전 영상도 따로 기록한다.

배경 에디터가 느리면 현재 CPU 절전 설정과 실제 틱을 먼저 읽는다. 작업용 프로세스의 절전을 일시 해제할 때는 원래 값을 보존하고 복원하며 전역 설정으로 저장하지 않는다. 병렬 에디터의 VRAM/commit 경고는 FX의 정상 단일 실행 비용과 구분하고, 작업을 마친 에디터를 정리해 다음 검수에 재사용한다.

음향 장치 전환 오류를 피하기 위해 검수용 출력 백엔드를 바꿨다면 실제 로드 모듈·플랫폼과 PCM 길이/게임·wall 시간을 함께 기록한다. UE5.8 사례의 `-DeterministicAudio`는 `NonRealtimeAudioRenderer`를 사용했으며 약4.234초 관측에31.168초 PCM이 나왔다. 비영 샘플과 최대 진폭 샘플 없음은 시간 동기·하드웨어 청감·일반 실시간 믹스의 합격이 아니다. 이 백엔드의 성능 표본도 원래 하드웨어 출력 표본과 동등하게 합치지 않는다. 현재 버전의 지원을 읽고 필요한 소유 검수 프로세스에만 선택하며 기본 제작/배포 설정으로 강제하지 않는다. V047 사례(프로젝트 내부 파일)를 참고한다.

### 창 크기·렌더 크기·녹화 크기를 구분한다

확인한 UE5.8 `FrameGrabber.cpp`는 초기 viewport 크기 뒤에 **실제 배치된 SViewport의 영역**을 읽고 해당 Slate 창의 backbuffer에서 캡처한다. 영상 출력 숫자나 `SetFixedViewportSize`만 키우면 실제 작은 화면을 확대할 수 있다. 실제 AVI를 해독해 확인하기 전에는 요청한 해상도로 촬영됐다고 기록하지 않는다. `WidgetLayoutLibrary.get_viewport_widget_geometry`는 GameLayerManager 쪽 UMG 호스트이며, 이 캐시가0이라고 캡처 SViewport도0이라고 단정하지 않는다.

설치 버전에서 먼저 메인 창·레이아웃·뷰포트의 원래 조절 기능을 찾는다. UE5.8에서 확인한 `Editor.ResizeMainFrame <width> <height>`는 현재 프로세스의 RootWindow를 조절했다. 프로젝트·PID가 확인된 작업용 창에 한정해 사용하고 다른 사람의 창을 대상으로 하지 않는다. 최대화 창은 Restore가 개입해 활성화될 수 있으므로 포커스 비간섭이 필요한 경우 해당 분기를 먼저 확인한다. `RootWindow.WindowSize`·`InitiallyMaximized` 시작 설정도 있지만, CLI 전달과 실제 촬영 영역은 별도 실측이다. 다른 에디터가 존재한다는 이유로 전부 종료할 필요는 없다.

네이티브 `StartMovieCapture`가 현재 PIE 방식에서 초기화되지 않으면 설치 버전의 해당 분기를 확인한다. ProjectN의 UE5.8 사례에서는 Floating 경로와 InViewport 경로가 다른 Slate viewport를 사용했다. 지원 도구를 확인한 뒤 기존 `UMovieSceneCapture.Initialize`에 이미 존재하는 viewport를 연결하는 최소 보완을 사용했다. 이 프로젝트 사례가 모든 엔진·촬영 방식에 새 C++ 연결 함수를 만들라는 뜻은 아니다. 실제 게임 시계를 고정한 오프라인 렌더를 정상 플레이 영상으로 표기하지 않는다. 촬영용 객체 설정과 공용 CDO도 구분한다.

### 첫 사용 리소스 준비

Niagara의 `UpToDate`·`IsReadyToRun`은 재질 셰이더와 PSO 준비 완료의 동의어가 아니다. 실제 프레임에 셰이더 준비 표시가 있거나 방출/명중 순간의 영상이 빠지면, 아트를 바로 낮게 평가하기 전에 이 준비 상태를 분리한다.

UE5.8에서 확인한 `unreal.AutomationLibrary.finish_loading_before_screenshot()`는 비동기 로딩, 현재 월드의 재질 작업 제출, 에셋 컴파일 완료, 텍스처 스트리밍 준비를 동기 실행한다. 제출되지 않은 미래 FX 사용까지 보장하지는 않는다. 필요한 경우 최종 촬영 구도에서 정상 규칙의 준비 시전을 따로 기록하고, 수명 정리 후 이 엔진 기능을 적용한다. 준비 시전을 콜드 첫 사용 성능이 좋다는 증거로 쓰지 않는다.

같은 버전의 실제 Python 이름은 `unreal.RenderingLibrary.num_precompiling_ps_os_remaining()`이었다. 이름을 추측해 반복 호출하지 말고 현재 노출된 함수를 확인한다. 이 값은 PSO precompile 개수이며 셰이더 작업 개수는 아니다. 읽을 수 없는 셰이더/에셋/화면 표시 개수는 `null`로 남기고, void 준비 함수의 반환이나 PSO0만으로 그 숫자를0으로 채우지 않는다. 준비 후 실제 영상의 문구·프레임 간격도 확인한다. PIE가 살아 있을 때 불필요하게 editor-world 전용 getter를 호출해 오류 로그를 만들지 않는다.

### 캡처 함수 내부 대기와 인코더 의존성

프레임 콜백에서 호출할 촬영 함수는 선언뿐 아니라 구현의 동기 대기·Slate 펌프를 확인한다. UE5.8 `AutomationLibrary.take_high_res_screenshot()`는 내부에서 `FinishLoadingBeforeScreenshot()`를 호출한다. ProjectN V056에서는 Slate post-tick 안에서 이를 호출해 콜백 재진입과 timeout이 발생했다. 이 경로를 시전 중 연속 촬영에 재사용하지 않는다. 재진입할 수 있는 콜백은 외부 호출 전에 진행 상태를 표시하고 완료·해제는 한 번만 수행한다. 출력 PNG가 생겨도 요청 시각과 실제 촬영 시각이 불확실하면 동작 검수로 승격하지 않는다.

`HighlightRecorder` 명령과 `GameplayMediaEncoder` 모듈의 존재도 MP4 사용 가능 증거가 아니다. UE5.8 V056은 AAC 초기화 후 `No video encoders found`로 실패했다. 설치된 legacy `HardwareEncoders` 플러그인은 기본 비활성화였고, `EncoderNVENC`의 등록은 CUDA 초기화 이벤트에 연결돼 있었다. 늦은 모듈 로드가 복구된다고 가정하지 않는다. 이 경우 시작 시 의존성을 갖춘 새 세션 검증은 별도 후속 작업으로 남기며, 인코더 복구를 이유로 원래 아트 반복을 계속 지연시키지 않는다. 근거와 적용 한계는 V056 중단 기록(프로젝트 내부 파일)에 둔다.

### 컨테이너 정보와 실제 프레임

AVI 헤더의 명목24fps·논리 프레임 수와 실제 저장된 영상 payload는 다를 수 있다. 실제 파일을 해독해 프레임 수와 PTS 간격을 읽고, 방출·명중·최대 효과의 관측 시각이 저장된 어느 프레임에 대응하는지 기록한다. 가까운 이전 프레임을 정확한 최대 순간이라고 부르지 않는다.

```text
python scripts/inspect_capture_timing.py <원본영상> --ffmpeg <설치된-ffmpeg-실행파일> --output <새-진단.json>
```

도구의 gap 기준은 프레임 간격을 찾기 위한 진단값이며 게임 성능·AAA 합격선이 아니다. FFmpeg는 환경에 준비된 실행파일을 명시하며 이 스크립트가 설치·다운로드하지 않는다. 원본의 빠진 구간을 보간·반복·슬로모션으로 감추지 않는다. 변환본이 필요하면 원본과 시간축을 보존하고, 인코더 때문에 홀수 크기를 짝수로 맞췄다면 추가한 검정 가장자리와 원본 크기를 적는다. 무음 영상은 음향 검수로 승격하지 않는다.

### 구현과 빌드 범위를 작게 유지한다

촬영이나 준비가 막히면 설치 엔진의 콘솔 명령·반사 API를 먼저 찾는다. 위 사례에서는 기존 창 크기 명령과 리소스 준비 API로 해결해 새 viewport/셰이더 진단 라이브러리를 만들지 않았다. C++ 보완이 실제로 필요할 때도 공용 기본 인터페이스로 충족되는지 확인한다. 구체 프로토콜 헤더의 불필요한 모듈 의존성을 추가해 전체 프로젝트 재컴파일을 유발하지 않는다. 실제 헤더의 반환 타입과 컴파일 결과를 확인하고, 로드된 작업용 DLL을 핫리로드로 덮지 않는다.

## 표현과 권한

준비 문양·방출·투사체 꼬리·명중·영역·잔여물은 각자 필요한 데이터와 수명을 가진다. 피해를 파티클 개수나 플립북 프레임에서 결정하지 않는다. 투사체는 실제 엔진 충돌 좌표, 체인은 실제 방문 표적, 지속 영역은 실제 승인된 틱으로 표현한다. 예고 영역과 피해 범위가 다른 경우 의도와 차이를 명시한다.

게임 시계가 멈추면 Niagara·빛·음향·보간이 어떻게 멈추는지 확인한다. 사망/장면 종료/월드 변경 시 액터뿐 아니라 풀에 들어간 컴포넌트도 정지·반환한다. 컴포넌트 풀링이 표현 액터 생성·ISM 갱신 비용까지 해결하지는 않는다.

## 비용과 품질

[Epic Niagara 최적화](https://dev.epicgames.com/documentation/unreal-engine/scalability-and-best-practices-for-niagara)를 참고해 Effect Type, 인스턴스·이미터 수, CPU/GPU 선택과 풀링을 현재 하드웨어에서 비교한다. GPU 파티클이어도 시스템/이미터 CPU 비용이 있고 작은 효과는 다른 선택이 유리할 수 있다. 풀 초기화·활성화·반환 비용도 측정한다. 반투명 중첩, 동적 조명, 왜곡은 GPU 비용과 플레이 판독 양쪽에서 확인한다.

저장은 수정한 패키지에 한정하고, 새 실행에서 디스크 애셋과 사용 참조를 읽는다. cook/package 검증은 해당 작업 범위 또는 프로젝트 완료 기준에 있을 때 수행한다. 임시 MID나 프리뷰 화면을 저장 완료로 기록하지 않는다.
