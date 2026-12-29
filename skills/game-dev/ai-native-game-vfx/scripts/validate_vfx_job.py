#!/usr/bin/env python3
"""Validate a portable VFX manifest and its evidence links; never judge artistic quality."""
import argparse
import binascii
import hashlib
import json
import math
import struct
import sys
from datetime import datetime
from pathlib import Path

CORE_CHECKS = ("engine", "runtime", "timing", "clarity", "pause", "death", "reload", "performance")
ROLES = {"concept", "source", "production_texture", "production_atlas", "production_mesh",
         "production_audio", "production_material_source", "engine_asset"}
STATUSES = {"draft", "candidate", "blocked", "verified"}


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def positive_number(value, allow_zero=False):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and (value >= 0 if allow_zero else value > 0)


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def image_size(path):
    """Pillow validates when available; a PNG chunk/CRC probe is the stdlib fallback."""
    try:
        from PIL import Image
    except ImportError:
        Image = None
    if Image is not None:
        with Image.open(path) as image:
            size = list(image.size)
            image.verify()
            return size, "pillow"
    with path.open("rb") as handle:
        header = handle.read(24)
        if header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR" or len(header) != 24:
            raise ValueError("PNG 이외 이미지 크기 검사는 Pillow가 필요합니다. 사용 가능한 Pillow 환경에서 실행하세요.")
        size = list(struct.unpack(">II", header[16:24]))
        handle.seek(8)
        image_data = False
        while True:
            chunk = handle.read(8)
            if len(chunk) != 8:
                raise ValueError("PNG IEND 전에 파일이 끝났습니다.")
            length, kind = struct.unpack(">I4s", chunk)
            if kind == b"IHDR" and length != 13:
                raise ValueError("PNG IHDR 길이가 잘못됐습니다.")
            remaining, crc = length, binascii.crc32(kind)
            while remaining:
                data = handle.read(min(remaining, 1024 * 1024))
                if not data:
                    raise ValueError("PNG chunk 데이터가 잘렸습니다.")
                crc = binascii.crc32(data, crc)
                remaining -= len(data)
            stored = handle.read(4)
            if len(stored) != 4 or struct.unpack(">I", stored)[0] != (crc & 0xffffffff):
                raise ValueError("PNG chunk CRC가 다릅니다.")
            image_data |= kind == b"IDAT" and length > 0
            if kind == b"IEND":
                if length or not image_data or min(size) <= 0:
                    raise ValueError("PNG 이미지 데이터가 유효하지 않습니다.")
                return size, "png_chunks_crc"


def validate_job(job, project_root):
    errors, warnings, pending, inspected = [], [], [], []
    root = Path(project_root).resolve()

    def error(message):
        errors.append(message)

    def resolve_file(relative, label):
        if not nonempty(relative):
            error(f"{label}: 프로젝트 기준 상대 파일 경로가 필요합니다.")
            return None
        path = Path(relative)
        if path.is_absolute() or ":" in relative:
            error(f"{label}: 절대/엔진/URL 경로 대신 프로젝트 기준 상대 파일 경로를 사용하세요.")
            return None
        path = (root / path).resolve()
        try:
            path.relative_to(root)
        except ValueError:
            error(f"{label}: 프로젝트 밖을 가리킵니다.")
            return None
        if not path.is_file() or path.stat().st_size == 0:
            error(f"{label}: 파일이 없거나 비어 있습니다: {relative}")
            return None
        return path

    if not isinstance(job, dict):
        return {"schema_valid": False, "claim_verified": False, "ready_for_verified": False,
                "errors": ["job은 JSON object여야 합니다."], "warnings": [], "pending_checks": [], "artifacts": []}
    if job.get("schema_version") != 1:
        error("schema_version은 1이어야 합니다.")
    for key in ("job_id", "revision"):
        if not nonempty(job.get(key)):
            error(f"{key}: 비어 있지 않은 문자열이 필요합니다.")
    status = job.get("status")
    if status not in STATUSES:
        error(f"status: 지원 값은 {sorted(STATUSES)}입니다.")
    claiming = status == "verified"
    engine = job.get("engine")
    if not isinstance(engine, dict) or not nonempty(engine.get("name")):
        error("engine.name: 실제 엔진 이름이 필요합니다.")
        engine = {}
    if nonempty(engine.get("name")) and engine["name"].lower() in {"unknown", "unverified", "undecided"}:
        if claiming:
            error("verified에는 확인한 실제 engine.name이 필요합니다.")
        else:
            pending.append({"effect": "*", "check": "engine_name", "reason": "엔진 선택/확인 미완료"})
    if claiming and (not nonempty(engine.get("version")) or engine.get("version").lower() in {"unknown", "unverified"}):
        error("verified에는 실제 확인한 engine.version이 필요합니다.")
    elif not nonempty(engine.get("version")) or engine.get("version").lower() in {"unknown", "unverified"}:
        pending.append({"effect": "*", "check": "engine_version", "reason": "설치 엔진 버전 미확인"})
    brief = job.get("brief")
    if not isinstance(brief, dict) or any(not nonempty(brief.get(key)) for key in ("intent", "style", "camera")):
        error("brief: intent/style/camera 문자열이 필요합니다.")

    def indexed_list(name):
        values = job.get(name, [])
        if not isinstance(values, list):
            error(f"{name}: 배열이어야 합니다.")
            return {}
        result = {}
        for index, row in enumerate(values):
            if not isinstance(row, dict) or not nonempty(row.get("id")):
                error(f"{name}[{index}]: 고유 id를 가진 object가 필요합니다.")
            elif row["id"] in result:
                error(f"{name}: 중복 id {row['id']}")
            else:
                result[row["id"]] = row
        return result

    artifacts, evidence, effects = (indexed_list(name) for name in ("artifacts", "evidence", "effects"))
    if not effects:
        error("effects: 실제 제작할 효과를 한 개 이상 선언하세요.")
    artifact_files = {}
    for ident, row in artifacts.items():
        label = f"artifact[{ident}]"
        role = row.get("role")
        if role not in ROLES:
            error(f"{label}: 지원하지 않는 role {role!r}")
        if row.get("status") not in {"candidate", "adopted", "rejected"}:
            error(f"{label}: status는 candidate/adopted/rejected 중 하나여야 합니다.")
        path = resolve_file(row.get("path"), label)
        if not path:
            continue
        artifact_files[ident] = path
        actual_hash = digest(path)
        declared_hash = row.get("sha256")
        if declared_hash and declared_hash != actual_hash:
            error(f"{label}: sha256가 현재 파일과 다릅니다.")
        if claiming and row.get("status") == "adopted" and not declared_hash:
            error(f"{label}: verified 채택 리소스에 sha256가 필요합니다.")
        elif row.get("status") == "adopted" and not declared_hash:
            pending.append({"effect": "*", "check": "artifact_hash", "reason": ident})
        report = {"id": ident, "path": row["path"], "role": role, "sha256": actual_hash}
        if role in {"production_texture", "production_atlas"}:
            for key in ("color_space", "channels", "alpha_mode"):
                if not nonempty(row.get(key)):
                    error(f"{label}: {key} 임포트 계약이 필요합니다.")
            if row.get("color_space") not in {"linear", "srgb", "data"}:
                error(f"{label}: color_space는 linear/srgb/data여야 합니다.")
            declared = row.get("dimensions")
            if not isinstance(declared, list) or len(declared) != 2 or any(type(v) is not int or v <= 0 for v in declared):
                error(f"{label}: dimensions는 양의 정수 [폭,높이]여야 합니다.")
            try:
                actual, probe = image_size(path)
                report.update(dimensions=actual, dimension_probe=probe)
                if declared != actual:
                    error(f"{label}: 선언 크기 {declared}와 실제 크기 {actual}가 다릅니다.")
            except (OSError, ValueError, struct.error) as exc:
                error(f"{label}: 이미지 검사 실패: {exc}")
            if role == "production_atlas":
                layout = row.get("atlas")
                if not isinstance(layout, dict):
                    error(f"{label}: atlas object가 필요합니다.")
                    layout = {}
                for key in ("columns", "rows", "frame_count", "tile_width", "tile_height"):
                    if type(layout.get(key)) is not int or layout[key] <= 0:
                        error(f"{label}.atlas.{key}: 양의 정수가 필요합니다.")
                if all(type(layout.get(key)) is int and layout[key] > 0 for key in ("columns", "rows", "frame_count", "tile_width", "tile_height")):
                    if layout["frame_count"] > layout["columns"] * layout["rows"]:
                        error(f"{label}: frame_count가 타일 수를 초과합니다.")
                    expected = [layout["columns"] * layout["tile_width"], layout["rows"] * layout["tile_height"]]
                    if declared != expected:
                        error(f"{label}: 정수 타일 크기의 합 {expected}가 dimensions와 다릅니다.")
                if not positive_number(layout.get("playback_fps")) or not positive_number(layout.get("duration_seconds")):
                    error(f"{label}: 실제 playback_fps와 duration_seconds가 필요합니다.")
                elif type(layout.get("frame_count")) is int and abs(layout["frame_count"] / layout["playback_fps"] - layout["duration_seconds"]) > 1. / layout["playback_fps"] + 1.e-6:
                    error(f"{label}: 프레임 수/FPS와 재생 길이가 1프레임 이상 다릅니다.")
                if type(layout.get("loop")) is not bool:
                    error(f"{label}: loop는 boolean이어야 합니다.")
                if layout.get("temporal_source") not in {"engine_simulation", "continuous_video", "manual_sequence"}:
                    error(f"{label}: 시간 일관성 있는 temporal_source가 필요합니다. 독립 AI 프레임은 연속 베이크로 인정하지 않습니다.")
        provenance = row.get("provenance")
        if row.get("status") == "adopted" and (not isinstance(provenance, dict) or not nonempty(provenance.get("method")) or not nonempty(provenance.get("source"))):
            error(f"{label}: 채택 리소스에는 method/source를 기록한 provenance가 필요합니다.")
        inspected.append(report)

    concept_hashes = {row["sha256"] for row in inspected if row["role"] == "concept"}
    evidence_valid = {}
    for ident, row in evidence.items():
        label = f"evidence[{ident}]"
        start = len(errors)
        state = row.get("status")
        if state not in {"pending", "pass", "fail", "not_applicable"}:
            error(f"{label}: 잘못된 status입니다.")
        if not nonempty(row.get("check")):
            error(f"{label}: 검사 종류 check가 필요합니다.")
        members = row.get("effect_ids")
        if not isinstance(members, list) or not members or any(not isinstance(v, str) or v not in effects for v in members):
            error(f"{label}: 존재하는 effect_ids를 명시해야 합니다.")
        if state == "not_applicable" and not nonempty(row.get("reason")):
            error(f"{label}: not_applicable에는 이유가 필요합니다.")
        current_revision = row.get("subject_revision") == job.get("revision")
        if state in {"pass", "fail"}:
            path = resolve_file(row.get("path"), label)
            if not nonempty(row.get("summary")) or not nonempty(row.get("build_id")):
                error(f"{label}: 실제 관측 summary와 build_id가 필요합니다.")
            try:
                when = datetime.fromisoformat(row.get("observed_at", "").replace("Z", "+00:00"))
                if when.tzinfo is None:
                    raise ValueError("timezone missing")
            except (ValueError, TypeError, AttributeError):
                error(f"{label}: 시간대가 있는 ISO observed_at이 필요합니다.")
            if not nonempty(row.get("subject_revision")):
                error(f"{label}: 실제 관측 대상 subject_revision이 필요합니다.")
            elif not current_revision:
                warnings.append(f"{label}: 과거 리비전 증거는 보관하지만 현재 검사 통과로 사용하지 않습니다.")
            if path:
                actual = digest(path)
                if actual in concept_hashes and row.get("check") != "concept_review":
                    error(f"{label}: 콘셉트 파일은 실제 실행/베이크/성능 검사의 증거가 될 수 없습니다.")
                if row.get("sha256") and row["sha256"] != actual:
                    error(f"{label}: 증거 sha256가 현재 파일과 다릅니다.")
                if claiming and not row.get("sha256"):
                    error(f"{label}: verified 증거에 sha256가 필요합니다.")
                elif not row.get("sha256"):
                    pending.append({"effect": "*", "check": "evidence_hash", "reason": ident})
            if state == "pass" and row.get("check") == "performance":
                validate_performance(row.get("metrics"), label, error)
        evidence_valid[ident] = len(errors) == start and state == "pass" and current_revision

    requested = job.get("required_checks", [])
    if not isinstance(requested, list) or any(not nonempty(v) for v in requested):
        error("required_checks는 문자열 배열이어야 합니다.")
        requested = []
    required = list(dict.fromkeys(CORE_CHECKS + tuple(requested)))

    def proof(ident, check, effect_id):
        row = evidence.get(ident)
        return bool(row and evidence_valid.get(ident) and row.get("check") == check and effect_id in row.get("effect_ids", []))

    for ident, row in effects.items():
        label = f"effect[{ident}]"
        if not nonempty(row.get("intent")):
            error(f"{label}: 의도 intent가 필요합니다.")
        timing = row.get("timing")
        if not isinstance(timing, dict):
            error(f"{label}: timing object와 release_seconds/duration_seconds/impact_driver가 필요합니다.")
        else:
            unresolved = []
            for key in ("release_seconds", "duration_seconds", "impact_driver"):
                if key not in timing:
                    error(f"{label}.timing.{key}: 필드가 필요합니다. draft에서 미정 값은 null로 기록하세요.")
                    continue
                value = timing[key]
                if value is None and status == "draft":
                    unresolved.append(key)
                elif key == "impact_driver":
                    if value not in {"collision", "authority_event", "cosmetic"}:
                        error(f"{label}.timing.{key}: 확정된 collision/authority_event/cosmetic 값이 필요합니다.")
                elif not positive_number(value, allow_zero=key == "release_seconds"):
                    error(f"{label}.timing.{key}: 확정된 {'0 이상' if key == 'release_seconds' else '양수'} 유한 수가 필요합니다.")
            if unresolved:
                pending.append({"effect": ident, "check": "timing_contract", "reason": "타이밍 미정: " + ", ".join(unresolved)})
        used = row.get("runtime_artifact_ids", [])
        if not isinstance(used, list):
            error(f"{label}: runtime_artifact_ids는 배열이어야 합니다.")
            used = []
        if not used:
            pending.append({"effect": ident, "check": "runtime_artifacts", "reason": "실제 사용 리소스 미등록"})
        for artifact_id in used:
            artifact = artifacts.get(artifact_id) if isinstance(artifact_id, str) else None
            if not artifact:
                error(f"{label}: 없는 runtime artifact {artifact_id!r}")
                continue
            if artifact.get("role") in {"concept", "source"} or artifact.get("status") == "rejected":
                error(f"{label}: 콘셉트/제작 원본/기각 리소스를 실제 런타임 리소스로 사용할 수 없습니다: {artifact_id}")
            if artifact.get("status") != "adopted":
                pending.append({"effect": ident, "check": "artifact_adoption", "reason": artifact_id})
            if artifact.get("role") == "production_atlas":
                if not proof(artifact.get("temporal_review_evidence"), "temporal", ident):
                    pending.append({"effect": ident, "check": "temporal", "reason": artifact_id})
                if artifact.get("atlas", {}).get("loop") and not proof(artifact.get("loop_review_evidence"), "loop_seam", ident):
                    pending.append({"effect": ident, "check": "loop_seam", "reason": artifact_id})
        entries = row.get("engine_entries", [])
        if not isinstance(entries, list) or any(not nonempty(v) for v in entries):
            error(f"{label}: engine_entries는 엔진 참조 문자열 배열이어야 합니다.")
            entries = []
        if not entries:
            pending.append({"effect": ident, "check": "engine_entries", "reason": "실제 런타임 바인딩 미등록"})
        checks = row.get("checks", {})
        if not isinstance(checks, dict):
            error(f"{label}: checks는 검사 종류별 증거 ID 배열 object여야 합니다.")
            checks = {}
        for check, ids in checks.items():
            if not isinstance(ids, list) or any(not isinstance(v, str) or v not in evidence for v in ids):
                error(f"{label}.checks.{check}: 존재하는 증거 ID 배열이 필요합니다.")
        for check in required:
            ids = checks.get(check, [])
            if not isinstance(ids, list) or not ids or not all(isinstance(value, str) and proof(value, check, ident) for value in ids):
                pending.append({"effect": ident, "check": check, "reason": "현재 리비전의 통과 증거 없음"})
    if claiming and pending:
        error(f"verified 선언에 필요한 검사/리소스 {len(pending)}개가 아직 충족되지 않았습니다.")
    if not claiming:
        warnings.append("기록 형식 통과는 실제 VFX 품질 통과를 뜻하지 않습니다. pending_checks와 원본 증거를 검토하세요.")
    return {"schema_valid": not errors, "claim_verified": claiming and not errors and not pending,
            "ready_for_verified": not errors and not pending, "errors": errors, "warnings": warnings,
            "pending_checks": pending, "artifacts": inspected}


def validate_performance(metrics, label, error):
    if not isinstance(metrics, dict):
        error(f"{label}: performance metrics가 필요합니다.")
        return
    environment = metrics.get("environment")
    if not isinstance(environment, dict) or any(not environment.get(key) for key in ("platform", "hardware", "resolution", "quality", "concurrency")):
        error(f"{label}: platform/hardware/resolution/quality/concurrency 측정 조건이 필요합니다.")
    measurements = metrics.get("measurements")
    if not isinstance(measurements, list) or not measurements:
        error(f"{label}: 예산과 비교할 반복 측정이 필요합니다.")
        return
    for measurement in measurements:
        if not isinstance(measurement, dict):
            error(f"{label}: 각 measurement는 object여야 합니다.")
            continue
        base, active, budget = (measurement.get(key) for key in ("baseline", "with_effect", "budget"))
        valid = all(isinstance(values, list) and len(values) >= 2 and all(positive_number(v, True) for v in values) for values in (base, active))
        if not valid or not nonempty(measurement.get("metric")) or not nonempty(measurement.get("unit")) or not isinstance(budget, dict):
            error(f"{label}: metric/unit, baseline/with_effect 각 2회 이상과 budget이 필요합니다.")
            continue
        mode, maximum = budget.get("mode"), budget.get("maximum")
        if mode not in {"delta_mean", "absolute_mean", "absolute_max"} or not positive_number(maximum, True):
            error(f"{label}: 예산 mode(delta_mean/absolute_mean/absolute_max)와 maximum이 필요합니다.")
            continue
        observed = max(active) if mode == "absolute_max" else sum(active) / len(active)
        if mode == "delta_mean":
            observed -= sum(base) / len(base)
        if observed > maximum + 1.e-9:
            error(f"{label}: {measurement['metric']} {observed:.6g} {measurement['unit']}가 예산 {maximum}을 초과합니다.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    parser.add_argument("--project-root", type=Path, help="생략 시 job.project_root를 job 파일 위치에서 해석")
    parser.add_argument("--require-verified", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    try:
        job = json.loads(args.job.read_text(encoding="utf-8-sig"))
        declared_root = job.get("project_root", ".") if isinstance(job, dict) else "."
        root = args.project_root or args.job.parent / declared_root
        report = validate_job(job, root)
    except (OSError, ValueError, TypeError) as exc:
        report = {"schema_valid": False, "claim_verified": False, "ready_for_verified": False,
                  "errors": [str(exc)], "warnings": [], "pending_checks": [], "artifacts": []}
    output = json.dumps(report, ensure_ascii=False, indent=2)
    print(output)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(output + "\n", encoding="utf-8")
    if not report["schema_valid"]:
        return 2
    return 0 if not args.require_verified or report["ready_for_verified"] else 1


if __name__ == "__main__":
    sys.exit(main())
