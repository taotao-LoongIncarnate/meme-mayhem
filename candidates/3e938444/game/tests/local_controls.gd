extends SceneTree
const D = preload("res://combat/duel.gd")
var host
var cases := 0
var failures := 0

class HelpProbe extends "res://visual/overlay.gd":
	var measured := 0
	var overflows := []
	var pages := 0

	func txt(s,x,y,sz,c=PAPER,align=0,font=bold,outline=0):
		var w: float = font.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,sz).x
		var left: float = x-align*w
		var right: float = left+w
		var limit := 353 if x==107 else 1510
		if left<88 or right>limit: overflows.append([s,left,right])
		measured+=1

	func _draw():
		if pages: return
		var prev: int = host.guide_page
		for i in 3:
			host.guide_page = i
			guide()
			pages += 1
		host.guide_page = prev

func check(ok: bool, title: String):
	cases += 1
	if not ok:
		failures += 1
		printerr("FAIL ",title)

func key(code: Key, down := true, physical := 0, alt := false):
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = physical if physical else code
	event.pressed = down
	event.alt_pressed = alt
	host._input(event)

func tap(code: Key):
	key(code)
	key(code,false)

func btn(id: int, button: JoyButton, down := true):
	var event := InputEventJoypadButton.new()
	event.device = id
	event.button_index = button
	event.pressed = down
	host._input(event)

func press(id: int, button: JoyButton):
	btn(id,button)
	btn(id,button,false)

func axis(id: int, code: JoyAxis, value: float):
	var event := InputEventJoypadMotion.new()
	event.device = id
	event.axis = code
	event.axis_value = value
	host._input(event)

func frames(n := 1):
	for i in n: host._physics_process(1.0/60)

func _initialize():
	call_deferred("run")

func run():
	host = load("res://main.tscn").instantiate()
	root.add_child(host)
	host.set_physics_process(false)
	for id in host.controls.devices.keys(): host._joy_changed(id,false)
	Input.joy_connection_changed.emit(4,true)
	host._joy_changed(4,true)
	check(host.controls.seats==[4,-1],"single pad assigned once, sparse id")
	axis(4,JOY_AXIS_LEFT_Y,0.34)
	axis(4,JOY_AXIS_LEFT_Y,0.49)
	check(host.cursor==0,"stick below threshold")
	axis(4,JOY_AXIS_LEFT_Y,0.8)
	axis(4,JOY_AXIS_LEFT_Y,0.47)
	axis(4,JOY_AXIS_LEFT_Y,0.95)
	check(host.cursor==1,"one menu event with hysteresis")
	axis(4,JOY_AXIS_LEFT_Y,0.1)
	axis(4,JOY_AXIS_LEFT_Y,-0.8)
	axis(4,JOY_AXIS_LEFT_Y,0.0)
	check(host.cursor==0,"rearmed stick")
	press(4,JOY_BUTTON_X)
	check(host.mode=="guide","pad guide")
	press(4,JOY_BUTTON_DPAD_RIGHT)
	check(host.guide_page==1,"guide next")
	press(4,JOY_BUTTON_B)
	frames(1)
	press(4,JOY_BUTTON_Y)
	check(host.showing,"pad demo")
	press(4,JOY_BUTTON_DPAD_RIGHT)
	check(host.showing and host.swap,"demo swap")
	press(4,JOY_BUTTON_A)
	frames()
	check(host.training and not host.showing and host.swap and host.duel.fighters[0].move=="","demo takeover no phantom light")
	press(4,JOY_BUTTON_RIGHT_SHOULDER)
	check(host.dummy==1,"practice dummy")
	press(4,JOY_BUTTON_RIGHT_STICK)
	check(not host.swap and host.clock==0,"practice swap")
	press(4,JOY_BUTTON_RIGHT_SHOULDER)
	press(4,JOY_BUTTON_RIGHT_SHOULDER)
	press(4,JOY_BUTTON_RIGHT_SHOULDER)
	check(host.dummy==0,"dummy loop")
	var original: bool = host.swap
	key(KEY_TAB,true,KEY_TAB,true)
	key(KEY_TAB,false)
	check(host.swap==original,"Alt Tab cannot swap")
	press(4,JOY_BUTTON_A)
	frames()
	check(host.duel.fighters[0].move=="light","short press reaches duel")
	press(4,JOY_BUTTON_LEFT_SHOULDER)
	check(host.duel.fighters[0].move=="" and host.duel.fighters[0].meter==3,"reset")
	chords()
	press(4,JOY_BUTTON_BACK)
	check(host.mode=="guide" and host.fx.paused,"guide from practice pauses")
	frames(1)
	press(4,JOY_BUTTON_BACK)
	check(host.mode=="pause","guide returns to pause")
	frames(1)
	press(4,JOY_BUTTON_START)
	check(host.mode=="fight","start resumes")
	frames(1)
	press(4,JOY_BUTTON_START)
	frames(1)
	press(4,JOY_BUTTON_DPAD_UP)
	press(4,JOY_BUTTON_A)
	check(host.mode=="menu" and not host.training,"pad returns to selection")
	frames(1)
	tap(KEY_F3)
	press(4,JOY_BUTTON_B)
	check(host.mode=="menu" and not host.showing,"F3 exit")
	frames(1)
	press(4,JOY_BUTTON_DPAD_RIGHT)
	press(4,JOY_BUTTON_LEFT_STICK)
	check(not host.cpu and host.controls.seats==[-1,4],"keyboard P1 pad P2")
	press(4,JOY_BUTTON_DPAD_LEFT)
	check(host.cpu and host.controls.seats==[4,-1],"single switches to P1")
	press(4,JOY_BUTTON_DPAD_RIGHT)
	check(not host.cpu and host.controls.seats==[-1,4],"restore preferred local seat")
	press(4,JOY_BUTTON_START)
	frames(64)
	tap(KEY_J)
	press(4,JOY_BUTTON_X)
	frames()
	check(host.duel.fighters[0].move=="light" and host.duel.fighters[1].move=="upper","keyboard vs gamepad")
	aliases()
	host._joy_changed(7,true)
	host._joy_changed(9,true)
	check(host.controls.seats==[7,4] and host.controls.devices.size()==2,"attach in vacant seat and ignore third")
	press(9,JOY_BUTTON_START)
	check(host.mode=="fight","unassigned pad cannot pause")
	press(4,JOY_BUTTON_START)
	frames(1)
	tap(KEY_F6)
	check(host.controls.seats==[4,7] and host.mode=="pause","F6 swaps both seats")
	press(7,JOY_BUTTON_START)
	frames(1)
	var bits := [D.LEFT,D.RIGHT,D.UP,D.DOWN,D.LIGHT,D.HEAVY,D.SKILL,D.GUARD]
	for i in 8:
		var button = host.controls.BUTTONS[i]
		btn(4,button)
		btn(7,button)
		check(host.held==[bits[i],bits[i]],"both pads mapping "+str(i))
		btn(4,button,false)
		check(host.held==[0,bits[i]],"independent release "+str(i))
		btn(7,button,false)
	axis(4,JOY_AXIS_LEFT_X,0.85)
	btn(4,JOY_BUTTON_DPAD_RIGHT)
	axis(4,JOY_AXIS_LEFT_X,0.25)
	check(host.held[0]==D.RIGHT,"recenter keeps dpad")
	btn(4,JOY_BUTTON_DPAD_RIGHT,false)
	axis(4,JOY_AXIS_LEFT_X,-0.85)
	axis(4,JOY_AXIS_LEFT_Y,0.67)
	check(host.held[0]==(D.DOWN|D.LEFT),"diagonal")
	key(KEY_I)
	btn(4,JOY_BUTTON_B)
	key(KEY_I,false)
	check(bool(host.held[0]&D.GUARD),"pad keeps guard")
	key(KEY_I)
	btn(4,JOY_BUTTON_B,false)
	check(bool(host.held[0]&D.GUARD),"keyboard keeps guard")
	host.duel.freeze=3
	key(KEY_L)
	frames()
	check(host.duel.fighters[0].buffer>0,"pending move in hitstop")
	host._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	check(host.mode=="pause" and host.held==[0,0] and host.edges==[0,0],"focus clears inputs")
	check(not host.duel.fighters[0].buffer and not host.duel.fighters[0].last and not host.duel.fighters[0].fresh,"focus clears buffered actions")
	tap(KEY_ESCAPE)
	press(7,JOY_BUTTON_START)
	check(host.mode=="pause","unfocused input rejected")
	host._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	frames(1)
	press(7,JOY_BUTTON_START)
	frames(1)
	axis(4,JOY_AXIS_LEFT_X,-0.98)
	check(host.mode=="fight" and host.held==[0,0],"resuming requires fresh stick tilt")
	axis(4,JOY_AXIS_LEFT_X,0.0)
	axis(4,JOY_AXIS_LEFT_X,0.8)
	check(host.held[0]==D.RIGHT,"stick rearmed")
	btn(7,JOY_BUTTON_B)
	Input.joy_connection_changed.emit(7,false)
	check(host.mode=="pause" and host.held==[0,0] and host.controls.seats==[4,-1],"disconnect pauses and preserves other pad")
	host._joy_changed(2,true)
	check(host.controls.seats==[4,2],"replacement in empty seat")
	frames(1)
	press(2,JOY_BUTTON_START)
	press(7,JOY_BUTTON_A)
	check(host.mode=="fight" and host.held==[0,0] and host.edges==[0,0],"stale device rejected")
	frames(1)
	host._menu()
	host.cpu=true
	press(4,JOY_BUTTON_A)
	frames(64)
	press(2,JOY_BUTTON_START)
	press(2,JOY_BUTTON_X)
	check(host.mode=="fight" and host.edges==[0,0],"CPU seat locked")
	host._joy_changed(2,false)
	check(host.mode=="fight","unused CPU pad removal is harmless")
	host._joy_changed(4,false)
	check(host.mode=="pause","active pad unplug")
	frames(1)
	tap(KEY_ESCAPE)
	frames(1)
	key(KEY_I)
	check(host.held[0]==D.GUARD,"keyboard available without pads")
	host._menu()
	check(host.held==[0,0] and host.edges==[0,0],"menu clears sources")
	var injected := InputEventKey.new()
	injected.keycode = KEY_DOWN
	injected.physical_keycode = KEY_DOWN
	injected.pressed = true
	Input.parse_input_event(injected)
	Input.flush_buffered_events()
	check(host.cursor==1,"Godot event dispatch")
	var up := injected.duplicate()
	up.pressed = false
	Input.parse_input_event(up)
	Input.flush_buffered_events()
	check(host.cursor==1,"release is not another menu step")
	host._joy_changed(3,true)
	for down in [true,false]:
		var pad := InputEventJoypadButton.new()
		pad.device = 3
		pad.button_index = JOY_BUTTON_DPAD_UP
		pad.pressed = down
		Input.parse_input_event(pad)
		Input.flush_buffered_events()
	check(host.cursor==0,"Godot joypad dispatch")
	control_boundaries()
	component_hooks()
	ui_feedback_checks()
	var probe := HelpProbe.new()
	probe.host = host
	root.add_child(probe)
	await process_frame
	await process_frame
	check(probe.pages==3 and probe.measured==57,"all guide rows measured")
	check(probe.overflows.is_empty(),"guide text bounds "+str(probe.overflows))
	print("GUIDE pages=",probe.pages," lines=",probe.measured," overflow=",probe.overflows.size())
	probe.queue_free()
	var duel = D.new(false)
	var echo = duel.fighters[1]
	check(duel.fighters[0].info().contains("只按技"),"vow hint explains neutral")
	duel.tick(0,D.RIGHT|D.SKILL)
	check(duel.events.any(func(e): return e.text.contains("先按前＋技")),"missing plate instruction")
	echo.plate=12
	check(echo.info().contains("后＋技"),"outbound plate can return")
	echo.plate=-12
	check(echo.info().contains("回程中") and not echo.info().contains("后＋技"),"no second recall on return")
	print("INPUT cases=",cases," failures=",failures)
	host.queue_free()
	await process_frame
	await process_frame
	quit(int(failures>0))

func aliases():
	for i in 4:
		var primary: Key = host.controls.ALT_P2[i]
		var keypad: Key = host.controls.MAP[1][4+i]
		for pair in [[primary,keypad],[keypad,primary]]:
			key(pair[0])
			tap(pair[1])
			check(host.held[1]==(16<<i),"alias hold "+str(pair))
			key(pair[0],false)
			check(host.held[1]==0,"alias release "+str(pair))
	key(KEY_AMPERSAND,true,KEY_1)
	check(host.held[1]==D.LIGHT,"physical 1 maps on alternate layouts")
	key(KEY_AMPERSAND,false,KEY_1)
	check(host.held[1]==0,"physical 1 release")
	key(KEY_J,true,KEY_1)
	check(host.held==[0,D.LIGHT],"physical match cannot feed two seats")
	key(KEY_J,false,KEY_1)

func chords():
	for delay in [1,2,3]:
		press(4,JOY_BUTTON_LEFT_SHOULDER)
		btn(4,JOY_BUTTON_X)
		frames(delay)
		key(KEY_L)
		frames()
		check((host.duel.fighters[0].move=="pledge")==(delay<=2),"pad heavy keyboard skill "+str(delay))
		key(KEY_L,false)
		btn(4,JOY_BUTTON_X,false)
		press(4,JOY_BUTTON_LEFT_SHOULDER)
		key(KEY_L)
		frames(delay)
		btn(4,JOY_BUTTON_B)
		frames()
		check(host.duel.fighters[0].enhanced==(delay<=2),"keyboard skill pad guard "+str(delay))
		btn(4,JOY_BUTTON_B,false)
		key(KEY_L,false)
	press(4,JOY_BUTTON_LEFT_SHOULDER)
	btn(4,JOY_BUTTON_A)
	frames()
	key(KEY_J)
	btn(4,JOY_BUTTON_A,false)
	frames(32)
	check(host.duel.fighters[0].move=="" and host.held[0]==D.LIGHT,"no repeat after source handover")
	key(KEY_J,false)
	press(4,JOY_BUTTON_LEFT_SHOULDER)

func control_boundaries():
	host.training = true
	host.swap = false
	host._start()
	for first in [KEY_K,KEY_L]:
		var second := KEY_L if first==KEY_K else KEY_K
		tap(KEY_R)
		tap(first)
		tap(second)
		frames(2)
		var f = host.duel.fighters[0]
		check(f.meter==3 and f.timer==0 and f.move==("heavy" if first==KEY_K else "vow"),"separate taps keep first "+str(first))
		for n in [0,1,2]:
			tap(KEY_R)
			key(first)
			frames(n)
			press(3,JOY_BUTTON_Y if first==KEY_K else JOY_BUTTON_X)
			key(first,false)
			frames()
			f = host.duel.fighters[0]
			check(f.move=="pledge" and f.meter==0,"real cross-source overlap "+str([first,n]))
	tap(KEY_R)
	tap(KEY_L)
	press(3,JOY_BUTTON_B)
	frames()
	check(host.duel.fighters[0].meter==3 and not host.duel.fighters[0].enhanced,"separate skill and guard do not EX")
	tap(KEY_R)
	btn(3,JOY_BUTTON_Y)
	frames()
	tap(KEY_I)
	btn(3,JOY_BUTTON_Y,false)
	frames()
	check(host.duel.fighters[0].enhanced,"actual guard overlap retained")
	tap(KEY_R)
	key(KEY_A)
	key(KEY_D)
	press(3,JOY_BUTTON_X)
	frames()
	check(host.duel.fighters[0].held==D.HEAVY,"opposite directions neutral for attacks")
	key(KEY_A,false)
	key(KEY_D,false)
	tap(KEY_R)
	tap(KEY_A)
	key(KEY_D)
	press(3,JOY_BUTTON_Y)
	frames()
	check(host.duel.fighters[0].held==(D.RIGHT|D.SKILL),"latest direction wins after release")
	key(KEY_D,false)
	tap(KEY_R)
	for idx in 4:
		var logical = [KEY_AMPERSAND,KEY_AT,KEY_QUOTEDBL,KEY_PERCENT][idx]
		var physical = host.controls.ALT_P2[idx]
		key(logical,true,physical)
		check(host.held[1]==16<<idx,"physical row "+str(idx))
		key(physical,false,physical)
		check(host.held[1]==0,"release with changed layout "+str(idx))
	key(KEY_Q,true,KEY_A)
	tap_physical_alias()
	check(host.held[0]==D.LEFT,"alias source on alternate keyboard")
	key(KEY_Q,false,KEY_A)
	host._menu()

func tap_physical_alias():
	key(KEY_A,true,KEY_Q)
	key(KEY_A,false,KEY_Q)

func ui_feedback_checks():
	host._menu()
	for id in host.controls.devices.keys(): host._joy_changed(id,false)
	host.cpu=true
	host.level=0
	host.swap=false
	host.rng.seed=18500
	host._start()
	frames(64)
	var found := false
	for n in 270:
		frames()
		var label: String=host.overlay.warning_label(host.duel.fighters[1])
		if label!="":
			found=host.brains[1].planned!=0 and host.brains[1].tell>0
			break
	check(found,"CPU battle shows a real pending action")
	host._menu()
	host.training=true
	for target in 4:
		host.dummy=target
		host._start()
		var before: int=host.brains[1].rng.state
		var clean := true
		for n in 180:
			frames()
			var f=host.duel.fighters[1]
			if f.warning!="" or host.overlay.warning_label(f)!="" or host.brains[1].planned!=0: clean=false
		check(clean and before==host.brains[1].rng.state,"no CPU plan in dummy mode %d"%target)
	host._menu()
	host.cpu=false
	check(host.overlay.card_hint(1,false).begins_with("1 ") and host.overlay.card_hint(1,true).begins_with("3 "),"2P keyboard selection")
	host.cpu=true
	check(host.overlay.card_hint(1,false).begins_with("轻击"),"CPU selection has no phantom keys")
	host._menu()
	host.training=true
	host.swap=false
	host.dummy=0
	host._start()
	tap(KEY_TAB)
	var c=host.feedback.coach
	key(KEY_A)
	tap(KEY_L)
	frames(3)
	key(KEY_A,false)
	check(host.swap and c.tip().contains("无盘可撤"),"Tab Echo A+L missing plate")
	tap(KEY_R)
	key(KEY_D)
	tap(KEY_L)
	frames(42)
	tap(KEY_L)
	frames(2)
	key(KEY_D,false)
	check(c.tip().contains("盘在外"),"D+L repeat after 42 ticks")
	key(KEY_A)
	tap(KEY_L)
	frames(20)
	tap(KEY_L)
	frames(3)
	key(KEY_A,false)
	check(c.tip().contains("回程中"),"A+L repeat after 20 ticks")
	host._menu()
	for pad in [false,true]:
		if pad:
			host._joy_changed(6,true)
			host._joy_changed(9,true)
		host.swap=false
		tap(KEY_F3)
		tap(KEY_RIGHT)
		frames(84)
		var d=host.duel
		var t=d.fighters[1]
		check(host.swap and host.showing and d.freeze==3 and d.fighters[0].move=="super" and t.stun==10 and t.locked and host.overlay.demo_reserve()[1].contains("等收招"),"frame 84 is locked")
		frames(13)
		check(host.page_clock==97 and t.locked and host.overlay.demo_reserve()[1].contains("等收招"),"last lock step still waiting")
		frames()
		check(host.page_clock==98 and not d.freeze and not t.stun and not t.locked and d.fighters[0].move=="" and host.overlay.demo_reserve()[1].contains("双方都能行动"),"both playable after recovery")
		frames(116)
		var before: Array=host.overlay.demo_block()
		check(not host.demo_blocked and before[0]==("1P  Y" if pad else "1P  L") and before[1]==("2P 按 B 防御第九击" if pad else "2P 按 5 防御第九击"),"demo before guard by seat")
		frames(19)
		check(host.page_clock==233 and t.hp==82 and not host.demo_blocked,"guard not yet resolved")
		frames()
		check(host.page_clock==234 and host.demo_blocked and t.hp==80 and host.overlay.demo_block()[1].contains("挡住"),"demo acknowledges actual ninth guard")
		tap(KEY_ENTER)
		frames(90)
		check(not host.showing and host.training and host.duel.fighters[1].warning=="" and host.brains[1].planned==0,"demo takeover clears warnings")
		var ui=host.feedback
		for echo in [true,false]:
			if host.swap!=echo: tap(KEY_TAB)
			host.dummy=0
			tap(KEY_R)
			var last := 5 if echo else 4
			for index in last+2:
				var verb := "换课" if index<last else ("隐藏" if index==last else "显示")
				var hint: String=("LS " if pad else "F5 ")+verb
				var bar: String=host.overlay.training_prompt()
				check(bar.ends_with(hint) and ui.lesson_hint()==hint and host.overlay.bold.get_string_size(bar,HORIZONTAL_ALIGNMENT_LEFT,-1,20).x<=590,"lesson shortcut in bar "+bar)
				for compact in [0,1]:
					ui._compact_ticks=compact
					var rows: Array=ui.rows()
					check(rows.is_empty() if index>last else rows[0 if compact else 1][2].contains(hint),"lesson shortcut in card "+hint)
				if index==4:
					check(ui.lesson_tip().begins_with("RB" if pad else "T"),"counter target selection")
					host.dummy=3
					tap(KEY_R)
					check(ui.lesson_tip().begins_with("等重击"),"no redundant target switching")
				if pad: press(6,JOY_BUTTON_LEFT_STICK)
				else: tap(KEY_F5)
		host._menu()

func settings_roundtrip():
	var panel = host.settings_panel
	var dir := ProjectSettings.globalize_path("res://").path_join("../.runs/verification")
	DirAccess.make_dir_recursive_absolute(dir)
	panel.storage_path = dir.path_join("pad-settings-%d.json" % Time.get_ticks_usec())
	var initial: int = host.cursor
	press(3,JOY_BUTTON_RIGHT_SHOULDER)
	press(3,JOY_BUTTON_DPAD_LEFT)
	press(3,JOY_BUTTON_DPAD_DOWN)
	press(3,JOY_BUTTON_A)
	press(3,JOY_BUTTON_DPAD_DOWN)
	press(3,JOY_BUTTON_DPAD_RIGHT)
	press(3,JOY_BUTTON_DPAD_DOWN)
	press(3,JOY_BUTTON_DPAD_DOWN)
	press(3,JOY_BUTTON_DPAD_LEFT)
	press(3,JOY_BUTTON_DPAD_DOWN)
	press(3,JOY_BUTTON_A)
	press(3,JOY_BUTTON_DPAD_DOWN)
	press(3,JOY_BUTTON_DPAD_RIGHT)
	check(panel.cursor==7 and not FileAccess.file_exists(panel.storage_path),"pad edits remain draft")
	press(3,JOY_BUTTON_A)
	check(not host.settings_open and initial==host.cursor and FileAccess.file_exists(panel.storage_path),"save restores menu focus")
	check(not host.fast and host.muted and AudioServer.is_bus_mute(0) and panel.volume==90,"apply volume mute and quality")
	check(is_equal_approx(db_to_linear(AudioServer.get_bus_volume_db(0)),0.9),"game bus gain")
	check(panel.reduce_flash and host.fx.settings_panel.reduce_flash and panel.shake_scale==0.75,"saved flash and shake options")
	host.fx.shake=0.17
	host.elapsed=5
	host._camera(1,true)
	check(is_equal_approx(host.camera.h_offset,0.17*0.75*sin(5*2.46)) and is_equal_approx(host.camera.v_offset,0.17*0.75*cos(5*2.16)*0.53),"shake scales both axes")
	host.fx.shake=0.0
	frames(1)
	tap(KEY_F4)
	press(3,JOY_BUTTON_DPAD_UP)
	press(3,JOY_BUTTON_DPAD_LEFT)
	press(3,JOY_BUTTON_A)
	press(3,JOY_BUTTON_A)
	check(not host.settings_open and host.fast and not host.muted and not panel.reduce_flash and panel.shake_scale==1.0,"restore defaults")
	check(Engine.max_fps==60 and ProjectSettings.get_setting("display/window/vsync/vsync_mode")==1,"settings keep cap and vsync")

func component_hooks():
	check(host.settings_panel!=null and host.feedback!=null,"real components")
	if not host.settings_panel or not host.feedback: return
	var panel=host.settings_panel
	var coach=host.feedback
	check(host.fx.settings_panel==panel and panel.shake_scale==1.0 and not panel.reduce_flash,"default effects")
	check(Engine.max_fps==60 and Engine.physics_ticks_per_second==60,"frame limits")
	settings_roundtrip()
	frames(1)
	tap(KEY_M)
	tap(KEY_F2)
	tap(KEY_F4)
	check(panel.draft.muted and not panel.draft.fast,"F2 and M mirrored to options")
	tap(KEY_M)
	tap(KEY_F2)
	check(host.muted and not host.fast and panel.draft.fast and not panel.draft.muted,"draft does not change live game")
	tap(KEY_ESCAPE)
	check(host.muted and not host.fast and not host.settings_open,"cancel discards options")
	frames(1)
	tap(KEY_M)
	tap(KEY_F2)
	tap(KEY_F4)
	press(3,JOY_BUTTON_DPAD_DOWN)
	check(host.settings_open and host.settings_panel.visible and host.settings_panel.cursor==1 and host.cursor==0,"isolated settings navigation")
	press(3,JOY_BUTTON_B)
	check(not host.settings_open and host.mode=="menu","cancel settings to menu")
	frames(1)
	press(3,JOY_BUTTON_RIGHT_SHOULDER)
	tap(KEY_F4)
	check(not host.settings_open and not host.settings_panel.visible,"pad settings / F4 cancel")
	frames(1)
	press(3,JOY_BUTTON_DPAD_UP)
	press(3,JOY_BUTTON_DPAD_UP)
	press(3,JOY_BUTTON_A)
	frames(3)
	check(host.training and host.feedback.visible and host.dummy==0,"fresh practice shows coach")
	tap(KEY_F5)
	press(3,JOY_BUTTON_LEFT_STICK)
	check(coach.coach.goal==coach.Coach.Goal.FIRST and coach.coach._clock==3,"coach toggles and post-tick steps")
	for i in 3: tap(KEY_F5)
	check(coach.rows().is_empty(),"oath hides after its fifth lesson")
	press(3,JOY_BUTTON_LEFT_SHOULDER)
	check(coach.rows().is_empty(),"reset retains hidden state")
	press(3,JOY_BUTTON_LEFT_STICK)
	check(not coach.rows().is_empty() and coach.coach.goal==0,"hidden cycles to mechanism")
	press(3,JOY_BUTTON_RIGHT_STICK)
	for i in 5: press(3,JOY_BUTTON_LEFT_STICK)
	check(coach.coach.goal==coach.Coach.Goal.NINTH and coach.coach.role=="echo","echo sixth lesson")
	press(3,JOY_BUTTON_RIGHT_STICK)
	check(coach.coach.goal==0 and coach.coach.role=="oath","swap returns to mechanism")
	press(3,JOY_BUTTON_A)
	frames(6)
	check(coach.coach.hits==1 and coach.coach.total==5 and coach.coach.inputs(true).contains("A"),"real coach observes player input and hit")
	press(3,JOY_BUTTON_LEFT_SHOULDER)
	check(coach.coach.total==0 and coach.coach.history.is_empty(),"reset clears history")
	tap(KEY_F4)
	var old_clock: int=host.clock
	frames(10)
	check(host.settings_open and host.clock==old_clock and not host.feedback.visible,"settings freeze practice")
	tap(KEY_ESCAPE)
	check(host.mode=="fight" and host.feedback.visible,"restore direct settings entry")
	frames(1)
	press(3,JOY_BUTTON_START)
	frames(1)
	press(3,JOY_BUTTON_RIGHT_SHOULDER)
	frames(1)
	press(3,JOY_BUTTON_BACK)
	check(host.mode=="pause" and not host.settings_open and not host.feedback.visible,"settings from pause stay paused")
	frames(1)
	press(3,JOY_BUTTON_START)
	frames(1)
	tap(KEY_F4)
	host._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	host._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	frames(1)
	tap(KEY_F4)
	check(host.mode=="pause" and not host.settings_open,"focus loss prevents settings auto-resume")
	frames(1)
	host._menu()
	tap(KEY_F3)
	check(not host.feedback.visible,"coach hidden during demonstration")
	frames(110)
	press(3,JOY_BUTTON_A)
	check(coach.visible and coach.coach.goal==0 and coach.coach.history.is_empty(),"F3 takeover fresh session")
	frames(1)
	tap(KEY_F5)
	host._menu()
	check(coach.coach.goal==0 and not coach.visible,"menu clears last lesson")
