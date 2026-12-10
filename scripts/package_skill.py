#!/usr/bin/env python3
"""Package one skill (or all) into dist/<name>.skill zip files for uploading to Claude.

Usage:
  python3 scripts/package_skill.py <skill-name>   # one skill
  python3 scripts/package_skill.py --all          # every skill
The zip holds the skill folder itself, with SKILL.md inside it.
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
SKIP = {".DS_Store", ".gitkeep"}


def package(skill_dir: Path) -> Path:
    DIST.mkdir(exist_ok=True)
    out = DIST / f"{skill_dir.name}.skill"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(skill_dir.rglob("*")):
            if f.is_file() and f.name not in SKIP and "__pycache__" not in f.parts:
                zf.write(f, Path(skill_dir.name) / f.relative_to(skill_dir))
    return out


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    arg = sys.argv[1]
    dirs = sorted(p.parent for p in (ROOT / "skills").glob("*/*/SKILL.md"))
    if arg != "--all":
        dirs = [d for d in dirs if d.name == arg]
        if not dirs:
            print(f"스킬을 찾을 수 없습니다: {arg}")
            return 1
    for d in dirs:
        print(f"만들었습니다: {package(d).relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
