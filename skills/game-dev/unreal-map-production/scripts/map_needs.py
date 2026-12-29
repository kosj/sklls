#!/usr/bin/env python3
"""Does git hold every file a map needs? Files that exist only on one PC break the map everywhere else, and nobody sees it there.

1. In the editor (changes nothing):   py "<path>/map_needs.py" /Game/Maps/MyMap [/Game/Maps/Other ...] out=<project>/Saved/needs.json
2. In the project folder, outside:    python map_needs.py <project>/Saved/needs.json
Step 2 lists needed files that are not in git and new files that nothing needs. Exit code 1 when a needed file is missing from git or from the disk."""
import json, os, subprocess, sys

try:
    import unreal
except ImportError:
    unreal = None


def collect(words):
    maps = [w for w in words if w.startswith('/Game/')]; out = next((w[4:] for w in words if w.startswith('out=')), None)
    registry = unreal.AssetRegistryHelpers.get_asset_registry(); registry.wait_for_completion()
    options = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True, include_hard_package_references=True, include_searchable_names=False, include_soft_management_references=False, include_hard_management_references=False)
    todo, seen = list(maps), set(maps)
    while todo:
        for d in registry.get_dependencies(todo.pop(), options) or []:
            d = str(d)
            if d.startswith('/Game/') and d not in seen:
                seen.add(d); todo.append(d)
    root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()); files, lost = [], []
    for p in sorted(seen):
        f = next((p[6:] + e for e in ('.uasset', '.umap') if os.path.exists(root + p[6:] + e)), None)
        files.append(f) if f else lost.append(p)
    json.dump(dict(maps=maps, files=files, lost=lost), open(out or unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'needs.json', 'w'), indent=0)
    unreal.log('MAP_NEEDS %d files, %d not on disk' % (len(files), len(lost)))


def compare(path):
    d = json.load(open(path)); listed = lambda *a: {f for f in subprocess.run(['git', *a, '-z', '--', 'Content'], capture_output=True, text=True, encoding='utf-8', check=True).stdout.split('\0') if f}
    have = {f.lower() for f in listed('ls-files')}; new = listed('ls-files', '-o', '--exclude-standard'); hidden = {f.lower() for f in listed('ls-files', '-o', '-i', '--exclude-standard')}
    need = {'Content/' + f for f in d['files']}; miss = sorted(f for f in need if f.lower() not in have); spare = sorted(new - need)
    print(f'{len(need)} needed, {len(miss)} of them not in git, {len(spare)} new files that nothing needs')
    for f in miss:
        print('  not in git' + (' (.gitignore keeps it out)' if f.lower() in hidden else ''), f)
    for p in d['lost'][:40]:
        print('  not on disk', p)
    for f in spare[:40]:
        print('  not needed', f)
    sys.exit(1 if miss or d['lost'] else 0)


if unreal:
    collect(sys.argv[1:])
elif len(sys.argv) > 1:
    compare(sys.argv[1])
else:
    sys.exit(__doc__)
