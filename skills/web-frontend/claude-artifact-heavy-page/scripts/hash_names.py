#!/usr/bin/env python3
"""자주 바뀌는 파일의 이름에 내용의 표시(해시)를 넣는다. 이름이 그대로면 브라우저가 저장해 둔 옛 파일을 새것인 줄 알고 쓴다.
사용: hash_names.py site/ release/ 'js/**/*.js' 'sounds/*.mp3' 'assets/*.json'
  site/를 release/로 복사한 뒤, 무늬에 맞는 파일을 이름.해시.확장자로 바꾸고 html·js·mjs·css·json 안에서 부르는 곳도 고친다.
  서로 부르는 파일은 불리는 쪽부터 바꾼다(부르는 파일의 해시도 따라 바뀐다). 서로가 서로를 부르면 한 묶음으로 같은 해시를 쓴다.
어디에서도 부르지 않는 파일, 코드에서 이름을 조립해 부르는 것으로 보이는 파일은 종료 코드 1로 알린다.
release/가 이미 있으면 이 도구가 만든 폴더일 때만 지우고 다시 만든다."""
import hashlib, json, os, re, shutil, sys
from pathlib import Path
TEXT = {'.html', '.js', '.mjs', '.css', '.json'}; MARK = '.hash_names'
def main():
    if len(sys.argv) < 4: print(__doc__); sys.exit(2)
    src, out, pats = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    if out.exists():
        if not (out / MARK).exists(): raise SystemExit(f'{out}: 이 도구가 만든 폴더가 아니라 지우지 않습니다')
        shutil.rmtree(out)
    shutil.copytree(src, out); (out / MARK).write_text('made by hash_names.py\n'); files = sorted({f for p in pats for f in out.glob(p) if f.is_file()})
    if not files: raise SystemExit('무늬에 맞는 파일이 없습니다')
    text = {f: f.read_text('utf8') for f in out.rglob('*') if f.is_file() and f.suffix in TEXT}; word = lambda f: re.compile(r'(?<![\w.-])' + re.escape(f.name) + r'(?![\w-])')
    same = {}; [same.setdefault(f.name, []).append(f) for f in files]; twin = {n: v for n, v in same.items() if len(v) > 1}
    def calls(a, b):  # a가 b를 부르나. 같은 이름이 여러 폴더에 있으면 폴더까지 맞춰 본다
        if a not in text or a == b: return False
        if b.name not in twin: return bool(word(b).search(text[a]))
        rel = os.path.relpath(b, a.parent).replace(os.sep, '/'); return any(q + x in text[a] for q in '"\'`(' for x in (rel, './' + rel))
    uses = {f: {g for g in files if calls(f, g)} for f in files}; left = set(files); new = {}; problems = []
    def reach(f):
        seen, st = set(), [f]
        while st:
            for g in uses[st.pop()]:
                if g not in seen: seen.add(g); st.append(g)
        return seen
    R = {f: reach(f) for f in files}
    while left:
        f = min(left, key=lambda x: (len(R[x]), str(x))); group = sorted({f} | {g for g in left if g in R[f] and f in R[g]}); h = hashlib.sha256()
        for g in group: h.update(str(g.relative_to(out)).encode()); h.update(text[g].encode() if g in text else g.read_bytes()); [h.update(new[u].encode()) for u in sorted(uses[g] - set(group))]
        for g in group: new[g] = f'{g.stem}.{h.hexdigest()[:8]}{g.suffix}'
        left -= set(group)
    for f in files:
        if not any(calls(a, f) for a in text): problems.append(f'부르는 곳을 찾지 못함: {f.relative_to(out)} (코드에서 이름을 조립해 부르면 목록을 만들어 주세요)')
    for a in text:
        t = text[a]
        for f in files:
            if not calls(a, f): continue
            if f.name in twin:
                rel = os.path.relpath(f, a.parent).replace(os.sep, '/')
                for q in '"\'`(':
                    for x in ('', './'): t = t.replace(q + x + rel, q + x + rel[:-len(f.name)] + new[f])
            else: t = word(f).sub(new[f], t)
        if t != text[a]: a.write_text(t, 'utf8')
    for f in files: f.rename(f.with_name(new[f]))
    print(json.dumps(dict(ok=not problems, renamed=len(files), problems=problems), ensure_ascii=False)); sys.exit(bool(problems))
main()
