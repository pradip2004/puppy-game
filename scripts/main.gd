extends Control
## Root: swaps between the home screen and the game screen.

const Home = preload("res://scripts/home.gd")
const Game = preload("res://scripts/game.gd")

var _screen: Control


func _ready() -> void:
	show_home()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shots="):
			var d = load("res://scripts/debug_shots.gd").new()
			d.out = a.substr(8)
			d.main = self
			add_child(d)
			d.run()
		elif a == "--test":
			var t = load("res://scripts/test_flow.gd").new()
			t.main = self
			add_child(t)
			t.run()


func _swap(c: Control) -> void:
	if _screen:
		_screen.queue_free()
	_screen = c
	add_child(c)


func show_home() -> void:
	var h := Home.new()
	h.play.connect(show_game)
	_swap(h)


func show_game() -> void:
	var g := Game.new()
	g.go_home.connect(show_home)
	_swap(g)


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		if _screen is Game:
			show_home()
		else:
			get_tree().quit()
