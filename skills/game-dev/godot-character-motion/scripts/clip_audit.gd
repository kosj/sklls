extends SceneTree
## Audits the animation clips of character GLBs (Godot 4, headless):
##   godot --headless --path <project> -s <this file> -- <res:// dir or .glb> [more ...]
## For every clip: length, loop mode, held start (seconds before anything moves), and
##  - one-shot clips: whether the last part rises back toward the first pose (a death clip
##    exported for looping stands the corpse up again) and where to cut it;
##  - locomotion clips (run, walk): the ground speed of the support foot at playback speed 1 and
##    model scale 1, to set the playback speed from the movement speed (ClipFixes.locomotion_speed).
## Prints "WARN ..." lines for: held start over 0.2 s on attack-like clips, a rise at the end of a
## death-like clip. Exit code 1 if any WARN (use --no-fail to only report).
## From Rune Bastion (https://github.com/kosj/rune-bastion-defence).

const ROOTS := [":Root", ":Hips", ":hips", ":mixamorig_Hips"]
const FEET := [["LeftToeBase", "RightToeBase"], ["LeftFoot", "RightFoot"], ["mixamorig_LeftToeBase", "mixamorig_RightToeBase"]]
var _done := false

func _process(_d: float) -> bool:
	if _done:
		return true
	_done = true
	var args := OS.get_cmdline_user_args()
	var fail := not args.has("--no-fail")
	var files := []
	for a in args:
		if a.begins_with("--"):
			continue
		if a.ends_with(".glb") or a.ends_with(".gltf"):
			files.append(a)
		else:
			var d := DirAccess.open(a)
			if d:
				for f in d.get_files():
					if f.ends_with(".glb") or f.ends_with(".gltf"):
						files.append(a.path_join(f))
	if files.is_empty():
		print("usage: godot --headless --path <project> -s clip_audit.gd -- <res:// dir or .glb> [--no-fail]")
		quit(2)
		return true
	var warns := 0
	for f in files:
		var s: Node3D = load(f).instantiate()
		get_root().add_child(s)
		var aps := s.find_children("*", "AnimationPlayer", true, false)
		var sks := s.find_children("*", "Skeleton3D", true, false)
		if aps.is_empty():
			s.queue_free()
			continue
		var ap: AnimationPlayer = aps[0]
		var sk: Skeleton3D = sks[0] if not sks.is_empty() else null
		print("== ", f)
		for n in ap.get_animation_list():
			if n == "RESET":
				continue
			var a := ap.get_animation(n)
			var line := "  %-10s %5.2fs loop=%d hold=%.2fs" % [n, a.length, a.loop_mode, _hold(a)]
			var lname := String(n).to_lower()
			if ("attack" in lname or "cast" in lname or "skill" in lname) and _hold(a) > 0.2:
				line += "  WARN held start %.2fs (start past it, ClipFixes.play_from_motion)" % _hold(a)
				warns += 1
			if a.loop_mode == Animation.LOOP_NONE or "death" in lname or "die" in lname:
				var rise := _rise(a)
				if rise.size() > 0:
					line += "  root y %.3f -> low %.3f -> end %.3f" % [rise[0], rise[1], rise[2]]
					if ("death" in lname or "die" in lname) and rise[3] > 0.0:
						line += "  WARN rises at the end: cut at %.2fs (ClipFixes.trim_fall)" % rise[3]
						warns += 1
			if sk and ("run" in lname or "walk" in lname):
				line += "  stride %.2f m/s at speed 1, scale 1" % _stride(ap, sk, String(n), s)
			print(line)
		s.queue_free()
	print("clip_audit: %d warning(s)" % warns)
	quit(1 if (warns > 0 and fail) else 0)
	return true

func _hold(a: Animation) -> float:
	var t1 := INF
	for t in a.get_track_count():
		if a.track_get_key_count(t) > 1:
			t1 = minf(t1, a.track_get_key_time(t, 1))
	return t1 if t1 != INF else 0.0

## [start y, lowest y, end y, cut time or -1]
func _rise(a: Animation) -> Array:
	var tr := -1
	for want in ROOTS:
		for t in a.get_track_count():
			if a.track_get_type(t) == Animation.TYPE_POSITION_3D and str(a.track_get_path(t)).ends_with(want):
				tr = t
				break
		if tr >= 0:
			break
	if tr < 0 or a.track_get_key_count(tr) < 3:
		return []
	var kc := a.track_get_key_count(tr)
	var y0: float = (a.track_get_key_value(tr, 0) as Vector3).y
	var yl: float = (a.track_get_key_value(tr, kc - 1) as Vector3).y
	var ymin := INF
	for k in kc:
		ymin = minf(ymin, (a.track_get_key_value(tr, k) as Vector3).y)
	var cut := -1.0
	if y0 - ymin >= 0.08 and yl > ymin + (y0 - ymin) / 6.0:
		var down := ymin + (y0 - ymin) / 6.0
		for k in range(kc - 1, -1, -1):
			if (a.track_get_key_value(tr, k) as Vector3).y <= down:
				cut = a.track_get_key_time(tr, k)
				break
	return [y0, ymin, yl, cut]

## Median horizontal speed of the lower foot while it is on the ground (within 1.2 cm of its lowest).
func _stride(ap: AnimationPlayer, sk: Skeleton3D, n: String, s: Node3D) -> float:
	var pair := []
	for p in FEET:
		if sk.find_bone(p[0]) >= 0 and sk.find_bone(p[1]) >= 0:
			pair = p
			break
	if pair.is_empty():
		return -1.0
	s.scale = Vector3.ONE
	ap.play(n)
	var L := ap.get_animation(n).length
	var vs := []
	for fn in pair:
		var bi := sk.find_bone(fn)
		var ps := []
		var t := 0.0
		var dt := 1.0 / 120.0
		while t < L:
			ap.seek(t, true)
			ps.append(sk.global_transform * sk.get_bone_global_pose(bi).origin)
			t += dt
		var ymin := INF
		for p in ps:
			ymin = minf(ymin, p.y)
		for i in range(1, ps.size()):
			if ps[i].y < ymin + 0.012 and ps[i - 1].y < ymin + 0.012:
				vs.append(Vector2(ps[i].x - ps[i - 1].x, ps[i].z - ps[i - 1].z).length() / dt)
	ap.stop()
	if vs.is_empty():
		return -1.0
	vs.sort()
	return vs[vs.size() / 2]
