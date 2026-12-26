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

func finish_match():
	var protected_round := false
	for n in 7000:
		if h.mode == "result": break
		if h.mode == "fight" and h.round_id == 2 and not protected_round:
			var old = h.duel
			var ticks = old.remaining
			tap(KEY_ESCAPE)
			tap(KEY_W)
			tap(KEY_J)
			if h.mode != "pause" or h.cursor != 0 or h.duel != old or h.wins != [1,0]: return false
			h._physics_process(1.0 / 60)
			if h.mode != "pause" or h.duel.remaining != ticks: return false
			tap(KEY_ENTER)
			if h.mode != "fight" or h.duel != old or h.wins != [1,0] or h.duel.remaining != ticks: return false
			print("RC_PROTECTED round=",h.round_id," wins=",h.wins," ticks=",ticks)
			protected_round = true
		var p = h.duel.fighters[0]
		var q = h.duel.fighters[1]
		if h.mode == "fight" and p.move == "" and not p.stun:
			if absf(p.x - q.x) > 1.45:
				tap(KEY_D if p.x < q.x else KEY_A)
			else:
				tap(KEY_K)
		h._physics_process(1.0 / 60)
	return protected_round and h.mode == "result" and h.wins == [2,0] and h.round_id == 2

func run():
	h = load("res://main.tscn").instantiate()
	root.add_child(h)
	if h.mode != "menu" or not h.cpu or not h.focused:
		quit(3)
		return
	print("RC_SELECT mode=",h.mode," fast=",h.fast," logic=",Engine.physics_ticks_per_second," vsync_setting=",ProjectSettings.get_setting("display/window/vsync/vsync_mode",1)," cap_setting=",ProjectSettings.get_setting("application/run/max_fps",0))
	if not h.fast or Engine.physics_ticks_per_second != 60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode",1) != 1 or ProjectSettings.get_setting("application/run/max_fps",0) != 60:
		quit(12)
		return
	tap(KEY_RIGHT)
	tap(KEY_ENTER)
	if h.cpu or h.mode != "intro":
		quit(4)
		return
	if not finish_match():
		quit(11)
		return
	print("RC_RESULT ", h.mode, " wins=",h.wins," round=",h.round_id)
	if h.mode != "result" or h.wins != [2,0] or h.round_id != 2:
		quit(5)
		return
	tap(KEY_ENTER)
	for n in 70: h._physics_process(1.0 / 60)
	print("RC_REMATCH ",h.mode," wins=",h.wins," round=",h.round_id)
	if h.mode != "fight" or h.wins != [0,0] or h.round_id != 1 or h.cpu:
		quit(9)
		return
	if not finish_match():
		quit(10)
		return
	print("RC_RESULT_2 ", h.mode, " wins=",h.wins," round=",h.round_id)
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
	h._physics_process(1.0 / 60)
	var original = h.swap
	tap(KEY_TAB)
	if h.swap == original:
		quit(13)
		return
	print("RC_RESELECT swap=",h.swap)
	tap(KEY_ENTER)
	for n in 70: h._physics_process(1.0 / 60)
	print("RC_RESTART ",h.mode," wins=",h.wins," round=",h.round_id)
	if h.mode != "fight" or h.wins != [0,0] or h.round_id != 1:
		quit(8)
		return
	print("RC_FLOW_OK")
	quit(0)
