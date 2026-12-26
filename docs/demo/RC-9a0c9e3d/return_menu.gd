extends SceneTree

# External headless test only. No edits to fighters or game state.
var h

func _initialize():
	if DisplayServer.get_name() != "headless" or AudioServer.get_driver_name() != "Dummy":
		quit(2)
		return
	call_deferred("run")

func tap(code):
	for pressed in [true, false]:
		var e = InputEventKey.new()
		e.keycode = code
		e.physical_keycode = code
		e.pressed = pressed
		root.push_input(e, true)

func run():
	h = load("res://main.tscn").instantiate()
	root.add_child(h)
	if h.mode != "menu" or not h.cpu or not h.focused:
		quit(3)
		return
	tap(KEY_RIGHT)
	tap(KEY_ENTER)
	if h.cpu or h.mode != "intro":
		quit(4)
		return
	for n in 7000:
		if h.mode == "result": break
		var p = h.duel.fighters[0]
		var q = h.duel.fighters[1]
		if h.mode == "fight" and p.move == "" and not p.stun:
			if absf(p.x - q.x) > 1.45:
				tap(KEY_D if p.x < q.x else KEY_A)
			else:
				tap(KEY_K)
		h._physics_process(1.0 / 60)
	print("RC_RESULT ", h.mode, " wins=",h.wins," round=",h.round_id)
	if h.mode != "result" or h.wins != [2,0] or h.round_id != 2:
		quit(5)
		return
	tap(KEY_DOWN)
	tap(KEY_DOWN)
	if h.cursor != 2:
		quit(6)
		return
	tap(KEY_ENTER)
	print("RC_BACK ", h.mode, " cursor=",h.cursor," bodies=",h.bodies.size())
	if h.mode != "menu" or h.cursor != 0 or h.bodies.size() != 2:
		quit(7)
		return
	tap(KEY_ENTER)
	for n in 70: h._physics_process(1.0 / 60)
	print("RC_RESTART ",h.mode," wins=",h.wins," round=",h.round_id)
	if h.mode != "fight" or h.wins != [0,0] or h.round_id != 1:
		quit(8)
		return
	print("RC_FLOW_OK")
	quit(0)
