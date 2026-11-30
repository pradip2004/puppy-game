extends Control
## Title screen.

const UI = preload("res://scripts/ui.gd")
const Widgets = preload("res://scripts/widgets.gd")
const Leaderboard = preload("res://scripts/leaderboard.gd")
const Dialog = preload("res://scripts/dialog.gd")
const FrameAnim = preload("res://scripts/frame_anim.gd")
const Feedback = preload("res://scripts/feedback.gd")

signal play


func _ready() -> void:
	UI.full_rect(self)
	add_child(UI.background())

	var v := VBoxContainer.new()
	UI.full_rect(v)
	v.add_theme_constant_override("separation", 0)
	add_child(v)
	v.add_child(UI.spacer(180, false))
	var t1 := UI.title("Puppy", 170)
	v.add_child(t1)
	var t2 := UI.title("Queens", 170)
	v.add_child(t2)
	var tag := UI.label("One pup per row, column & colour", 46, Color("#9A6A5E"), 0, Color.WHITE, Color.TRANSPARENT, 500)
	v.add_child(tag)

	var stage := Control.new()
	stage.size_flags_vertical = Control.SIZE_EXPAND_FILL
	stage.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(stage)
	var rays := Widgets.new()
	rays.kind = "rays"
	rays.ray_color = Color("#FFC861")
	rays.size = Vector2(1300, 1300)
	stage.add_child(rays)
	var dog := FrameAnim.new("win", 16.0)
	dog.size = Vector2(880, 880)
	stage.add_child(dog)
	var place := func():
		var c := stage.size * 0.5
		rays.position = c - rays.size * 0.5
		dog.position = c - dog.size * 0.5
	stage.resized.connect(place)
	stage.clip_contents = true

	var play_btn := UI.button("Level %d" % GameState.level, "orange", 78, Vector2(760, 180))
	play_btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	play_btn.pressed.connect(func(): play.emit())
	v.add_child(play_btn)
	v.add_child(UI.spacer(40, false))

	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 40)
	var lb := UI.button("Leaderboard", "blue", 46, Vector2(430, 125))
	lb.pressed.connect(func(): add_child(Leaderboard.new()))
	row.add_child(lb)
	var how := UI.button("How to play", "purple", 46, Vector2(430, 125))
	how.pressed.connect(_how_to)
	row.add_child(how)
	v.add_child(row)
	v.add_child(UI.spacer(22, false))
	var fb := UI.button("Send feedback", "red", 40, Vector2(420, 100))
	fb.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	fb.pressed.connect(Feedback.open)
	v.add_child(fb)
	v.add_child(UI.spacer(30, false))
	var score := UI.label("Score %d   ·   Bones today %d" % [GameState.score, GameState.bones_today], 38, Color("#A47F72"), 0, Color.WHITE, Color.TRANSPARENT, 500)
	v.add_child(score)
	var ver := UI.label("v" + Updater.current_version(), 30, Color("#C2A496"), 0, Color.WHITE, Color.TRANSPARENT, 500)
	v.add_child(ver)
	v.add_child(UI.spacer(40, false))

	UI.pop_in.call_deferred(t1, 0.0)
	UI.pop_in.call_deferred(t2, 0.12)
	UI.pop_in.call_deferred(play_btn, 0.3)

	# new version on GitHub? (the check may finish before or after this screen appears)
	if Updater.has_update():
		_offer_update.call_deferred(Updater.latest_version, Updater.notes)
	else:
		Updater.update_available.connect(func(version, _url, notes): _offer_update(version, notes))


func _offer_update(version: String, notes: String) -> void:
	if Updater.dismissed or not is_inside_tree():
		return
	var msg := "Version %s of Puppy Queens is here!" % version
	if notes != "":
		# show whole lines only, up to ~260 characters
		var shown := ""
		for line in notes.split("\n"):
			if (shown + line).length() > 260:
				shown += "..."
				break
			shown += line + "\n"
		msg += "\n\n" + shown.strip_edges()
	msg += "\n\nYour progress is kept."
	var d := Dialog.new()
	d.setup("Update!", msg, [["Update now", "orange"], ["Later", "gray"]])
	d.chosen.connect(func(i):
		if i == 0:
			Updater.open_download()
		else:
			Updater.dismissed = true)
	add_child(d)


func _how_to() -> void:
	var d := Dialog.new()
	d.setup("How to play",
		"Place exactly one pup in every row, every column and every colour.\n\nPups can't touch - not even diagonally.\n\nTap once for an X, tap the X again to clear it.\nDouble-tap a square to place a pup. Drag to paint X's.\n\nA wrong pup costs a bone and that square stays red.\nLose 3 bones and you restart.",
		[["Got it!", "orange"]])
	add_child(d)
