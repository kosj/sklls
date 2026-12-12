# 경량 웹 엔진 템플릿

파일: `assets/engine/` (`web_template.env`, `build_template.sh`, `template_key.sh`, `patches/`) + 검사 `scripts/check_classes.py`.
프로젝트의 `tools/engine/`에 복사해 쓰는 구성이다(`check_classes.py`가 그 위치의 env를 읽음, `WEB_TEMPLATE_ENV`로 바꿀 수 있음).

## 무엇을 빼나 ('Rune Bastion' 기준)

- 2D·3D 물리(Jolt 포함), 내비게이션, XR, 네트워크(멀티플레이·ENet·WebRTC·WebSocket·UPnP·mbedTLS), mp3·비디오·인터랙티브 음악, 정규식, zip, CSG, GridMap, glTF·FBX 런타임, 비주얼 셰이더, 쓰지 않는 이미지 로더
- 결과: wasm 39.5MB → 28.8MB, gzip 10.1 → 7.3MB, Brotli 6.9 → 5.0MB
- 텍스트 서버: 대체(fallback) 서버로 바꾸면 1.6MB 더 줄지만 문서상 라틴·그리스·키릴만 완전 지원이라, 한국어 게임은 고급 서버를 유지했다.

## 규칙

- 공식 템플릿과 **같은 엔진 태그, 같은 Emscripten 버전, 같은 최적화(-Os, production)**. 템플릿 버전이 에디터와 다르면 동작하지 않는다.
- 옵션은 `web_template.env` 한 곳에. `template_key.sh`가 버전·플래그·빌드 스크립트·패치 내용으로 캐시 키를 만들므로, 무엇이든 바꾸면 CI가 다시 빌드한다(약 40분).
- 엔진 소스 수정은 `patches/*.patch`로 두고 파일 머리에 이유를 적는다. `build_template.sh`가 이미 적용된 패치는 건너뛴다.
- **빌드 전에 `scripts/check_classes.py <godot 소스> <프로젝트>`.** 뺀 모듈·기능이 등록하는 클래스(‘Rune Bastion’ 306개)를 스크립트·씬·임포트된 씬이 쓰면 실패한다.
  실제로 오디오 스크립트가 `AudioStreamMP3`를 이름으로만 참조한 것을 잡았다(웹에서 스크립트 전체가 컴파일 실패). 지금은 클래스 없이 속성을 이름으로 설정한다.
- 기능을 새로 쓰게 되면(물리 노드, RegEx) env에서 그 옵션을 지운다. 클래스 검사가 먼저 알려 준다.
- 템플릿을 만들지 못하면 공식 템플릿으로 내보내고 경고만 남긴다(배포가 멈추지 않게).
- CI 산출물(아티팩트) 다운로드가 막힌 환경이면, 배포 브랜치(gh-pages)에 올라간 파일에서 엔진을 꺼내 쓴다.
