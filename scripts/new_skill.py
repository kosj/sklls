#!/usr/bin/env python3
"""Scaffold a new skill folder from the template, then rebuild the index.

Usage:
  python3 scripts/new_skill.py <category> <skill-name> "<언제 쓰는지 한 문장>"
Example:
  python3 scripts/new_skill.py art-animation live2d-workflow "Live2D 모델을 PSD 준비부터 리깅·출력까지 만들 때 사용"
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    category, name, description = sys.argv[1], sys.argv[2], sys.argv[3].strip()
    cat_docs = yaml.safe_load((ROOT / "categories.yaml").read_text(encoding="utf-8"))["categories"]
    cats = [c["id"] for c in cat_docs]
    if category not in cats:
        print(f"없는 카테고리입니다: {category}\n가능한 값: {', '.join(cats)}")
        return 1
    if not NAME_RE.match(name) or len(name) > 64:
        print("스킬 이름은 영문 소문자·숫자·하이픈, 64자 이내여야 합니다 (예: live2d-workflow)")
        return 1
    if "<" in description or ">" in description:
        print("description에는 꺾쇠(< >)를 쓸 수 없습니다")
        return 1
    existing = list((ROOT / "skills").glob(f"*/{name}"))
    if existing:
        print(f"같은 이름의 스킬이 이미 있습니다: {existing[0].relative_to(ROOT)}")
        return 1

    target = ROOT / "skills" / category / name
    (target / "references").mkdir(parents=True)
    template = (ROOT / "templates" / "SKILL.template.md").read_text(encoding="utf-8")
    title = name.replace("-", " ").title()
    desc_yaml = yaml.safe_dump(description, allow_unicode=True, width=10_000).strip()
    if desc_yaml.endswith("\n..."):
        desc_yaml = desc_yaml[:-4].strip()
    text = (template.replace("{{name}}", name)
            .replace("{{description}}", desc_yaml)
            .replace("{{category}}", category)
            .replace("{{title}}", title))
    (target / "SKILL.md").write_text(text, encoding="utf-8")
    (target / "references" / ".gitkeep").write_text("", encoding="utf-8")
    print(f"만들었습니다: {target.relative_to(ROOT)}/SKILL.md")
    requires = next(c.get("requires") or [] for c in cat_docs if c["id"] == category)
    if "lessons" in requires:
        ledger = (ROOT / "templates" / "lessons.template.yaml").read_text(encoding="utf-8")
        (target / "lessons.yaml").write_text(ledger, encoding="utf-8")
        print(f"만들었습니다: {target.relative_to(ROOT)}/lessons.yaml (겪은 문제를 적는 곳)")
    if requires:
        print(f"이 카테고리는 status를 stable로 바꿀 때 {', '.join(requires)} 검사를 통과해야 합니다.")
    return subprocess.call([sys.executable, str(ROOT / "scripts" / "build_index.py")])


if __name__ == "__main__":
    sys.exit(main())
