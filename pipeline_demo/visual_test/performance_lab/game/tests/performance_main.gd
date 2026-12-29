extends SceneTree
# Real local input path, scene reset and variable render cadence. No captures.
var main
var checks := 0
var failures := 0

func _initialize():
	call_deferred("run")

func check(ok: bool, tag: String):
	checks += 1
	if not ok:
		printerr("FAIL ",tag)
		failures += 1

func key(code: Key, down: bool):
	var e := InputEventKey.new()
	e.keycode = code
	e.physical_keycode = code
	e.pressed = down
	main._input(e)

func run():
	if DisplayServer.get_name()!="headless": quit(2); return
	main = load("res://main.tscn").instantiate()
	root.add_child(main)
	main.set_physics_process(false)
	main.set_process(false)
	main.cpu = false
	for swap in [false,true]:
		for stride in [1,2,3]:
			for fatal in [false,true]:
				main.swap = swap
				main._start()
				for i in 68: main._physics_process(1.0/60)
				check(main.mode=="fight" and not main.cpu,"match setup")
				var f = main.duel.fighters[0]
				var t = main.duel.fighters[1]
				f.x = -.43
				t.x = .43
				if fatal: t.hp = 3
				var actor = main.bodies[0]
				# Ease from spawn to the chosen separation before the first jab.
				for j in 10:
					main._physics_process(1.0/60)
					main._process(1.0/60)
				check(actor.joints.lead_fist.x<.33,"pair after reset")
				key(KEY_J,true)
				var sampled := false
				for i in 15:
					main._physics_process(1.0/60)
					if i==0: key(KEY_J,false)
					if i%stride!=0: continue
					main._process(stride/60.0)
					if i<5:
						check(t.hp==(3 if fatal else 100),"early contact")
					elif i<=9:
						sampled = true
						check(main.mode==("end" if fatal else "fight"),"mode")
						check(t.hp==(0 if fatal else 95),"damage")
						check(absf(actor.joints.lead_fist.x-.603)<.001,"contact palm")
						check(actor.joints.lead_sole_y<.002,"planted")
				check(sampled,"sample window")
	print("SCENE resets=12 checks=",checks," failures=",failures)
	main.queue_free()
	await process_frame
	await process_frame
	quit(int(failures>0))
