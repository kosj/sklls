#!/usr/bin/env python3
"""시작 묶음이 쓰는 무료 글꼴(모두 SIL OFL)을 fonts/에 받는다.   python3 fetch_fonts.py <작품 폴더>"""
import io
import json
import pathlib
import sys
import tarfile
import urllib.request

d = pathlib.Path(sys.argv[1]) / "fonts"
d.mkdir(parents=True, exist_ok=True)
get = lambda u: urllib.request.urlopen(u, timeout=60).read()
for p in ("blackhansans/BlackHanSans-Regular", "dohyeon/DoHyeon-Regular", "nanumpenscript/NanumPenScript-Regular"):
    (d / (p.split("/")[1] + ".ttf")).write_bytes(get(f"https://raw.githubusercontent.com/google/fonts/main/ofl/{p}.ttf"))
tgz = get(json.loads(get("https://registry.npmjs.org/galmuri/latest"))["dist"]["tarball"])
with tarfile.open(fileobj=io.BytesIO(tgz)) as t:
    for n in ("Galmuri11", "Galmuri11-Bold", "Galmuri14"):
        (d / f"{n}.ttf").write_bytes(t.extractfile(f"package/dist/{n}.ttf").read())
for f in sorted(d.glob("*.ttf")):
    print(f.name, f.stat().st_size)
