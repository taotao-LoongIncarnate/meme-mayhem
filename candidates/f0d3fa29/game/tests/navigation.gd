extends SceneTree
var main
var failures := 0
var count := 0

func check(ok: bool, label: String):
	count += 1
	if not ok:
		failures += 1
		printerr("FAIL ",label)

func input_key(key: Key, down: bool):
	var event := InputEventKey.new()
	event.keycode = key
	event.physical_keycode = key
	event.pressed = down
	main._input(event)

func tap(key: Key):
	input_key(key,true)
	input_key(key,false)

func frames(n: int):
	for i in n: main._physics_process(1.0/60.0)

func cast_eight():
	input_key(KEY_K,true)
	tap(KEY_L)
	input_key(KEY_K,false)
	frames(90)
	var f=main.duel.fighters[0]
	check(f.stock==9 and f.timer>0 and f.info().contains("8/9"),"reserve before reset")

func clean_echo():
	for f in main.duel.fighters:
		if f.id=="echo": return not f.stock and not f.timer and not f.buffer and not f.info().contains("8/9")
	return false

func _initialize():
	call_deferred("run")

func run():
	main = load("res://main.tscn").instantiate()
	root.add_child(main)
	main.set_physics_process(false)
	check(main.cpu and main.mode=="menu","defaults")
	check(main.fast and not main.stage.get_node("Sun").shadow_enabled and main.stage.get_node("Terrace").material_override!=null and root.msaa_3d==Viewport.MSAA_DISABLED,"fast preset")
	tap(KEY_F2)
	check(not main.fast and main.stage.get_node("Sun").shadow_enabled and root.msaa_3d==Viewport.MSAA_4X and root.scaling_3d_scale==1.0,"high preset")
	tap(KEY_F2)
	tap(KEY_F3)
	check(main.showing and main.training and main.mode=="fight","showcase")
	frames(209)
	check(main.duel.fighters[0].vow==180,"demo full vow")
	frames(45)
	check(main.duel.fighters[1].hp==79 and main.duel.fighters[0].vow==-1,"demo palm")
	frames(190)
	check(main.swap and main.duel.fighters[0].stock==9 and main.duel.fighters[1].hp==82,"demo retained")
	frames(142)
	check(main.duel.fighters[1].hp==80 and main.duel.fighters[0].stock==0,"demo ninth guarded")
	tap(KEY_ESCAPE)
	frames(1)
	check(main.mode=="menu" and not main.showing and not main.swap,"exit demo restore")
	tap(KEY_F3)
	tap(KEY_RIGHT)
	tap(KEY_ENTER)
	check(main.training and not main.showing and main.swap and main.dummy==0,"demo to practice")
	frames(1)
	tap(KEY_TAB)
	tap(KEY_ESCAPE)
	frames(1)
	tap(KEY_UP)
	tap(KEY_ENTER)
	frames(1)
	tap(KEY_F1)
	tap(KEY_RIGHT)
	tap(KEY_RIGHT)
	check(main.mode=="guide" and main.guide_page==2,"guide navigation")
	tap(KEY_ESCAPE)
	frames(1)
	tap(KEY_TAB)
	check(main.duel.fighters[0].id=="echo","swap")
	tap(KEY_RIGHT)
	tap(KEY_ENTER)
	frames(68)
	check(main.mode=="fight" and not main.cpu,"local start")
	tap(KEY_J)
	tap(KEY_KP_2)
	frames(1)
	check(main.duel.fighters[0].move=="light" and main.duel.fighters[1].move=="heavy","two-player inputs")
	tap(KEY_ESCAPE)
	var before = main.duel.remaining
	frames(30)
	check(main.mode=="pause" and before == main.duel.remaining,"pause")
	tap(KEY_F2)
	check(not main.fast and main.duel.remaining==before,"switch while paused")
	tap(KEY_F2)
	tap(KEY_F1)
	frames(1)
	tap(KEY_ESCAPE)
	frames(1)
	tap(KEY_ESCAPE)
	check(main.mode=="fight","resume")
	frames(40)
	for f in main.duel.fighters: f.x=-0.6*f.face
	main.duel.fighters[0].meter=3.0
	cast_eight()
	for i in 2:
		main.duel.fighters[1].hp = 0
		frames(160)
		if i==0: check(main.round_id==2 and clean_echo(),"round two clears old ninth")
	check(main.mode=="result" and main.wins==[2,0],"bo3")
	tap(KEY_DOWN)
	tap(KEY_ENTER)
	check(main.mode=="intro" and main.wins==[0,0] and not main.swap,"swap rematch")
	frames(1)
	tap(KEY_ESCAPE)
	frames(1)
	tap(KEY_UP)
	tap(KEY_ENTER)
	frames(1)
	check(main.mode=="menu","return")
	tap(KEY_UP)
	tap(KEY_UP)
	tap(KEY_ENTER)
	check(main.training and main.duel.fighters[0].meter==3 and main.mode=="fight","training")
	tap(KEY_T)
	tap(KEY_J)
	frames(23)
	check(main.duel.fighters[1].hp==100 and main.dummy==1,"guard dummy")
	tap(KEY_T)
	frames(26)
	check(main.duel.fighters[0].hp<100,"retaliation dummy")
	tap(KEY_R)
	check(main.duel.fighters[0].hp==100,"practice reset")
	tap(KEY_TAB)
	check(main.duel.fighters[0].id=="echo","practice swap")
	tap(KEY_T)
	tap(KEY_T)
	cast_eight()
	tap(KEY_R)
	check(clean_echo(),"training reset clears ninth")
	cast_eight()
	tap(KEY_TAB)
	check(main.duel.fighters[1].id=="echo" and clean_echo(),"swapping seats clears ninth")
	tap(KEY_TAB)
	check(clean_echo(),"swap back cannot restore old reserve")
	for i in 3: tap(KEY_T)
	frames(40)
	check(main.duel.fighters[0].hp<100,"heavy dummy")
	tap(KEY_ESCAPE)
	frames(1)
	tap(KEY_UP)
	tap(KEY_ENTER)
	check(not main.training and main.mode=="menu","exit practice")
	print("NAV cases=",count," failures=",failures)
	main.queue_free()
	await process_frame
	await process_frame
	quit(int(failures>0))
