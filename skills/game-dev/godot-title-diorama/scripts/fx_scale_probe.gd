extends SceneTree
## Does this engine keep CPUParticles3D sizes (scale_amount) on billboard particles?
##   DISPLAY=:77 godot --path <project> --rendering-driver opengl3 --resolution 900x300 -s <this file>
## In Godot 4.7.2 (Compatibility) a particle billboard (BILLBOARD_PARTICLES) drops the particle's
## scale unless the material sets billboard_keep_scale: every sprite draws as a full-size quad,
## whatever scale_amount says (a 0.1 spark and a 3.0 explosion flash are the same size).
## Renders one white particle at scale 0.25 and one at 1.0, with keep_scale off and on, and
## measures their size in pixels. Exit 1 if, with keep_scale off, both come out the same size.
## From Rune Bastion (https://github.com/kosj/rune-bastion-defence).

var frame := 0
var cells := []   # [x centre px, label]

func _initialize() -> void:
	var root := Node3D.new()
	get_root().add_child(root)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 3.0
	cam.position = Vector3(0, 0, 5)
	root.add_child(cam)
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	we.environment = env
	root.add_child(we)
	var xs := [-3.3, -1.1, 1.1, 3.3]
	var specs := [[false, 0.25], [false, 1.0], [true, 0.25], [true, 1.0]]
	for i in 4:
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		m.billboard_keep_scale = specs[i][0]
		m.albedo_color = Color.WHITE
		var q := QuadMesh.new()
		q.size = Vector2(1.6, 1.6)
		q.material = m
		var p := CPUParticles3D.new()
		p.mesh = q
		p.amount = 1
		p.lifetime = 10.0
		p.explosiveness = 1.0
		p.gravity = Vector3.ZERO
		p.initial_velocity_min = 0.0
		p.initial_velocity_max = 0.0
		p.scale_amount_min = specs[i][1]
		p.scale_amount_max = specs[i][1]
		p.position = Vector3(xs[i], 0, 0)
		root.add_child(p)
		p.emitting = true
		cells.append(["keep_scale=%s scale=%.2f" % [specs[i][0], specs[i][1]], i])

func _process(_d: float) -> bool:
	frame += 1
	if frame < 6:
		return false
	var img := get_root().get_texture().get_image()
	var w := img.get_width()
	var h := img.get_height()
	var widths := []
	for i in 4:
		var x0 := int(w * i / 4.0)
		var x1 := int(w * (i + 1) / 4.0)
		var lo := w
		var hi := -1
		for x in range(x0, x1):
			if img.get_pixel(x, h / 2).r > 0.5:
				lo = mini(lo, x)
				hi = maxi(hi, x)
		widths.append(maxi(hi - lo + 1, 0))
		print("fx_scale_probe: %s -> %d px" % [cells[i][0], widths[-1]])
	var dropped: bool = widths[0] > 0 and absf(widths[0] - widths[1]) <= 2
	if dropped:
		print("fx_scale_probe: FAIL billboard particles ignore scale_amount here: set billboard_keep_scale = true on particle materials (or tune sizes knowing every sprite is full size)")
	else:
		print("fx_scale_probe: OK particle scale is kept")
	quit(1 if dropped else 0)
	return true
