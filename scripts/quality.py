"""교훈 장부(lessons.yaml), 관문 표, 동봉 파일 검사.

build_index.py(검사·LESSONS.md 생성)와 lessons.py(사전 부검·기록)가 함께 씁니다.
규칙 설명: skills/meta/sklls-contributing/references/lessons-ledger.md
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import yaml

LEVELS = ["guide", "checklist", "check", "structure"]  # 약함 → 강함
LEVEL_KO = {"guide": "지침", "checklist": "확인 목록", "check": "자동 검사", "structure": "구조"}
AUTO_LEVELS = {"check", "structure"}
SCOPES = {"general", "project"}
PROMOTE_AT = 2  # 이 횟수만큼 겪었으면 자동 검사·구조로 올려야 함
REQUIREMENTS = {"lessons", "gates"}  # categories.yaml의 requires에 쓸 수 있는 값

ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
FILE_REF_RE = re.compile(r"(?<![\w./-])((?:scripts|references|assets)/[\w.\-/]*\w)")
LINK_RE = re.compile(r"\]\(([^)#\s]+)(?:#[^)\s]*)?\)")
GATES_RE = re.compile(r"^##\s+관문[^\n]*\n(.*?)(?=^##\s|\Z)", re.M | re.S)


def skill_texts(skill_dir: Path) -> str:
    """SKILL.md와 references/ 아래 마크다운을 이어 붙인 글."""
    files = [skill_dir / "SKILL.md"] + sorted((skill_dir / "references").rglob("*.md"))
    return "\n".join(f.read_text(encoding="utf-8") for f in files if f.is_file())


def check_file_refs(root: Path, skill_dir: Path, rel: str) -> list[str]:
    """글에서 가리킨 파일이 실제로 함께 올라와 있는지.

    1) SKILL.md에 적은 scripts/·references/·assets/ 경로: 이 스킬, 다른 스킬, 저장소 루트 중 한 곳에 있어야 합니다.
       (참고 자료 안의 경로는 만드는 작품의 폴더를 가리키는 일이 많아 검사하지 않습니다.)
    2) 모든 마크다운 파일의 상대 링크 [글](경로): 그 파일 기준으로 있어야 합니다.
    """
    errors = []
    skill_md = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    linked = set(LINK_RE.findall(skill_md))  # 링크는 아래 2)에서 검사
    for ref in sorted(set(FILE_REF_RE.findall(skill_md)) - linked):
        if (skill_dir / ref).exists() or (root / ref).exists() or any(root.glob(f"skills/*/*/{ref}")):
            continue
        errors.append(f"{rel}: SKILL.md에서 가리킨 `{ref}`가 스킬 폴더에 없습니다. 파일을 함께 올리세요 "
                      f"(만드는 작품이나 외부 도구의 경로라면 `tools/{ref}`처럼 앞에 그 폴더 이름을 붙여 적습니다)")
    for md in sorted(skill_dir.rglob("*.md")):
        for target in sorted(set(LINK_RE.findall(md.read_text(encoding="utf-8")))):
            if re.match(r"[a-z][a-z0-9+.-]*:", target) or "{{" in target:
                continue
            if not (md.parent / target).exists():
                errors.append(f"{rel}/{md.relative_to(skill_dir).as_posix()}: 링크 `{target}`가 가리키는 파일이 없습니다")
    return errors


def check_skill_refs(skill_dir: Path, rel: str, cat_ids: list[str], known: set[str]) -> list[str]:
    """`카테고리/스킬이름`으로 가리킨 다른 스킬이 저장소에 있는지."""
    pattern = re.compile(r"(?<![\w-])(" + "|".join(map(re.escape, cat_ids)) + r")/([a-z0-9]+(?:-[a-z0-9]+)*)(?![\w-])")
    errors = []
    for cat, name in sorted(set(pattern.findall(skill_texts(skill_dir)))):
        if f"{cat}/{name}" not in known:
            errors.append(f"{rel}: 글에서 가리킨 스킬 `{cat}/{name}`가 없습니다")
    return errors


def check_python(skill_dir: Path, rel: str) -> list[str]:
    errors = []
    for f in sorted(skill_dir.rglob("*.py")):
        try:
            ast.parse(f.read_text(encoding="utf-8"), filename=str(f))
        except SyntaxError as exc:
            errors.append(f"{rel}/{f.relative_to(skill_dir).as_posix()}: 파이썬 문법 오류 (줄 {exc.lineno}: {exc.msg})")
    return errors


def check_leftovers(skill_dir: Path, rel: str) -> list[str]:
    """파일이 들어온 폴더에 남은 .gitkeep (빈 폴더를 올리려고 둔 자리표시)."""
    errors = []
    for keep in sorted(skill_dir.rglob(".gitkeep")):
        if any(p.name != ".gitkeep" for p in keep.parent.iterdir()):
            errors.append(f"{rel}/{keep.relative_to(skill_dir).as_posix()}: 폴더에 파일이 생겼으니 .gitkeep을 지우세요")
    return errors


def check_gates(skill_dir: Path, rel: str) -> list[str]:
    """`## 관문` 아래에 단계·통과 기준·확인 방법 표가 한 줄 이상 있는지."""
    m = GATES_RE.search((skill_dir / "SKILL.md").read_text(encoding="utf-8"))
    if not m:
        return [f"{rel}: SKILL.md에 `## 관문` 표가 없습니다 (단계 | 통과 기준 | 확인 방법)"]
    rows = [ln for ln in m.group(1).splitlines() if ln.strip().startswith("|")]
    data = [ln for ln in rows[2:] if len([c for c in ln.strip().strip("|").split("|") if c.strip()]) >= 3]
    if not data:
        return [f"{rel}: `## 관문` 표에 '단계 | 통과 기준 | 확인 방법' 세 칸을 채운 줄이 없습니다"]
    return []


def _resolve_where(root: Path, skill_dir: Path, where: str) -> Path | None:
    for base in (skill_dir, root):
        p = base / where
        if p.is_file():
            return p
    return None


def load_lessons(root: Path, skill_dir: Path, rel: str, required: bool) -> tuple[dict | None, list[str]]:
    """lessons.yaml을 읽고 검사합니다. (정리된 내용 또는 None, 오류 목록)"""
    path = skill_dir / "lessons.yaml"
    if not path.exists():
        if required:
            return None, [f"{rel}: lessons.yaml이 없습니다. 이 카테고리의 stable 스킬은 겪은 문제를 lessons.yaml에 적어야 합니다 "
                          f"(틀: templates/lessons.template.yaml)"]
        return None, []
    here = f"{rel}/lessons.yaml"
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        return None, [f"{here}: YAML 오류 ({exc})"]
    if not isinstance(doc, dict):
        return None, [f"{here}: 키-값 형식이 아닙니다"]
    errors: list[str] = []
    validated_on = doc.get("validated_on") or []
    if isinstance(validated_on, str):
        validated_on = [validated_on]
    validated_on = [str(v).strip() for v in validated_on if str(v or "").strip()]
    lessons = doc.get("lessons") or []
    if not isinstance(lessons, list):
        return None, [f"{here}: lessons는 목록이어야 합니다"]
    if required and not validated_on:
        errors.append(f"{here}: validated_on에 이 스킬을 검증한 작품을 하나 이상 적으세요")
    if required and not lessons:
        errors.append(f"{here}: lessons가 비어 있습니다. 작품을 만들며 겪은 문제를 하나 이상 적으세요")

    seen: set[str] = set()
    out = []
    for i, raw in enumerate(lessons, 1):
        if not isinstance(raw, dict):
            errors.append(f"{here}: {i}번째 항목이 키-값 형식이 아닙니다")
            continue
        lid = str(raw.get("id", ""))
        tag = f"{here} [{lid or i}]"
        if not ID_RE.match(lid):
            errors.append(f"{tag}: id는 영문 소문자·숫자·하이픈이어야 합니다")
        elif lid in seen:
            errors.append(f"{tag}: id가 겹칩니다")
        seen.add(lid)
        for key in ("problem", "cause", "fix", "where"):
            if not str(raw.get(key) or "").strip():
                errors.append(f"{tag}: {key}가 비어 있습니다")
        level = raw.get("level")
        if level not in LEVELS:
            errors.append(f"{tag}: level은 {LEVELS} 중 하나여야 합니다")
        scope = raw.get("scope", "general")
        if scope not in SCOPES:
            errors.append(f"{tag}: scope는 general(다른 작품에도 해당) 또는 project(그 작품에만 해당)여야 합니다")
        count = raw.get("count", 1)
        if not isinstance(count, int) or isinstance(count, bool) or count < 1:
            errors.append(f"{tag}: count는 1 이상의 정수여야 합니다")
            count = 1
        where = str(raw.get("where") or "").strip()
        external = where.startswith(("http://", "https://"))
        if where and not external:
            target = _resolve_where(root, skill_dir, where)
            if target is None:
                errors.append(f"{tag}: where `{where}` 파일이 없습니다 (스킬 폴더 기준 경로, 다른 스킬이면 skills/…로 시작하는 경로)")
            elif level in AUTO_LEVELS and not ({"scripts", "assets"} & set(target.relative_to(root).parts)):
                errors.append(f"{tag}: level이 {level}이면 where는 scripts/ 또는 assets/ 안의 파일이어야 합니다 (지금: {where})")
        manual = str(raw.get("manual_reason") or "").strip()
        if level in LEVELS and level not in AUTO_LEVELS and count >= PROMOTE_AT and not manual:
            errors.append(f"{tag}: {count}번 겪었는데 아직 '{LEVEL_KO[level]}'입니다. 스크립트 검사(check)나 템플릿·도구(structure)로 "
                          f"올리거나, 자동화할 수 없으면 manual_reason에 이유를 적으세요")
        out.append({
            "id": lid, "problem": str(raw.get("problem") or "").strip(), "cause": str(raw.get("cause") or "").strip(),
            "fix": str(raw.get("fix") or "").strip(), "scope": scope, "level": level if level in LEVELS else "guide",
            "where": where, "count": count, "manual_reason": manual,
        })
    return {"validated_on": validated_on, "lessons": out}, errors


def render_ledger(ledgers: list[tuple[str, dict]]) -> str:
    """LESSONS.md 본문. ledgers = [(스킬 경로, load_lessons 결과)]"""
    def cell(text: str) -> str:
        return " ".join(str(text).split()).replace("|", "\\|")

    everything = [(rel, l) for rel, doc in ledgers for l in doc["lessons"]]
    by_level = {lv: sum(1 for _, l in everything if l["level"] == lv) for lv in LEVELS}
    lines = [
        "# 교훈 장부 (LESSONS)",
        "",
        "> 이 파일은 `scripts/build_index.py`가 각 스킬의 `lessons.yaml`을 모아 만듭니다. 직접 고치지 마세요.",
        "> 새 작품을 시작할 때는 `python3 scripts/lessons.py premortem <카테고리 또는 스킬>`로 필요한 부분만 뽑아 보세요.",
        "",
        f"교훈 {len(everything)}개 · 스킬 {len(ledgers)}개",
        "",
        "| 단계 | 뜻 | 개수 |",
        "|---|---|---|",
        f"| 구조 `structure` | 템플릿·도구가 그 실수를 못 하게 막음 | {by_level['structure']} |",
        f"| 자동 검사 `check` | 스크립트가 실패로 알려 줌 | {by_level['check']} |",
        f"| 확인 목록 `checklist` | 관문·확인 목록에 있어 사람이 봐야 잡힘 | {by_level['checklist']} |",
        f"| 지침 `guide` | 글을 읽고 기억해야 지켜짐 | {by_level['guide']} |",
        "",
        "## 다시 겪은 것",
        "",
    ]
    repeated = sorted((x for x in everything if x[1]["count"] >= PROMOTE_AT), key=lambda x: -x[1]["count"])
    if repeated:
        lines += ["| 스킬 | 겪은 문제 | 횟수 | 단계 | 사람 손에 둔 이유 |", "|---|---|---|---|---|"]
        for rel, l in repeated:
            lines.append(f"| {rel.split('/', 1)[1]} | {cell(l['problem'])} | {l['count']} | {LEVEL_KO[l['level']]} | {cell(l['manual_reason'])} |")
    else:
        lines.append("_두 번 이상 겪은 교훈이 아직 없습니다._")
    lines.append("")
    for rel, doc in ledgers:
        lines += [f"## {rel.split('/', 1)[1]}", ""]
        if doc["validated_on"]:
            lines += ["검증한 작품: " + ", ".join(doc["validated_on"]), ""]
        lines += ["| 겪은 문제 | 원인 | 다음엔 | 단계 | 반영한 곳 | 범위 | 횟수 |", "|---|---|---|---|---|---|---|"]
        order = sorted(doc["lessons"], key=lambda l: (-l["count"], LEVELS.index(l["level"])))
        for l in order:
            scope = "공통" if l["scope"] == "general" else "그 작품만"
            lines.append(f"| {cell(l['problem'])} | {cell(l['cause'])} | {cell(l['fix'])} | {LEVEL_KO[l['level']]} | `{l['where']}` | {scope} | {l['count']} |")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
