#!/usr/bin/env python3
"""한글 웹 글꼴을 화면에 실제로 쓰는 글자만 남겨 줄인다(예: Jua 719KB → 187KB, Black Han Sans 308KB → 72KB).

사용법:
  python3 subset_fonts.py --root <웹 루트> --src assets/fonts/full --out assets/fonts \\
      --fonts jua.woff black-han-sans.woff [--text 'index.html' 'js/*.js']

- --src 폴더의 원본 글꼴(woff/ttf/otf)은 그대로 두고, 줄인 결과를 --out 폴더에 같은 이름의 woff로 쓴다.
- 남기는 글자: 기본 라틴·라틴-1·문장부호·화살표·도형·전각 기호 + --text 파일들(glob)에 나오는 한글.
- 줄인 글꼴에 없는 글자(사용자가 고른 곡 이름 등)를 위해 CSS에서 원본을 unicode-range로 한 번 더 선언해 두면
  그런 글자가 나올 때만 원본을 받는다:
    @font-face{font-family:"Jua Full";src:url(assets/fonts/full/jua.woff);unicode-range:U+1100-11FF,U+3130-318F,U+AC00-D7A3}
    --ui:"Jua","Jua Full",sans-serif;
- 화면 문구에 새 한글을 넣으면 다시 돌린다.
- 라이선스: OFL 글꼴은 줄이는 것도 수정에 해당한다. 예약 글꼴 이름(Reserved Font Name)이 있는 글꼴은 줄인 뒤 같은 이름을 쓰면 안 되므로
  원본 그대로 쓰거나 이름을 바꾼다. name 표(저작권·라이선스 정보)는 모두 남긴다.
필요: pip install fonttools  (woff2로 만들려면 brotli도 필요하고 --flavor woff2)
"""
import argparse
import glob
import os

from fontTools import subset
from fontTools.ttLib import TTFont

RANGES = [(0x20, 0x7E), (0xA0, 0xFF), (0x2000, 0x206F), (0x2190, 0x21FF), (0x2500, 0x25FF), (0x3000, 0x303F), (0xFF01, 0xFF5E)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--root', default='.')
    ap.add_argument('--src', default='assets/fonts/full')
    ap.add_argument('--out', default='assets/fonts')
    ap.add_argument('--fonts', nargs='+', required=True)
    ap.add_argument('--text', nargs='+', default=['index.html', 'js/*.js'])
    ap.add_argument('--flavor', default='woff', choices=['woff', 'woff2'])
    a = ap.parse_args()

    text = ''
    for pat in a.text:
        for f in sorted(glob.glob(os.path.join(a.root, pat))):
            text += open(f, encoding='utf-8', errors='ignore').read()
    hangul = {ord(c) for c in text if '가' <= c <= '힣' or 'ㄱ' <= c <= 'ㆎ'}
    unicodes = set(hangul)
    for lo, hi in RANGES:
        unicodes.update(range(lo, hi + 1))

    for name in a.fonts:
        src = os.path.join(a.root, a.src, name)
        dst = os.path.join(a.root, a.out, os.path.splitext(name)[0] + '.' + a.flavor)
        opts = subset.Options()
        opts.name_IDs = ['*']; opts.name_languages = ['*']; opts.name_legacy = True
        opts.layout_features = ['*']; opts.notdef_outline = True; opts.flavor = a.flavor
        font = TTFont(src)
        sub = subset.Subsetter(opts); sub.populate(unicodes=unicodes); sub.subset(font)
        font.flavor = a.flavor
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        font.save(dst)
        print(f'{name}: {os.path.getsize(src) // 1024} KB -> {os.path.getsize(dst) // 1024} KB (한글 {len(hangul)}자)')


if __name__ == '__main__':
    main()
