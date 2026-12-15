"""AI로 만든 효과음에서 쓸 한 토막만 잘라 게임용 mp3로 만듭니다.

생성된 효과음은 몇 초짜리 파일 안에 같은 소리가 여러 번 들어 있거나(칼 휘두르는 소리 4번), 앞에 빈 구간이 있습니다.
그대로 쓰면 타격 순간과 소리가 어긋나고 한 번 누른 선택지에 소리가 여러 번 납니다.

  python3 sfx_cut.py spec.json <원본 폴더> <출력 폴더>

spec.json: {"이름": [최대 길이(초), "first"|"peak"|"whole", 끝 페이드(초)], …}   원본은 <원본 폴더>/<이름>.wav (또는 .mp3)
  first  처음 소리가 시작되는 곳부터 (충돌·타격처럼 첫 소리가 쓸 소리일 때)
  peak   가장 큰 소리가 든 사건의 시작부터 (여러 번 든 것 가운데 가장 또렷한 것)
  whole  소리가 시작되는 곳부터 통째로 (바람·불처럼 이어지는 소리)
출력: <출력 폴더>/<이름>.mp3 (모노 44.1kHz 96k, 음량 −16 LUFS). 원본이 없거나 소리가 거의 없으면 실패(종료 코드 1).
"""
import json, os, subprocess, sys
import numpy as np

if len(sys.argv) != 4: sys.exit(__doc__)
spec = json.load(open(sys.argv[1], encoding='utf-8')); src, out = sys.argv[2], sys.argv[3]; os.makedirs(out, exist_ok=True); bad = []
for n, (mx, mode, fo) in spec.items():
    f = next((os.path.join(src, n + e) for e in ('.wav', '.mp3') if os.path.exists(os.path.join(src, n + e))), None)
    if not f: bad.append(n + ': 원본 없음'); continue
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 's16le', '-ac', '1', '-ar', '22050', '-'], capture_output=True).stdout
    a = np.abs(np.frombuffer(raw, np.int16).astype(np.float32) / 32768); w = 441
    env = np.array([a[i:i + w].max() for i in range(0, len(a), w)]) if len(a) else np.zeros(1); dt = w / 22050; pk = float(env.max())
    if pk < 0.02: bad.append(n + ': 소리가 거의 없음'); continue
    if mode == 'whole': s = max(0, np.argmax(env > pk * 0.08) * dt - 0.02)
    elif mode == 'first': s = max(0, np.argmax(env > pk * 0.2) * dt - 0.015)
    else:
        j = int(np.argmax(env))
        while j > 0 and env[max(0, j - 6):j].max() > pk * 0.12: j -= 1
        s = max(0, j * dt - 0.02)
    mx = min(mx, len(a) / 22050 - s)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % s, '-t', '%.3f' % mx, '-i', f, '-af',
                    'afade=t=in:d=0.008,afade=t=out:st=%.3f:d=%.3f,loudnorm=I=-16:TP=-1.5' % (max(0, mx - fo), fo), '-ac', '1', '-ar', '44100', '-b:a', '96k', os.path.join(out, n + '.mp3')], check=True)
    print('%s: %.2f초부터 %.2f초' % (n, s, mx))
if bad: print('\n'.join(bad)); sys.exit(1)
