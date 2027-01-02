#!/usr/bin/env python3
"""장면마다 적어 둔 소리 기록을 편집 순서에 맞춰 한 파일로 섞는다. 효과음은 장면을 따라 옮기고, 음악은 전체에 하나만 깐다.
사용: mix_events.py cut.json sounds/ out.wav [--music bgm.mp3 --music-gain 0.35] [--allow-opening 이름]
  cut.json   {"fps":60,"shots":[{"scene":"A","dir":"shots"},{"scene":"B","dir":"shots","trim":[0,90]}]}
  sounds/    이름.mp3|wav|ogg. 기록 한 줄은 [초, "이름", 크기, 좌우(-1~1), 빠르기]
없는 소리, 세 장면 이상에서 첫 0.3초에 똑같이 나는 소리(따로 찍은 장면마다 시작 대사가 반복되는 사고), 소리 없는 결과, 찌그러짐(피크 1 초과)은 종료 코드 1.
게임에 자기 믹서(WebAudio)가 있으면 이 파일 대신 그 믹서를 OfflineAudioContext로 돌리는 편이 게임과 똑같이 들린다."""
import argparse, glob, json, os, subprocess, sys, wave
import numpy as np
SR = 48000
def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True)
    if raw.returncode: raise SystemExit(f'읽지 못함: {path}\n{raw.stderr.decode()[:300]}')
    return np.frombuffer(raw.stdout, np.float32).reshape(-1, 2)
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('cut'); p.add_argument('sounds'); p.add_argument('out'); p.add_argument('--music'); p.add_argument('--music-gain', type=float, default=.35); p.add_argument('--allow-silent', action='store_true'); p.add_argument('--allow-opening', nargs='*', default=[]); a = p.parse_args()
    cut = json.load(open(a.cut, encoding='utf8')); fps = cut.get('fps', 60); base = os.path.dirname(os.path.abspath(a.cut)); at = 0.0; plan = []; missing = set(); cache = {}; first = {}
    for s in cut['shots']:
        d = os.path.join(base, s['dir']); e = json.load(open(f"{d}/events_{s['scene']}.json", encoding='utf8')); n = len(glob.glob(f"{d}/{s['scene']}[0-9][0-9][0-9][0-9].jpg")); lo, hi = s.get('trim', [0, n]); start = e['from'] + lo / fps; length = (hi - lo) / fps
        for name in {ev[1] for ev in e['events'] if 0 <= ev[0] - start < .3}: first.setdefault(name, []).append(s['scene'])
        for ev in e['events']:
            t = ev[0] - start
            if -.05 <= t < length: plan.append((max(0, t) + at, *(list(ev[1:]) + [1, 0, 1][len(ev) - 2:])))
        at += length
    mix = np.zeros((int(at * SR) + SR * 2, 2), np.float64)
    for t, name, gain, pan, rate in plan:
        if name not in cache:
            f = next((f for x in ('wav', 'mp3', 'ogg') if os.path.exists(f := f'{a.sounds}/{name}.{x}')), None); cache[name] = load(f) if f else None
        x = cache[name]
        if x is None: missing.add(name); continue
        if rate != 1: k = np.arange(0, len(x) - 1, rate); x = np.stack([np.interp(k, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
        i = int(t * SR); x = x[:max(0, len(mix) - i)]; mix[i:i + len(x)] += x * gain * np.array([min(1, 1 - pan), min(1, 1 + pan)])
    if a.music:
        m = load(a.music); m = np.tile(m, (len(mix) // len(m) + 1, 1))[:len(mix)]; mix += m * a.music_gain
    mix = mix[:int(at * SR)]; peak = float(np.abs(mix).max()) if len(mix) else 0
    if peak > .89: mix = np.tanh(mix / peak * 1.1) / np.tanh(1.1) * .89
    with wave.open(a.out, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
    bad = [f'없는 소리: {sorted(missing)}'] * bool(missing) + ['결과가 무음'] * (peak < 1e-3 and not a.allow_silent) + [f'장면이 시작될 때마다 나는 소리: {n} ({len(v)}개 장면 {"".join(v)[:12]}). 시작 대사가 장면 수만큼 반복된 것일 수 있음. 맞는 소리면 --allow-opening {n}' for n, v in first.items() if len(v) >= 3 and n not in a.allow_opening]; print(json.dumps(dict(ok=not bad, seconds=round(at, 3), sounds=len(plan), peak_before_limit=round(peak, 2), problems=bad), ensure_ascii=False)); sys.exit(bool(bad))
main()
