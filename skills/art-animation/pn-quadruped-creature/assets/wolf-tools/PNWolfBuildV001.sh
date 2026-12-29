#!/usr/bin/env bash
# Wolf: form -> openings -> reduced mesh -> unwrapped mesh. Usage: PNWolfBuildV001.sh [openings] [reduce] [unwrap] [parts] [bake] [textures] [assemble]   (run from the worktree root)
R="$PWD/ContentSource/Characters/MON_002_FieldMonsters/Wolf3DV001"; T=Docs/Characters/MON_002_FieldMonsters/Tools; B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"; mkdir -p "$R/GameV001"
run() { nice -n 5 "$B" --factory-startup -b -t 8 -P "$@" 2>&1 | grep -v "^Blender\|Read blend\|Saved\|^$"; }
for s in "$@"; do echo "== $s"; case $s in
openings) run $T/PNWolfOpeningsV001.py -- "$R/RepairV001/PNWolf_SculptV001.blend" "$R/RepairV001/PNWolf_SculptV002.blend";;
reduce) run $T/PNWolfReduceV001.py -- "$R/RepairV001/PNWolf_SculptV002.blend" "$R/GameV001/PNWolf_ReducedV001.npz" 88000;;
unwrap) run $T/PNWolfUnwrapV001.py -- "$R/GameV001/PNWolf_ReducedV001.npz" "$R/RepairV001/PNWolf_SculptV002.blend" "$R/GameV001/PNWolf_UnwrapV001.blend";;
parts) run $T/PNWolfPartsV001.py -- "$R/GameV001/PNWolf_UnwrapV001.blend" "$R/GameV001/PNWolf_PartsV001.blend" "$R/GameV001/Textures";;
bake) bash $T/PNWolfBakeAll.sh "head body" "normal colorA colorB pos geo ao";;
textures) for p in head body; do nice -n 5 python $T/PNWolfTexturesV001.py "$R/GameV001" $p & done; wait;;
assemble) run $T/PNWolfAssembleV001.py -- "$R/GameV001/PNWolf_PartsV001.blend" "$R/GameV001/Textures" "$R/GameV001/PNWolf_GameV001.blend";;
esac; done
