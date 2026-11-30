extends Control
## Multi-purpose drawn widget: header strip of coloured dog silhouettes, rule mini-icons,
## sunburst rays, multiplier chevrons, heart button. Select with `kind`.

const UI = preload("res://scripts/ui.gd")

signal tapped

var kind := ""
# header
var colors: Array = []
var done: Array = []
# rule icon: "color", "rowcol", "touch"
var rule := ""
# rays
var ray_color := Color(1.0, 0.85, 0.3)
# chevrons
var active := 1
# heart
var liked := false
var _spin := 0.0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _process(delta: float) -> void:
	if kind == "rays":
		_spin += delta * 0.25
		queue_redraw()


func _gui_input(e: InputEvent) -> void:
	if kind == "heart" and e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		tapped.emit()
		accept_event()


func _draw() -> void:
	match kind:
		"header":
			_draw_header()
		"rule":
			_draw_rule()
		"rays":
			_draw_rays()
		"chevrons":
			_draw_chevrons()
		"heart":
			var hs := minf(size.x, size.y)
			draw_texture_rect(UI.T_HEART if liked else UI.T_HEART_EMPTY, Rect2((size - Vector2(hs, hs)) * 0.5, Vector2(hs, hs)), false)


func _draw_header() -> void:
	var count := colors.size()
	if count == 0:
		return
	var ic := minf(size.y * 0.8, size.x * 0.84 / count)
	var w := ic * count + ic * 0.7
	var tab := UI.box(Color.WHITE, int(size.y * 0.45))
	tab.corner_radius_bottom_left = 0
	tab.corner_radius_bottom_right = 0
	tab.shadow_color = Color(0.35, 0.2, 0.1, 0.10)
	tab.shadow_size = 12
	tab.shadow_offset = Vector2(0, -2)
	draw_style_box(tab, Rect2((size.x - w) * 0.5, 0, w, size.y + 4))
	for g in count:
		var r := Rect2((size.x - ic * count) * 0.5 + g * ic, size.y - ic - size.y * 0.05, ic, ic)
		if g < done.size() and done[g]:
			draw_texture_rect(UI.DOG_FACE, r.grow(ic * 0.04), false)
		else:
			draw_texture_rect(UI.DOG_MASK, r.grow(-ic * 0.08).grow_individual(0, 0, 0, 0), false, Color(colors[g], 1.0))


func _draw_rule() -> void:
	var s := minf(size.x, size.y)
	var cs := s / 3.0
	var g := cs * 0.1
	var o := (size - Vector2(s, s)) * 0.5
	var dog := 4
	var xs: Array = []
	var shade: Array = []
	match rule:
		"color":
			xs = [0, 1, 2, 3, 6]
			shade = [5, 7, 8]
		"rowcol":
			xs = [1, 3, 5, 7]
		"touch":
			xs = [0, 1, 2, 3, 5, 6, 7, 8]
	for i in 9:
		var r := Rect2(o + Vector2((i % 3) * cs + g * 0.5, (i / 3) * cs + g * 0.5), Vector2(cs - g, cs - g))
		var col := Color("#EBC9B4") if shade.has(i) else Color("#F6E2D3")
		if xs.has(i) or i == dog:
			col = Color("#C89A80")
		var cb := UI.box(col, int(r.size.x * 0.18))
		draw_style_box(cb, r)
		if xs.has(i):
			draw_texture_rect(UI.T_X_FLAT, r.grow(-r.size.x * 0.1), false)
		if i == dog:
			draw_texture_rect(UI.DOG_FACE, r.grow(r.size.x * 0.12), false)


func _draw_rays() -> void:
	var c := size * 0.5
	var rad := maxf(size.x, size.y) * 0.75
	for k in 18:
		var a0 := _spin + TAU * k / 18.0
		var a1 := a0 + TAU / 36.0
		var pts := PackedVector2Array([c, c + Vector2.from_angle(a0) * rad, c + Vector2.from_angle(a1) * rad])
		var cols := PackedColorArray([Color(ray_color, 0.55), Color(ray_color, 0.0), Color(ray_color, 0.0)])
		draw_polygon(pts, cols)
	for i in 10:
		var t := i / 10.0
		draw_circle(c, rad * 0.45 * (1.0 - t), Color(ray_color, 0.05 + t * 0.05))


func _draw_chevrons() -> void:
	var count := 5
	var h := size.y
	var seg := size.x / count
	var tip := h * 0.32
	for i in count:
		var x0 := i * seg
		var x1 := x0 + seg
		var pts := PackedVector2Array()
		if i == 0:
			pts.append(Vector2(x0 + h * 0.5, 0))
		else:
			pts.append(Vector2(x0, 0))
		pts.append(Vector2(x1, 0))
		if i < count - 1:
			pts.append(Vector2(x1 + tip, h * 0.5))
		pts.append(Vector2(x1, h))
		if i == 0:
			pts.append(Vector2(x0 + h * 0.5, h))
			for k in range(1, 12):
				var ang := PI * 0.5 + PI * k / 12.0
				pts.append(Vector2(x0 + h * 0.5, h * 0.5) + Vector2.from_angle(ang) * h * 0.5)
		else:
			pts.append(Vector2(x0, h))
			pts.append(Vector2(x0 + tip, h * 0.5))
		if i == count - 1:
			pts = PackedVector2Array([Vector2(x0, 0), Vector2(x1 - h * 0.5, 0)])
			for k in range(0, 13):
				var ang2 := -PI * 0.5 + PI * k / 12.0
				pts.append(Vector2(x1 - h * 0.5, h * 0.5) + Vector2.from_angle(ang2) * h * 0.5)
			pts.append(Vector2(x0, h))
			pts.append(Vector2(x0 + tip, h * 0.5))
		var on := (i + 1) == active
		draw_colored_polygon(pts, UI.GREEN if on else Color("#FBE3C8"))
		var pts2 := pts.duplicate()
		pts2.append(pts[0])
		draw_polyline(pts2, Color("#6B3A2A", 0.5), 3.0, true)
		var fs := int(h * 0.5)
		draw_string(UI.font(), Vector2(x0 + tip * 0.5, h * 0.5 + fs * 0.36), "x%d" % (i + 1), HORIZONTAL_ALIGNMENT_CENTER, seg, fs,
			Color.WHITE if on else Color("#C77A3A"))
