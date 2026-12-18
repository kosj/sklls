#!/usr/bin/env python3
"""완성 파일 검사. 하나라도 어긋나면 실패한다.

  python3 check_video.py out.mp4 --project <작품 폴더> [--song song.wav]
프레임 수, 화면·소리 길이, 노래 길이, 끝까지 풀리는지, 소리 크기(-18~-11 LUFS, 피크 -0.5 dBTP 이하), 중간 검은 화면.
"""
import argparse
import json
import re
import subprocess
import sys

a = argparse.ArgumentParser()
a.add_argument("video")
a.add_argument("--project")
a.add_argument("--song")
o = a.parse_args()
bad = []


def probe(f, *extra):
    r = subprocess.run(["ffprobe", "-v", "error", "-of", "json", "-show_streams", "-show_format", *extra, f], capture_output=True, text=True)
    return json.loads(r.stdout or "{}")


v = {s["codec_type"]: s for s in probe(o.video, "-count_packets").get("streams", [])}
if "video" not in v or "audio" not in v:
    sys.exit("실패: 화면이나 소리가 없습니다")
dv, da, n = float(v["video"]["duration"]), float(v["audio"]["duration"]), int(v["video"]["nb_read_packets"])
print(f"{v['video']['width']}x{v['video']['height']} {n}프레임, 화면 {dv:.2f}초, 소리 {da:.2f}초")
if abs(dv - da) > .15:
    bad.append("화면과 소리 길이가 다름")
if o.project:
    from filmkit import film_page
    with film_page(o.project) as (_, info, _e):
        want = round(info["dur"] * info["fps"])
    if n != want:
        bad.append(f"프레임 수가 순서표와 다름: {n} != {want}")
if o.song:
    ds = float(probe(o.song)["format"]["duration"])
    if ds - dv > .25:
        bad.append(f"노래가 {ds - dv:.2f}초 잘림. 순서표의 끝 박을 늘릴 것")
r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", o.video, "-vf", "blackdetect=d=0.3:pix_th=0.06", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
err = r.stderr
if r.returncode or re.search(r"Error|corrupt|Invalid data", err):
    bad.append("푸는 중 오류")
tail = err[err.rfind("Summary:"):]
lufs, peak = float(re.search(r"I:\s+(-?[\d.]+|-inf)", tail)[1]), float(re.search(r"Peak:\s+(-?[\d.]+|-inf)", tail)[1])
print(f"소리 크기 {lufs} LUFS, 피크 {peak} dBTP")
if not -18 <= lufs <= -11:
    bad.append("소리 크기가 범위 밖")
if peak > -.5:
    bad.append("피크가 너무 큼")
for s in re.findall(r"black_start:([\d.]+)", err):
    if .5 < float(s) < dv - 2:
        bad.append(f"{s}초에 검은 화면")
print("OK" if not bad else "실패: " + " / ".join(bad))
sys.exit(bool(bad))
