extends SceneTree
# Minimal regression runner. Run with --headless --audio-driver Dummy --script ... -- <scratch>.
var h
var faults := 0
var isolated : String
func _initialize(): call_deferred("run")

func redirect(node):
	if node.get_script() and node.get_script().resource_path=="res://settings/panel.gd":
		node.storage_path=isolated

func setup():
	h=load("res://main.tscn").instantiate()
	root.add_child(h)
	h.set_physics_process(false)
	for n in [h,h.stage,h.fx,h.overlay,h.hud]: n.set_process(false)
	assert(h.controls.devices.is_empty() and h.settings_panel.storage_path==isolated)

func frames(n:=1):
	for i in n: h._physics_process(1.0/60)

func key(code,down,echo:=false):
	var e=InputEventKey.new()
	e.physical_keycode=code
	e.keycode=code
	e.pressed=down
	e.echo=echo
	root.push_input(e,true)

func tap(code):
	key(code,true)
	key(code,false)

func button(id,code,down):
	var e=InputEventJoypadButton.new()
	e.device=id
	e.button_index=code
	e.pressed=down
	root.push_input(e,true)

func press(id,code):
	button(id,code,true)
	button(id,code,false)

func expect(ok:bool,why:String):
	if not ok: faults+=1
	print("OK " if ok else "REGRESSION ",why)

func knockout():
	tap(KEY_RIGHT)
	tap(KEY_ENTER)
	frames(64)
	assert(h.mode=="fight" and not h.cpu and not h.auto)
	key(KEY_D,true)
	for i in 2000:
		if i%24==0: tap(KEY_J)
		frames()
		if h.mode=="end": break
	key(KEY_D,false)
	assert(h.mode=="end" and h.last_winner==0 and h.duel.fighters[1].hp==0)
	print("KO elapsed=",h.elapsed," mode=",h.mode," wins=",h.wins)

func run():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or OS.get_cmdline_user_args().size()!=1 or Engine.max_fps!=60:
		quit(2)
		return
	isolated=OS.get_cmdline_user_args()[0].path_join("sandbox.json")
	node_added.connect(redirect)
	setup()
	knockout()
	h.notification(h.NOTIFICATION_APPLICATION_FOCUS_OUT)
	frames(219)
	print("BACKGROUND focus=",h.focused," mode=",h.mode," round=",h.round_id," remaining=",h.duel.remaining," clock=",h.clock)
	expect(h.duel.remaining==4500 or h.round_id==1,"No second-round combat ticks in background")
	h.notification(h.NOTIFICATION_APPLICATION_FOCUS_IN)
	print("REGAIN mode=",h.mode," focus=",h.focused)
	expect(h.mode=="pause" or h.mode=="end","Regain must not auto-resume")
	h.free()
	setup()
	h._joy_changed(61,true)
	h._joy_changed(62,true)
	press(61,JOY_BUTTON_A)
	frames(64)
	assert(h.mode=="fight" and h.cpu)
	h._joy_changed(61,false)
	assert(h.mode=="pause")
	print("P1 DETACHED mode=",h.mode," seats=",h.controls.seats," notices=",h.input_notice)
	frames(1)
	press(62,JOY_BUTTON_START)
	frames(1)
	press(62,JOY_BUTTON_A)
	frames()
	print("SURVIVOR mode=",h.mode," seats=",h.controls.seats," p1=",h.duel.fighters[0].move," sample=",h.duel.fighters[0].held)
	expect(h.mode=="fight" and h.duel.fighters[0].move=="light","Single surviving pad controls the solo fighter")
	if h.controls.seats[0]==-1:
		tap(KEY_J)
		frames()
		print("KEYBOARD p1=",h.duel.fighters[0].move)
		tap(KEY_ESCAPE)
		tap(KEY_F6)
		tap(KEY_ESCAPE)
		frames(30)
		press(62,JOY_BUTTON_A)
		frames()
		print("F6 workaround seats=",h.controls.seats," p1=",h.duel.fighters[0].move)
	h.free()
	print("PROBE failures=",faults)
	quit(10 if faults else 0)
