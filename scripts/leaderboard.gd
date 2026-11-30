extends Control
## Daily leaderboard overlay: title, countdown, streak multiplier, podium, list. Tap to continue.

const UI = preload("res://scripts/ui.gd")
const Widgets = preload("res://scripts/widgets.gd")

signal closed

const PEDESTAL := [Color("#F7C23C"), Color("#93B4EA"), Color("#F59A5A")]
const PED_KEY := ["ped_gold", "ped_blue", "ped_orange"]
const FRAME := [Color("#4F9BEA"), Color("#F0A23B"), Color("#F2B84B")]

var _timer_label: Label
var _tap_label: Label
var _t := 0.0
var _closing := false


func _ready() -> void:
	UI.full_rect(self)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.color = Color(0.1, 0.07, 0.07, 0.86)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(UI.full_rect(dim))

	var margin := MarginContainer.new()
	UI.full_rect(margin)
	margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for s in ["left", "right"]:
		margin.add_theme_constant_override("margin_" + s, 36)
	margin.add_theme_constant_override("margin_top", 140)
	margin.add_theme_constant_override("margin_bottom", 60)
	add_child(margin)
	var v := VBoxContainer.new()
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_theme_constant_override("separation", 22)
	margin.add_child(v)

	var title := UI.title("Leaderboard", 120)
	v.add_child(title)

	var pill_c := CenterContainer.new()
	pill_c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pill := UI.panel("pill_brown", 10)
	var ph := HBoxContainer.new()
	ph.add_theme_constant_override("separation", 10)
	ph.add_child(UI.tex_rect(UI.T_CLOCK, Vector2(58, 58)))
	_timer_label = UI.label("", 48, Color.WHITE, 0, Color.WHITE, Color.TRANSPARENT, 700)
	_timer_label.custom_minimum_size.x = 250
	ph.add_child(_timer_label)
	pill.add_child(ph)
	pill_c.add_child(pill)
	v.add_child(pill_c)

	var chev := Widgets.new()
	chev.kind = "chevrons"
	chev.active = GameState.multiplier()
	chev.custom_minimum_size = Vector2(880, 92)
	chev.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(chev)
	v.add_child(UI.spacer(10, false))

	var rows := GameState.leaderboard()

	# podium: 2nd, 1st, 3rd
	var podium := HBoxContainer.new()
	podium.mouse_filter = Control.MOUSE_FILTER_IGNORE
	podium.alignment = BoxContainer.ALIGNMENT_CENTER
	podium.add_theme_constant_override("separation", 0)
	for rank in [2, 1, 3]:
		if rank - 1 < rows.size():
			podium.add_child(_podium_col(rows[rank - 1], rank))
	v.add_child(podium)

	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 16)
	for i in range(3, rows.size()):
		list.add_child(_row(rows[i], i + 1))
	scroll.add_child(list)
	v.add_child(scroll)

	_tap_label = UI.label("Tap to Continue", 60, Color("#FFD866"), 0, Color.WHITE, Color.TRANSPARENT, 700)
	_tap_label.custom_minimum_size.y = 120
	v.add_child(_tap_label)
	UI.pop_in.call_deferred(title)


func _process(delta: float) -> void:
	_t += delta
	var s := GameState.seconds_to_midnight()
	_timer_label.text = "%02d:%02d:%02d" % [s / 3600, (s / 60) % 60, s % 60]
	_tap_label.modulate.a = 0.65 + 0.35 * sin(_t * 4.0)


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT and not _closing:
		_closing = true
		closed.emit()
		queue_free()


func _frame(tex: Texture2D, sz: float, col: Color) -> PanelContainer:
	var p := PanelContainer.new()
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var b := UI.box(Color("#FFF7EE"), int(sz * 0.16), 0, int(sz * 0.05), col)
	p.add_theme_stylebox_override("panel", b)
	p.add_child(UI.tex_rect(tex, Vector2(sz, sz)))
	p.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	return p


func _bone_pill(count: int, font_size: int) -> PanelContainer:
	var p := PanelContainer.new()
	var pb := UI.box(Color("#FFF8EE"), 30)
	pb.content_margin_left = 8
	pb.content_margin_right = 8
	pb.content_margin_top = 4
	pb.content_margin_bottom = 4
	p.add_theme_stylebox_override("panel", pb)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h := HBoxContainer.new()
	h.add_child(UI.tex_rect(UI.BONE, Vector2(font_size * 1.6, font_size * 1.1)))
	var l := UI.label(str(count), font_size, UI.BROWN, 0, Color.WHITE, Color.TRANSPARENT, 700)
	l.custom_minimum_size.x = font_size * 1.4
	h.add_child(l)
	p.add_child(h)
	return p


func _heart(row: Dictionary, sz: float, count_color: Color) -> Control:
	var v := VBoxContainer.new()
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_theme_constant_override("separation", -6)
	var hw := Widgets.new()
	hw.kind = "heart"
	hw.mouse_filter = Control.MOUSE_FILTER_STOP
	hw.custom_minimum_size = Vector2(sz, sz)
	hw.liked = int(GameState.likes.get(row.name, 0)) > 0
	var cl := UI.label(str(row.likes), int(sz * 0.5), count_color)
	hw.tapped.connect(func():
		var was: bool = hw.liked
		GameState.toggle_like(row.name)
		hw.liked = not was
		row.likes += -1 if was else 1
		cl.text = str(row.likes)
		hw.pivot_offset = hw.size * 0.5
		var tw := hw.create_tween()
		tw.tween_property(hw, "scale", Vector2(1.35, 1.35), 0.1)
		tw.tween_property(hw, "scale", Vector2.ONE, 0.15)
		hw.queue_redraw())
	v.add_child(hw)
	v.add_child(cl)
	return v


func _status_pill(text: String, font_size: int) -> PanelContainer:
	var live := text.ends_with("now")
	var p := UI.panel("pill_green" if live else "pill_tan", 2)
	var l := UI.label(text, font_size, Color.WHITE if live else Color("#7B5A4E"), 0, Color.WHITE, Color.TRANSPARENT, 600)
	l.custom_minimum_size.x = font_size * 5.5
	p.add_child(l)
	p.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	return p


func _podium_col(row: Dictionary, rank: int) -> Control:
	var first := rank == 1
	var col := VBoxContainer.new()
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	col.alignment = BoxContainer.ALIGNMENT_END
	col.add_theme_constant_override("separation", -14)
	col.custom_minimum_size.x = 340 if first else 300
	var fr := _frame(UI.avatar(row.avatar), 190.0 if first else 160.0, FRAME[rank - 1])
	fr.z_index = 1
	col.add_child(fr)
	var ped := PanelContainer.new()
	ped.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var b: StyleBoxTexture = UI.candy(PED_KEY[rank - 1]).duplicate()
	b.content_margin_top = 34
	b.content_margin_bottom = 34
	ped.add_theme_stylebox_override("panel", b)
	ped.custom_minimum_size.y = 400 if first else 340
	var inner := VBoxContainer.new()
	inner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	inner.add_theme_constant_override("separation", 12)
	var rank_l := UI.label(str(rank), 70, Color.WHITE, 12, PEDESTAL[rank - 1].darkened(0.35), Color.TRANSPARENT, 700)
	inner.add_child(rank_l)
	var name_l := UI.label(row.name, 44, Color("#FFF") if not row.me else Color("#FFF3B0"), 10, PEDESTAL[rank - 1].darkened(0.45), Color.TRANSPARENT, 700)
	inner.add_child(name_l)
	var h := HBoxContainer.new()
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_child(_bone_pill(row.bones, 38))
	h.add_child(_heart(row, 64, Color.WHITE))
	inner.add_child(h)
	inner.add_child(_status_pill(row.status, 28))
	ped.add_child(inner)
	col.add_child(ped)
	return col


func _row(row: Dictionary, rank: int) -> Control:
	var p := PanelContainer.new()
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var b: StyleBox = UI.candy("panel_cream").duplicate() if not row.me else UI.box(UI.CREAM, 24, 0, 6, UI.ORANGE)
	b.content_margin_left = 24
	b.content_margin_right = 24
	b.content_margin_top = 14
	b.content_margin_bottom = 20
	p.add_theme_stylebox_override("panel", b)
	var h := HBoxContainer.new()
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_theme_constant_override("separation", 22)
	var rl := UI.label(str(rank), 54, UI.BROWN, 0, Color.WHITE, Color.TRANSPARENT, 700)
	rl.custom_minimum_size.x = 64
	h.add_child(rl)
	h.add_child(_frame(UI.avatar(row.avatar), 110.0, Color("#E06B5B") if rank % 2 == 0 else Color("#5FA8E8")))
	var nv := VBoxContainer.new()
	nv.mouse_filter = Control.MOUSE_FILTER_IGNORE
	nv.alignment = BoxContainer.ALIGNMENT_CENTER
	var nl := UI.label(row.name, 48, UI.BROWN, 0, Color.WHITE, Color.TRANSPARENT, 600)
	nl.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	nv.add_child(nl)
	var sp := _status_pill(row.status, 26)
	sp.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	nv.add_child(sp)
	nv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(nv)
	var bp := _bone_pill(row.bones, 44)
	bp.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(bp)
	h.add_child(_heart(row, 70, UI.BROWN))
	p.add_child(h)
	return p
