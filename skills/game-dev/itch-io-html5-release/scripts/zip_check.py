"""공개할 게임 폴더를 점검하고, 업로드한(할) zip이 그 폴더와 같은지 비교합니다. zip은 build_itch_zip.py로 만듭니다.

  python3 zip_check.py folder 게임폴더 [--exclude tools --exclude README.md] [--allow 패턴] [--no-fail]
  python3 zip_check.py diff   게임폴더 game-itch.zip [--exclude ...]

folder
  - 파일 수와 전체 크기를 보여 줍니다.
  - index.html 이 참조하는 상대 경로 파일 중 폴더에 없는 것을 경고합니다.
    (그림은 같은 이름의 다른 형식이 있으면 있는 것으로 봅니다. 엔진이 경로를 바꿔 쓰는 코드에서 나온 경고는 무시해도 됩니다)
  - 내부 자료처럼 보이는 파일(기획서, 프롬프트, 메모, .env 등, 그림·소리 제외)이 들어가면 경고합니다.
    index.html 안에 들어간 내부 자료(제작 노트 화면, 생성 프롬프트 문자열)는 이 검사로 못 찾으니 따로 봅니다.
  - itch.io 한도 초과, 없는 파일, 내부 자료 중 하나라도 있으면 종료 코드 1. 모두 없으면 'ok'.
    확인해 보니 괜찮은 파일은 --allow 로 하나씩 받아들입니다 (예: --allow 'js/notes.js' --allow 'images/tmp_*').
    --no-fail 은 알려 주기만 하고 종료 코드 0으로 끝납니다.
diff
  - zip에만 있는 파일(지웠는데 zip에 남은 것), 폴더에만 있는 파일(새로 생겼는데 zip에 없는 것),
    내용이 다른 파일을 보여 줍니다. 모두 비어 있으면 'same'. 다르면 종료 코드 1.
"""
import argparse
import fnmatch
import hashlib
import os
import re
import sys
import zipfile

LIMIT_FILES, LIMIT_TOTAL, LIMIT_ONE = 1000, 500 * 1024 ** 2, 200 * 1024 ** 2
DEFAULT_EXCLUDE = ['.git', 'tools', 'node_modules', '__pycache__', '.DS_Store', '*.map', 'README.md', '.gitignore', '.github']
SUSPECT = re.compile(r'(^\.env|(^|[_\-. ])(secrets?|credentials?|prompts?|plan|draft|todo|notes?)([_\-. ]|$)|기획|프롬프트|메모)', re.I)
MEDIA = ('.jpg', '.jpeg', '.png', '.webp', '.avif', '.gif', '.mp3', '.ogg', '.m4a', '.wav', '.mp4', '.webm', '.woff', '.woff2', '.ttf')

ap = argparse.ArgumentParser()
ap.add_argument('cmd', choices=['folder', 'diff'])
ap.add_argument('folder')
ap.add_argument('zip', nargs='?')
ap.add_argument('--exclude', action='append', default=[], help='더 뺄 파일·폴더 이름이나 패턴')
ap.add_argument('--allow', action='append', default=[], help='folder: 확인을 마친 파일의 경로 패턴 (경고에서 뺌)')
ap.add_argument('--no-fail', action='store_true', help='folder: 경고가 있어도 종료 코드 0')
a = ap.parse_args()
excl = DEFAULT_EXCLUDE + a.exclude


def skipped(rel):
    parts = rel.split('/')
    return any(fnmatch.fnmatch(p, e) for p in parts for e in excl) or any(fnmatch.fnmatch(rel, e) for e in excl)


def files(root):
    out = {}
    for d, dirs, fs in os.walk(root):
        dirs[:] = [x for x in dirs if not skipped(os.path.relpath(os.path.join(d, x), root).replace(os.sep, '/'))]
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), root).replace(os.sep, '/')
            if not skipped(rel):
                out[rel] = os.path.join(d, f)
    return out


def md5(b):
    return hashlib.md5(b).hexdigest()


F = files(a.folder)
if 'index.html' not in F:
    sys.exit('index.html 이 폴더 맨 위에 없습니다: ' + a.folder)

if a.cmd == 'diff' and not a.zip:
    ap.error('diff 에는 zip 경로가 필요합니다')

if a.cmd == 'folder':
    sizes = {r: os.path.getsize(p) for r, p in F.items()}
    total = sum(sizes.values())
    big = [r for r, s in sizes.items() if s > LIMIT_ONE]
    print('파일 %d개, 전체 %.1fMB, 가장 큰 파일 %s (%.1fMB)' % (len(F), total / 1024 ** 2, max(sizes, key=sizes.get), max(sizes.values()) / 1024 ** 2))
    over = len(F) > LIMIT_FILES or total > LIMIT_TOTAL or bool(big)
    if over:
        print('itch.io 한도를 넘습니다 (파일 %d/%d, 전체 %.0f/%.0fMB, 200MB 넘는 파일 %s)' % (len(F), LIMIT_FILES, total / 1024 ** 2, LIMIT_TOTAL / 1024 ** 2, big))
    html = open(F['index.html'], encoding='utf-8', errors='ignore').read()
    refs = set(re.findall(r'''["'(]((?:images|audio|i18n|fonts|js|css|assets)/[^"'()\s?#]+)''', html))
    refs = {r for r in refs if '+' not in r and '${' not in r and os.path.splitext(r)[1]}
    stems = {os.path.splitext(r)[0] for r in F}
    # 그림은 같은 이름의 다른 형식(JPG 대신 AVIF·WebP)이 있으면 있는 것으로 봅니다
    allowed = lambda r: any(fnmatch.fnmatch(r, pat) for pat in a.allow)
    missing = sorted(r for r in refs if r not in F and not allowed(r) and not (r.lower().endswith(MEDIA) and os.path.splitext(r)[0] in stems))
    if missing:
        print('경고: index.html 이 가리키는데 폴더에 없는 파일 %d개: %s' % (len(missing), missing[:10]))
    sus = sorted(r for r in F if not r.lower().endswith(MEDIA) and SUSPECT.search(os.path.basename(r)) and not allowed(r))
    if sus:
        print('경고: 공개 zip에 들어가도 되는지 확인할 파일:', sus[:10])
    bad = over or bool(missing) or bool(sus)
    print('ok' if not bad else '확인할 것이 있습니다 (괜찮은 파일은 --allow 패턴으로 받아들입니다)')
    sys.exit(1 if bad and not a.no_fail else 0)
else:
    z = zipfile.ZipFile(a.zip)
    Z = {n: n for n in z.namelist() if not n.endswith('/')}
    only_zip = sorted(set(Z) - set(F))
    only_dir = sorted(set(F) - set(Z))
    changed = sorted(r for r in set(F) & set(Z) if md5(z.read(r)) != md5(open(F[r], 'rb').read()))
    top = 'index.html' in Z
    print('zip에만 있음 (지울 것):', only_zip[:20], '…' if len(only_zip) > 20 else '')
    print('폴더에만 있음 (넣을 것):', only_dir[:20], '…' if len(only_dir) > 20 else '')
    print('내용이 다름 (바꿀 것):', changed[:20], '…' if len(changed) > 20 else '')
    if not top:
        print('zip 맨 위에 index.html 이 없습니다')
    same = not (only_zip or only_dir or changed) and top
    print('same' if same else 'different: %d / %d / %d' % (len(only_zip), len(only_dir), len(changed)))
    sys.exit(0 if same else 1)
