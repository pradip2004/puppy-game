extends Control
## The puzzle grid.
##   tap an empty square   -> paints a brush-stroke X
##   tap an X              -> wipes the X away
##   double-tap any square -> places a pup (checked against the solution immediately)
##   tap a pup             -> removes it
##   drag                  -> paints X's (or wipes them, if the drag started on an X)
## A wrong pup costs a bone and leaves the square locked red with an X - it can't be changed.
## Squares press down like piano keys while touched.

const UI = preload("res://scripts/ui.gd")

signal dog_placed(ok: bool)
signal solved
signal changed

enum { EMPTY, XM, DOG, WRONG }

const DOUBLE_TAP_SEC := 0.32
const STROKE_SEC := 0.085
const WRONG_COLOR := Color("#E8383D")

var n := 5
var regions: Array = []
var solution: Array = []
var colors: Array = []
var state: Array = []
var locked := false
var given := {}       # cell -> true for the starter pup placed at level start (can't be removed)

var _pops := {}       # cell -> start time (pup pop-in)
var _wrong := {}      # cell -> start time (shake + flash)
var _sparkle := {}    # cell -> start time
var _paint_t := {}    # cell -> start time (brush stroke draw-in)
var _erase_t := {}    # cell -> start time (X fading out)
var _key_down := {}   # cell -> true while the finger is on it
var _key_up := {}     # cell -> release time (spring back)
var _celebrate_t := -1.0
var _press_cell := -1
var _press_state := EMPTY
var _dragging := false
var _last_tap_cell := -1
var _last_tap_time := -10.0
var _cell_box := StyleBoxFlat.new()
var _panel_box: StyleBox
var _strokes_a: Array = []
var _strokes_b: Array = []


func _init() -> void:
	_cell_box.anti_aliasing = true
	_cell_box.corner_detail = 10
	_cell_box.anti_aliasing_size = 1.0
	var pb := UI.box(Color.WHITE, 30)
	pb.shadow_color = Color(0.45, 0.28, 0.18, 0.08)
	pb.shadow_size = 18
	pb.shadow_offset = Vector2(0, 6)
	_panel_box = pb
	for k in 3:
		_strokes_a.append(load("res://assets/ui/x_brush_a%d.png" % k))
		_strokes_b.append(load("res://assets/ui/x_brush_b%d.png" % k))
	mouse_filter = Control.MOUSE_FILTER_STOP


func setup(level: Dictionary, cols: Array) -> void:
	n = level.n
	regions = level.regions
	solution = level.solution
	colors = cols
	state = []
	state.resize(n * n)
	state.fill(EMPTY)
	for d in [_pops, _wrong, _sparkle, _paint_t, _erase_t, _key_down, _key_up]:
		d.clear()
	_celebrate_t = -1.0
	_last_tap_cell = -1
	given.clear()
	locked = false
	_place_starter()
	queue_redraw()


## If no colour has just 1 or 2 squares there is no obvious first move, so start the player
## off with one locked pup in the smallest colour region.
func _place_starter() -> void:
	var sizes := {}
	for i in n * n:
		sizes[regions[i]] = int(sizes.get(regions[i], 0)) + 1
	var smallest := -1
	for g in sizes:
		if smallest == -1 or sizes[g] < sizes[smallest] or (sizes[g] == sizes[smallest] and g < smallest):
			smallest = g
	if sizes[smallest] <= 2:
		return
	for r in n:
		var i: int = r * n + int(solution[r])
		if regions[i] == smallest:
			state[i] = DOG
			given[i] = true
			_pops[i] = _now() + 0.35
			_sparkle[i] = _now() + 0.35
			return


func _now() -> float:
	return Time.get_ticks_msec() / 1000.0


func _gap() -> float:
	return size.x * 0.008


func cell_rect(i: int) -> Rect2:
	var pad := size.x * 0.022
	var g := _gap()
	var s := (size.x - pad * 2.0 - g * (n - 1)) / n
	return Rect2(pad + (i % n) * (s + g), pad + (i / n) * (s + g), s, s)


func cell_at(p: Vector2) -> int:
	for i in n * n:
		if cell_rect(i).grow(_gap() * 0.5).has_point(p):
			return i
	return -1


# ---------------------------------------------------------------- drawing
## 0 = resting, 1 = fully pressed. Release springs back with a small overshoot.
func _press_amount(i: int, now: float) -> float:
	if _key_down.has(i):
		return 1.0
	if _key_up.has(i):
		var t: float = (now - _key_up[i]) / 0.28
		if t >= 1.0:
			return 0.0
		return cos(t * PI * 1.5) * (1.0 - t)        # 1 -> -0.3 overshoot -> 0
	return 0.0


func _draw() -> void:
	draw_style_box(_panel_box, Rect2(Vector2.ZERO, size))
	if state.is_empty():
		return
	var now := _now()
	var rects: Array = []
	rects.resize(n * n)
	for i in n * n:
		var r := cell_rect(i)
		var col: Color = colors[regions[i]]
		if _wrong.has(i):
			var t: float = now - _wrong[i]
			var k := maxf(0.0, 1.0 - t / 0.5)
			r.position.x += sin(t * 55.0) * r.size.x * 0.08 * k
		if _celebrate_t >= 0.0:
			var t2: float = now - _celebrate_t - ((i / n) + (i % n)) * 0.045
			if t2 > 0.0 and t2 < 0.5:
				var w := sin(t2 / 0.5 * PI)
				r.position.y -= w * r.size.y * 0.16
				col = col.lightened(0.3 * w)
		# piano-key press: the key sinks, shrinks a touch and darkens; a darker "side" shows above
		var p := _press_amount(i, now)
		if p != 0.0:
			var sink := r.size.y * 0.06 * p
			var shrink := r.size.x * 0.035 * p
			_cell_box.bg_color = col.darkened(0.28)
			_cell_box.set_corner_radius_all(int(r.size.x * 0.16))
			if p > 0.0:
				draw_style_box(_cell_box, r)                       # the key bed
			r = r.grow(-shrink)
			r.position.y += sink
			col = col.darkened(0.1 * maxf(p, 0.0))
		rects[i] = r
		_cell_box.bg_color = col
		_cell_box.set_corner_radius_all(int(r.size.x * 0.16))
		draw_style_box(_cell_box, r)
	# marks + pups (after all tiles so fluffy pups can overlap neighbours)
	for i in n * n:
		var r: Rect2 = rects[i]
		match state[i]:
			XM, WRONG:
				_draw_brush_x(i, r, now, 1.0)
			EMPTY:
				if _erase_t.has(i):
					var a: float = 1.0 - (now - _erase_t[i]) / 0.18
					if a > 0.0:
						_draw_brush_x(i, r, now, a)
			DOG:
				var sc := 1.0
				if _pops.has(i):
					if now < _pops[i]:
						continue          # starter pup waits for the board to fade in
					var t3: float = clampf((now - _pops[i]) / 0.4, 0.0, 1.0)
					sc = (1.0 + 0.3 * sin(t3 * PI) * (1.0 - t3)) * clampf(t3 * 3.0, 0.3, 1.0)
				var tint := Color(1, 0.55, 0.55) if _wrong.has(i) else Color.WHITE
				var d := r.size * 1.02 * sc
				draw_texture_rect(UI.DOG_FACE, Rect2(r.get_center() - d * 0.5 + Vector2(0, -r.size.y * 0.04), d), false, tint)
		if _sparkle.has(i):
			var t4: float = now - _sparkle[i]
			if t4 < 0.0:
				continue
			var a2 := maxf(0.0, 1.0 - t4 / 0.9)
			for k in 6:
				var ang := TAU * k / 6.0 + t4 * 2.5
				var pp := r.get_center() + Vector2.from_angle(ang) * r.size.x * (0.3 + t4 * 0.55)
				var ss := r.size.x * 0.32 * a2
				draw_texture_rect(UI.T_SPARKLE, Rect2(pp - Vector2(ss, ss) * 0.5, Vector2(ss, ss)), false, Color(1, 1, 1, a2))


## Two brush strokes; while being painted they are revealed along the stroke direction.
func _draw_brush_x(i: int, r: Rect2, now: float, alpha: float) -> void:
	var v := (i * 7 + i / n) % 3
	var ta: Texture2D = _strokes_a[v]
	var tb: Texture2D = _strokes_b[v]
	var xr := r.grow(r.size.x * 0.02)
	var mod := Color(1, 1, 1, 0.96 * alpha)
	if state[i] == WRONG:
		mod = Color(WRONG_COLOR, alpha)     # mistake: red brush X on the normal colour
	var pa := 1.0
	var pb := 1.0
	if _paint_t.has(i):
		var t: float = now - _paint_t[i]
		pa = clampf(t / STROKE_SEC, 0.0, 1.0)
		pb = clampf((t - STROKE_SEC * 0.8) / STROKE_SEC, 0.0, 1.0)
	_reveal(ta, xr, pa, false, mod)
	_reveal(tb, xr, pb, true, mod)


func _reveal(tex: Texture2D, dst: Rect2, p: float, from_right: bool, mod: Color) -> void:
	if p <= 0.0:
		return
	var ts := tex.get_size()
	var lo := 0.18          # strokes live roughly between 18% and 82% of the texture
	var frac := lo + (1.0 - 2.0 * lo) * p if p < 1.0 else 1.0
	if not from_right:
		draw_texture_rect_region(tex, Rect2(dst.position, Vector2(dst.size.x * frac, dst.size.y)),
			Rect2(Vector2.ZERO, Vector2(ts.x * frac, ts.y)), mod)
	else:
		var off := 1.0 - frac
		draw_texture_rect_region(tex, Rect2(dst.position + Vector2(dst.size.x * off, 0), Vector2(dst.size.x * frac, dst.size.y)),
			Rect2(Vector2(ts.x * off, 0), Vector2(ts.x * frac, ts.y)), mod)


func _process(_delta: float) -> void:
	var now := _now()
	var busy := not _key_down.is_empty()
	for pair in [[_pops, 0.45], [_sparkle, 0.9], [_paint_t, 0.3], [_erase_t, 0.2], [_key_up, 0.3]]:
		var d: Dictionary = pair[0]
		for i in d.keys():
			if now - d[i] > pair[1]:
				d.erase(i)
			busy = true
	for i in _wrong.keys():
		if now - _wrong[i] > 0.55:
			_wrong.erase(i)
			if state[i] == DOG:
				state[i] = WRONG          # locked red square with an X
				_paint_t[i] = now
				changed.emit()
		busy = true
	if _celebrate_t >= 0.0:
		busy = true
		if now - _celebrate_t > 2.0:
			_celebrate_t = -1.0
	if busy:
		queue_redraw()


# ---------------------------------------------------------------- input
func _key_press(i: int) -> void:
	if i < 0:
		return
	_key_down[i] = true
	_key_up.erase(i)
	Sfx.play("key", 0.08)
	queue_redraw()


func _key_release(i: int) -> void:
	if _key_down.has(i):
		_key_down.erase(i)
		_key_up[i] = _now()
		queue_redraw()


func _gui_input(e: InputEvent) -> void:
	if locked:
		return
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			_press_cell = cell_at(e.position)
			_dragging = false
			if _press_cell >= 0:
				_press_state = state[_press_cell]
				_key_press(_press_cell)
		else:
			for i in _key_down.keys():
				_key_release(i)
			if _press_cell >= 0 and not _dragging:
				_tap(_press_cell)
			_press_cell = -1
			_dragging = false
		accept_event()
	elif e is InputEventMouseMotion and _press_cell >= 0 and (e.button_mask & MOUSE_BUTTON_MASK_LEFT):
		var c := cell_at(e.position)
		if c < 0:
			return
		if not _dragging and c != _press_cell and (_press_state == EMPTY or _press_state == XM):
			_dragging = true
			_paint(_press_cell)
		if _dragging and not _key_down.has(c):
			for k in _key_down.keys():
				_key_release(k)
			_key_press(c)
			_paint(c)
		accept_event()


func _set_x(i: int) -> void:
	state[i] = XM
	_paint_t[i] = _now()
	_erase_t.erase(i)
	Sfx.play("brush", 0.12)


func _clear_x(i: int) -> void:
	state[i] = EMPTY
	_erase_t[i] = _now()
	Sfx.play("erase", 0.1)


func _paint(i: int) -> void:
	if _press_state == EMPTY and state[i] == EMPTY:
		_set_x(i)
	elif _press_state == XM and state[i] == XM:
		_clear_x(i)
	else:
		return
	queue_redraw()
	changed.emit()


func _tap(i: int) -> void:
	if given.has(i):
		_pops[i] = _now()          # starter pup: just a happy bounce, it can't be removed
		Sfx.play("pup", 0.06, -6.0)
		queue_redraw()
		return
	if state[i] == WRONG:
		Sfx.play("wrong", 0.0, -12.0)
		_wrong_nudge(i)
		return
	var now := _now()
	var is_double := i == _last_tap_cell and now - _last_tap_time <= DOUBLE_TAP_SEC
	_last_tap_cell = i
	_last_tap_time = now
	if is_double and state[i] != DOG:
		_last_tap_cell = -1     # a third quick tap starts fresh
		_paint_t.erase(i)
		_erase_t.erase(i)
		_try_dog(i)
	else:
		match state[i]:
			EMPTY:
				_set_x(i)
			XM:
				_clear_x(i)
			DOG:
				if not _wrong.has(i):
					state[i] = EMPTY
					_last_tap_cell = -1
					Sfx.play("erase")
	queue_redraw()
	changed.emit()


func _wrong_nudge(i: int) -> void:
	# small shake to show the red square is locked
	_wrong[i] = _now() - 0.25
	queue_redraw()


func _try_dog(i: int) -> void:
	state[i] = DOG
	if int(solution[i / n]) == i % n:
		_pops[i] = _now()
		Sfx.play("pup", 0.06)
		dog_placed.emit(true)
		_check_solved()
	else:
		_wrong[i] = _now()
		Sfx.play("wrong")
		dog_placed.emit(false)


func _check_solved() -> void:
	var dogs := 0
	for i in n * n:
		if state[i] == DOG and not _wrong.has(i):
			dogs += 1
	if dogs == n:
		locked = true
		solved.emit()


# ---------------------------------------------------------------- helpers / power-ups
func region_done(g: int) -> bool:
	for i in n * n:
		if regions[i] == g and state[i] == DOG and not _wrong.has(i):
			return true
	return false


func _blocked_by(d: int, i: int) -> bool:
	var dr := absi(d / n - i / n)
	var dc := absi(d % n - i % n)
	return dr == 0 or dc == 0 or regions[d] == regions[i] or (dr <= 1 and dc <= 1)


## Dog power-up: X every cell that a placed dog rules out. Returns cells changed.
func auto_mark() -> int:
	var changed_count := 0
	var now := _now()
	for d in n * n:
		if state[d] != DOG or _wrong.has(d):
			continue
		for i in n * n:
			if i != d and state[i] == EMPTY and _blocked_by(d, i):
				state[i] = XM
				_paint_t[i] = now + changed_count * 0.012
				changed_count += 1
	if changed_count > 0:
		Sfx.play("brush")
	queue_redraw()
	changed.emit()
	return changed_count


## Bulb power-up: place one correct dog. Returns false if nothing to do.
func hint() -> bool:
	var rows: Array = []
	for r in n:
		var idx: int = r * n + int(solution[r])
		if state[idx] != DOG:
			rows.append(r)
	if rows.is_empty():
		return false
	var r: int = rows[randi() % rows.size()]
	var i: int = r * n + int(solution[r])
	state[i] = DOG
	_pops[i] = _now()
	_sparkle[i] = _now()
	Sfx.play("hint")
	queue_redraw()
	changed.emit()
	_check_solved()
	return true


## Sniff power-up: X out every wrong cell in the emptiest unsolved row.
func sniff_row() -> bool:
	var best := -1
	var best_empty := -1
	for r in n:
		if state[r * n + int(solution[r])] == DOG:
			continue
		var empties := 0
		for c in n:
			if state[r * n + c] == EMPTY:
				empties += 1
		if empties > best_empty:
			best_empty = empties
			best = r
	if best < 0 or best_empty <= 1:
		return false
	var now := _now()
	for c in n:
		var i := best * n + c
		if c != int(solution[best]) and state[i] == EMPTY:
			state[i] = XM
			_paint_t[i] = now + c * 0.03
			_sparkle[i] = now
	Sfx.play("hint")
	queue_redraw()
	changed.emit()
	return true


func celebrate() -> void:
	_celebrate_t = _now()
	queue_redraw()


func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED:
		queue_redraw()
