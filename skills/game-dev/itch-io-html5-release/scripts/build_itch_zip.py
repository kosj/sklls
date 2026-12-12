#!/usr/bin/env python3
"""itch.io HTML5 업로드용 zip을 만들고 itch.io 제한을 미리 검사한다.

사용법:
  python3 build_itch_zip.py --root <웹 루트> --out dist/mygame-itch.zip \\
      --include index.html js assets THIRD_PARTY_NOTICES.md

- --include에 적은 파일·폴더만 담는다(개발용 tools/, README, 원본 그림 등은 빼고). 숨김 파일은 뺀다.
- 검사(itch.io 문서의 HTML5 ZIP 제한): 압축 푼 파일 1,000개 이하, 파일 하나 200MB 이하, 전체 500MB 이하,
  경로 240자 이하, 루트에 index.html. 하나라도 걸리면 zip을 만들지 않고 끝낸다(종료 코드 1).
- 이미 압축된 형식(mp3·ogg·jpg·png·webp·woff·woff2·wasm 제외)은 다시 압축하지 않고 그대로 담는다.
"""
import argparse
import os
import sys
import zipfile

SKIP_NAMES = {'.DS_Store', 'Thumbs.db', 'desktop.ini'}
LIMITS = {'files': 1000, 'file_mb': 200, 'total_mb': 500, 'path': 240}
STORED = ('.mp3', '.ogg', '.m4a', '.jpg', '.jpeg', '.png', '.webp', '.avif', '.woff', '.woff2', '.gif', '.mp4', '.webm')


def collect(root, include):
    files = []
    for entry in include:
        full = os.path.join(root, entry)
        if os.path.isfile(full):
            files.append(entry.replace(os.sep, '/'))
            continue
        if not os.path.isdir(full):
            print('없음(건너뜀):', entry)
            continue
        for dirpath, dirnames, filenames in os.walk(full):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith('.'))
            for name in sorted(filenames):
                if name in SKIP_NAMES or name.startswith('.'):
                    continue
                files.append(os.path.relpath(os.path.join(dirpath, name), root).replace(os.sep, '/'))
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--root', default='.')
    ap.add_argument('--out', default='dist/game-itch.zip')
    ap.add_argument('--include', nargs='+', default=['index.html', 'js', 'assets'])
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    out = os.path.join(root, a.out) if not os.path.isabs(a.out) else a.out

    files = collect(root, a.include)
    problems = []
    if 'index.html' not in files:
        problems.append('루트에 index.html이 없습니다.')
    if len(files) > LIMITS['files']:
        problems.append('파일이 %d개입니다(최대 %d개).' % (len(files), LIMITS['files']))
    total = 0
    for rel in files:
        size = os.path.getsize(os.path.join(root, rel))
        total += size
        if size > LIMITS['file_mb'] * 1048576:
            problems.append('%s 가 %.1fMB입니다(파일 하나 최대 %dMB).' % (rel, size / 1048576, LIMITS['file_mb']))
        if len(rel) > LIMITS['path']:
            problems.append('%s 경로가 %d자입니다(최대 %d자).' % (rel, len(rel), LIMITS['path']))
    if total > LIMITS['total_mb'] * 1048576:
        problems.append('전체 %.1fMB입니다(최대 %dMB).' % (total / 1048576, LIMITS['total_mb']))
    if problems:
        print('itch.io 제한에 걸립니다:')
        for p in problems:
            print('  -', p)
        sys.exit(1)

    os.makedirs(os.path.dirname(out), exist_ok=True)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel in files:
            method = zipfile.ZIP_STORED if rel.lower().endswith(STORED) else zipfile.ZIP_DEFLATED
            z.write(os.path.join(root, rel), rel, compress_type=method)
    print('만든 파일: %s' % out)
    print('파일 %d개 · 압축 해제 %.1fMB · zip %.1fMB' % (len(files), total / 1048576, os.path.getsize(out) / 1048576))
    print('itch.io 제한 검사 통과')


if __name__ == '__main__':
    main()
