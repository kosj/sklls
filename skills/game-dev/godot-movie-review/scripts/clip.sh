#!/usr/bin/env bash
# Turns recorded frames into a short mp4 to send (a before/after, a fix for review on a phone).
#   clip.sh <frame dir> <first frame> <frame count> <out.mp4> [fps=20] [crop=w:h:x:y] [width=540]
# e.g. clip.sh /tmp/mv 244 110 /tmp/turn.mp4 20 720:600:520:120 540
# H.264, -preset veryfast, crf 23, yuv420p (plays everywhere). Check a few stills before sending.
# From Rune Bastion (https://github.com/kosj/rune-bastion-defence).
set -euo pipefail
DIR=$1; START=$2; N=$3; OUT=$4; FPS=${5:-20}; CROP=${6:-}; W=${7:-540}
vf="scale=${W}:-2"
[ -n "$CROP" ] && vf="crop=${CROP},${vf}"
ffmpeg -y -loglevel error -start_number "$START" -framerate "$FPS" -i "$DIR/f%08d.png" -frames:v "$N" \
  -vf "$vf" -c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p "$OUT"
ls -la "$OUT"
