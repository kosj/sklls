"""Unreal Editor Python: import the FXKit procedural meshes (.glb preferred, .obj fallback).

Run inside the editor (Output Log > Python, or `py "<path>/unreal_import_fxkit_meshes.py" --apply ...`).
Default is a DRY RUN: it only lists what would be imported and writes a receipt.

  --src      folder with SM_FXKit_*.glb/.obj (default: <Project>/ContentSource/FXKit/Meshes)
  --dest     content path (default: /Game/FXKit/Meshes)
  --apply    actually import
  --replace  re-import over existing assets (default: skip existing)
  --postprocess-existing  only re-run collision/LOD/Nanite post steps on already imported meshes
  --only     comma separated mesh names
  --format   glb|obj (default glb)

Post-import settings applied per StaticMesh (each step logged; a failure does not stop the others):
  * all simple collision removed, collision complexity left to the engine (FX meshes never collide)
  * LOD0 build settings: generate_lightmap_u_vs = False, recompute_normals = False (keep authored hard
    normals for crystals), recompute_tangents = True
  * Nanite disabled (translucent FX meshes cannot use Nanite)
Each .glb holds exactly one mesh, so "combine meshes" is implicitly satisfied; if your project's
Interchange pipeline splits nodes, enable Combine Static Meshes in the import dialog and re-run.

Receipt: <Project>/Saved/FXKit/import_meshes_receipt.json

NOT executed in Unreal by the author of this script (written offline). Names of a few editor
properties differ between engine versions; every such call is wrapped and reported in the receipt.
"""
import json
import os
import sys
import time

import unreal


def _args(argv):
    out = {"src": None, "dest": "/Game/FXKit/Meshes", "apply": False, "replace": False, "post_existing": False, "only": "",
           "format": "glb"}
    it = iter(argv)
    for a in it:
        if a == "--apply":
            out["apply"] = True
        elif a == "--replace":
            out["replace"] = True
        elif a == "--postprocess-existing":
            out["post_existing"] = True
        elif a in ("--src", "--dest", "--only", "--format"):
            out[a[2:]] = next(it, "")
    return out


def _try(log, label, fn):
    try:
        r = fn()
        log.append({"step": label, "ok": True, "result": str(r)})
        return r
    except Exception as exc:  # noqa: BLE001 - editor API differences are reported, not hidden
        log.append({"step": label, "ok": False, "error": repr(exc)})
        return None


def post_process(mesh, log):
    # StaticMeshEditorSubsystem is None in commandlets; fall back to the (older) static library.
    sms = None
    try:
        sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    except Exception:  # noqa: BLE001
        sms = None
    if sms is None:
        sms = getattr(unreal, "EditorStaticMeshLibrary", None)
    if sms is None:
        log.append({"step": "mesh_api", "ok": False, "error": "no StaticMeshEditorSubsystem or EditorStaticMeshLibrary"})
    _try(log, "remove_collisions", lambda: sms.remove_collisions(mesh))

    def lod_settings():
        bs = sms.get_lod_build_settings(mesh, 0)
        bs.set_editor_property("generate_lightmap_u_vs", False)
        bs.set_editor_property("recompute_normals", False)
        bs.set_editor_property("recompute_tangents", True)
        sms.set_lod_build_settings(mesh, 0, bs)
        return "lod0 build settings applied"
    _try(log, "lod0_build_settings", lod_settings)

    def nanite_off():
        ns = mesh.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", False)
        mesh.set_editor_property("nanite_settings", ns)
        return "nanite disabled"
    _try(log, "nanite_off", nanite_off)

    def no_collision_profile():
        bs = mesh.get_editor_property("body_setup")
        if bs is None:
            return "no body setup"
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
        return "simple-as-complex (no simple shapes -> no collision)"
    _try(log, "collision_trace_flag", no_collision_profile)
    _try(log, "save", lambda: unreal.EditorAssetLibrary.save_loaded_asset(mesh))


def main(argv):
    a = _args(argv)
    proj = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    src = a["src"] or os.path.join(proj, "ContentSource", "FXKit", "Meshes")
    ext = "." + a["format"].lstrip(".")
    files = sorted(f for f in os.listdir(src) if f.startswith("SM_FXKit_") and f.endswith(ext)) \
        if os.path.isdir(src) else []
    if a["only"]:
        want = {w if w.startswith("SM_") else "SM_FXKit_" + w for w in a["only"].split(",")}
        files = [f for f in files if os.path.splitext(f)[0] in want]
    receipt = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "engine": unreal.SystemLibrary.get_engine_version(),
               "src": src, "dest": a["dest"], "apply": a["apply"], "items": []}
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    for f in files:
        name = os.path.splitext(f)[0]
        obj_path = f"{a['dest']}/{name}"
        # Interchange (glTF) may place the mesh at <dest>/<name>/StaticMeshes/<name>
        nested = f"{a['dest']}/{name}/StaticMeshes/{name}"
        found = obj_path if unreal.EditorAssetLibrary.does_asset_exist(obj_path) else (
            nested if unreal.EditorAssetLibrary.does_asset_exist(nested) else None)
        exists = found is not None
        item = {"file": f, "asset": found or obj_path, "existed": exists, "log": []}
        if a["apply"] and exists and a["post_existing"] and not a["replace"]:
            mesh = unreal.load_asset(found)
            if isinstance(mesh, unreal.StaticMesh):
                post_process(mesh, item["log"])
                item["action"] = "postprocessed-existing"
                item["static_mesh"] = mesh.get_path_name()
            else:
                item["action"] = "existing-not-static-mesh"
            receipt["items"].append(item)
            continue
        if not a["apply"] or (exists and not a["replace"]):
            item["action"] = "dry-run" if not a["apply"] else "skipped-existing"
            receipt["items"].append(item)
            continue
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", os.path.join(src, f))
        task.set_editor_property("destination_path", a["dest"])
        task.set_editor_property("destination_name", name)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", bool(a["replace"]))
        task.set_editor_property("save", False)
        _try(item["log"], "import", lambda: tools.import_asset_tasks([task]))
        imported = list(task.get_editor_property("imported_object_paths") or [])
        item["imported_object_paths"] = [str(p) for p in imported]
        mesh = None
        for p in imported:
            o = unreal.load_asset(str(p))
            if isinstance(o, unreal.StaticMesh):
                mesh = o
        if mesh is None and unreal.EditorAssetLibrary.does_asset_exist(obj_path):
            mesh = unreal.load_asset(obj_path)
        if isinstance(mesh, unreal.StaticMesh):
            post_process(mesh, item["log"])
            item["action"] = "imported"
            item["static_mesh"] = mesh.get_path_name()
        else:
            item["action"] = "import-failed-or-no-static-mesh"
        receipt["items"].append(item)
    out_dir = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "FXKit")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "import_meshes_receipt.json")
    with open(out, "w", encoding="utf-8") as fp:
        json.dump(receipt, fp, indent=2, ensure_ascii=False, default=str)
    failed = [i for i in receipt["items"] if any(not s["ok"] for s in i["log"])]
    unreal.log(f"[FXKit] meshes: {len(files)} files, apply={a['apply']}, items with failed steps={len(failed)}; receipt {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
