"""Create a reusable character-parts job and a read-only Unreal capture launcher."""
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path


def pn_identifier(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", value):
        raise argparse.ArgumentTypeError("Use 1-80 letters, digits, underscores or hyphens; no paths.")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--job", type=pn_identifier, required=True)
    parser.add_argument("--character", type=pn_identifier)
    parser.add_argument("--mode", choices=["reference", "metahuman", "part", "skin", "repair"], default="part")
    parser.add_argument("--slot")
    parser.add_argument("--part-name", type=pn_identifier)
    parser.add_argument("--body-asset")
    parser.add_argument("--metahuman-asset")
    args = parser.parse_args()
    root = args.project_root.resolve()
    projects = list(root.glob("*.uproject"))
    if len(projects) != 1:
        parser.error("Select a root containing exactly one .uproject file.")
    profile = json.loads(args.profile.read_text(encoding="utf-8-sig")) if args.profile else {}
    character = args.character or profile.get("character")
    if not character:
        parser.error("Provide --character or a profile containing character.")
    pn_identifier(character)
    if args.part_name and not args.part_name.startswith("PN"):
        parser.error("New project part names must start with PN.")
    source = root / "ContentSource" / character / "PartsJobs" / args.job
    evidence = root / "Saved" / "PNPartsJobs" / args.job
    manifest = source / "PNPartsJob.json"
    launcher = source / "PNCaptureReference.py"
    if manifest.exists() or launcher.exists():
        parser.error("This job already exists; continue its manifest or choose a new job id.")
    source.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True, exist_ok=True)
    data = {
        "schema_version": 1,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "project_root": str(root),
        "uproject": str(projects[0]),
        "character": character,
        "job_id": args.job,
        "mode": args.mode,
        "profile": profile,
        "inputs": {
            "metahuman_asset": args.metahuman_asset or profile.get("metahuman_asset"),
            "assembled_actor": profile.get("assembled_actor"),
            "body_asset": args.body_asset or profile.get("body_asset"),
            "skeleton_asset": profile.get("skeleton_asset"),
            "reference_blend": profile.get("reference_blend"),
            "reference_fbx": profile.get("reference_fbx"),
        },
        "part": {"slot": args.slot, "name": args.part_name, "source_asset": None, "candidate_asset": None},
        "paths": {"source": str(source), "evidence": str(evidence), "capture_launcher": str(launcher)},
        "stages": {name: {"status": "not_started", "evidence": []} for name in [
            "metahuman_baseline", "complete_body_and_skin", "part_creation", "fit_and_bind",
            "materials_and_lod", "runtime_review", "persisted_runtime", "shipping"
        ]},
        "runtime_updates": [],
        "save_assets": [],
        "shipping_policy": "follow_current_user_request",
        "observed_limitations": [],
    }
    collector = Path(__file__).with_name("PNCaptureContract.py").resolve()
    with manifest.open("x", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
    with launcher.open("x", encoding="utf-8") as handle:
        handle.write("import runpy\nrunpy.run_path(" + repr(str(collector)) +
                     ", init_globals={'PN_JOB_PATH': " + repr(str(manifest)) + "})\n")
    print(json.dumps({"manifest": str(manifest), "capture_launcher": str(launcher),
                      "evidence": str(evidence), "runtime_assets_modified": False}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
