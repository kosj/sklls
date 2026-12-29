"""Read-only native bind/LOD capture; execute the generated launcher in Unreal."""
import hashlib
import json
from pathlib import Path


def pn_capture(job_path):
    import unreal
    path = Path(job_path).resolve()
    job = json.loads(path.read_text(encoding="utf-8"))
    root = Path(job["project_root"]).resolve()
    evidence = Path(job["paths"]["evidence"]).resolve()
    if not evidence.is_relative_to(root / "Saved"):
        raise ValueError("Evidence output must remain inside this project's Saved directory.")
    active_root = Path(unreal.Paths.project_dir()).resolve()
    if active_root != root:
        raise ValueError("The editor is running a different project: " + str(active_root))
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop this verification PIE before native mesh capture.")
    report = {
        "status": "CAPTURED_INPUTS_ONLY",
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project_root": str(active_root),
        "runtime_assets_modified": False,
        "metahuman": None,
        "body": None,
    }
    mh_path = job["inputs"].get("metahuman_asset")
    if mh_path:
        mh = unreal.load_asset(mh_path)
        if not mh:
            raise ValueError("MetaHuman input does not exist: " + mh_path)
        report["metahuman"] = {"asset": mh.get_path_name(), "class": mh.get_class().get_name()}
    body_path = job["inputs"].get("body_asset")
    if body_path:
        body = unreal.load_asset(body_path)
        if not isinstance(body, unreal.SkeletalMesh):
            raise ValueError("The reference body must be an existing SkeletalMesh: " + str(body_path))
        expected = job["inputs"].get("skeleton_asset")
        skeleton = body.skeleton.get_path_name() if body.skeleton else None
        if expected and skeleton.split(".")[0] != expected.split(".")[0]:
            raise ValueError("The body's actual skeleton differs from the profile.")
        subsystem = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
        lods = []
        bones = []
        for lod in range(subsystem.get_lod_count(body)):
            dynamic = unreal.DynamicMesh()
            result = unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(
                body, dynamic, unreal.GeometryScriptCopyMeshFromAssetOptions(),
                unreal.GeometryScriptMeshReadLOD(lod_type=unreal.GeometryScriptLODType.RENDER_DATA, lod_index=lod))
            if "SUCCESS" not in str(result).upper():
                raise RuntimeError("Native mesh read failed at LOD " + str(lod))
            lods.append({"lod": lod, "triangles": dynamic.get_triangle_count()})
            if lod == 0:
                values = unreal.GeometryScript_BoneWeights.get_all_bones_info(dynamic)
                native = next(list(v) for v in (values if isinstance(values, tuple) else (values,))
                              if not isinstance(v, (bool, str, unreal.Object)))
                for b in native:
                    t = b.world_transform
                    bones.append({"name": str(b.name), "parent_index": b.parent_index,
                                  "translation_cm": [t.translation.x, t.translation.y, t.translation.z],
                                  "rotation_xyzw": [t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w],
                                  "scale": [t.scale3d.x, t.scale3d.y, t.scale3d.z]})
        signature = hashlib.sha256(json.dumps(bones, sort_keys=True).encode()).hexdigest()
        report["body"] = {
            "asset": body.get_path_name(), "skeleton": skeleton, "lods": lods,
            "native_bone_count": len(bones), "native_bind_sha256": signature, "bones": bones,
            "materials": [s.material_interface.get_path_name() if s.material_interface else None for s in body.materials],
        }
        report["status"] = "CAPTURED_REFERENCE_NOT_FIT_VALIDATION"
    evidence.mkdir(parents=True, exist_ok=True)
    target = evidence / "PNCharacterContract.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"contract": str(target), "status": report["status"],
                      "native_bone_count": report["body"]["native_bone_count"] if report["body"] else None}))


if "PN_JOB_PATH" in globals():
    pn_capture(globals()["PN_JOB_PATH"])
