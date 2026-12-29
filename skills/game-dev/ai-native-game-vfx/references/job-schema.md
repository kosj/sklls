# Job JSON v1과 실행

job은 UTF-8 JSON이다. 파일 경로는 현재 프로젝트 루트 기준의 상대 경로, `project_root` 자체는 job 파일 위치에서의 상대 경로다. 엔진 참조는 파일 경로와 구분해 `engine_entries`에 기록한다. 작업 장소를 옮겼다면 CLI의 `--project-root`로 루트를 지정할 수 있다.

## 생성과 검사

```text
python <skill>/scripts/new_vfx_job.py --brief <brief.json> --project-root <project> --job-id <job-id> --out <project>/<job-dir>/job.json
python <skill>/scripts/validate_vfx_job.py <job.json> --project-root <project> --report <report.json>
python <skill>/scripts/validate_vfx_job.py <job.json> --project-root <project> --require-verified
```

생성기는 기존 job을 덮어쓰지 않는다. 엔진이나 리소스를 만들지 않고 브리프를 기록으로 옮긴다. 신규 brief는 `engine`, `brief`, `effects`를 가진다. [마도사 brief](mage-brief.json)는 값의 출처가 명시된 프로젝트 예시이며 새 프로젝트용 기본값이 아니다.

검증기는 표준 라이브러리로 동작한다. Pillow가 있으면 이미지의 크기와 파일 구조를 함께 검사하며, 없으면 PNG 청크/CRC/크기를 검사한다. PNG 외 형식은 Pillow가 필요하다. 픽셀의 예술적 품질·정규 맵 정확성·시퀀스의 실제 시간 일관성을 자동 증명하지 않는다.

종료 코드는 `0`: 기록 유효, `1`: `--require-verified` 조건 미충족, `2`: 잘못된 기록/파일/verified 주장이다. JSON의 `pending_checks`를 함께 읽는다. draft/candidate의 코드 0은 게임 품질 합격이 아니다.

## 필드

| 위치 | 값 |
|---|---|
| 최상위 | `schema_version:1`, `job_id`, `revision`, `status:draft/candidate/blocked/verified`, `project_root` |
| engine | `name`, `version`; verified에는 실제 버전 필요 |
| brief | `intent`, `style`, `camera` 문자열. 플랫폼·예산·동시 시전 조건 등은 추가 필드에 기록 |
| effects[] | 고유 `id`, `intent`, `timing`, `runtime_artifact_ids:[]`, `engine_entries:[]`, `checks:{}` |
| timing | `release_seconds`(0 이상), `duration_seconds`(양수), `impact_driver:collision/authority_event/cosmetic`. draft는 미정 필드를 `null`로 기록 가능; 실제 시전 기준 정의도 추가 기록 |
| artifacts[] | 고유 `id`, `role`, `path`, `status:candidate/adopted/rejected`, 선택 `sha256` |
| adopted artifact | `provenance:{method,source}`. verified에는 현재 파일의 `sha256` 필요 |
| evidence[] | 고유 `id`, `check`, `effect_ids:[효과ID]`, `status:pending/pass/fail/not_applicable` |
| pass/fail evidence | 비어 있지 않은 실제 `path`, `summary`, `build_id`, 시간대 있는 `observed_at`, 현재 job과 같은 `subject_revision`; verified에는 현재 파일 `sha256` |
| required_checks | 기본 검사 외 필요한 이름 배열. 기본 검사를 제거하지 않음 |

엔진/규칙이 미정인 사전 제작도 정식 draft job으로 기록한다. `timing`의 세 필드는 유지하되 모르는 값만 `null`로 두면 `timing_contract` pending이 된다. `engine.name:unknown`도 엔진 선택 증거가 아니며 별도 pending이다. 검증기가 값을 자동 확정하지 않는다. 숫자 `-1`, 문자열 `unknown`, NaN 같은 잘못된 값을 null 대신 쓰지 않는다. candidate/verified에는 확정된 타이밍 값이 필요하며 리소스 채택·증거 조건은 그대로 유지한다.

role은 `concept`, `source`, `production_texture`, `production_atlas`, `production_mesh`, `production_audio`, `production_material_source`, `engine_asset` 중 하나다. `concept`/`source`/기각 파일을 실제 런타임 리소스로 지정하면 오류다. `runtime_artifact_ids`는 엔진에서 실제 사용하는 제작 파일을 가리키고, 설계 참고나 편집 원본은 별도 artifact로 유지한다. 등록된 concept와 내용이 같은 파일은 이름을 바꿔도 runtime 등 검사 증거로 인정하지 않는다. 콘셉트 자체 검토는 별도 `concept_review`로 기록할 수 있다.

`production_texture`와 `production_atlas`에는 실제 `dimensions:[폭,높이]`, `color_space:linear/srgb/data`, `channels`, `alpha_mode`를 기록한다. 채널과 알파는 재질에 넘길 의미를 명시하는 임포트 계약이다. 투명도 픽셀의 실제 품질은 직접 검사한다.

atlas에는 `columns`, `rows`, `tile_width`, `tile_height`, `frame_count`, `playback_fps`, `duration_seconds`, `loop:boolean`, `temporal_source:engine_simulation/continuous_video/manual_sequence`가 필요하다. 타일 합은 전체 크기와 정확히 맞고 프레임 수는 용량을 넘지 않아야 한다. 마지막 프레임 포함 방식의 차이로 길이 비교에는 1프레임 오차를 허용한다. 고정 해상도나 프레임 수는 요구하지 않는다.

사용하는 atlas는 `temporal_review_evidence`로 `check:temporal` 통과 근거를 연결한다. `loop:true`라면 `loop_review_evidence`의 `check:loop_seam` 통과도 필요하다. 그 증거의 effect_ids에는 해당 아틀라스를 사용하는 효과 ID가 있어야 한다.

## 레이어·구성 설계 기록

기존 schema v1을 유지한다. 레이어·구성·파라미터·API/에디터 작업 표는 기존 job의 `brief.design`에 추가하거나, 별도 설계 문서를 `brief.design_plan_path`에 프로젝트 루트 상대 경로로 연결한다. 작성 항목은 [Unreal 설계 계약](unreal-design.md)을 따른다. 이는 추가 설계 필드이며 생성기는 brief를 보존하지만 현재 검증기는 해당 필드의 내용·경로·설계 품질을 자동 검사하지 않는다. 실제 검토 결과를 engine/timing/clarity/performance 근거에 연결하고, 설계 문서 존재만으로 pass를 주지 않는다.

## 검사 연결과 verified

각 효과의 `checks`는 `검사 이름:[증거 ID,…]`다. 기본 검사는 `engine/runtime/timing/clarity/pause/death/reload/performance`이며 전부 현재 리비전의 pass 증거가 필요하다. 한 검사에 여러 증거를 연결하면 연결된 항목 모두 통과해야 한다. 해결된 과거 실패는 evidence에 보관하되 현재 checks에서 분리한다. 기본 검사에 not_applicable을 붙여 verified를 우회할 수 없다. death는 해당 효과 소유자의 사망 또는 소스 파괴로 검수한다. 각 효과의 런타임 리소스가 adopted이고 실제 engine_entries가 있어야 한다.

`observed_at` 예: `2026-10-25T13:15:00+09:00`. `build_id`는 캡처한 실제 실행 모듈/빌드를 식별한다. 증거를 새 리비전에 재사용할 때는 변경 영향과 실제 참조를 다시 확인하고 근거 없이 revision 문자열만 바꾸지 않는다.

`performance` pass는 metrics에 다음 구조가 필요하다. 수치는 형식을 설명하는 가상 값이며 어느 프로젝트의 측정값/예산도 아니다.

```json
{
  "environment": {
    "platform": "target platform", "hardware": "measured device",
    "resolution": [1600, 900], "quality": "tested preset", "concurrency": 4
  },
  "measurements": [{
    "metric": "GPU time", "unit": "ms",
    "baseline": [8.1, 8.2, 8.0], "with_effect": [8.5, 8.6, 8.4],
    "budget": {"mode": "delta_mean", "maximum": 0.6}
  }]
}
```

예산 mode는 `delta_mean`(평균 증가량), `absolute_mean`(효과 장면 평균), `absolute_max`(효과 장면 최대)다. 원본 측정 파일을 evidence.path에 연결한다. 검증기는 선언된 샘플의 예산 초과를 계산한다. 샘플이 실제 장면을 대표하는지, 측정 파일과 일치하는지, 어떤 지표가 필요한지는 별도 직접 검수한다.
