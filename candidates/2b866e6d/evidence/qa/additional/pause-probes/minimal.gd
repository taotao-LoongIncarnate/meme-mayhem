extends "probe.gd"
# Reproduce with the keyboard alone. No devices, no switching focus, no state writes.
func run():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or OS.get_cmdline_user_args().size()!=1 or Engine.max_fps!=60:
		quit(2)
		return
	isolated=OS.get_cmdline_user_args()[0].path_join("sandbox.json")
	node_added.connect(redirect)
	setup()
	tap(KEY_RIGHT)
	tap(KEY_ENTER)
	frames(64)
	assert(h.mode=="fight" and not h.cpu and h.controls.devices.is_empty())
	var original=h.duel
	key(KEY_ESCAPE,true)
	key(KEY_W,true)
	key(KEY_J,true)
	print("KEYBOARD ONLY Esc-down W-down J-down mode=",h.mode," original_duel=",original==h.duel)
	expect(h.mode=="pause" and h.duel==original,"no jump+jab menu exit in the pause-entry tick")
	h.free()
	setup()
	knockout()
	frames(95+64+15)
	assert(h.round_id==2 and h.wins==[1,0] and h.mode=="fight")
	original=h.duel
	print("BEFORE round=",h.round_id," wins=",h.wins," remaining=",h.duel.remaining)
	key(KEY_ESCAPE,true)
	key(KEY_W,true)
	key(KEY_J,true)
	key(KEY_ESCAPE,false)
	key(KEY_W,false)
	key(KEY_J,false)
	frames()
	print("AFTER mode=",h.mode," original_duel=",original==h.duel," remaining=",h.duel.remaining)
	expect(h.mode=="pause" and h.duel==original and h.wins==[1,0],"keep an ongoing scored match")
	if h.mode=="menu":
		tap(KEY_ENTER)
		frames()
		print("RE-ENTER mode=",h.mode," round=",h.round_id," wins=",h.wins)
	h.free()
	print("MINIMAL failures=",faults)
	quit(10 if faults else 0)
