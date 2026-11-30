extends SceneTree
## Pre-generates levels into res://data/levels.json
##   Godot_console.exe --headless --path . -s res://scripts/gen_levels.gd -- 200

const Puzzle = preload("res://scripts/puzzle.gd")


func _init() -> void:
	var count := 200
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		count = int(args[0])
	var levels: Array = []
	var t0 := Time.get_ticks_msec()
	for lv in range(1, count + 1):
		var rng := RandomNumberGenerator.new()
		rng.seed = Puzzle.level_seed(lv)
		var d := Puzzle.generate(Puzzle.size_for_level(lv), rng)
		# self-check: exactly one solution and it matches
		var sols := Puzzle.find_solutions(d.n, d.regions, 2)
		assert(sols.size() == 1 and sols[0] == d.solution)
		levels.append(d)
		if lv % 20 == 0:
			print("level %d (n=%d) done, %d ms" % [lv, d.n, Time.get_ticks_msec() - t0])
	DirAccess.make_dir_recursive_absolute("res://data")
	var f := FileAccess.open("res://data/levels.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(levels))
	f.close()
	print("WROTE %d levels" % levels.size())
	quit()
