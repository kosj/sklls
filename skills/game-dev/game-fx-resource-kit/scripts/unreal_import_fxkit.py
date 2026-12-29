"""Import a game-fx-resource-kit manifest into Unreal (Editor Python).

Run inside the Unreal Editor (Python console, `py` command, -run=pythonscript, or MCP python):
  py "<path>/unreal_import_fxkit.py" --manifest "<kit>/manifest.json" --dest /Game/FXKit [--apply]

Default is a DRY RUN: it prints what would be imported and with which settings, writing nothing.
With --apply it imports each non-preview entry, applies compression / sRGB / LOD group / address /
mip settings from the manifest, and saves ONLY the packages it imported. It never deletes assets.
Existing assets at the same path are skipped unless --replace is given.

Prints a JSON receipt (one object) to the log; also writes it next to the manifest
as unreal_import_receipt.json when --apply is used.

Enum names are resolved defensively (several spellings are tried) and any name that cannot be
resolved in the running engine version is reported instead of guessed.
"""
import argparse
import json
import os
import shlex
import sys

import unreal

ENUM_CANDIDATES = {
    "TC_GRAYSCALE": ["TC_GRAYSCALE", "GRAYSCALE"],
    "TC_MASKS": ["TC_MASKS", "MASKS"],
    "TC_DEFAULT": ["TC_DEFAULT", "DEFAULT"],
    "TC_NORMALMAP": ["TC_NORMALMAP", "NORMALMAP"],
    "TC_HDR": ["TC_HDR", "HDR"],
    "TC_VECTOR_DISPLACEMENTMAP": ["TC_VECTOR_DISPLACEMENTMAP", "VECTOR_DISPLACEMENTMAP", "TC_VECTORDISPLACEMENTMAP"],
    "TEXTUREGROUP_EFFECTS": ["TEXTUREGROUP_EFFECTS", "EFFECTS"],
    "TMGS_NO_MIPMAPS": ["TMGS_NO_MIPMAPS", "NO_MIPMAPS"],
    "TF_BILINEAR": ["TF_BILINEAR", "BILINEAR"],
    "TA_WRAP": ["TA_WRAP", "WRAP"],
    "TA_CLAMP": ["TA_CLAMP", "CLAMP"],
}


def resolve(enum_cls, key, problems):
    for name in ENUM_CANDIDATES.get(key, [key]):
        if hasattr(enum_cls, name):
            return getattr(enum_cls, name)
    problems.append(f"{enum_cls.__name__}.{key} not found in this engine build")
    return None


def parse_args():
    argv = sys.argv[1:]
    if len(argv) == 1 and " " in argv[0]:  # `py script "args"` sometimes passes one string
        argv = shlex.split(argv[0])
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--dest", default="/Game/FXKit")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--replace", action="store_true")
    ap.add_argument("--only", default="", help="comma separated entry names")
    return ap.parse_args(argv)


def subfolder(entry):
    k = entry["kind"]
    if k.startswith("flipbook"):
        return "Flipbooks"
    if k == "gradient_lut":
        return "Ramps"
    return "Textures"


def apply_settings(tex, rule, problems):
    changed = {}
    comp = resolve(unreal.TextureCompressionSettings, rule.get("compression", "TC_DEFAULT"), problems)
    if comp is not None:
        tex.set_editor_property("compression_settings", comp)
        changed["compression_settings"] = str(comp)
    tex.set_editor_property("srgb", bool(rule.get("srgb", False)))
    changed["srgb"] = bool(rule.get("srgb", False))
    grp = resolve(unreal.TextureGroup, rule.get("lod_group", "TEXTUREGROUP_EFFECTS"), problems)
    if grp is not None:
        tex.set_editor_property("lod_group", grp)
        changed["lod_group"] = str(grp)
    addr = rule.get("address", "wrap")  # wrap | clamp | wrap_u_clamp_v
    u_key = "TA_CLAMP" if addr == "clamp" else "TA_WRAP"
    v_key = "TA_WRAP" if addr == "wrap" else "TA_CLAMP"
    ax = resolve(unreal.TextureAddress, u_key, problems)
    ay = resolve(unreal.TextureAddress, v_key, problems)
    if ax is not None and ay is not None:
        tex.set_editor_property("address_x", ax)
        tex.set_editor_property("address_y", ay)
        changed["address"] = addr
    if rule.get("mips"):
        m = resolve(unreal.TextureMipGenSettings, rule["mips"], problems)
        if m is not None:
            tex.set_editor_property("mip_gen_settings", m)
            changed["mip_gen_settings"] = str(m)
    if rule.get("filter"):
        f = resolve(unreal.TextureFilter, rule["filter"], problems)
        if f is not None:
            tex.set_editor_property("filter", f)
            changed["filter"] = str(f)
    return changed


def main():
    args = parse_args()
    root = os.path.dirname(os.path.abspath(args.manifest))
    with open(args.manifest, encoding="utf-8") as fh:
        manifest = json.load(fh)
    only = {n for n in args.only.split(",") if n}
    receipt = {"dry_run": not args.apply, "dest": args.dest, "imported": [], "skipped": [], "problems": [], "saved": []}
    eal = unreal.EditorAssetLibrary
    tasks, plan = [], []
    for e in manifest["entries"]:
        rule = e.get("import", {})
        if rule.get("skip_import") or (only and e["name"] not in only):
            continue
        dest_dir = f"{args.dest.rstrip('/')}/{subfolder(e)}"
        obj_path = f"{dest_dir}/{e['name']}"
        if eal.does_asset_exist(obj_path) and not args.replace:
            receipt["skipped"].append({"name": e["name"], "reason": "exists (use --replace)"})
            continue
        plan.append((e, rule, dest_dir, obj_path))
        if args.apply:
            t = unreal.AssetImportTask()
            t.set_editor_property("filename", os.path.join(root, e["path"]))
            t.set_editor_property("destination_path", dest_dir)
            t.set_editor_property("destination_name", e["name"])
            t.set_editor_property("automated", True)
            t.set_editor_property("replace_existing", bool(args.replace))
            t.set_editor_property("save", False)
            tasks.append(t)
    if not args.apply:
        receipt["plan"] = [{"name": e["name"], "to": p, "settings": r} for e, r, _, p in plan]
        unreal.log(json.dumps(receipt, ensure_ascii=False, indent=1))
        return
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    to_save = []
    for (e, rule, dest_dir, obj_path) in plan:
        tex = eal.load_asset(obj_path)
        if not isinstance(tex, unreal.Texture2D):
            receipt["problems"].append(f"{obj_path}: import did not produce a Texture2D")
            continue
        probs = []
        changed = apply_settings(tex, rule, probs)
        receipt["problems"] += [f"{e['name']}: {p}" for p in probs]
        info = {"name": e["name"], "path": obj_path, "settings": changed}
        for k in ("flipbook_rows", "flipbook_cols", "recommended_fps", "motion_vector_strength", "loop"):
            if k in e:
                info[k] = e[k]
        receipt["imported"].append(info)
        to_save.append(obj_path)
    for p in to_save:
        if eal.save_asset(p, only_if_is_dirty=False):
            receipt["saved"].append(p)
        else:
            receipt["problems"].append(f"save failed: {p}")
    out = os.path.join(root, "unreal_import_receipt.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(receipt, fh, ensure_ascii=False, indent=1)
    unreal.log(json.dumps(receipt, ensure_ascii=False, indent=1))


main()
