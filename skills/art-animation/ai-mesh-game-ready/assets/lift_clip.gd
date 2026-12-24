class_name LiftClip
extends RefCounted
## scripts/ground_lift.py가 만든 표(GroundLift.LIFT)를 클립에 적용합니다. GLB의 클립은 공유 리소스라
## 모델마다 한 번만 부릅니다:
##   for n in anim.get_animation_list():
##       var a := anim.get_animation(n)
##       var up: Array = GroundLift.LIFT.get(model, {}).get(n, [])
##       if not up.is_empty() and not a.has_meta("lifted"):
##           a.set_meta("lifted", true)
##           LiftClip.lift_clip(a, up)

## Raises (or lowers) the root through a clip so the skinned body lies on the ground: the clips were
## made for a slimmer body, so a fallen orc's back sank 0.1 into the grass, the wolf's paws dipped
## at every stride, and a skeleton rising hovered over its grave. `lift` holds the height to add at
## GroundLift.RATE samples a second (measured by tools/pipeline/ground_lift.py).
static func lift_clip(a: Animation, lift: Array) -> void:
	var tr := -1
	for want in [":Root", ":Hips"]:
		for t in a.get_track_count():
			if a.track_get_type(t) == Animation.TYPE_POSITION_3D and str(a.track_get_path(t)).ends_with(want):
				tr = t
				break
		if tr >= 0:
			break
	if tr < 0:
		return
	var times := {}
	for k in a.track_get_key_count(tr):
		times[snappedf(a.track_get_key_time(tr, k), 0.0001)] = true
	for i in lift.size():
		if i / GroundLift.RATE <= a.length:
			times[snappedf(i / GroundLift.RATE, 0.0001)] = true
	var keys := []
	for t: float in times:
		var f := clampf(t * GroundLift.RATE, 0.0, lift.size() - 1.0)
		var i := int(f)
		var up := lerpf(lift[i], lift[mini(i + 1, lift.size() - 1)], f - i)
		keys.append([t, a.position_track_interpolate(tr, t) + Vector3(0, up, 0)])
	for k in keys:
		a.position_track_insert_key(tr, k[0], k[1])
