#!/usr/bin/env python3
"""Validate every skill and regenerate the catalog files.

Reads  : categories.yaml, skills/<category>/<skill>/SKILL.md, skills/<category>/<skill>/lessons.yaml
Writes : catalog.json, INDEX.md, LESSONS.md, skills/<category>/README.md

Usage:
  python3 scripts/build_index.py          # validate + regenerate
  python3 scripts/build_index.py --check  # validate + fail if generated files are stale (CI)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML이 필요합니다: pip install pyyaml")

import quality

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
VALID_STATUS = {"stable", "draft", "deprecated"}
MAX_DESC = 1024


def load_frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise ValueError("SKILL.md가 '---' 프런트매터로 시작하지 않습니다")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError("프런트매터 끝 '---'을 찾을 수 없습니다")
    data = yaml.safe_load(parts[1]) or {}
    if not isinstance(data, dict):
        raise ValueError("프런트매터가 키-값 형식이 아닙니다")
    return data


def as_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [v.strip() for v in value.split(",") if v.strip()]
    return [str(v) for v in value]


def collect():
    cats_doc = yaml.safe_load((ROOT / "categories.yaml").read_text(encoding="utf-8"))
    categories = cats_doc["categories"]
    cat_ids = [c["id"] for c in categories]
    errors: list[str] = []
    skills: list[dict] = []
    seen_names: dict[str, str] = {}
    ledgers: list[tuple[str, dict]] = []
    skill_dirs: list[tuple[Path, str]] = []
    requires = {c["id"]: set(c.get("requires") or []) for c in categories}

    for c in categories:
        if not NAME_RE.match(c["id"]):
            errors.append(f"카테고리 id 형식 오류: {c['id']}")
        unknown = requires[c["id"]] - quality.REQUIREMENTS
        if unknown:
            errors.append(f"{c['id']}: requires에 쓸 수 없는 값 {sorted(unknown)} (가능: {sorted(quality.REQUIREMENTS)})")

    if SKILLS_DIR.exists():
        for cat_dir in sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir()):
            if cat_dir.name not in cat_ids:
                errors.append(f"skills/{cat_dir.name}: categories.yaml에 없는 카테고리입니다")
                continue
            for skill_dir in sorted(p for p in cat_dir.iterdir() if p.is_dir()):
                rel = skill_dir.relative_to(ROOT).as_posix()
                skill_md = skill_dir / "SKILL.md"
                if not skill_md.exists():
                    errors.append(f"{rel}: SKILL.md가 없습니다")
                    continue
                try:
                    fm = load_frontmatter(skill_md)
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"{rel}/SKILL.md: {exc}")
                    continue
                meta = fm.get("metadata") or {}
                name = fm.get("name", "")
                desc = (fm.get("description") or "").strip()
                if name != skill_dir.name:
                    errors.append(f"{rel}: name '{name}'이 폴더 이름과 다릅니다")
                if not NAME_RE.match(skill_dir.name) or len(skill_dir.name) > 64:
                    errors.append(f"{rel}: 폴더 이름은 영문 소문자·숫자·하이픈, 64자 이내여야 합니다")
                if not desc:
                    errors.append(f"{rel}: description이 비어 있습니다")
                elif len(desc) > MAX_DESC:
                    errors.append(f"{rel}: description이 {MAX_DESC}자를 넘습니다")
                elif "<" in desc or ">" in desc:
                    errors.append(f"{rel}: description에 꺾쇠(< >)를 쓸 수 없습니다")
                if meta.get("category") != cat_dir.name:
                    errors.append(f"{rel}: metadata.category가 '{cat_dir.name}'이어야 합니다")
                status = meta.get("status", "stable")
                if status not in VALID_STATUS:
                    errors.append(f"{rel}: status는 {sorted(VALID_STATUS)} 중 하나여야 합니다")
                if name in seen_names:
                    errors.append(f"{rel}: 스킬 이름 '{name}'이 {seen_names[name]}와 겹칩니다")
                seen_names[name] = rel
                skill_dirs.append((skill_dir, rel))
                # 품질 검사: 가리킨 파일이 들어 있는지, 스크립트 문법, 관문 표, 교훈 장부
                enforce = status == "stable"
                errors += quality.check_file_refs(ROOT, skill_dir, rel)
                errors += quality.check_python(skill_dir, rel)
                errors += quality.check_leftovers(skill_dir, rel)
                if enforce and "gates" in requires[cat_dir.name]:
                    errors += quality.check_gates(skill_dir, rel)
                ledger, ledger_errors = quality.load_lessons(
                    ROOT, skill_dir, rel, required=enforce and "lessons" in requires[cat_dir.name])
                errors += ledger_errors
                if ledger is not None:
                    ledgers.append((rel, ledger))
                skills.append({
                    "name": skill_dir.name,
                    "category": cat_dir.name,
                    "description": " ".join(desc.split()),
                    "tags": as_list(meta.get("tags")),
                    "status": status,
                    "version": str(meta.get("version", "")),
                    "source": meta.get("source", ""),
                    "path": rel,
                    "skill_md": f"{rel}/SKILL.md",
                    **({"lessons": f"{rel}/lessons.yaml"} if ledger is not None else {}),
                })

    for c in categories:
        for planned in (c.get("planned") or {}):
            if planned in seen_names:
                errors.append(f"{c['id']}: planned '{planned}'은 이미 올라왔으니 categories.yaml에서 지우세요")

    known = {f"{s['category']}/{s['name']}" for s in skills}
    known |= {f"{c['id']}/{planned}" for c in categories for planned in (c.get("planned") or {})}
    for skill_dir, rel in skill_dirs:
        errors += quality.check_skill_refs(skill_dir, rel, cat_ids, known)
    return categories, skills, ledgers, errors


def render(categories, skills, ledgers):
    by_cat = {c["id"]: [s for s in skills if s["category"] == c["id"]] for c in categories}

    catalog = {
        "schema_version": 1,
        "generated_by": "scripts/build_index.py — 직접 고치지 마세요",
        "how_to_use": "작업에 맞는 카테고리를 keywords와 description으로 고른 뒤, 그 안의 skills에서 description과 tags가 맞는 스킬의 skill_md만 여세요.",
        "categories": [
            {
                "id": c["id"],
                "name": c["name"],
                "description": c["description"],
                "keywords": c.get("keywords", []),
                "path": f"skills/{c['id']}",
                "skills": [s["name"] for s in by_cat[c["id"]]],
                "planned": list((c.get("planned") or {}).keys()),
                **({"requires": sorted(c["requires"])} if c.get("requires") else {}),
            }
            for c in categories
        ],
        "skills": skills,
    }
    catalog_text = json.dumps(catalog, ensure_ascii=False, indent=2) + "\n"

    def table(rows):
        if not rows:
            return "_아직 스킬이 없습니다._\n"
        out = ["| 스킬 | 설명 | 태그 | 상태 |", "|---|---|---|---|"]
        for s in rows:
            desc = s["description"].replace("|", "\\|")
            tags = ", ".join(s["tags"])
            out.append(f"| [{s['name']}]({s['skill_md']}) | {desc} | {tags} | {s['status']} |")
        return "\n".join(out) + "\n"

    lines = [
        "# 스킬 목록 (INDEX)",
        "",
        "> 이 파일은 `scripts/build_index.py`가 만듭니다. 직접 고치지 마세요.",
        "> AI는 기계용 목록인 [`catalog.json`](catalog.json)을 먼저 읽는 편이 빠릅니다.",
        "",
        f"전체 스킬 {len(skills)}개 · 카테고리 {len(categories)}개",
        "",
        "| 카테고리 | 설명 | 스킬 수 |",
        "|---|---|---|",
    ]
    for c in categories:
        lines.append(f"| [{c['name']}](#{c['id']}) `{c['id']}` | {c['description']} | {len(by_cat[c['id']])} |")
    lines.append("")
    for c in categories:
        lines += [f'<a id="{c["id"]}"></a>', f"## {c['name']} (`{c['id']}`)", "", c["description"], ""]
        lines.append(table([{**s, "skill_md": s["skill_md"]} for s in by_cat[c["id"]]]))
        planned = c.get("planned") or {}
        if planned:
            lines.append("예정: " + ", ".join(f"`{k}` ({v})" for k, v in planned.items()))
            lines.append("")
    index_text = "\n".join(lines).rstrip() + "\n"

    cat_readmes = {}
    for c in categories:
        rows = [{**s, "skill_md": f"{s['name']}/SKILL.md"} for s in by_cat[c["id"]]]
        body = [
            f"# {c['name']} (`{c['id']}`)",
            "",
            "> 이 파일은 `scripts/build_index.py`가 만듭니다. 카테고리 설명은 `categories.yaml`에서 고치세요.",
            "",
            c["description"],
            "",
            "**찾는 단어:** " + ", ".join(c.get("keywords", [])),
            "",
            "## 스킬",
            "",
            table(rows).rstrip(),
            "",
        ]
        planned = c.get("planned") or {}
        if planned:
            body += ["## 예정", ""] + [f"- `{k}`: {v}" for k, v in planned.items()] + [""]
        cat_readmes[SKILLS_DIR / c["id"] / "README.md"] = "\n".join(body)

    return {ROOT / "catalog.json": catalog_text, ROOT / "INDEX.md": index_text,
            ROOT / "LESSONS.md": quality.render_ledger(ledgers), **cat_readmes}


def main() -> int:
    check = "--check" in sys.argv
    categories, skills, ledgers, errors = collect()
    if errors:
        print("검사 실패:")
        for e in errors:
            print(f"  - {e}")
        return 1
    outputs = render(categories, skills, ledgers)
    stale = []
    for path, text in outputs.items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current != text:
            stale.append(path.relative_to(ROOT).as_posix())
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
    if check and stale:
        print("생성 파일이 최신이 아닙니다. `python3 scripts/build_index.py`를 실행하고 커밋하세요:")
        for s in stale:
            print(f"  - {s}")
        return 1
    print(f"OK: 스킬 {len(skills)}개, 카테고리 {len(categories)}개" + ("" if check else f", 갱신한 파일 {len(stale)}개"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
