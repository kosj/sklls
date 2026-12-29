#!/usr/bin/env python3
"""Inspect decoded video cadence without rewriting or synthesizing media.

Usage: inspect_capture_timing.py video --ffmpeg PATH [--output report.json]
       [--gap-threshold-ms N]

Requires an existing ffmpeg supporting showinfo and -fps_mode passthrough.
ffprobe is not required. Container/decoder nominal rates are metadata, not an
observed rendering FPS or an art-quality verdict. Deliberate variable-rate
video can also contain timestamp gaps; this tool does not infer their cause.
"""
import argparse
import json
import math
import re
import statistics
import struct
import subprocess
import sys
from fractions import Fraction
from pathlib import Path


def avi_main_header(path):
    """Read only a conventional RIFF AVI hdrl/avih, within a 1 MiB prefix.

    No OpenDML/AVIX frame-total reconstruction or codec/container expansion.
    """
    result = {"riff_avi": False, "logical_frame_count": None,
              "microseconds_per_frame": None, "nominal_rate_from_microseconds_hz": None,
              "width": None, "height": None}
    with path.open("rb") as stream:
        prefix = stream.read(12)
        if prefix[:4] != b"RIFF" or prefix[8:12] != b"AVI ":
            result["status"] = "not_conventional_riff_avi; no logical count parsed"
            return result
        result["riff_avi"] = True
        limit = min(path.stat().st_size, 1024 * 1024)
        offset = 12
        while offset + 12 <= limit:
            stream.seek(offset)
            kind, size = struct.unpack("<4sI", stream.read(8))
            if kind == b"LIST" and stream.read(4) == b"hdrl":
                end = min(offset + 8 + size, limit)
                child = offset + 12
                while child + 8 <= end:
                    stream.seek(child)
                    tag, length = struct.unpack("<4sI", stream.read(8))
                    if tag == b"avih" and length >= 56 and child + 64 <= end:
                        values = struct.unpack("<14I", stream.read(56))
                        result.update(status="avih_read", logical_frame_count=values[4],
                                      microseconds_per_frame=values[0], width=values[8], height=values[9],
                                      nominal_rate_from_microseconds_hz=1000000 / values[0] if values[0] else None,
                                      scope="dwTotalFrames is the main-header logical count; not a decoded count or reconstructed OpenDML total")
                        return result
                    child += 8 + length + (length & 1)
                break
            offset += 8 + size + (size & 1)
    result["status"] = "avih_not_found_within_1MiB_hdrl_scan"
    return result


def parse_showinfo(log):
    frames = []
    frame_pattern = re.compile(r"\bn:\s*(\d+).*?\bpts_time:([^\s]+)")
    for line in log.splitlines():
        if "showinfo" not in line:
            continue
        match = frame_pattern.search(line)
        if not match:
            continue
        try:
            pts = float(match[2])
        except ValueError as error:
            raise RuntimeError("A decoded frame has no numeric PTS; cadence cannot be established") from error
        if not math.isfinite(pts):
            raise RuntimeError("A decoded frame has a non-finite PTS")
        size = re.search(r"\bs:(\d+)x(\d+)", line)
        duration = re.search(r"\bduration_time:([-+\d.eE]+)", line)
        duration_seconds = float(duration[1]) if duration else None
        if duration_seconds is not None and not math.isfinite(duration_seconds):
            duration_seconds = None
        frames.append({"index": int(match[1]), "pts_seconds": pts,
                       "duration_seconds": duration_seconds,
                       "width": int(size[1]) if size else None,
                       "height": int(size[2]) if size else None})
    if not frames or [row["index"] for row in frames] != list(range(len(frames))):
        raise RuntimeError("No complete, sequential decoded showinfo frame records; inspect ffmpeg stderr")
    if any(b["pts_seconds"] <= a["pts_seconds"] for a, b in zip(frames, frames[1:])):
        raise RuntimeError("Decoded PTS are not strictly increasing; refusing to invent a cadence or retime frames")
    config = re.search(r"config in time_base:\s*(\d+/\d+),\s*frame_rate:\s*(\d+/\d+)", log)
    nominal = {"configured_time_base": config[1] if config else None,
               "configured_nominal_frame_rate": config[2] if config else None,
               "configured_nominal_rate_hz": None}
    if config:
        try:
            rate = float(Fraction(config[2]))
            nominal["configured_nominal_rate_hz"] = rate if rate > 0 else None
        except (ValueError, ZeroDivisionError):
            pass
    return frames, nominal


def inspect(video, ffmpeg, threshold_ms):
    before = video.stat()
    header = avi_main_header(video)
    # showinfo records decoder input timestamps. copyts avoids resetting a
    # nonzero input origin, and passthrough prevents output frame duplication.
    command = [str(ffmpeg), "-hide_banner", "-nostdin", "-xerror", "-copyts",
               "-i", str(video), "-map", "0:v:0", "-an", "-sn", "-dn",
               "-vf", "showinfo", "-fps_mode", "passthrough", "-f", "null", "-"]
    decoded = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                             text=True, encoding="utf-8", errors="replace", shell=False)
    if decoded.returncode:
        raise RuntimeError(f"ffmpeg decode failed (exit {decoded.returncode}):\n" + "\n".join(decoded.stderr.splitlines()[-25:]))
    frames, nominal = parse_showinfo(decoded.stderr)
    after = video.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise RuntimeError("Source size/mtime changed during inspection; inspect a completed stable capture")
    rate = nominal["configured_nominal_rate_hz"] or header["nominal_rate_from_microseconds_hz"]
    if threshold_ms is None:
        threshold_ms = 1500 / rate if rate else 100.0
        threshold_source = "1.5 * nominal frame interval" if rate else "100ms fallback; no usable nominal rate"
    else:
        threshold_source = "explicit CLI threshold"
    intervals = [(b["pts_seconds"] - a["pts_seconds"]) * 1000 for a, b in zip(frames, frames[1:])]
    gaps = [{"from_decoded_index": a["index"], "to_decoded_index": b["index"],
             "from_pts_seconds": a["pts_seconds"], "to_pts_seconds": b["pts_seconds"],
             "interval_ms": interval}
            for a, b, interval in zip(frames, frames[1:], intervals) if interval > threshold_ms]
    first, last = frames[0]["pts_seconds"], frames[-1]["pts_seconds"]
    span = last - first
    last_duration = frames[-1]["duration_seconds"]
    playback_span = span + last_duration if last_duration is not None and last_duration > 0 else None
    return {"schema_version": 1, "status": "inspected", "source": str(video), "source_bytes": before.st_size,
            "ffmpeg": str(ffmpeg), "decode_command": command, "video_stream": "first video stream (0:v:0)",
            "container_avi_main_header": header, "decoder_configuration_metadata": nominal,
            "decoded_frame_count": len(frames),
            "logical_minus_decoded_frame_count": header["logical_frame_count"] - len(frames) if header["logical_frame_count"] is not None else None,
            "pts_range_seconds": {"first": first, "last": last, "first_to_last_span": span},
            "playback_span_with_reported_last_frame_duration_seconds": playback_span,
            "decoded_dimensions": [dict(width=w, height=h) for w, h in sorted({(row["width"], row["height"]) for row in frames}, key=str)],
            "cadence": {"interval_count": len(intervals),
                        "interval_min_ms": min(intervals) if intervals else None,
                        "interval_median_ms": statistics.median(intervals) if intervals else None,
                        "interval_mean_ms": statistics.mean(intervals) if intervals else None,
                        "interval_max_ms": max(intervals) if intervals else None,
                        "observed_inter_frame_frequency_hz": (len(frames) - 1) / span if span > 0 else None,
                        "frequency_scope": "Decoded timestamp cadence; not engine/GPU rendering FPS or a performance pass"},
            "gap_threshold_ms": threshold_ms, "gap_threshold_source": threshold_source,
            "gap_count": len(gaps), "gaps": gaps,
            "decoded_frame_pts_seconds": [row["pts_seconds"] for row in frames],
            "limitations": ["Nominal rate/logical frame slots do not prove that every slot has a decoded frame.",
                            "PTS gaps may reflect deliberate variable-rate content; their cause or missing visual events is not inferred.",
                            "Only conventional AVI avih metadata is parsed; other containers have no logical header count here.",
                            "This is a full read-only decode, not pixel/art review. ffmpeg must support showinfo and fps_mode passthrough."],
            "source_stat_unchanged_during_decode": True, "media_written_or_interpolated": False,
            "art_assessment": "not_assessed", "art_accepted": False, "performance_accepted": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--ffmpeg", required=True, type=Path, help="Existing ffmpeg executable; never downloaded")
    parser.add_argument("--output", type=Path, help="New JSON report; otherwise JSON is printed to stdout")
    parser.add_argument("--gap-threshold-ms", type=float, help="Positive interval threshold; default is 1.5 nominal intervals, or100ms if unknown")
    args = parser.parse_args()
    if args.gap_threshold_ms is not None and (not math.isfinite(args.gap_threshold_ms) or args.gap_threshold_ms <= 0):
        parser.error("--gap-threshold-ms must be finite and greater than zero")
    report = None
    try:
        video = args.video.expanduser().resolve(strict=True)
        ffmpeg = args.ffmpeg.expanduser().resolve(strict=True)
        if not video.is_file() or not ffmpeg.is_file():
            raise ValueError("Video and ffmpeg must be existing files")
        output = args.output.expanduser().resolve() if args.output else None
        if output and (output in (video, ffmpeg) or output.suffix.lower() != ".json" or output.exists()):
            raise ValueError("--output must be a new distinct .json file; existing evidence is never overwritten")
        report = inspect(video, ffmpeg, args.gap_threshold_ms)
    except (OSError, ValueError, RuntimeError, struct.error) as error:
        print("Capture timing inspection failed: " + str(error), file=sys.stderr)
        return 1
    data = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.output:
        try:
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("x", encoding="utf-8") as stream:
                stream.write(data)
        except OSError as error:
            print("Could not write JSON report: " + str(error), file=sys.stderr)
            return 1
    else:
        sys.stdout.write(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
