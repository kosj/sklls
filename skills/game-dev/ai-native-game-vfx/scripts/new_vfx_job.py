#!/usr/bin/env python3
"""Create one portable job from an explicit project brief, without creating assets."""
import argparse
import json
import os
from pathlib import Path

from validate_vfx_job import validate_job


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--brief", required=True, type=Path, help="brief/engine/effects를 포함한 JSON")
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--job-id", required=True)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("기존 job은 덮어쓰지 않습니다. 해당 job을 읽고 이어서 수정하세요.")
    try:
        source = json.loads(args.brief.read_text(encoding="utf-8-sig"))
        root = args.project_root.resolve()
        destination = args.out.resolve()
        destination.relative_to(root)
        job = {"schema_version": 1, "job_id": args.job_id, "revision": "v001", "status": "draft",
               "project_root": Path(os.path.relpath(root, destination.parent)).as_posix(),
               "engine": source["engine"], "brief": source["brief"], "effects": source["effects"],
               "required_checks": source.get("required_checks", []), "artifacts": [], "evidence": []}
        report = validate_job(job, root)
        if not report["schema_valid"]:
            raise ValueError("; ".join(report["errors"]))
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("x", encoding="utf-8") as handle:
            json.dump(job, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        print(json.dumps({"job": str(destination), "status": "draft", "effects": len(job["effects"]),
                          "pending_checks": len(report["pending_checks"])}, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
