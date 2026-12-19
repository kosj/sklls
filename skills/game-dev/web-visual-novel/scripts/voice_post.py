#!/usr/bin/env python3
"""생성한 대사 음성을 게임에 넣을 모양으로 다듬는다: 앞뒤 무음 자르기 → 소리 크기 맞추기(-18 LUFS) → 모노 80kbps mp3.

  python3 voice_post.py 받은폴더 audio --rename 'v_{name}'   # 받은폴더/*.mp3 → audio/v_<이름>.mp3
  python3 voice_post.py raw out --lufs -18 --kbps 80

무음 자르기와 loudnorm을 한 필터 사슬에 넣으면 어떤 파일에서는 ffmpeg가 끝나지 않는다(무명검 62개 중 1개가 5분 넘게 멈춤).
그래서 두 번에 나눠 돌리고(-nostdin), 파일마다 시간 제한을 둔다. 끝나면 파일마다 길이와 소리 크기를 표로 낸다.
"""
import argparse, glob, os, re, subprocess, sys, tempfile

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('dst')
ap.add_argument('--lufs', type=float, default=-18); ap.add_argument('--kbps', type=int, default=80)
ap.add_argument('--rename', default='{name}', help="나갈 이름 틀. {name} = 원래 파일 이름(확장자 빼고)")
ap.add_argument('--timeout', type=int, default=60)
a = ap.parse_args()
os.makedirs(a.dst, exist_ok=True)
FF = ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y']
TRIM = 'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.15,areverse'

def dur(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True)
    try: return float(r.stdout.strip())
    except ValueError: return 0.0

def lufs(p):
    r = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True, timeout=a.timeout)
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)
    return float(m[-1]) if m else None

fails = []; rows = []
for f in sorted(glob.glob(os.path.join(a.src, '*.mp3')) + sorted(glob.glob(os.path.join(a.src, '*.wav')))):
    name = os.path.splitext(os.path.basename(f))[0]
    out = os.path.join(a.dst, a.rename.format(name=name) + '.mp3')
    with tempfile.TemporaryDirectory() as td:
        mid = os.path.join(td, 'trim.wav')
        try:
            subprocess.run(FF + ['-i', f, '-af', TRIM, mid], check=True, timeout=a.timeout)
            subprocess.run(FF + ['-i', mid, '-af', 'loudnorm=I=%g:TP=-1.5:LRA=11' % a.lufs, '-ac', '1', '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '%dk' % a.kbps, out], check=True, timeout=a.timeout)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            fails.append((f, type(e).__name__)); continue
    d0, d1 = dur(f), dur(out)
    rows.append((os.path.basename(out), round(d0, 2), round(d1, 2), lufs(out)))
    if d1 < 0.3 or d0 - d1 > 2.0: fails.append((f, '자른 뒤 길이가 이상함 %.2f → %.2f' % (d0, d1)))
for r in rows: print('%-22s %6.2fs → %6.2fs  %s LUFS' % r)
print('파일 %d개, 문제 %d개' % (len(rows), len(fails)))
for x in fails: print('  문제:', *x)
sys.exit(1 if fails else 0)
