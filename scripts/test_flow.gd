extends Node
## Dev check: `godot --headless --path . -- --test` solves levels through real taps and checks rules.

var main: Control


func _wait(t: float) -> void:
	await get_tree().create_timer(t).timeout


func _fail(msg: String) -> void:
	print("TEST FAIL: ", msg)
	get_tree().quit(1)


func run() -> void:
	GameState.reset_progress()
	main.show_game()
	await _wait(0.3)
	for round in 3:
		var game: Control = main._screen
		var b = game.board
		var lv: int = GameState.level
		var n: int = b.n
		# rows still needing a pup (a starter pup may already be on the board)
		var todo: Array = []
		for r in n:
			if b.state[r * n + int(b.solution[r])] != 2:
				todo.append(r)
		for gi in b.given:
			b._tap(gi)
			b._tap(gi)
			if b.state[gi] != 2:
				return _fail("starter pup could be removed")
		# half-solved should not count as solved
		for r in todo.slice(0, todo.size() - 1):
			var i: int = r * n + int(b.solution[r])
			b._tap(i)
			b._tap(i)  # double-tap -> pup
		if b.locked:
			return _fail("locked before all pups placed")
		# one wrong pup costs a bone
		var wr: int = todo[todo.size() - 1]
		var wc: int = (int(b.solution[wr]) + 2) % n
		var wi: int = wr * n + wc
		# single tap = X, tapping the X later clears it (no pup!)
		b._tap(wi)
		if b.state[wi] != 1:
			return _fail("single tap did not place X")
		await _wait(0.5)
		b._tap(wi)
		if b.state[wi] != 0:
			return _fail("tapping an X later did not clear it")
		await _wait(0.5)
		b._tap(wi)
		b._tap(wi)  # double-tap -> pup (wrong here)
		if game.mistakes != 1:
			return _fail("mistake not counted")
		await _wait(0.7)
		if b.state[wi] != 3:
			return _fail("wrong pup did not become a locked red square")
		b._tap(wi)
		b._tap(wi)
		await _wait(0.4)
		b._tap(wi)
		if b.state[wi] != 3 or game.mistakes != 1:
			return _fail("locked red square could be changed")
		var last: int = wr * n + int(b.solution[wr])
		b._tap(last)
		b._tap(last)
		if not b.locked:
			return _fail("not solved after all pups placed")
		if GameState.level != lv + 1:
			return _fail("level did not advance")
		print("level %d (n=%d) solved OK, score %d" % [lv, n, GameState.score])
		await _wait(1.6)
		var win = game.get_child(game.get_child_count() - 1)
		win.next_pressed.emit()
		await _wait(0.2)
		var lb = game.get_child(game.get_child_count() - 1)
		lb.closed.emit()
		lb.queue_free()
		await _wait(0.5)
		if game.level_label.text != str(lv + 1):
			return _fail("next level not shown")
	# starter pup: level 9 has no colour of 1-2 squares, so it must start with one locked pup
	GameState.level = 9
	main._screen.start_level()
	await _wait(0.6)
	var sb = main._screen.board
	if sb.given.size() != 1:
		return _fail("level 9 should start with exactly one starter pup")
	print("starter pup OK")
	GameState.level = 4
	main._screen.start_level()
	await _wait(0.3)
	if main._screen.board.given.size() != 0:
		return _fail("level 4 has a tiny colour and should not get a starter pup")
	# power-ups
	var g2: Control = main._screen
	var bb = g2.board
	if not bb.hint():
		return _fail("hint did nothing")
	if bb.auto_mark() <= 0:
		return _fail("auto mark did nothing")
	print("power-ups OK")
	# three mistakes -> animated lose screen
	var row := -1
	for r in bb.n:
		if bb.state[r * bb.n + int(bb.solution[r])] != 2:
			row = r
			break
	var wrongs := 0
	for c in bb.n:
		var i: int = row * bb.n + c
		if c != int(bb.solution[row]) and bb.state[i] == 0 and wrongs < 3:
			bb._tap(i)
			bb._tap(i)
			wrongs += 1
			await _wait(0.1)
	if wrongs < 3:
		print("(skipped lose check: row too short)")
	else:
		await _wait(1.2)
		var last_child = g2.get_child(g2.get_child_count() - 1)
		if not (last_child.get_script() == preload("res://scripts/lose_overlay.gd")):
			return _fail("lose screen not shown after 3 mistakes")
		print("lose screen OK")
	GameState.reset_progress()
	print("TEST PASS")
	get_tree().quit(0)
