extends Control
## Plays a looping PNG frame sequence rendered by tools/blender/dog5.py
## (res://assets/anim/<anim_name>/f_00.png ...), drawn centred and aspect-fit.

var anim_name := ""
var fps := 16.0
var frames: Array = []
var _t := 0.0

static var _cache := {}


func _init(name: String = "", frames_per_second: float = 16.0) -> void:
	anim_name = name
	fps = frames_per_second
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	frames = load_frames(anim_name)


static func load_frames(name: String) -> Array:
	if _cache.has(name):
		return _cache[name]
	var out: Array = []
	var i := 0
	while true:
		var path := "res://assets/anim/%s/f_%02d.png" % [name, i]
		if not ResourceLoader.exists(path):
			break
		out.append(load(path))
		i += 1
	_cache[name] = out
	return out


func _process(delta: float) -> void:
	if frames.is_empty():
		return
	_t += delta
	queue_redraw()


func current_frame() -> int:
	return int(_t * fps) % maxi(1, frames.size())


func _draw() -> void:
	if frames.is_empty():
		return
	var tex: Texture2D = frames[current_frame()]
	var ts := tex.get_size()
	var k := minf(size.x / ts.x, size.y / ts.y)
	var d := ts * k
	draw_texture_rect(tex, Rect2((size - d) * 0.5, d), false)
