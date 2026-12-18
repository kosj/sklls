#!/usr/bin/env python3
"""장면마다 파일 하나로 렌더링하고, 이어 붙여 노래를 얹는다.

  python3 render.py <작품 폴더> song.wav out.mp4                # 전부
  python3 render.py <작품 폴더> song.wav out.mp4 --scenes 1 5   # 고친 장면(0부터)만 다시. 전환에 물린 다음 장면도 함께
  python3 render.py <작품 폴더> song.wav out.mp4 --scenes none  # 노래만 바꿈(그림은 그대로)

조각은 <작품 폴더>/build/에 남는다. 끝난 조각만 제 이름을 받으므로 중단된 조각이 섞이지 않는다.
"""
import argparse
import base64
import json
import math
import pathlib
import subprocess
import sys
import time

from filmkit import film_page

a = argparse.ArgumentParser()
a.add_argument("project")
a.add_argument("song")
a.add_argument("out")
a.add_argument("--scenes", nargs="+")
a.add_argument("--workers", type=int, default=2)
a.add_argument("--crf", default="19")
a.add_argument("--only", help=argparse.SUPPRESS)  # 일꾼 프로세스용
o = a.parse_args()
build = pathlib.Path(o.project) / "build"
build.mkdir(exist_ok=True)


def plan(info):
    fps, total = info["fps"], round(info["dur"] * info["fps"])
    st = [max(0, math.ceil(s["start"] * fps - 1e-6)) for s in info["scenes"]] + [total]
    return fps, [(i, st[i], st[i + 1]) for i in range(len(st) - 1)]


if o.only:
    with film_page(o.project) as (pg, info, errors):
        fps, parts = plan(info)
        for i in map(int, o.only.split(",")):
            _, f0, f1 = parts[i]
            tmp, t0 = build / f"tmp_{i:03d}.mp4", time.time()
            ff = subprocess.Popen(
                ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(fps), "-i", "-",
                 "-vf", "scale=in_range=full:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
                 "-crf", o.crf, "-g", str(fps * 2), "-threads", "1", "-video_track_timescale", "15360",
                 "-color_range", "tv", str(tmp)], stdin=subprocess.PIPE)
            for f in range(f0, f1):
                ff.stdin.write(base64.b64decode(pg.evaluate("t=>snap(t,.93)", f / fps).split(",")[1]))
            ff.stdin.close()
            if ff.wait() or errors:
                sys.exit(f"장면 {i} 실패: {errors}")
            tmp.rename(build / f"scene_{i:03d}.mp4")
            print(f"장면 {i}: {f1 - f0}프레임, {time.time() - t0:.0f}초", flush=True)
    sys.exit()

with film_page(o.project) as (_, info, errors):
    fps, parts = plan(info)
key = json.dumps([parts, fps, o.crf])
same = (build / "plan.json").exists() and (build / "plan.json").read_text() == key
if o.scenes == ["none"]:
    todo = set()
elif o.scenes:
    todo = {int(x) for x in o.scenes}
    # circle·band 전환은 앞 장면을 다음 장면 파일 안에 그린다
    todo |= {i + 1 for i in todo if i + 1 < len(parts) and info["scenes"][i + 1]["trans"] in ("circle", "band")}
else:
    todo = {i for i, _, _ in parts}
if len(todo) < len(parts) and not same:
    sys.exit("장면 시각·개수나 화질이 지난 렌더링과 다릅니다. --scenes 없이 전부 다시 렌더링하세요.")
jobs = [[] for _ in range(max(1, o.workers))]
for i in sorted(todo, key=lambda i: parts[i][1] - parts[i][2]):
    min(jobs, key=lambda j: sum(parts[k][2] - parts[k][1] for k in j)).append(i)
if todo:
    (build / "plan.json").unlink(missing_ok=True)
run = [subprocess.Popen([sys.executable, __file__, o.project, o.song, o.out, "--crf", o.crf, "--only", ",".join(map(str, sorted(j)))]) for j in jobs if j]
if any([p.wait() for p in run]):
    sys.exit("렌더링 실패")
(build / "plan.json").write_text(key)
lst = build / "list.txt"
lst.write_text("".join(f"file 'scene_{i:03d}.mp4'\n" for i, _, _ in parts))
# 소리는 영상 길이에 맞춘다: 짧으면 무음으로 채우고 길면 자른다
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", o.song, "-map", "0:v", "-map", "1:a",
                "-c:v", "copy", "-af", "apad", "-t", f"{parts[-1][2] / fps:.4f}", "-c:a", "aac", "-b:a", "224k", "-movflags", "+faststart", o.out], check=True)
print(f"{o.out}: 장면 {len(todo)}/{len(parts)}개 새로 그림, {parts[-1][2]}프레임 {parts[-1][2] / fps:.2f}초")
