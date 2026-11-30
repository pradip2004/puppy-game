extends Node
## Autoload "Sfx": plays the synthesised sound effects from assets/sfx (see tools/make_sfx.py).
##   Sfx.play("pup")                 Sfx.play("key", 0.08)  (random pitch +-8%)
## Respects GameState.sound.

const NAMES := ["key", "brush", "erase", "pup", "wrong", "region", "hint", "click", "win", "lose", "toot"]
const VOLUME_DB := {"key": -9.0, "brush": -6.0, "erase": -8.0, "click": -6.0, "toot": -6.0, "win": -2.0, "lose": -2.0}

var _streams := {}
var _pool: Array = []
var _next := 0


func _ready() -> void:
	for n in NAMES:
		var path := "res://assets/sfx/%s.wav" % n
		if ResourceLoader.exists(path):
			_streams[n] = load(path)
	for i in 10:
		var p := AudioStreamPlayer.new()
		add_child(p)
		_pool.append(p)


func play(name: String, pitch_jitter: float = 0.0, volume_db: float = 0.0) -> void:
	if not GameState.sound or not _streams.has(name):
		return
	var p: AudioStreamPlayer = _pool[_next]
	_next = (_next + 1) % _pool.size()
	p.stream = _streams[name]
	p.volume_db = VOLUME_DB.get(name, -4.0) + volume_db
	p.pitch_scale = 1.0 + randf_range(-pitch_jitter, pitch_jitter)
	p.play()


func stop_all() -> void:
	for p in _pool:
		p.stop()
