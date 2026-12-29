#!/usr/bin/env python3
"""교훈 장부(lessons.yaml)를 읽고 쓰는 도구.

Usage:
  python3 scripts/lessons.py premortem <카테고리|스킬> [...]   # 새 작품을 시작할 때: 지난 교훈을 점검표로 뽑기
  python3 scripts/lessons.py bump <스킬> <id>                  # 같은 문제를 다시 겪었을 때: 횟수 +1
  python3 scripts/lessons.py add <스킬> <id> --problem "…" --cause "…" --fix "…" --where <파일>
                                 [--level guide|checklist|check|structure] [--scope general|project]
Example:
  python3 scripts/lessons.py premortem game-dev
  python3 scripts/lessons.py premortem web-visual-novel itch-io-html5-release
  python3 scripts/lessons.py bump web-visual-novel age-drift-from-base-scene

두 번 겪은 교훈은 스크립트 검사(check)나 템플릿·도구(structure)로 올려야 build_index.py 검사를 통과합니다.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

import quality

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "templates" / "lessons.template.yaml"


def find_skill(name: str) -> Path:
    hits = sorted(p for p in (ROOT / "skills").glob(f"*/{name}") if (p / "SKILL.md").exists())
    if not hits:
        sys.exit(f"스킬을 찾을 수 없습니다: {name}")
    return hits[0]


def targets(names: list[str]) -> list[Path]:
    dirs: list[Path] = []
    for name in names:
        cat = ROOT / "skills" / name
        if cat.is_dir() and not (cat / "SKILL.md").exists():
            dirs += sorted(p for p in cat.iterdir() if (p / "lessons.yaml").exists())
        else:
            dirs.append(find_skill(name))
    return dirs


def report(skill_dir: Path, only_id: str | None = None) -> int:
    rel = skill_dir.relative_to(ROOT).as_posix()
    _, errors = quality.load_lessons(ROOT, skill_dir, rel, required=False)
    if only_id:
        errors = [e for e in errors if f"[{only_id}]" in e]
    for e in errors:
        print(f"  ! {e}")
    return 1 if errors else 0


def cmd_premortem(args) -> int:
    print("# 사전 부검: 시작하기 전에 훑을 지난 교훈\n")
    print("항목마다 '이번 작품에 해당하는가'를 보고, 해당하면 어느 단계에서 어떻게 막을지 정한 뒤 표시합니다.")
    print("많이 겪은 것부터 나옵니다. [지침]과 [확인 목록]은 사람이 챙겨야 지켜지는 항목입니다.\n")
    total = 0
    for skill_dir in targets(args.names):
        rel = skill_dir.relative_to(ROOT).as_posix()
        doc, _ = quality.load_lessons(ROOT, skill_dir, rel, required=False)
        if not doc or not doc["lessons"]:
            continue
        print(f"## {rel.split('/', 1)[1]}" + (f"  (검증: {', '.join(doc['validated_on'])})" if doc["validated_on"] else ""))
        for l in sorted(doc["lessons"], key=lambda l: (-l["count"], quality.LEVELS.index(l["level"]))):
            scope = "" if l["scope"] == "general" else " (그 작품에만 해당했던 것)"
            print(f"- [ ] [{quality.LEVEL_KO[l['level']]}·{l['count']}회] {l['problem']}{scope}")
            print(f"      다음엔: {l['fix']}  → {l['where']}")
            total += 1
        print()
    print("## 이번 작품만의 위험")
    print("- [ ] '이 작품이 실패했다'고 가정하고 이유를 세 가지 적습니다. 위 목록에 없는 것이면 첫 관문에 넣습니다.")
    if not total:
        print("\n(해당 스킬에 기록된 교훈이 없습니다.)")
    return 0


def cmd_bump(args) -> int:
    skill_dir = find_skill(args.skill)
    path = skill_dir / "lessons.yaml"
    if not path.exists():
        sys.exit(f"{path.relative_to(ROOT)}이 없습니다")
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    start = next((i for i, ln in enumerate(lines) if re.match(rf"\s*-\s+id:\s*{re.escape(args.id)}\s*(#.*)?$", ln)), None)
    if start is None:
        sys.exit(f"id '{args.id}'를 찾을 수 없습니다. 새 교훈이면 add를 쓰세요")
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"\s*-\s+id:", lines[i])), len(lines))
    for i in range(start + 1, end):
        m = re.match(r"(\s*count:\s*)(\d+)(.*)$", lines[i], re.S)
        if m:
            new = int(m.group(2)) + 1
            lines[i] = f"{m.group(1)}{new}{m.group(3)}"
            break
    else:
        new = 2
        last = max(i for i in range(start, end) if lines[i].strip())
        if not lines[last].endswith("\n"):
            lines[last] += "\n"
        lines.insert(last + 1, "    count: 2\n")
    path.write_text("".join(lines), encoding="utf-8")
    print(f"{args.skill} [{args.id}] 겪은 횟수: {new}")
    if report(skill_dir, args.id):
        print("  → 이 상태로는 검사가 실패합니다. 검사 스크립트나 템플릿으로 옮기고 level과 where를 고치세요.")
    return 0


def cmd_add(args) -> int:
    skill_dir = find_skill(args.skill)
    path = skill_dir / "lessons.yaml"
    text = (path if path.exists() else TEMPLATE).read_text(encoding="utf-8")
    doc = yaml.safe_load(text) or {}
    if any(isinstance(l, dict) and l.get("id") == args.id for l in (doc.get("lessons") or [])):
        sys.exit(f"id '{args.id}'가 이미 있습니다. 다시 겪은 것이면 bump를 쓰세요")
    if not quality.ID_RE.match(args.id):
        sys.exit("id는 영문 소문자·숫자·하이픈이어야 합니다")
    if re.search(r"^lessons:\s*\[\s*\]\s*$", text, re.M):
        text = re.sub(r"^lessons:\s*\[\s*\]\s*$", "lessons:", text, flags=re.M)

    def q(v: str) -> str:
        return yaml.safe_dump(v, allow_unicode=True, width=10_000, default_style='"').strip()

    # 장부마다 목록 들여쓰기가 다르다('- id' 앞 0칸 또는 2칸). 이미 있는 항목에 맞춘다
    m = re.search(r"^( *)-\s+id:", text, re.M)
    pad = m.group(1) if m and doc.get("lessons") else "  "
    block = (f"{pad}- id: {args.id}\n{pad}  problem: {q(args.problem)}\n{pad}  cause: {q(args.cause)}\n{pad}  fix: {q(args.fix)}\n"
             f"{pad}  scope: {args.scope}\n{pad}  level: {args.level}\n{pad}  where: {args.where}\n{pad}  count: 1\n")
    new = text.rstrip("\n") + "\n\n" + block
    try:  # 형식이 깨진 장부는 쓰지 않는다
        ids = [l.get("id") for l in yaml.safe_load(new)["lessons"]]
    except (yaml.YAMLError, KeyError, TypeError, AttributeError) as e:
        sys.exit(f"{path.relative_to(ROOT)}에 넣으면 형식이 깨져 적지 않았습니다. 장부의 들여쓰기를 확인하세요: {e}")
    if ids.count(args.id) != 1:
        sys.exit(f"{path.relative_to(ROOT)}에 항목이 제대로 붙지 않아 적지 않았습니다")
    path.write_text(new, encoding="utf-8")
    print(f"적었습니다: {path.relative_to(ROOT)} [{args.id}]")
    report(skill_dir, args.id)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("premortem"); p.add_argument("names", nargs="+"); p.set_defaults(fn=cmd_premortem)
    p = sub.add_parser("bump"); p.add_argument("skill"); p.add_argument("id"); p.set_defaults(fn=cmd_bump)
    p = sub.add_parser("add"); p.add_argument("skill"); p.add_argument("id")
    for key in ("problem", "cause", "fix", "where"):
        p.add_argument(f"--{key}", required=True)
    p.add_argument("--level", default="guide", choices=quality.LEVELS)
    p.add_argument("--scope", default="general", choices=sorted(quality.SCOPES))
    p.set_defaults(fn=cmd_add)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
