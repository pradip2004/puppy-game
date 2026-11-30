extends Node
## Dev helper: `godot --path . -- --shots=C:/some/dir` walks through the screens and saves PNGs, then quits.

const WinOverlay = preload("res://scripts/win_overlay.gd")
const LoseOverlay = preload("res://scripts/lose_overlay.gd")
const Leaderboard = preload("res://scripts/leaderboard.gd")

var out := ""
var main: Control


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png(out.path_join(name + ".png"))
	print("SHOT ", name)


func _wait(t: float) -> void:
	await get_tree().create_timer(t).timeout


func run() -> void:
	GameState.sound = false
	await _wait(1.2)
	await _shot("1_home")
	main.show_game()
	await _wait(1.2)
	await _shot("2a_start")
	var game: Control = main._screen
	var b = game.board
	# brush X's along the first row, half the pups, one locked red mistake, one key held down
	for i in range(0, b.n):
		if i != int(b.solution[0]):
			b.state[i] = 1
	for r in range(0, b.n / 2):
		b.state[r * b.n + int(b.solution[r])] = 2
	var wrong_r: int = b.n - 1
	var wrong_c: int = (int(b.solution[wrong_r]) + 2) % b.n
	b._try_dog(wrong_r * b.n + wrong_c)
	game._refresh_header()
	await _wait(0.9)
	b._key_down[(b.n / 2) * b.n + (b.n - 1)] = true
	b.queue_redraw()
	await _shot("2_game")
	b._key_down.clear()
	var win := WinOverlay.new()
	win.setup(GameState.level, 0, 4280, 2)
	game.add_child(win)
	await _wait(1.6)
	await _shot("3_win")
	win.queue_free()
	var win2 := WinOverlay.new()
	win2.setup(GameState.level, 1, 2100, 1)
	game.add_child(win2)
	await _wait(1.8)
	await _shot("3b_win_trumpet")
	win2.queue_free()
	game.add_child(Leaderboard.new())
	await _wait(0.8)
	await _shot("4_leaderboard")
	game.get_child(game.get_child_count() - 1).queue_free()
	game.add_child(LoseOverlay.new())
	await _wait(1.2)
	await _shot("5_lose")
	GameState.load_game()
	get_tree().quit()
