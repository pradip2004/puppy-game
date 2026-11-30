extends RefCounted
## Puzzle generation + solving for the "one dog per row / column / colour, no touching" grid.
## A level is a Dictionary: { "n": int, "regions": Array[int] (n*n, row-major), "solution": Array[int] (column per row) }


static func size_for_level(level: int) -> int:
	if level <= 3:
		return 5
	if level <= 8:
		return 6
	if level <= 15:
		return 7
	if level <= 25:
		return 8
	if level <= 40:
		return 9
	return 10


static func _shuffle(a: Array, rng: RandomNumberGenerator) -> void:
	for i in range(a.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var t = a[i]
		a[i] = a[j]
		a[j] = t


static func random_queens(n: int, rng: RandomNumberGenerator) -> Array:
	var cols: Array = []
	cols.resize(n)
	var used: Array = []
	used.resize(n)
	used.fill(false)
	if _place(0, n, cols, used, rng):
		return cols
	return []


static func _place(r: int, n: int, cols: Array, used: Array, rng: RandomNumberGenerator) -> bool:
	var order: Array = range(n)
	_shuffle(order, rng)
	for c in order:
		if used[c]:
			continue
		if r > 0 and absi(int(cols[r - 1]) - c) <= 1:
			continue
		cols[r] = c
		used[c] = true
		if r == n - 1 or _place(r + 1, n, cols, used, rng):
			return true
		used[c] = false
	return false


static func _neighbors4(i: int, n: int) -> Array:
	var r := i / n
	var c := i % n
	var out: Array = []
	if r > 0:
		out.append(i - n)
	if r < n - 1:
		out.append(i + n)
	if c > 0:
		out.append(i - 1)
	if c < n - 1:
		out.append(i + 1)
	return out


static func grow_regions(n: int, sol: Array, rng: RandomNumberGenerator) -> Array:
	var reg: Array = []
	reg.resize(n * n)
	reg.fill(-1)
	var cells: Array = []
	var weight: Array = []
	for r in n:
		var i: int = r * n + int(sol[r])
		reg[i] = r
		cells.append([i])
		weight.append(rng.randf_range(0.15, 2.5))
	var remaining := n * n - n
	var blocked: Array = []
	blocked.resize(n)
	while remaining > 0:
		blocked.fill(false)
		var picked := -1
		var cand: Array = []
		while true:
			var total := 0.0
			for g in n:
				if not blocked[g]:
					total += weight[g]
			if total <= 0.0:
				break
			var roll := rng.randf() * total
			var g_pick := 0
			for g in n:
				if blocked[g]:
					continue
				roll -= weight[g]
				if roll <= 0.0:
					g_pick = g
					break
				g_pick = g
			cand.clear()
			for i in cells[g_pick]:
				for nb in _neighbors4(i, n):
					if reg[nb] == -1 and not cand.has(nb):
						cand.append(nb)
			if cand.is_empty():
				blocked[g_pick] = true
				continue
			picked = g_pick
			break
		if picked == -1:
			break
		var cell: int = cand[rng.randi_range(0, cand.size() - 1)]
		reg[cell] = picked
		cells[picked].append(cell)
		remaining -= 1
	return reg


static func find_solutions(n: int, reg: Array, limit: int) -> Array:
	var out: Array = []
	var cols: Array = []
	cols.resize(n)
	_solve(0, n, reg, 0, 0, -10, limit, cols, out)
	return out


static func _solve(r: int, n: int, reg: Array, colmask: int, regmask: int, prevc: int, limit: int, cols: Array, out: Array) -> void:
	if r == n:
		out.append(cols.duplicate())
		return
	for c in n:
		if colmask & (1 << c):
			continue
		if absi(c - prevc) <= 1:
			continue
		var g: int = reg[r * n + c]
		if regmask & (1 << g):
			continue
		cols[r] = c
		_solve(r + 1, n, reg, colmask | (1 << c), regmask | (1 << g), c, limit, cols, out)
		if out.size() >= limit:
			return


static func _region_connected(n: int, reg: Array, g: int) -> bool:
	var start := -1
	var count := 0
	for i in n * n:
		if reg[i] == g:
			count += 1
			if start == -1:
				start = i
	if start == -1:
		return false
	var seen := {start: true}
	var stack: Array = [start]
	while not stack.is_empty():
		var i: int = stack.pop_back()
		for nb in _neighbors4(i, n):
			if reg[nb] == g and not seen.has(nb):
				seen[nb] = true
				stack.append(nb)
	return seen.size() == count


## Nudges cells of a non-unique layout until only `sol` solves it.
static func make_unique(n: int, reg: Array, sol: Array, rng: RandomNumberGenerator, max_iter: int = 120) -> bool:
	for _it in max_iter:
		var sols := find_solutions(n, reg, 2)
		if sols.size() == 1:
			return true
		var alt: Array = sols[0] if sols[0] != sol else sols[1]
		var cands: Array = []
		for r in n:
			if alt[r] != sol[r]:
				cands.append(r * n + int(alt[r]))
		_shuffle(cands, rng)
		var changed := false
		for cell in cands:
			var g: int = reg[cell]
			var nregs: Array = []
			for nb in _neighbors4(cell, n):
				if reg[nb] != g and not nregs.has(reg[nb]):
					nregs.append(reg[nb])
			_shuffle(nregs, rng)
			for ng in nregs:
				reg[cell] = ng
				if _region_connected(n, reg, g):
					changed = true
					break
				reg[cell] = g
			if changed:
				break
		if not changed:
			return false
	return false


static func generate(n: int, rng: RandomNumberGenerator) -> Dictionary:
	for _attempt in 400:
		var sol := random_queens(n, rng)
		if sol.is_empty():
			continue
		var reg := grow_regions(n, sol, rng)
		if not make_unique(n, reg, sol, rng):
			continue
		# shuffle region ids so colours don't follow rows
		var perm: Array = range(n)
		_shuffle(perm, rng)
		for i in n * n:
			reg[i] = perm[reg[i]]
		return {"n": n, "regions": reg, "solution": sol}
	push_error("Puzzle.generate failed for n=%d" % n)
	return {}


static func level_seed(level: int) -> int:
	return level * 7919 + 17
