#!/usr/bin/env bash
# All bake passes, three processes at a time (each holds one high mesh). Usage: PNWolfBakeAll.sh "<parts>" "<passes>"
R="$PWD/ContentSource/Characters/MON_002_FieldMonsters/Wolf3DV001"; T=Docs/Characters/MON_002_FieldMonsters/Tools; B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"; mkdir -p "$R/GameV001/Bake"
for p in $1; do for x in $2; do echo "$p $x"; done; done | xargs -P 3 -L 1 bash -c 'nice -n 5 "$0" --factory-startup -b -t 9 -P '"$T"'/PNWolfBakeV001.py -- "$1/GameV001/PNWolf_UnwrapV001.blend" "$1/RepairV001" "$1/GameV001/Bake" "$3" "$2" 2>&1 | grep -E "covered|Error|Traceback|line [0-9]"' "$B" "$R"
