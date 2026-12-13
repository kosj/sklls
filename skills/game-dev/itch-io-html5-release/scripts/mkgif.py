#!/usr/bin/env python3
"""시간이 적힌 화면 캡처들로 설명 본문용 움짤(GIF)을 만든다. 용량이 넘으면 실패한다.

사용:
  python3 mkgif.py <캡처폴더> out.gif [--width 560] [--fps 10] [--uniform 0.15] [--every 2]
                   [--until 4.0] [--crop w,h,x,y] [--colors 128] [--dither sierra2_4a|bayer] [--max-mb 3]

<캡처폴더>: 0000.jpg, 0001.jpg … 와 times.json(각 장을 찍은 시각, 초). clip_frames.py가 이렇게 만든다.
- 기본은 찍힌 시각 그대로 재생. 캡처가 느려(소프트웨어 그래픽 등) 1~2장/초밖에 안 나오면
  --every 2 --uniform 0.15 로 일정 간격 재생(빨리 감기)한다. 빨리 감은 움짤은 설명에 '빨리 감기'라고 적는다.
- --until 초: 그 시각 이후 장면은 버린다(끝난 뒤 정지 화면이 길면 용량만 늘어난다).
- --crop 은 ffmpeg crop 순서(w,h,x,y). 위아래 검은 띠(영화 띠)를 잘라 낼 때 쓴다.
- 팔레트는 장면 전체에서 한 번 만든다(stats_mode=diff). 용량이 넘으면 --width 를 줄이거나 --colors 96, --dither bayer.
- --max-mb(기본 3)를 넘으면 종료 코드 1. itch.io 설명 본문에 여러 장 넣어도 페이지가 무겁지 않게 하는 기준이다
  ('빛 없는 자' 움짤 3개: 560px, 10fps, 2.4~3.0MB).
요구: ffmpeg
"""
import argparse, json, os, shutil, subprocess, sys, tempfile

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('out')
ap.add_argument('--width', type=int, default=560); ap.add_argument('--fps', type=float, default=10)
ap.add_argument('--uniform', type=float); ap.add_argument('--every', type=int, default=1)
ap.add_argument('--until', type=float); ap.add_argument('--crop')
ap.add_argument('--colors', type=int, default=128); ap.add_argument('--dither', default='sierra2_4a')
ap.add_argument('--max-mb', type=float, default=3.0)
a = ap.parse_args()
d = os.path.abspath(a.src)
t = json.load(open(os.path.join(d, 'times.json')))
fs = sorted(f for f in os.listdir(d) if f.endswith('.jpg') or f.endswith('.png'))
idx = [i for i in range(min(len(fs), len(t))) if (a.until is None or t[i] <= a.until)][::a.every]
if len(idx) < 2: sys.exit('장면이 두 장 미만입니다')
lst = tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False)
for k, i in enumerate(idx):
    if a.uniform: dur = a.uniform
    else: dur = (t[idx[k + 1]] - t[i]) if k + 1 < len(idx) else 1.2
    if k == len(idx) - 1: dur = max(dur, 1.0)
    lst.write(f"file '{os.path.join(d, fs[i])}'\nduration {dur:.3f}\n")
lst.write(f"file '{os.path.join(d, fs[idx[-1]])}'\n"); lst.close()
dith = 'bayer:bayer_scale=3' if a.dither == 'bayer' else a.dither
vf = (f"crop={a.crop.replace(',', ':')}," if a.crop else '') + \
     f"fps={a.fps},scale={a.width}:-1:flags=lanczos,split[x][y];[x]palettegen=max_colors={a.colors}:stats_mode=diff[p];[y][p]paletteuse=dither={dith}:diff_mode=rectangle"
if not shutil.which('ffmpeg'): sys.exit('ffmpeg가 필요합니다')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst.name, '-vf', vf, '-loop', '0', a.out], check=True)
mb = os.path.getsize(a.out) / 1e6
ok = mb <= a.max_mb
print(json.dumps({'ok': ok, 'out': a.out, 'frames_in': len(idx), 'mb': round(mb, 2), 'max_mb': a.max_mb}, ensure_ascii=False))
sys.exit(0 if ok else 1)
