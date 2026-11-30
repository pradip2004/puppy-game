extends Node
## Autoload "GameState": progress, power-ups, daily leaderboard. Saved to user://save.cfg

const Puzzle = preload("res://scripts/puzzle.gd")
const SAVE_PATH := "user://save.cfg"
const SNIFF_LEVEL := 21

const REGION_COLORS := [
	Color("#B5E2A8"), Color("#C6B4F0"), Color("#8ED6CF"), Color("#FBCFE0"), Color("#F2A7C4"),
	Color("#A2B9EC"), Color("#FFC59A"), Color("#F7DC8C"), Color("#B3DDF4"), Color("#F3A9A0"),
]

const BOT_NAMES := [
	"Biscuit", "Mochi", "Waffles", "Pepper", "Noodle", "Pickles", "Maple", "Bean",
	"Toffee", "Sprout", "Pudding", "Ziggy", "Dumpling", "Pretzel", "Nacho", "Juniper",
]
const AVATARS := ["golden", "corgi", "husky", "choco", "tuxedo", "spotty"]

var level := 1
var score := 0
var streak := 0
var hints := 5
var paws := 5
var sniffs := 3
var bones_today := 0
var day := ""
var likes := {}
var sound := true
var levels: Array = []


func _ready() -> void:
	_load_levels()
	load_game()
	_roll_day()


func _load_levels() -> void:
	var f := FileAccess.open("res://data/levels.json", FileAccess.READ)
	if f == null:
		return
	var data = JSON.parse_string(f.get_as_text())
	if data is Array:
		levels = data


func get_level(lv: int) -> Dictionary:
	var d: Dictionary
	if lv - 1 < levels.size():
		d = levels[lv - 1]
	else:
		var rng := RandomNumberGenerator.new()
		rng.seed = Puzzle.level_seed(lv)
		d = Puzzle.generate(Puzzle.size_for_level(lv), rng)
	var regions: Array = []
	for v in d.regions:
		regions.append(int(v))
	var sol: Array = []
	for v in d.solution:
		sol.append(int(v))
	return {"n": int(d.n), "regions": regions, "solution": sol}


func colors_for_level(lv: int, n: int) -> Array:
	var cols: Array = REGION_COLORS.duplicate()
	var rng := RandomNumberGenerator.new()
	rng.seed = lv * 31 + 5
	for i in range(cols.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var t = cols[i]
		cols[i] = cols[j]
		cols[j] = t
	return cols.slice(0, n)


func multiplier() -> int:
	return clampi(1 + streak, 1, 5)


func sniff_unlocked() -> bool:
	return level >= SNIFF_LEVEL


## Records a win; returns the points earned.
func register_win(n: int, seconds: float, mistakes: int) -> int:
	var base := n * n * 40
	var speed := maxi(0, n * 25 - int(seconds)) * 8
	var pts := (base + speed) * multiplier()
	if mistakes == 0:
		pts += 500 * multiplier()
		streak = mini(streak + 1, 4)
	else:
		streak = 0
	score += pts
	_roll_day()
	bones_today += 1
	level += 1
	if level % 4 == 0:
		hints += 1
	if level % 3 == 0:
		paws += 1
	if level >= SNIFF_LEVEL and level % 5 == 0:
		sniffs += 1
	save_game()
	return pts


func register_loss() -> void:
	streak = 0
	save_game()


func _today() -> String:
	var d := Time.get_date_dict_from_system()
	return "%04d-%02d-%02d" % [d.year, d.month, d.day]


func _roll_day() -> void:
	var t := _today()
	if t != day:
		day = t
		bones_today = 0
		likes = {}
		save_game()


func seconds_to_midnight() -> int:
	var t := Time.get_time_dict_from_system()
	return 86400 - (t.hour * 3600 + t.minute * 60 + t.second)


## Daily pretend leaderboard: friendly bots + you.
func leaderboard() -> Array:
	_roll_day()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(day)
	var t := Time.get_time_dict_from_system()
	var hours: float = t.hour + t.minute / 60.0
	var names: Array = BOT_NAMES.duplicate()
	for i in range(names.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var tmp = names[i]
		names[i] = names[j]
		names[j] = tmp
	var rows: Array = []
	for i in 11:
		var rate := rng.randf_range(0.05, 0.6)
		var bones := rng.randi_range(0, 3) + int(hours * rate)
		var mins := rng.randi_range(0, 59)
		var status := "%dm ago" % mins
		if mins < 4:
			status = "Playing now"
		elif mins < 8:
			status = "Online now"
		var name: String = names[i]
		rows.append({
			"name": name, "avatar": AVATARS[rng.randi_range(0, AVATARS.size() - 1)],
			"bones": bones, "likes": rng.randi_range(0, 9) + int(likes.get(name, 0)),
			"status": status, "me": false,
		})
	rows.append({"name": "You", "avatar": "golden", "bones": bones_today,
		"likes": int(likes.get("You", 0)), "status": "Online now", "me": true})
	rows.sort_custom(func(a, b): return a.bones > b.bones or (a.bones == b.bones and a.me and not b.me))
	return rows


func toggle_like(name: String) -> void:
	likes[name] = 0 if int(likes.get(name, 0)) > 0 else 1
	save_game()


func save_game() -> void:
	var c := ConfigFile.new()
	for k in ["level", "score", "streak", "hints", "paws", "sniffs", "bones_today", "day", "likes", "sound"]:
		c.set_value("game", k, get(k))
	c.save(SAVE_PATH)


func load_game() -> void:
	var c := ConfigFile.new()
	if c.load(SAVE_PATH) != OK:
		return
	for k in ["level", "score", "streak", "hints", "paws", "sniffs", "bones_today", "day", "likes", "sound"]:
		if c.has_section_key("game", k):
			set(k, c.get_value("game", k))


func reset_progress() -> void:
	level = 1
	score = 0
	streak = 0
	hints = 5
	paws = 5
	sniffs = 3
	bones_today = 0
	save_game()
