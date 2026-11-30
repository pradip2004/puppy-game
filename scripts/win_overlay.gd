extends Control
## Level-complete celebration: spinning rays, the animated trumpet pup with floating music notes,
## confetti, fanfare, "Perfect" title and next-level button.

const UI = preload("res://scripts/ui.gd")
const Widgets = preload("res://scripts/widgets.gd")
const FrameAnim = preload("res://scripts/frame_anim.gd")
const NOTES := [preload("res://assets/ui/note1.png"), preload("res://assets/ui/note2.png")]
const NOTE_COLORS := [Color("#FFE27A"), Color("#FFFFFF"), Color("#FFB5C8"), Color("#9FE3FF")]

signal next_pressed

var _level := 1
var _mistakes := 0
var _points := 0
var _mult := 1
var _dog: Control
var _note_t := 0.0
var _perfect := false
var _star: TextureRect
var _time := 0.0


func setup(level: int, mistakes: int, points: int, mult: int) -> void:
	_level = level
	_mistakes = mistakes
	_points = points
	_mult = mult


func _ready() -> void:
	UI.full_rect(self)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.color = Color(0.08, 0.06, 0.06, 0.82)
	add_child(UI.full_rect(dim))

	var v := VBoxContainer.new()
	UI.full_rect(v)
	v.add_theme_constant_override("separation", 0)
	add_child(v)
	v.add_child(UI.spacer(170, false))

	var titles := ["Perfect", "Great!", "Nice!"]
	var title := UI.title(titles[clampi(_mistakes, 0, 2)], 150)
	v.add_child(title)
	v.add_child(UI.spacer(10))

	# dog with rays behind
	var stage := Control.new()
	stage.custom_minimum_size = Vector2(0, 900)
	stage.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(stage)
	var rays := Widgets.new()
	rays.kind = "rays"
	rays.size = Vector2(1400, 1400)
	stage.add_child(rays)
	# perfect solve: the thumbs-up dancing pup; otherwise the trumpet pup with music notes
	_perfect = _mistakes == 0 and not FrameAnim.load_frames("thumbs").is_empty()
	var dog := FrameAnim.new("thumbs" if _perfect else "win", 16.0)
	dog.size = Vector2(920, 920)
	stage.add_child(dog)
	_dog = dog
	if _perfect:
		_star = TextureRect.new()
		_star.texture = UI.T_SPARKLE
		_star.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		_star.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_star.size = Vector2(150, 150)
		_star.pivot_offset = _star.size * 0.5
		_star.modulate = Color("#FFD23A")
		stage.add_child(_star)
	var place := func():
		var c := stage.size * 0.5
		rays.position = c - rays.size * 0.5
		dog.position = c - dog.size * 0.5
		if _star:
			_star.position = dog.position + dog.size * Vector2(0.83, 0.27) - _star.size * 0.5
	stage.resized.connect(place)
	place.call()
	v.add_child(UI.spacer(10))

	var msgs := ["No mistakes, you're a true pup master!", "Solved with 1 slip - so close to perfect!", "Solved! Every pup found a home."]
	var sub := UI.label(msgs[clampi(_mistakes, 0, 2)], 52, Color("#FFE9A8"), 10, Color("#3A2418"))
	sub.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	sub.custom_minimum_size.x = 900
	sub.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(sub)
	v.add_child(UI.spacer(10, false))
	var pts := UI.label("+%d" % _points + ("   (x%d streak)" % _mult if _mult > 1 else ""), 46, Color.WHITE, 8, Color("#3A2418"))
	v.add_child(pts)
	v.add_child(UI.spacer(40, false))

	var btn := UI.button("Level %d" % (_level + 1), "orange", 70, Vector2(780, 170))
	btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	btn.pressed.connect(func(): next_pressed.emit())
	v.add_child(btn)
	v.add_child(UI.spacer(160, false))

	_confetti()
	Sfx.play("win")

	# entrance animation
	await get_tree().process_frame
	UI.pop_in(title, 0.0)
	UI.pop_in(dog, 0.1)
	UI.pop_in(btn, 0.5)


func _process(delta: float) -> void:
	_time += delta
	if _star:
		# twinkle: pulse + slow spin
		var k := 0.75 + 0.35 * absf(sin(_time * 4.0))
		_star.scale = Vector2(k, k)
		_star.rotation = sin(_time * 1.5) * 0.35
		return
	_note_t -= delta
	if _note_t <= 0.0 and is_instance_valid(_dog) and _dog.is_inside_tree():
		_note_t = randf_range(0.28, 0.5)
		_spawn_note()


## A music note pops out of the trumpet bell and drifts up, wobbling and fading.
func _spawn_note() -> void:
	var t := TextureRect.new()
	t.texture = NOTES[randi() % NOTES.size()]
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sz := randf_range(60, 96)
	t.size = Vector2(sz, sz)
	t.pivot_offset = t.size * 0.5
	t.modulate = NOTE_COLORS[randi() % NOTE_COLORS.size()]
	var bell := _dog.global_position + _dog.size * Vector2(0.86, 0.26)
	t.position = bell - t.size * 0.5 - global_position
	t.scale = Vector2(0.2, 0.2)
	add_child(t)
	var drift := Vector2(randf_range(-40, 160), randf_range(-420, -300))
	var dur := randf_range(1.6, 2.3)
	var tw := t.create_tween().set_parallel(true)
	tw.tween_property(t, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(t, "position", t.position + drift, dur).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.tween_property(t, "rotation", randf_range(-0.5, 0.5), dur)
	tw.tween_property(t, "modulate:a", 0.0, 0.6).set_delay(dur - 0.6)
	tw.chain().tween_callback(t.queue_free)


func _confetti() -> void:
	var grad := Gradient.new()
	grad.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
	var cols := [Color("#F2546B"), Color("#4FC3F7"), Color("#FFD54F"), Color("#81C784"), Color("#BA68C8"), Color("#FF8A65"), Color.WHITE]
	grad.offsets = PackedFloat32Array()
	grad.colors = PackedColorArray()
	for i in cols.size():
		grad.add_point(float(i) / cols.size(), cols[i])
	for side in [0.15, 0.85]:
		var p := CPUParticles2D.new()
		p.position = Vector2(1080 * side, -40)
		p.amount = 70
		p.lifetime = 4.5
		p.explosiveness = 0.75
		p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
		p.emission_rect_extents = Vector2(300, 20)
		p.direction = Vector2(0, 1)
		p.spread = 35.0
		p.initial_velocity_min = 200.0
		p.initial_velocity_max = 650.0
		p.gravity = Vector2(0, 280)
		p.angular_velocity_min = -360.0
		p.angular_velocity_max = 360.0
		p.angle_min = 0.0
		p.angle_max = 360.0
		p.texture = UI.T_CONFETTI
		p.scale_amount_min = 0.9
		p.scale_amount_max = 1.6
		p.color_initial_ramp = grad
		p.damping_min = 20.0
		p.damping_max = 60.0
		p.one_shot = false
		add_child(p)
		p.position.x = size.x * side if size.x > 0 else p.position.x
	var sp := CPUParticles2D.new()
	sp.position = Vector2(540, 860)
	sp.amount = 30
	sp.lifetime = 1.6
	sp.emission_shape = CPUParticles2D.EMISSION_SHAPE_SPHERE
	sp.emission_sphere_radius = 380.0
	sp.gravity = Vector2.ZERO
	sp.initial_velocity_min = 10.0
	sp.initial_velocity_max = 40.0
	sp.texture = UI.T_SPARKLE
	sp.scale_amount_min = 0.5
	sp.scale_amount_max = 1.1
	sp.color = Color(1, 0.95, 0.7)
	var fade := Gradient.new()
	fade.set_color(0, Color(1, 1, 1, 0))
	fade.add_point(0.3, Color(1, 1, 1, 1))
	fade.set_color(fade.get_point_count() - 1, Color(1, 1, 1, 0))
	sp.color_ramp = fade
	add_child(sp)


func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED:
		for c in get_children():
			if c is CPUParticles2D and c.amount == 30:
				c.position = Vector2(size.x * 0.5, 860)
