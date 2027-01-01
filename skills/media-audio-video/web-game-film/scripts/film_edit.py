#!/usr/bin/env python3
"""찍은 그림을 순서대로 이어 붙이고 소리를 얹어 올릴 수 있는 mp4로 만든다.
사용: film_edit.py cut.json out.mp4 [--audio mix.wav] [--crf 18] [--maxrate 45] [--scale 1920x1080] [--title title.png --title-from 40]
빠진 번호, 크기가 다른 그림, 프레임 수가 안 맞는 결과는 종료 코드 1. cut.json 형식은 mix_events.py와 같다."""
import argparse, glob, json, os, re, subprocess, sys, tempfile
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('cut'); p.add_argument('out'); p.add_argument('--audio'); p.add_argument('--crf', type=int, default=18); p.add_argument('--maxrate', type=int, default=45, help='Mbps'); p.add_argument('--scale'); p.add_argument('--title', help='투명 PNG (영상과 같은 크기)'); p.add_argument('--title-from', type=float, default=0); a = p.parse_args()
    cut = json.load(open(a.cut, encoding='utf8')); fps = cut.get('fps', 60); base = os.path.dirname(os.path.abspath(a.cut)); files = []; bad = []
    for s in cut['shots']:
        f = sorted(glob.glob(f"{os.path.join(base, s['dir'])}/{s['scene']}[0-9][0-9][0-9][0-9].jpg")); num = [int(re.search(r'(\d{4})\.jpg$', x)[1]) for x in f]
        if not f: bad.append(f"{s['scene']}: 그림 없음"); continue
        if num != list(range(len(f))): bad.append(f"{s['scene']}: 번호가 끊김 (찍다 멈춘 장면)")
        want = json.load(open(f"{os.path.join(base, s['dir'])}/events_{s['scene']}.json", encoding='utf8'))['frames'] if os.path.exists(f"{os.path.join(base, s['dir'])}/events_{s['scene']}.json") else None
        if want is None: bad.append(f"{s['scene']}: events 기록이 없음 (끝까지 찍히지 않음)")
        elif want != len(f): bad.append(f"{s['scene']}: {len(f)}장, 기록은 {want}장")
        lo, hi = s.get('trim', [0, len(f)]); files += f[lo:hi]
    if bad: print(json.dumps(dict(ok=False, problems=bad), ensure_ascii=False)); sys.exit(1)
    sizes = {subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', f], capture_output=True, text=True).stdout.strip() for f in files[::max(1, len(files) // 40)]}
    if len(sizes) > 1: print(json.dumps(dict(ok=False, problems=[f'그림 크기가 섞임: {sorted(sizes)}']), ensure_ascii=False)); sys.exit(1)
    T = len(files) / fps; lst = tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False); [lst.write(f"file '{os.path.abspath(f)}'\nduration {1 / fps:.8f}\n") for f in files]; lst.close()
    cmd = ['ffmpeg', '-v', 'error', '-y', '-r', str(fps), '-f', 'concat', '-safe', '0', '-i', lst.name] + (['-i', a.audio] if a.audio else []); scale = f"scale={a.scale.replace('x', ':')}:flags=lanczos," if a.scale else ''
    # 그림(JPEG)은 full range, 영상은 limited range다. 바꾸지 않으면 올린 뒤 검은색이 뜨거나 묻힌다
    v = f'fps={fps},fade=t=in:d=0.25,fade=t=out:st={max(0, T - .45):.3f}:d=0.45'; tail = f'{scale}scale=out_color_matrix=bt709:out_range=tv,format=yuv420p'
    if a.title: cmd += ['-loop', '1', '-i', a.title]; n = 2 if a.audio else 1; cmd += ['-filter_complex', f'[0:v]fps={fps}[v];[{n}:v]format=rgba,fade=t=in:st={a.title_from}:d=0.8:alpha=1[t];[v][t]overlay=shortest=1:enable=\'gte(t,{a.title_from})\',fade=t=in:d=0.25,fade=t=out:st={max(0, T - .45):.3f}:d=0.45,{tail}[o]', '-map', '[o]'] + (['-map', '1:a'] if a.audio else [])
    else: cmd += ['-vf', f'{v},{tail}']
    if a.audio: cmd += ['-af', f'afade=t=in:d=0.12,afade=t=out:st={max(0, T - .6):.3f}:d=0.6,loudnorm=I=-15:TP=-1.2:LRA=11', '-c:a', 'aac', '-b:a', '320k', '-ar', '48000']
    cmd += ['-t', f'{T:.3f}', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(a.crf), '-maxrate', f'{a.maxrate}M', '-bufsize', f'{a.maxrate * 4 // 3}M', '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', a.out]
    r = subprocess.run(cmd, capture_output=True, text=True); os.unlink(lst.name)
    if r.returncode: print(r.stderr[-800:]); sys.exit(1)
    q = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-show_entries', 'stream=codec_name,width,height,nb_read_packets', '-of', 'json', a.out], capture_output=True, text=True).stdout)['streams'][0]; got = int(q['nb_read_packets'])
    if abs(got - len(files)) > 2: bad.append(f'영상 {got}장, 그림 {len(files)}장')
    print(json.dumps(dict(ok=not bad, seconds=round(T, 2), frames=got, size=f"{q['width']}x{q['height']}", mb=round(os.path.getsize(a.out) / 1e6, 1), problems=bad), ensure_ascii=False)); sys.exit(bool(bad))
main()
