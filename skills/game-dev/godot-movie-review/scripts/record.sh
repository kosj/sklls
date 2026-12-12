#!/usr/bin/env bash
# Records a Godot run frame by frame (Movie Maker: --write-movie + --fixed-fps), so every frame is
# exactly 1/fps of game time however slow the machine renders.
#   record.sh <out dir> <fps> [--bg] -- <godot args ...>
# e.g. record.sh /tmp/mv 20 -- --path . --resolution 1280x720 res://scenes/test_runner.tscn -- mode=menu max_t=20
# Frames: <out dir>/f00000000.png ... (frame n = n/fps seconds). The game must quit by itself
# (a max time in its test runner), or set TIMEOUT. Starts Xvfb on $DISPLAY (default :77) if none
# runs (it does not survive a restarted session). --bg: return at once; poll with `ls <dir> | wc -l`.
# Software GL renders ~20 frames a minute at 1280x720 (Rune Bastion's title): 20 s of game = 15 min.
# From Rune Bastion (https://github.com/kosj/rune-bastion-defence).
set -euo pipefail
OUT=$1; FPS=$2; shift 2
BG=0
if [ "${1:-}" = "--bg" ]; then BG=1; shift; fi
[ "${1:-}" = "--" ] && shift
export DISPLAY="${DISPLAY:-:77}"
if ! xdpyinfo >/dev/null 2>&1 && ! pgrep -f "Xvfb $DISPLAY" >/dev/null; then
  (Xvfb "$DISPLAY" -screen 0 1920x1080x24 >/dev/null 2>&1 &)
  sleep 1
fi
rm -rf "$OUT"; mkdir -p "$OUT"
GODOT=${GODOT:-godot}
cmd=(timeout "${TIMEOUT:-2400}" "$GODOT" --rendering-driver opengl3 --fixed-fps "$FPS" --write-movie "$OUT/f.png" "$@")
if [ "$BG" = 1 ]; then
  ("${cmd[@]}" > "$OUT/log" 2>&1 &)
  echo "recording in the background: $OUT (log: $OUT/log)"
else
  "${cmd[@]}" > "$OUT/log" 2>&1 || true
  n=$(ls "$OUT"/f*.png 2>/dev/null | wc -l)
  echo "frames: $n ($(python3 -c "print(round($n/$FPS,1))") s at $FPS fps) in $OUT"
  grep -iE "script error|parse error" "$OUT/log" | head -5 || true
fi
