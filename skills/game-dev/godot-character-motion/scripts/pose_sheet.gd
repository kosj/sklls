extends SceneTree
## Renders character poses in a grid, one model per cell, frozen at given clip times - to see what a
## clip actually does (where an attack's motion starts, where a death clip lies flat or comes back
## up, what a weak hit reaction looks like) without running the game.
##   DISPLAY=:77 godot --path <project> --rendering-driver opengl3 --resolution 1600x900 \
##     -s <this file> -- out=/tmp/poses.png yaw=30 cols=6 \
##     "res://assets/characters/goblin.glb,death,0.0;res://assets/characters/goblin.glb,death,1.2"
## Each entry: <glb>,<clip>,<seconds>. yaw: degrees the models turn (0 = facing the camera).
## Needs a display (Xvfb). From Rune Bastion (https://github.com/kosj/rune-bastion-defence).

var frame := 0
var out := "/tmp/poses.png"

func _initialize() -> void:
	var yaw := 30.0
	var cols := 6
	var spec := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("out="):
			out = a.substr(4)
		elif a.begins_with("yaw="):
			yaw = float(a.substr(4))
		elif a.begins_with("cols="):
			cols = int(a.substr(5))
		else:
			spec = a
	var sets := []
	for part in spec.split(";", false):
		var f := part.split(",")
		if f.size() == 3:
			sets.append([f[0], f[1], float(f[2])])
	if sets.is_empty():
		print("usage: -- out=<png> yaw=<deg> cols=<n> \"<glb>,<clip>,<t>;...\"")
		quit(2)
		return
	cols = mini(cols, sets.size())
	var rows := int(ceil(sets.size() / float(cols)))
	var root := Node3D.new()
	get_root().add_child(root)
	# cell size from the first model's height (imported characters are anywhere from 0.6 to 2 m)
	var probe: Node3D = load(sets[0][0]).instantiate()
	var hm := _height(probe)
	probe.free()
	var cw := hm * 0.9
	var ch := hm * 1.25
	var w := cols * cw
	var h := rows * ch
	var vs := get_root().get_visible_rect().size
	var aspect := vs.x / maxf(vs.y, 1.0)
	var t := tan(deg_to_rad(20.0))
	var dist := maxf(w / (2.0 * t * aspect), h / (2.0 * t)) + hm
	var cam := Camera3D.new()
	cam.fov = 40
	cam.position = Vector3(cw * (cols - 1) / 2.0, hm * 0.5 - ch * (rows - 1) / 2.0, dist)
	root.add_child(cam)
	var l := DirectionalLight3D.new()
	l.rotation_degrees = Vector3(-40, 30, 0)
	root.add_child(l)
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.5, 0.55, 0.6)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.7, 0.7, 0.7)
	we.environment = env
	root.add_child(we)
	for i in sets.size():
		var s = sets[i]
		var n: Node3D = load(s[0]).instantiate()
		root.add_child(n)
		n.position = Vector3((i % cols) * cw, -(i / cols) * ch, 0)
		n.rotation_degrees.y = yaw
		var aps := n.find_children("*", "AnimationPlayer", true, false)
		if aps.is_empty():
			continue
		var ap: AnimationPlayer = aps[0]
		if not ap.has_animation(s[1]):
			push_warning("no clip %s in %s" % [s[1], s[0]])
			continue
		ap.play(s[1])
		ap.seek(s[2], true)
		ap.speed_scale = 0.0
		var lb := Label3D.new()
		lb.text = "%s %.2f" % [s[1], s[2]]
		lb.font_size = 48
		lb.pixel_size = hm * 0.0018
		lb.position = Vector3((i % cols) * cw, -(i / cols) * ch - hm * 0.1, hm * 0.3)
		root.add_child(lb)

## Height of a model's meshes (their bounding boxes in its own space).
func _height(n: Node3D) -> float:
	var lo := INF
	var hi := -INF
	for m in n.find_children("*", "MeshInstance3D", true, false):
		var mi := m as MeshInstance3D
		var t := Transform3D.IDENTITY
		var p: Node = mi
		while p != n and p is Node3D:
			t = (p as Node3D).transform * t
			p = p.get_parent()
		var box := t * mi.get_aabb()
		lo = minf(lo, box.position.y)
		hi = maxf(hi, box.end.y)
	return clampf(hi - lo, 0.2, 20.0) if hi > lo else 1.8

func _process(_d: float) -> bool:
	frame += 1
	if frame == 5:
		get_root().get_texture().get_image().save_png(out)
		print("pose_sheet: ", out)
		return true
	return false
