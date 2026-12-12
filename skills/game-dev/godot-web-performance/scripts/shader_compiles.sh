#!/usr/bin/env bash
# Counts the GL shader programs a Godot run compiles, and when (SKILL.md "셰이더 컴파일 세기").
#   shader_compiles.sh <out.log> [shader dump dir] -- <godot command line ...>
# e.g. shader_compiles.sh /tmp/glc.log -- godot --path . --rendering-driver opengl3 --resolution 192x108 \
#        res://scenes/test_runner.tscn -- level=2 mode=smart warmup=1
# Needs a display (Xvfb) and gcc. Native GL (llvmpipe) frame times are useless for hitches, but every
# compile is counted exactly. Godot's desktop shader cache and Mesa's cache must be off, or nothing is
# compiled at all: set GODOT_SHADER_CACHE to the project's user-data shader_cache folder
# (~/.local/share/godot/app_userdata/<project name>/shader_cache) and it is removed first.
# The game should print "NEWTHING t=<s> <what>" when something shows for the first time and a
# NEWTHING line containing "after-warmup" when its warm-up is done (glc_sum.py groups by them).
# Exit code 1 if programs were compiled after the warm-up (more than MAX_IN_BATTLE, default 0;
# MAX_IN_BATTLE=-1 only reports). A run without a warm-up only reports.
# From Rune Bastion (https://github.com/kosj/rune-bastion-defence, tools/perf/shader_compiles.sh).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
OUT=$1; shift
DUMP=""
if [ "${1:-}" != "--" ]; then DUMP=$1; shift; fi
[ "${1:-}" = "--" ] && shift
SHIM=/tmp/glshim_$$.so
gcc -shared -fPIC -O2 -o "$SHIM" "$here/glshim.c" -ldl
[ -n "${GODOT_SHADER_CACHE:-}" ] && rm -rf "$GODOT_SHADER_CACHE"
export GLSHIM_DUMP="$DUMP"
[ -n "$DUMP" ] && mkdir -p "$DUMP"
MESA_SHADER_CACHE_DISABLE=true LD_PRELOAD="$SHIM" DISPLAY="${DISPLAY:-:77}" \
  timeout "${TIMEOUT:-2400}" "$@" > "$OUT" 2>&1 || true
python3 "$here/glc_sum.py" "$OUT" $DUMP
