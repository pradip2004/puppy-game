extends BaseButton
## Glossy round button with an icon texture, optional red badge and lock state.

const UI = preload("res://scripts/ui.gd")

var kind := "tex"           # "back", "gear", "tex"
var tex: Texture2D
var badge := -1
var lock_text := ""         # e.g. "Lv.21" -> locked look
var tex_scale := 0.66


func _init() -> void:
	focus_mode = Control.FOCUS_NONE
	button_down.connect(func():
		Sfx.play("click")
		_squash(0.9))
	button_up.connect(func(): _squash(1.0))


func _squash(s: float) -> void:
	pivot_offset = size * 0.5
	create_tween().tween_property(self, "scale", Vector2(s, s), 0.1).set_trans(Tween.TRANS_BACK)


func set_badge(v: int) -> void:
	badge = v
	queue_redraw()


func _draw() -> void:
	var s := minf(size.x, size.y)
	var c := size * 0.5
	var full := Rect2(c - Vector2(s, s) * 0.5 / 0.84, Vector2(s, s) / 0.84)   # circle is 84% of texture
	draw_texture_rect(UI.T_CIRCLE, full, false)
	var icon_c := c + Vector2(0, -s * 0.02)
	if lock_text != "":
		var f := UI.font(700)
		var fs := int(s * 0.21)
		draw_string(f, Vector2(0, icon_c.y + fs * 0.36), lock_text, HORIZONTAL_ALIGNMENT_CENTER, size.x, fs, Color("#B19C95"))
		var ls := s * 0.34
		draw_texture_rect(UI.T_LOCK, Rect2(c + Vector2(s * 0.32 - ls * 0.5, -s * 0.5 - ls * 0.3), Vector2(ls, ls)), false)
		return
	var icon: Texture2D = tex
	var k := tex_scale
	if kind == "back":
		icon = UI.T_BACK
		k = 0.6
	elif kind == "gear":
		icon = UI.T_GEAR
		k = 0.58
	if icon:
		var d := Vector2(s, s) * k
		var tint := Color.WHITE if not disabled else Color(1, 1, 1, 0.45)
		draw_texture_rect(icon, Rect2(icon_c - d * 0.5, d), false, tint)
	if badge >= 0:
		var br := s * 0.17
		var bc := c + Vector2(s * 0.36, -s * 0.38)
		draw_texture_rect(UI.T_BADGE, Rect2(bc - Vector2(br, br) / 0.84, Vector2(br, br) * 2 / 0.84), false)
		var f2 := UI.font(700)
		var fs2 := int(br * 1.25)
		draw_string(f2, Vector2(bc.x - br, bc.y + fs2 * 0.36), str(badge), HORIZONTAL_ALIGNMENT_CENTER, br * 2.0, fs2, Color.WHITE)
