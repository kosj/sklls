class_name TitleCamera
extends Camera3D
## The title diorama's camera, as in Rune Bastion (https://github.com/kosj/rune-bastion-defence,
## scripts/menu/main_menu.gd): a slow orbit round the hero, an off-axis lens that slides the
## picture clear of the menu column, an entrance glide that can wait under a pre-rendered picture,
## and a lean-in while something happens. Numbers are Rune Bastion's (camera ~7 m from a ~2 m hero).
##
## Use: add it to the diorama, set `centre` to the hero's spot, call `hold()` while the world builds
## under the backdrop picture and `start()` when it is on screen. Set `focus_wanted` each frame
## (true while a fight is on). `tall` = upright screen (logo above, buttons below).

## Vertical field of view (degrees). The pictures are rendered with the same one.
@export var fov_deg := 40.0
## Lens shift in screen heights (+ slides the picture right). In screen heights it does not depend on
## the aspect, so a centred crop of a wide picture rendered with it matches the live view at any
## width. Wide screens: the logo and buttons fill the left half, so the scene moves right.
@export var lens_shift := 0.3
## Where the orbit turns (the hero's spot) and the rig in that frame: camera offset and look offset.
@export var centre := Vector3(1.5, 0, 5.5)
@export var eye := Vector3(0, 1.8, 6.8)
@export var aim := Vector3(-0.3, 2.5, -6.5)
## Upright screens: no shift, a step back, the hero in the middle (eased in with the entrance).
@export var tall_eye := Vector3(0, 0.4, 2.2)
@export var tall_aim := Vector3(0.8, -0.9, 0)
## Entrance: starts this far off (high and wide) and glides in over `intro_secs`.
@export var intro_from_eye := Vector3(-2.2, 3.4, 5.5)
@export var intro_from_aim := Vector3(0, -1.2, -2.0)
@export var intro_secs := 3.2
## Orbit: +- radians, speed; bob height.
@export var swing := 0.28
@export var swing_speed := 0.07
@export var bob := 0.15
## Lean-in while focus_wanted: metres forward, down; how fast it eases (per second).
@export var focus_push := 1.1
@export var focus_drop := 0.25
@export var focus_rate := 0.35

var tall := false
var focus_wanted := false
var intro := 0.0          # 0..1
var _hold := true
var _t := 0.0
var _focus := 0.0
signal entrance_near_end  # at 78%: a good moment for the hero to salute

func _ready() -> void:
	projection = PROJECTION_FRUSTUM
	near = 0.05
	size = 2.0 * near * tan(deg_to_rad(fov_deg * 0.5))
	_apply(0.0)

## Waits at the entrance's start pose (the pose the backdrop picture was rendered at).
func hold() -> void:
	_hold = true
	intro = 0.0

## Starts the entrance glide (when the live scene has replaced the picture).
func start() -> void:
	_hold = false
	_t = 0.0

func shift() -> float:
	return 0.0 if tall else lens_shift

func _process(delta: float) -> void:
	if _hold:
		delta = 0.0  # everything waits under the picture
	_apply(delta)

func _apply(delta: float) -> void:
	_t += delta
	# the whole rig turns about the hero's spot: he holds his place on screen while the
	# background slides behind him
	var rig := Basis(Vector3.UP, sin(_t * swing_speed) * swing)
	var pos := centre + rig * (eye + Vector3(0, sin(_t * 0.15) * bob, 0))
	var look := centre + rig * aim
	if tall:
		var k := smoothstep(0.0, 1.0, intro)
		pos += rig * tall_eye * k
		look += rig * tall_aim * k
	_focus = move_toward(_focus, 1.0 if focus_wanted else 0.0, delta * focus_rate)
	var f := _focus * _focus * (3.0 - 2.0 * _focus)
	pos += (look - pos).normalized() * focus_push * f + Vector3(0, -focus_drop, 0) * f
	look += Vector3(0, -focus_drop * 1.4, 0) * f
	if intro < 1.0:
		var was := intro
		intro = minf(intro + minf(delta, 0.05) / intro_secs, 1.0)
		if was < 0.78 and intro >= 0.78:
			entrance_near_end.emit()
		# slow to leave the picture it cross-fades from, slow to settle
		var e := 1.0 - smoothstep(0.0, 1.0, intro)
		pos += intro_from_eye * e
		look += intro_from_aim * e
	position = pos
	look_at(look, Vector3.UP)
	frustum_offset = Vector2(-shift() * size, 0.0)

## Places the backdrop picture (a TextureRect, KEEP_ASPECT_COVERED, full rect) to match the live
## view: rendered with the wide shift, it slides back by the difference on upright screens. The
## rect is widened to the left rather than moved (a moved rect would leave a bare strip).
func place_backdrop(rect: TextureRect, screen_h: float) -> void:
	var dx := (lens_shift - shift()) * screen_h
	rect.offset_left = -2.0 * dx
	rect.offset_right = 0.0
