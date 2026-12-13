#!/usr/bin/env python3
"""itch.io 업로드 묶음(kit)을 올리기 전에 검사한다. 하나라도 어기면 종료 코드 1.

폴더 구조(번호 = 올리는 순서):
  01_game/<이름>.zip            게임 zip (맨 위 index.html)
  02_cover/cover_630x500.png    정지 표지(필수), cover_630x500_animated.gif(선택)
  03_screenshots/*.png|jpg      스크린샷(실제 게임 화면)
  04_page_art/banner_960x320.*  배너(선택), embed_bg_1280x720.*(선택)
  05_description_gifs/*.gif     설명 본문 움짤(선택)
  07_text/page_text.txt         페이지 문구(선택)

사용:
  python3 kit_check.py <kit폴더> [--shot-size 1280x720] [--min-shots 3] [--max-shots 8] [--gif-mb 3] [--allow-stale]

검사:
  - zip: 맨 위 index.html, 파일 1,000개·파일 하나 200MB·전체 500MB·경로 240자 이하
  - 표지 630x500(315:250 비율, 315x250 이상이면 통과), 움직이는 표지는 3MB 이하이고 첫 장면이 정지 표지와 거의 같음
  - 스크린샷 개수·크기(기본 1280x720), 배너 960x320, Embed BG 1280x720, 움짤 3MB 이하
  - 오래된 스크린샷: 스크린샷 파일이 zip 안 가장 최근 파일보다 오래되면 실패. 연출을 고치거나 캐릭터를 다시 만든 뒤
    옛 스크린샷을 그대로 올리는 실수를 막는다('빛 없는 자'에서 두 번: 새 연출 추가 뒤, 캐릭터 테두리 수정 뒤).
    정말 그대로 써도 되면 --allow-stale.
"""
import argparse, glob, json, os, sys, zipfile, datetime
from PIL import Image
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('kit'); ap.add_argument('--shot-size', default='1280x720')
ap.add_argument('--min-shots', type=int, default=3); ap.add_argument('--max-shots', type=int, default=8)
ap.add_argument('--gif-mb', type=float, default=3.0); ap.add_argument('--allow-stale', action='store_true')
a = ap.parse_args()
K = a.kit; errs = []; info = {}
J = lambda *p: os.path.join(K, *p)
MB = lambda p: os.path.getsize(p) / 1e6

zips = glob.glob(J('01_game', '*.zip'))
newest = None
if len(zips) != 1: errs.append(f'01_game 에 zip이 {len(zips)}개 (1개여야 함)')
else:
    z = zipfile.ZipFile(zips[0]); names = [i for i in z.infolist() if not i.is_dir()]
    if 'index.html' not in [i.filename for i in names]: errs.append('zip 맨 위에 index.html 없음')
    if len(names) > 1000: errs.append(f'zip 파일 수 {len(names)} > 1000')
    tot = sum(i.file_size for i in names)
    if tot > 500e6: errs.append(f'zip 풀린 크기 {tot / 1e6:.0f}MB > 500MB')
    big = [i.filename for i in names if i.file_size > 200e6]
    if big: errs.append(f'200MB 넘는 파일 {big[:3]}')
    long_ = [i.filename for i in names if len(i.filename) > 240]
    if long_: errs.append(f'240자 넘는 경로 {long_[:2]}')
    newest = max(datetime.datetime(*i.date_time).timestamp() for i in names)
    info['zip'] = {'files': len(names), 'mb_unpacked': round(tot / 1e6, 1), 'newest_file': datetime.datetime.fromtimestamp(newest).isoformat(timespec='minutes')}

cov = J('02_cover', 'cover_630x500.png')
if not os.path.exists(cov): errs.append('02_cover/cover_630x500.png 없음')
else:
    w, h = Image.open(cov).size
    if abs(w / h - 315 / 250) > 0.01 or w < 315: errs.append(f'표지 {w}x{h}: 315:250 비율, 315x250 이상이어야 함(권장 630x500)')
    gif = J('02_cover', 'cover_630x500_animated.gif')
    if os.path.exists(gif):
        g = Image.open(gif)
        if MB(gif) > 3.0: errs.append(f'움직이는 표지 {MB(gif):.2f}MB > 3MB')
        if g.size != (w, h): errs.append(f'움직이는 표지 크기 {g.size} ≠ 정지 표지 {(w, h)}')
        else:
            g.seek(0); d = np.abs(np.asarray(g.convert('RGB'), np.int16) - np.asarray(Image.open(cov).convert('RGB'), np.int16)).mean()
            info['cover_gif'] = {'mb': round(MB(gif), 2), 'frames': getattr(g, 'n_frames', 1), 'first_vs_static': round(float(d), 1)}
            if d > 12: errs.append(f'움직이는 표지의 첫 장면이 정지 표지와 다름(평균 차 {d:.1f}). 목록에서는 첫 장면만 보인다')

SW, SH = (int(v) for v in a.shot_size.split('x'))
shots = sorted(glob.glob(J('03_screenshots', '*.png')) + glob.glob(J('03_screenshots', '*.jpg')))
if not (a.min_shots <= len(shots) <= a.max_shots): errs.append(f'스크린샷 {len(shots)}장 ({a.min_shots}~{a.max_shots}장)')
for s in shots:
    if Image.open(s).size != (SW, SH): errs.append(f'{os.path.basename(s)} 크기 {Image.open(s).size} ≠ {SW}x{SH}')
    if newest and os.path.getmtime(s) < newest - 60 and not a.allow_stale:
        errs.append(f'{os.path.basename(s)}가 게임 zip의 최신 파일보다 오래됨: 지금 빌드로 다시 찍기(그대로 쓰려면 --allow-stale)')
for pat, size in (('banner_960x320.*', (960, 320)), ('embed_bg_1280x720.*', (1280, 720))):
    for p in glob.glob(J('04_page_art', pat)):
        if Image.open(p).size != size: errs.append(f'{os.path.basename(p)} 크기 {Image.open(p).size} ≠ {size}')
for p in sorted(glob.glob(J('05_description_gifs', '*.gif'))):
    if MB(p) > a.gif_mb: errs.append(f'{os.path.basename(p)} {MB(p):.2f}MB > {a.gif_mb}MB')
info['shots'] = len(shots)
ok = not errs
print(json.dumps({'ok': ok, 'errors': errs, 'info': info}, ensure_ascii=False, indent=1))
sys.exit(0 if ok else 1)
