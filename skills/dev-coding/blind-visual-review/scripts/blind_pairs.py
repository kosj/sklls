#!/usr/bin/env python3
"""두 판의 화면을 이름을 가려 섞는다. 검토자에게는 나온 폴더만 보여 준다.

사용:
  python3 blind_pairs.py make 이전폴더 지금폴더 review/ --key key.json [--ref 시안1.png 시안2.png]
  python3 blind_pairs.py reveal key.json          # 채점을 받은 뒤에만 연다

두 폴더의 그림은 이름과 크기가 같아야 한다(같은 시점·같은 순간). 다르면 실패한다.
key.json 은 review/ 밖에 둔다. 안에 두면 실패한다.
"""
import argparse
import json
import secrets
import sys
from pathlib import Path

from PIL import Image

EXT = {".png", ".jpg", ".jpeg", ".webp"}


def shots(d):
    return {p.stem: p for p in sorted(Path(d).iterdir()) if p.suffix.lower() in EXT}


def make(a):
    old, new, out, key = shots(a.old), shots(a.new), Path(a.out).resolve(), Path(a.key).resolve()
    if out in key.parents:
        sys.exit("key 파일이 검토 폴더 안에 있다. 밖에 둔다.")
    if out.exists() and any(out.iterdir()):
        sys.exit("검토 폴더가 비어 있지 않다. 지난 그림이 섞이면 채점이 무효가 된다.")
    if not old or set(old) != set(new):
        sys.exit(f"두 폴더의 그림이 짝이 맞지 않는다: {sorted(set(old) ^ set(new))[:6]}")
    out.mkdir(parents=True, exist_ok=True)
    flip = secrets.randbelow(2)
    names = {"A": ("new", new) if flip else ("old", old), "B": ("old", old) if flip else ("new", new)}
    rows = []
    for i, stem in enumerate(sorted(old), 1):
        if Image.open(old[stem]).size != Image.open(new[stem]).size:
            sys.exit(f"크기가 다르다: {stem}")
        for label, (_, src) in names.items():
            Image.open(src[stem]).convert("RGB").save(out / f"{label}_{i:02d}.png")  # 원래 이름·날짜·메타데이터는 남기지 않는다
        rows.append({"no": i, "scene": stem})
    for i, r in enumerate(a.ref or [], 1):
        Image.open(r).convert("RGB").save(out / f"concept_{i}.png")
    key.write_text(json.dumps({"A": names["A"][0], "B": names["B"][0], "scenes": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(rows)}쌍을 섞었다 → {out}")


def reveal(a):
    k = json.loads(Path(a.key).read_text(encoding="utf-8"))
    print(f"A = {k['A']}, B = {k['B']}")
    for r in k["scenes"]:
        print(f"  {r['no']:02d} {r['scene']}")


def main():
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="cmd", required=True)
    m = s.add_parser("make")
    m.add_argument("old"); m.add_argument("new"); m.add_argument("out")
    m.add_argument("--key", required=True); m.add_argument("--ref", nargs="*")
    r = s.add_parser("reveal"); r.add_argument("key")
    a = p.parse_args()
    make(a) if a.cmd == "make" else reveal(a)


if __name__ == "__main__":
    main()
