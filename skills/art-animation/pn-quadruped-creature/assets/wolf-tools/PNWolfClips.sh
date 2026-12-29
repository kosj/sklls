#!/bin/bash
# All clips on the game wolf from the twelve VARCO clips. Right-hand clips are the left ones mirrored. Run from the worktree root. A clip whose GLB is not there yet is left out: buy walk, canter and strafe first, look at them, then buy the rest.
T=Docs/Characters/MON_002_FieldMonsters/Tools; R=ContentSource/Characters/MON_002_FieldMonsters/Wolf3DV001/RigV001; L=$R/Logs; mkdir -p $L; rm -f $L/*.log
G() { local n=$1 c=$2; shift 2; [ -f $R/PNWolf_Varco$c.glb ] || { echo "left out $n: no PNWolf_Varco$c.glb"; return; }; python $T/PNWolfRetargetV001.py $R PNWolf_Varco$c $R/PNWolf_Clip_$n.npz "$@" > $L/$n.log 2>&1 || echo "FAILED $n"; }
ONE="once=1 cycles=1 use=1 speed=0 flat=1 drop=2"
# chosen by the user on 12-28: do not change. The walk also stores the resting paw angles, LookL the resting paw places.
G Walk Walk cycles=3 use=1 seconds=1.0 speed=100 clear=3.5 cap=.56 center=5 edge=.11 saveflat=1
G LookL LookL $ONE seconds=.7333333 clear=0 saveplace=1
G Run Canter cycles=2 use=2 seconds=1.0 speed=380 clear=4 edge=.08 &
G StrafeL StrafeL cycles=2 use=1 seconds=1.1333333 speed=48 dir=1,0 clear=3 cap=.56 &
G StrafeR StrafeL cycles=2 use=1 seconds=1.1333333 speed=48 dir=-1,0 clear=3 cap=.56 mirror=1 &
# moving
G Gallop Gallop cycles=2 use=2 seconds=.8 speed=600 clear=4 edge=.08 flat=1 center=0 sink=5 ext=.95 &
G TrotL TrotStrafeL cycles=4 use=1 seconds=.85 speed=79 dir=1,0 clear=3 cap=.56 flat=1 body=1 &
G TrotR TrotStrafeL cycles=4 use=1 seconds=.85 speed=79 dir=-1,0 clear=3 cap=.56 flat=1 body=1 mirror=1 &
SPIN="place=1 cycles=1 use=1 speed=0 flat=1 seconds=4.0666667 clear=3 edge=.03 still=50 step=2 cap=.18"
G SpinL SpinL $SPIN turn=60 &
G SpinR SpinL $SPIN turn=-60 mirror=1 &
wait
# once
G HitFront HitFront $ONE seconds=1.3 clear=1.5 still=45 &
G HitBack HitBack $ONE seconds=1.0666667 clear=1.5 still=45 &
G HitLeft HitLeft $ONE seconds=1.1666667 clear=2.5 still=45 edge=.08 &
G HitRight HitLeft $ONE seconds=1.1666667 clear=2.5 still=45 edge=.08 mirror=1 &
G DeathL DeathL $ONE settle=1 seconds=2.1333333 clear=0 &
G DeathR DeathL $ONE settle=1 seconds=2.1333333 clear=0 mirror=1 &
G DeathGame DeathL $ONE settle=1 from=.4 to=1.6 seconds=.8 clear=0 &
G Rise LieToStand $ONE seconds=2.8333333 clear=4 still=40 edge=.08 &
wait
# made by hand: standing, bite, leap, howl at the sun. They start from the standing pose of LookL.
[ -f $R/PNWolf_VarcoLookL.glb ] || { echo 'left out the hand-made clips: they need LookL'; exit 0; }
for c in Idle IdleGame Bite Leap Howl; do python -B $T/PNWolfPoseV001.py $R $R $c > $L/$c.log 2>&1 || echo "FAILED $c" & done
wait
