#!/usr/bin/env python3
"""파일이 많은 아티팩트를 나눠 올릴 계획을 세우고, 올린 뒤 내용이 같은지 확인한다.

사용:
  python3 publish_plan.py plan site/ --live files.json [--max-mb 60]   # 바뀐 파일만 묶음으로 나눈다
  python3 publish_plan.py verify site/ --live files.json               # 올린 뒤: 하나라도 다르면 실패

files.json 은 아티팩트 도구의 list_files 결과를 그대로 저장한 것({"files": [{"path", "size", "sha256"}, …]}).
묶음 순서: 큰 데이터 먼저, 코드와 index.html 은 맨 마지막 묶음에 함께. 코드가 먼저 올라가면 없는 파일을 찾는 순간이 생긴다.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

MB = 1024 * 1024
LAST = {".html", ".js", ".mjs", ".css"}
SKIP = {".ds_store", "claude.md", "agents.md"}


def local(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): p for p in sorted(root.rglob("*")) if p.is_file() and p.name.lower() not in SKIP and not any(x.startswith(".") for x in p.relative_to(root).parts)}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def live(path):
    return {f["path"]: f.get("sha256") for f in json.loads(Path(path).read_text(encoding="utf-8"))["files"]} if path else {}


def plan(a):
    L, R = local(a.site), live(a.live)
    todo = [k for k, p in L.items() if R.get(k) != sha(p)]
    big = [k for k in todo if L[k].stat().st_size > 32 * MB]
    if big:
        sys.exit("한 파일 32MB를 넘는다. 나누거나 줄인다: " + ", ".join(big))
    linked = [k for k in todo if L[k].stat().st_nlink > 1 or L[k].is_symlink()]
    if linked:
        sys.exit("링크된 파일은 올리기 도구가 거부한다. 복사본으로 바꾼다: " + ", ".join(linked))
    data = sorted((k for k in todo if Path(k).suffix not in LAST), key=lambda k: -L[k].stat().st_size)
    code = [k for k in todo if Path(k).suffix in LAST]
    size = lambda ks: sum(L[k].stat().st_size for k in ks)
    lots = []
    for k in data:
        for lot in lots:
            if size(lot) + L[k].stat().st_size <= a.max_mb * MB and len(lot) < 250:
                lot.append(k)
                break
        else:
            lots.append([k])
    if code:
        if lots and size(lots[-1]) + size(code) <= a.max_mb * MB:
            lots[-1] += code
        else:
            lots.append(code)
    for i, lot in enumerate(lots, 1):
        print(f"묶음 {i}/{len(lots)}  {size(lot) / MB:.1f}MB")
        for k in lot:
            print(f"  {k}")
    gone = sorted(set(R) - set(L))
    if gone:
        print("로컬에 없는 파일(지울지는 사람이 정한다): " + ", ".join(gone[:10]))
    print(json.dumps({"ok": True, "changed": len(todo), "lots": len(lots)}))


def verify(a):
    L, R = local(a.site), live(a.live)
    bad = [k for k, p in L.items() if R.get(k) != sha(p)]
    for k in bad:
        print(("안 올라감: " if k not in R else "내용이 다름: ") + k)
    print(json.dumps({"ok": not bad, "files": len(L), "different": len(bad)}))
    sys.exit(1 if bad else 0)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["plan", "verify"]); p.add_argument("site"); p.add_argument("--live"); p.add_argument("--max-mb", type=float, default=60)
    a = p.parse_args()
    if a.cmd == "verify" and not a.live:
        sys.exit("--live 가 필요하다")
    plan(a) if a.cmd == "plan" else verify(a)


if __name__ == "__main__":
    main()
