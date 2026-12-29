#!/usr/bin/env python3
"""Finds mistakes in Unreal .usf/.ush files that the C++ build does not report. Exit code 1 when one is found.

    python usf_lint.py Plugins/MyPlugin/Shaders [more files or folders]

params   two global shader parameters declared on one line (`float3 A, B;`): C++ compiles, the game stops at start
hidden   code behind `//` on the same line: it is part of the comment, no error is given
hash     `frac(p * .1031)` style noise hashes: far from the origin or after hours of play neighbouring cells disagree, patterns break along straight lines; use an integer hash
A line that is right as it is gets `usf_lint: ok` in a comment."""
import pathlib, re, sys

TYPE = r'(?:float|half|int|uint|bool)(?:[1-4](?:x[1-4])?)?'
PARAMS = re.compile(r'^\s*(?:uniform\s+)?' + TYPE + r'\s+\w+\s*(?:\[[^\]]*\])?\s*,\s*\w+[^()={}]*;')
HIDDEN = re.compile(r'(?<!:)//.*?(?:\b' + TYPE + r'\s+\w+\s*=|\breturn\b[^.]*;|[\w\]\)]\s*[*+\-]?=\s*[^=;]+;)')
HASH = re.compile(r'frac\s*\([^;]*\*\s*(?:float[234]\s*\()?\s*0?\.(?:1031|1030|0973|3183099|1099)')


def lint(path):
    found, depth, block = [], 0, False
    for number, line in enumerate(path.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
        if 'usf_lint: ok' in line:
            continue
        code = re.sub(r'/\*.*?\*/', ' ', line)
        if block:
            if '*/' not in code:
                continue
            code, block = code.split('*/', 1)[1], False
        if '/*' in code:
            code, block = code.split('/*', 1)[0], True
        bare = code.split('//', 1)[0]
        if depth == 0 and PARAMS.match(bare):
            found.append((number, 'params', bare.strip()))
        if bare.strip() and HIDDEN.search(code):
            found.append((number, 'hidden', code[code.index('//'):].strip()))
        if HASH.search(bare):
            found.append((number, 'hash', bare.strip()))
        depth = max(0, depth + bare.count('{') - bare.count('}') + bare.count('(') - bare.count(')'))
    return found


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    files = []
    for name in sys.argv[1:]:
        p = pathlib.Path(name)
        files += sorted(q for q in p.rglob('*') if q.suffix in ('.usf', '.ush')) if p.is_dir() else [p]
    if not files:
        sys.exit('no .usf or .ush file found')
    bad = 0
    for path in files:
        for number, kind, text in lint(path):
            bad += 1
            print(f'{path}:{number}: {kind}: {text[:160]}')
    print(f'{len(files)} files, {bad} findings')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
