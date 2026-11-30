extends Control
## In-level screen: top bar, bone lives, rules, colour header, board, power-up buttons.

const UI = preload("res://scripts/ui.gd")
const Board = preload("res://scripts/board.gd")
const IconButton = preload("res://scripts/icon_button.gd")
const Widgets = preload("res://scripts/widgets.gd")
const WinOverlay = preload("res://scripts/win_overlay.gd")
const Leaderboard = preload("res://scripts/leaderboard.gd")
const Dialog = preload("res://scripts/dialog.gd")
const LoseOverlay = preload("res://scripts/lose_overlay.gd")
const Feedback = preload("res://scripts/feedback.gd")

signal go_home

const MAX_BONES := 3

var board: Board
var header: Widgets
var level_label: Label
var score_label: Label
var bone_icons: Array = []
var btn_paw: IconButton
var btn_hint: IconButton
var btn_sniff: IconButton

var level_data: Dictionary
var mistakes := 0
var started_at := 0.0
var _shown_score := 0.0


func _ready() -> void:
	UI.full_rect(self)
	add_child(UI.background())

	var margin := MarginContainer.new()
	UI.full_rect(margin)
	for side in ["left", "right"]:
		margin.add_theme_constant_override("margin_" + side, 20)
	margin.add_theme_constant_override("margin_top", 50)
	margin.add_theme_constant_override("margin_bottom", 40)
	add_child(margin)

	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 0)
	margin.add_child(col)

	# --- top bar
	var top := HBoxContainer.new()
	top.custom_minimum_size.y = 140
	var back := _icon_btn("back", null, 120)
	back.pressed.connect(func(): go_home.emit())
	top.add_child(back)
	top.add_child(UI.spacer())
	var lv_box := _stat("Level")
	level_label = lv_box.get_child(1)
	top.add_child(lv_box)
	top.add_child(UI.spacer(0, true))
	top.add_child(UI.spacer(0, true))
	var sc_box := _stat("Score")
	score_label = sc_box.get_child(1)
	top.add_child(sc_box)
	top.add_child(UI.spacer())
	var gear := _icon_btn("gear", null, 120)
	gear.pressed.connect(_open_settings)
	top.add_child(gear)
	col.add_child(top)
	col.add_child(UI.spacer(18, false))

	# --- bones (lives)
	var bones_center := CenterContainer.new()
	var bones_panel := UI.panel("panel_white", 10)
	var bones_row := HBoxContainer.new()
	bones_row.add_theme_constant_override("separation", 6)
	for i in MAX_BONES:
		var t := UI.tex_rect(UI.BONE, Vector2(110, 76))
		bone_icons.append(t)
		bones_row.add_child(t)
	bones_panel.add_child(bones_row)
	bones_center.add_child(bones_panel)
	col.add_child(bones_center)
	col.add_child(UI.spacer(26, false))

	# --- rules
	var rules := UI.panel("panel_white", 12)
	var rules_row := HBoxContainer.new()
	rules_row.add_theme_constant_override("separation", 10)
	for r in [["color", "1 Pup per\ncolour"], ["rowcol", "1 Pup per\nrow & column"], ["touch", "Pups cannot\ntouch"]]:
		var card := PanelContainer.new()
		var cb := UI.box(Color("#FCF3EC"), 18)
		cb.content_margin_left = 10
		cb.content_margin_right = 6
		cb.content_margin_top = 8
		cb.content_margin_bottom = 8
		card.add_theme_stylebox_override("panel", cb)
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 10)
		var icon := Widgets.new()
		icon.kind = "rule"
		icon.rule = r[0]
		icon.custom_minimum_size = Vector2(78, 78)
		h.add_child(icon)
		var l := UI.label(r[1], 28, Color("#9A6A5E"), 0, Color.WHITE, Color.TRANSPARENT, 500)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		h.add_child(l)
		card.add_child(h)
		rules_row.add_child(card)
	rules.add_child(rules_row)
	col.add_child(rules)
	col.add_child(UI.spacer(30))

	# --- header + board
	header = Widgets.new()
	header.kind = "header"
	header.custom_minimum_size.y = 104
	col.add_child(header)
	var aspect := AspectRatioContainer.new()
	aspect.ratio = 1.0
	aspect.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	aspect.custom_minimum_size.y = 1040
	board = Board.new()
	aspect.add_child(board)
	col.add_child(aspect)
	col.add_child(UI.spacer(30))

	# --- power-ups
	var bottom := HBoxContainer.new()
	bottom.alignment = BoxContainer.ALIGNMENT_CENTER
	bottom.add_theme_constant_override("separation", 90)
	btn_paw = _icon_btn("tex", UI.DOG_WINK, 170)
	btn_paw.tex_scale = 0.8
	btn_paw.pressed.connect(_use_paw)
	btn_hint = _icon_btn("tex", UI.BULB, 170)
	btn_hint.tex_scale = 0.62
	btn_hint.pressed.connect(_use_hint)
	btn_sniff = _icon_btn("tex", UI.avatar("husky"), 170)
	btn_sniff.pressed.connect(_use_sniff)
	for b in [btn_paw, btn_hint, btn_sniff]:
		bottom.add_child(b)
	col.add_child(bottom)
	col.add_child(UI.spacer(20, false))

	board.dog_placed.connect(_on_dog_placed)
	board.solved.connect(_on_solved)
	board.changed.connect(_refresh_header)

	start_level()


func _icon_btn(kind: String, tex: Texture2D, sz: float) -> IconButton:
	var b := IconButton.new()
	b.kind = kind
	b.tex = tex
	b.custom_minimum_size = Vector2(sz, sz)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return b


func _stat(title: String) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", -8)
	v.add_child(UI.label(title, 42, Color("#8C5F5F"), 0, Color.WHITE, Color.TRANSPARENT, 500))
	v.add_child(UI.label("0", 60, UI.BROWN_DARK, 0, Color.WHITE, Color.TRANSPARENT, 700))
	return v


func start_level() -> void:
	level_data = GameState.get_level(GameState.level)
	board.setup(level_data, GameState.colors_for_level(GameState.level, level_data.n))
	header.colors = board.colors
	mistakes = 0
	started_at = Time.get_ticks_msec() / 1000.0
	level_label.text = str(GameState.level)
	_shown_score = GameState.score
	score_label.text = str(GameState.score)
	_refresh_bones()
	_refresh_buttons()
	_refresh_header()
	board.modulate.a = 0.0
	create_tween().tween_property(board, "modulate:a", 1.0, 0.35)


func _refresh_header() -> void:
	var d: Array = []
	for g in board.n:
		d.append(board.region_done(g))
	header.done = d
	header.queue_redraw()


func _refresh_bones() -> void:
	for i in MAX_BONES:
		var lost := i >= MAX_BONES - mistakes
		bone_icons[i].modulate = Color(0.3, 0.25, 0.25, 0.35) if lost else Color.WHITE


func _refresh_buttons() -> void:
	btn_paw.set_badge(GameState.paws)
	btn_paw.disabled = GameState.paws <= 0
	btn_hint.set_badge(GameState.hints)
	btn_hint.disabled = GameState.hints <= 0
	if GameState.sniff_unlocked():
		btn_sniff.lock_text = ""
		btn_sniff.set_badge(GameState.sniffs)
		btn_sniff.disabled = GameState.sniffs <= 0
	else:
		btn_sniff.lock_text = "Lv.%d" % GameState.SNIFF_LEVEL
		btn_sniff.badge = -1
		btn_sniff.disabled = true
	for b in [btn_paw, btn_hint, btn_sniff]:
		b.queue_redraw()


func _use_paw() -> void:
	if GameState.paws <= 0 or board.locked:
		return
	if board.auto_mark() > 0:
		GameState.paws -= 1
		GameState.save_game()
	else:
		_toast("Place a pup first - then I'll sniff out the blocked squares!")
	_refresh_buttons()


func _use_hint() -> void:
	if GameState.hints <= 0 or board.locked:
		return
	if board.hint():
		GameState.hints -= 1
		GameState.save_game()
	_refresh_buttons()


func _use_sniff() -> void:
	if not GameState.sniff_unlocked() or GameState.sniffs <= 0 or board.locked:
		return
	if board.sniff_row():
		GameState.sniffs -= 1
		GameState.save_game()
	_refresh_buttons()


func _on_dog_placed(ok: bool) -> void:
	if ok:
		return
	mistakes += 1
	Input.vibrate_handheld(60)
	_refresh_bones()
	var t: Control = bone_icons[MAX_BONES - mistakes]
	t.pivot_offset = t.size * 0.5
	var tw := create_tween()
	tw.tween_property(t, "scale", Vector2(1.4, 1.4), 0.1)
	tw.tween_property(t, "scale", Vector2.ONE, 0.15)
	if mistakes >= MAX_BONES:
		board.locked = true
		GameState.register_loss()
		await get_tree().create_timer(0.8).timeout
		var lose := LoseOverlay.new()
		lose.retry.connect(start_level)
		lose.home.connect(func(): go_home.emit())
		add_child(lose)


func _on_solved() -> void:
	var secs := Time.get_ticks_msec() / 1000.0 - started_at
	var mult := GameState.multiplier()
	var finished_level := GameState.level
	var pts := GameState.register_win(level_data.n, secs, mistakes)
	board.celebrate()
	var tw := create_tween()
	tw.tween_method(func(v: float): score_label.text = str(int(v)), _shown_score, float(GameState.score), 1.0)
	await get_tree().create_timer(1.3).timeout
	var win := WinOverlay.new()
	win.setup(finished_level, mistakes, pts, mult)
	add_child(win)
	win.next_pressed.connect(func():
		win.queue_free()
		var lb := Leaderboard.new()
		add_child(lb)
		lb.closed.connect(func():
			lb.queue_free()
			start_level()))


func _open_settings() -> void:
	var dlg := Dialog.new()
	dlg.setup("Settings", "Level %d" % GameState.level,
		[["Restart level", "orange"], ["Sound: %s" % ("On" if GameState.sound else "Off"), "green"],
		["Send feedback", "red"], ["Leaderboard", "blue"], ["Home", "purple"], ["Close", "gray"]])
	dlg.chosen.connect(_on_settings_choice)
	add_child(dlg)


func _on_settings_choice(i: int) -> void:
	if i == 0:
		start_level()
	elif i == 1:
		GameState.sound = not GameState.sound
		GameState.save_game()
		Sfx.stop_all()
		_toast("Sound " + ("on" if GameState.sound else "off"))
	elif i == 2:
		Feedback.open()
	elif i == 3:
		add_child(Leaderboard.new())
	elif i == 4:
		go_home.emit()


func _toast(text: String) -> void:
	var p := PanelContainer.new()
	var tb := UI.box(Color(0.25, 0.15, 0.12, 0.92), 34, 16)
	tb.set_content_margin_all(26)
	p.add_theme_stylebox_override("panel", tb)
	var l := UI.label(text, 34, Color.WHITE)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = 800
	p.add_child(l)
	add_child(p)
	p.position = Vector2((size.x - 850) * 0.5, size.y * 0.42)
	p.modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(p, "modulate:a", 1.0, 0.2)
	tw.tween_interval(1.8)
	tw.tween_property(p, "modulate:a", 0.0, 0.3)
	tw.tween_callback(p.queue_free)
