class_name ClipFixes
## Fixes for imported character clips (VARCO 3D, Mixamo-like rigs) in Godot 4, and helpers to play
## them so they read as continuous motion. From Rune Bastion
## (https://github.com/kosj/rune-bastion-defence, scripts/entities/character_model.gd).
##
## Clips are the GLB's shared resources: fix each Animation once (keep a dictionary of the ones
## already done), not once per character instance.

const LOOPING := ["idle", "run", "walk"]

## Seconds a clip holds its first pose before anything moves (the first key after the first).
## VARCO humanoid attacks hold 0.43 s: played from 0, every blow starts with a frozen stance.
static func hold(a: Animation) -> float:
	var t1 := INF
	for t in a.get_track_count():
		if a.track_get_key_count(t) > 1:
			t1 = minf(t1, a.track_get_key_time(t, 1))
	return t1 if t1 != INF else 0.0

## Moves every key after the first earlier by `by` seconds and shortens the clip to match: for a
## bad cut whose motion starts far into the clip (an orc's swing sat 19.6 s in).
static func shift_motion(a: Animation, by: float) -> void:
	for t in a.get_track_count():
		for k in range(1, a.track_get_key_count(t)):
			a.track_set_key_time(t, k, a.track_get_key_time(t, k) - by)
	a.length = maxf(a.length - by, 0.05)

## Death clips exported for looping come back up at the end: the body lies flat, then in the last
## frames rises toward the first (standing) pose. Held on its last frame, a fallen enemy stood up
## again. Cuts the clip at the last moment the body is down (the root's height back within a
## sixth of its fall from the lowest). A clip that does not fall (fliers) is left as it is.
static func trim_fall(a: Animation, bones := [":Root", ":Hips"]) -> void:
	var tr := -1
	for want in bones:
		for t in a.get_track_count():
			if a.track_get_type(t) == Animation.TYPE_POSITION_3D and str(a.track_get_path(t)).ends_with(want):
				tr = t
				break
		if tr >= 0:
			break
	if tr < 0 or a.track_get_key_count(tr) < 3:
		return
	var kc := a.track_get_key_count(tr)
	var y0: float = (a.track_get_key_value(tr, 0) as Vector3).y
	var ymin := INF
	for k in kc:
		ymin = minf(ymin, (a.track_get_key_value(tr, k) as Vector3).y)
	if y0 - ymin < 0.08:
		return
	var down := ymin + (y0 - ymin) / 6.0
	for k in range(kc - 1, -1, -1):
		if (a.track_get_key_value(tr, k) as Vector3).y <= down:
			var end := a.track_get_key_time(tr, k)
			if end < a.length - 0.02 and end > a.length * 0.4:
				a.length = end
			return

## Starts a clip just short of where its motion begins (`lead` seconds of the held start kept, so
## the blend has something to ease out of). Returns the clip time it started from.
static func play_from_motion(ap: AnimationPlayer, clip: String, speed: float, blend: float, lead := 0.06) -> float:
	ap.play(clip, blend)
	ap.speed_scale = speed
	var from := maxf(hold(ap.get_animation(clip)) - lead, 0.0)
	ap.seek(from, true)
	return from

## Keeps one-shot clips on their last frame. When a non-looping clip runs out the player stops and
## the skeleton falls back to its rest pose (arms out, standing) - a swing that ended before the
## next clip snapped through it. Connect once per AnimationPlayer:
##     ap.animation_finished.connect(func(n): ClipFixes.hold_last.call_deferred(ap, n))
## (deferred: the player clears its clip after the signal; it still runs before the frame is drawn.
## Paused, is_playing() stays false for code that waits for the clip to end.)
static func hold_last(ap: AnimationPlayer, n: StringName) -> void:
	if not is_instance_valid(ap) or String(n) in LOOPING or not ap.has_animation(n) or ap.is_playing():
		return
	var sp := ap.speed_scale
	ap.play(n, 0.0)
	ap.seek(ap.get_animation(n).length, true)
	ap.pause()
	ap.speed_scale = sp

## Playback speed for a locomotion clip so the feet keep pace with the ground: `stride` is the clip's
## ground speed in m/s at speed 1 and model scale 1 (scripts/clip_audit.gd measures it).
## Rune Bastion's battle rule for its VARCO runners was speed / scale x 1.7.
static func locomotion_speed(move_speed: float, model_scale: float, stride: float) -> float:
	return move_speed / maxf(model_scale * stride, 0.001)
