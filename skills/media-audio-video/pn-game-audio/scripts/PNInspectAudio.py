"""Inspect PCM16 WAV signal/sample levels without changing the audio.

Exit 0: requested numeric checks passed; 1: requested numeric check failed;
2: invalid arguments, unsupported/corrupt input or report write failure.
No true-peak, distortion, timbre or hardware-listening claim is made.
"""
from __future__ import annotations

import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import sys
import wave


def pn_db(amplitude: float) -> float | None:
    return 20 * math.log10(amplitude) if amplitude > 0 else None


def pn_inspect(path: Path, minimum_dbfs: float) -> dict:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    peak = squares = count = full_scale = 0
    with wave.open(str(path), "rb") as source:
        if source.getcomptype() != "NONE" or source.getsampwidth() != 2:
            raise ValueError("PCM16 WAV required; decode a working copy first.")
        rate, channels, frames = source.getframerate(), source.getnchannels(), source.getnframes()
        if rate <= 0 or channels <= 0 or frames <= 0:
            raise ValueError("WAV has no valid frames, sample rate or channels.")
        while payload := source.readframes(65536):
            samples = array("h", payload)
            if sys.byteorder != "little":
                samples.byteswap()
            for value in samples:
                peak = max(peak, abs(value))
                squares += value * value
                full_scale += value in (-32768, 32767)
            count += len(samples)
        if count != frames * channels:
            raise ValueError("Truncated or inconsistent WAV data.")
    peak_dbfs = pn_db(peak / 32768)
    return {
        "path": str(path), "sha256": digest.hexdigest(),
        "sample_rate": rate, "channels": channels, "sample_width_bytes": 2,
        "frames": frames, "duration_seconds": frames / rate, "sample_count": count,
        "all_samples_zero": peak == 0, "sample_peak_dbfs": peak_dbfs,
        "rms_dbfs": pn_db(math.sqrt(squares / count) / 32768),
        "full_scale_sample_count": full_scale,
        "checks": {"signal_above_threshold": peak_dbfs is not None and peak_dbfs > minimum_dbfs,
                   "no_full_scale_samples": full_scale == 0},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--require-signal", action="store_true")
    parser.add_argument("--min-peak-dbfs", type=float, default=-60.0,
                        help="Example signal floor; not a perceptual loudness target.")
    parser.add_argument("--require-no-clipping", action="store_true",
                        help="Require no signed-16 full-scale samples, not proof of no distortion.")
    parser.add_argument("--report", type=Path, help="New JSON file; existing files are not overwritten.")
    args = parser.parse_args()
    if not math.isfinite(args.min_peak_dbfs) or args.min_peak_dbfs >= 0:
        parser.error("--min-peak-dbfs must be finite and negative.")
    paths = [path.resolve() for path in args.files]
    report = args.report.resolve() if args.report else None
    if report and (report in paths or report.exists()):
        parser.error("Report must be a new file distinct from the audio inputs.")
    results = []
    errors = []
    for path in paths:
        try:
            results.append(pn_inspect(path, args.min_peak_dbfs))
        except (OSError, ValueError, EOFError, wave.Error) as exc:
            errors.append({"path": str(path), "error": str(exc)})
    passed = not errors and all(
        (not args.require_signal or item["checks"]["signal_above_threshold"])
        and (not args.require_no_clipping or item["checks"]["no_full_scale_samples"])
        for item in results
    )
    payload = {"numeric_checks_passed": passed, "signal_threshold_dbfs": args.min_peak_dbfs,
               "required_checks": {"signal": args.require_signal, "no_full_scale_samples": args.require_no_clipping},
               "scope": "PCM16 sample measurements only; no true peak, perceived quality or hardware listening validation.",
               "files": results, "errors": errors}
    output = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if report:
        try:
            report.parent.mkdir(parents=True, exist_ok=True)
            with report.open("x", encoding="utf-8") as destination:
                destination.write(output)
        except OSError as exc:
            print(f"Report error: {exc}", file=sys.stderr)
            return 2
    # ASCII JSON remains valid under redirected Windows legacy stdout encodings.
    # The optional report retains the original UTF-8 paths and labels.
    print(json.dumps(payload, ensure_ascii=True, indent=2, allow_nan=False))
    return 2 if errors else 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
