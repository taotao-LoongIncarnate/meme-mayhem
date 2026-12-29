extends Node3D
const UiFonts = preload("res://fonts/ui_fonts.gd")
const Duel = preload("res://combat/duel.gd")
const Brain = preload("res://combat/brain.gd")
const Body = preload("res://visual/body.gd")
const Sparks = preload("res://visual/sparks.gd")
const Dojo = preload("res://visual/dojo.gd")
const Sound = preload("res://visual/sound.gd")
const Overlay = preload("res://visual/overlay.gd")
const LocalControls = preload("res://input/local_controls.gd")
var controls := LocalControls.new()
var recap := preload("res://after_round/recap.gd").new()
var focused := true
var settings_panel
var local_second := -1
var settings_open := false
var resume_after_settings := false
var feedback
var input_timer := 0.0
var input_notice := ""
var stage: Node3D
var fast := true
var switch_timer := 0.0
var camera := Camera3D.new()
var audio := Sound.new()
var fx := Sparks.new()
var overlay := Overlay.new()
var hud: Control
var duel
var bodies := []
var brains := []
var mode := "menu"
var prior := "menu"
# Discard commands routed to another page within the same physics interval.
var input_handoff := ""
var cursor := 0
var cpu := true
var level := 0
var swap := false
var round_id := 1
var wins := [0,0]
var clock := 0
var banner := ""
var held := controls.held
var edges := controls.edges
var auto := false
var captures := ""
var shot_list := []
var _preview_hold := false
var elapsed := 0
var match_point := false
var last_winner := -1
var muted := false
var guide_page := 0
var training := false
var showing := false
var show_swap := false
var pose_tick := 0
var page_clock := 0
var demo_blocked := false
var dummy := 0
var reset_wait := 0
const DUMMIES = ["站立","格挡","反击","连续重击"]
var rng := RandomNumberGenerator.new()

func set_fast(enabled: bool, scale_3d := 1.0):
	fast = enabled
	var viewport := get_viewport()
	viewport.msaa_3d = Viewport.MSAA_2X if fast else Viewport.MSAA_4X
	viewport.scaling_3d_scale = scale_3d if fast else 1.0
	if fast: _limit_resolution()
	for body in bodies: body.shadow.fast=fast
	if stage.has_method("set_performance_mode"): stage.set_performance_mode(fast)
	print("QUALITY fast=",fast," 3D=",viewport.scaling_3d_scale," MSAA=",viewport.msaa_3d)

func _limit_resolution():
	if fast:
		var pixels := DisplayServer.window_get_size()
		var span := minf(pixels.x, pixels.y*16.0/9.0)
		get_viewport().scaling_3d_scale = clampf(1280.0/maxf(span,1),0.25,1.0)

var asset_error := ""

func _asset_failure(reason: String):
	asset_error = reason
	push_error("FIGHTER_ASSETS: " + reason)
	set_process(false)
	set_physics_process(false)
	set_process_input(false)
	if DisplayServer.get_name()=="headless":
		get_tree().quit(2)
		return
	var layer := CanvasLayer.new()
	layer.layer = 100
	add_child(layer)
	var backdrop := ColorRect.new()
	backdrop.color = Color("150f22")
	layer.add_child(backdrop)
	backdrop.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var label := Label.new()
	label.text = "角色资源未就绪，无法开始对局\n\n"+reason+"\n\n请使用完整游戏包。"
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size",30)
	label.add_theme_font_override("font",UiFonts.BODY)
	layer.add_child(label)
	label.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

func _ready():
	var missing := Body.missing()
	if not missing.is_empty():
		_asset_failure("\n".join(missing))
		return
	get_viewport().size_changed.connect(_limit_resolution)
	rng.randomize()
	for arg in OS.get_cmdline_user_args():
		if arg == "--auto": auto = true
		if arg == "--high": fast = false
		if arg.begins_with("--shots="): captures = arg.trim_prefix("--shots=")
	if auto or captures != "": rng.seed = 3814
	var stage_path := "res://stage/arena.tscn"
	stage = load(stage_path).instantiate() if ResourceLoader.exists(stage_path) else Dojo.new()
	set_fast(fast)
	add_child(stage)
	add_child(camera)
	camera.fov = 36
	camera.current = true
	add_child(audio)
	var canvas := CanvasLayer.new()
	add_child(canvas)
	fx.camera = camera
	canvas.add_child(fx)
	fx.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	if ResourceLoader.exists("res://ui/hud.tscn"):
		hud = load("res://ui/hud.tscn").instantiate()
		canvas.add_child(hud)
		hud.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	overlay.host = self
	canvas.add_child(overlay)
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	fx.font = overlay.bold
	feedback = _component("res://training/feedback.gd",canvas)
	if not auto and captures == "":
		settings_panel = _component("res://settings/panel.gd",canvas)
	if settings_panel:
		settings_panel.closed.connect(_close_settings)
		fx.settings_panel = settings_panel
	Input.joy_connection_changed.connect(_joy_changed)
	for id in Input.get_connected_joypads(): controls.attach(id)
	_reset(false)
	if not asset_error.is_empty(): return
	if auto and captures == "": _start()
	print("DUEL READY stage=",stage.name," external HUD=",hud != null," renderer=",RenderingServer.get_current_rendering_method())

func _reset(play: bool):
	audio.clear_fight()
	if not play or round_id == 1: recap.reset()
	duel = Duel.new(swap)
	duel.fighters[1].cpu = cpu or training
	if training:
		for f in duel.fighters:
			f.meter = 3.0
			f.x = -0.595*f.face
		reset_wait = 0
	brains = [Brain.new(1,rng.randi()),Brain.new(level,rng.randi())]
	fx.sim = duel
	fx.bursts.clear()
	fx.shake = 0.0
	# Keep the two imported rigs across retries and seat swaps. Never share
	# a Skeleton3D between fighters, even when both slots use one appearance.
	var available := bodies.duplicate()
	bodies.clear()
	for f in duel.fighters:
		var body
		for candidate in available:
			if candidate.role==f.id:
				body=candidate
				available.erase(body)
				break
		if not body:
			body=Body.new()
			add_child(body)
			if not body.setup(f.id):
				_asset_failure(body.error)
				return
			body.pair=duel.fighters
		else:
			body.reset_pose(duel.fighters)
		body.shadow.fast=fast
		bodies.append(body)
		if not play: f.x = -1.06*f.face
		body.show_pose(f,0.0)
	for spare in available: spare.queue_free()
	fx.actors=bodies
	clock = 0
	pose_tick = 0
	mode = ("fight" if training else "intro") if play else "menu"
	banner = "第 %d 回合" % round_id if play and not training else ""
	controls.clear()
	if feedback and training and not showing: feedback.reset()
	fx.paused = false
	_camera(1,true)
	_sync()

func _start():
	if not showing: _prefer_single()
	round_id = 1
	wins = [0,0]
	match_point = false
	_reset(true)

func _menu(rebuild := true):
	if feedback: feedback.begin_session()
	if showing: swap = show_swap
	showing = false
	training = false
	_prefer_single()
	cursor = 0
	if rebuild: _reset(false)

func _notification(what):
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		focused = false
		_lost_input()
		for device in controls.devices.values(): device.buttons.clear()
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN or what == NOTIFICATION_WM_WINDOW_FOCUS_IN:
		focused = true

func _pause():
	if mode == "pause":
		mode = prior
		fx.paused = false
	else:
		audio.clear_fight()
		prior = mode
		mode = "pause"
		cursor = 0
		fx.paused = true
	_clear_player_input()
	_sync()

func _clear_player_input():
	controls.clear()
	if not duel or auto or showing or captures != "": return
	for f in duel.fighters:
		if f.cpu: continue
		f.last = 0
		f.held = 0
		f.fresh = 0
		f.buffer = 0
		f.command = 0

func _lost_input():
	resume_after_settings = false
	_clear_player_input()
	# Only non-final KOs/timeouts advance to another round without a menu.
	var advancing := mode in ["fight","intro"] or (mode=="end" and not match_point)
	if advancing and not auto and not showing and captures == "": _pause()
	if mode == "pause" or (mode == "guide" and fx.paused): input_handoff = "lost"

func _joy_changed(id: int, connected: bool):
	if connected:
		if controls.attach(id):
			_notice("手柄 %d 已连接" % (id+1))
			if settings_open: settings_panel.queue_redraw()
		return
	var seat := controls.seats.find(id)
	if seat < 0: return
	controls.detach(id)
	if settings_open: settings_panel.queue_redraw()
	if local_second == id: local_second = -1
	if seat == 0 or not (cpu or training): _lost_input()
	# Clear the parked controller's held inputs before making it playable.
	if seat == 0 and (cpu or training) and not showing and controls.seats[1] >= 0:
		_prefer_single()
		_notice("手柄 %d 断开   ·   %s 接管 1P" % [id+1,_seat_text(0)])
	else:
		_notice("手柄 %d 断开   ·   键盘可继续" % (id+1))

func _notice(message: String):
	input_notice = message
	input_timer = 2.8

func _seat_text(slot: int) -> String:
	var id: int = controls.seats[slot]
	return "手柄 %d" % (id+1) if id >= 0 else "键盘"

func _prefer_single():
	if cpu or training:
		if controls.devices.size()==1 and controls.seats[0] == -1:
			local_second = controls.seats[1]
			controls.seats.reverse()
	elif local_second >= 0:
		# Restore the borrowed local seat even if a second pad joined practice.
		if controls.seats[0] == local_second:
			controls.seats.reverse()
		local_second = -1

func _assign():
	if controls.devices.is_empty():
		_notice("未检测到手柄   ·   键盘可用")
		return
	if controls.devices.size()==1 and (cpu or training):
		_prefer_single()
		_notice("单人使用 1P   ·   本地双人可换席")
	else:
		local_second = -1
		controls.seats.reverse()
		_notice("手柄已换席   ·   键盘位置不变")
	_clear_player_input()
	audio.play("click")

func _component(path: String, canvas: CanvasLayer):
	if not ResourceLoader.exists(path): return null
	var component = load(path).new()
	canvas.add_child(component)
	component.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	component.hide()
	component.setup(self)
	return component

func _close_settings():
	settings_open = false
	settings_panel.hide()
	if resume_after_settings and mode == "pause":
		resume_after_settings = false
		_pause()
	else:
		_clear_player_input()
		_sync()

func _input_page() -> String:
	return "settings" if settings_open else ("show" if showing else mode)

func _input(event):
	if auto or captures != "" or not focused: return
	var key := 0
	# A non-playing route still tracks releases, pad button edges and stick centering.
	var state := "handoff" if input_handoff != "" else _input_page()
	if event is InputEventKey:
		key = controls.keyboard(event,state in ["intro","fight"])
	elif event is InputEventJoypadButton or event is InputEventJoypadMotion:
		key = controls.gamepad(event,state,training,cpu or training)
	else: return
	if key == 0: return
	if input_handoff != "":
		# Quality and mute are global except when editing the settings draft.
		if key in [KEY_F2, KEY_M] and not settings_open and input_handoff not in ["settings","lost"]:
			_route_key(key)
		return
	_route_key(key)
	# Keep normal selection, same-page navigation and combat chords immediate.
	if state != "menu" and state != _input_page(): input_handoff = state

func _route_key(key: int):
	if settings_open:
		settings_panel.handle_key(key)
		return
	if key == KEY_F6 and mode in ["menu","pause"]:
		_assign()
		return
	if key == KEY_F4 and settings_panel and not showing and mode in ["menu","pause","fight","intro"]:
		resume_after_settings = mode in ["fight","intro"]
		if resume_after_settings: _pause()
		settings_open = true
		_clear_player_input()
		settings_panel.show()
		settings_panel.open()
		return
	if key == KEY_F2:
		set_fast(not fast)
		switch_timer = 1.6
		audio.play("click")
		return
	if key == KEY_M:
		muted = not muted
		AudioServer.set_bus_mute(0,muted)
		if muted: audio.clear_fight(true)
		return
	if mode=="menu" and key==KEY_F3:
		show_swap = swap
		_showcase(swap)
		return
	if showing:
		if key in [KEY_ESCAPE, KEY_F3]: _menu()
		elif key in [KEY_ENTER,KEY_KP_ENTER,KEY_SPACE]:
			showing = false
			dummy = 0
			_start()
		elif key in [KEY_RIGHT,KEY_LEFT,KEY_TAB]: _showcase(not swap)
		return
	if mode in ["fight","intro"]:
		if key == KEY_ESCAPE: _pause()
		elif key == KEY_F1:
			_pause()
			_show_guide()
		elif training:
			if key == KEY_F5 and feedback: feedback.toggle()
			if key == KEY_R: _reset(true)
			if key == KEY_T: dummy = posmod(dummy+1,DUMMIES.size())
			if key == KEY_TAB:
				swap = not swap
				_reset(true)
		return
	if mode == "end": return
	var accept := key in [KEY_ENTER,KEY_KP_ENTER,KEY_SPACE,KEY_J]
	var back := key == KEY_ESCAPE
	var horizontal := int(key in [KEY_RIGHT,KEY_D])-int(key in [KEY_LEFT,KEY_A])
	var vertical := int(key in [KEY_DOWN,KEY_S])-int(key in [KEY_UP,KEY_W])
	if not (accept or back or horizontal or vertical or key in [KEY_F1,KEY_TAB]): return
	audio.play("click")
	if mode == "guide":
		if back or key==KEY_F1: mode = "pause" if fx.paused else "menu"
		elif accept or horizontal: guide_page = posmod(guide_page+(1 if accept else horizontal),3)
	elif mode == "menu":
		cursor = posmod(cursor+vertical,6)
		if key == KEY_F1 or cursor == 3 and accept: _show_guide()
		elif key == KEY_TAB or (cursor==1 and (horizontal or accept)):
			swap = not swap
			_reset(false)
		elif cursor==0 and horizontal:
			cpu = not cpu
			_prefer_single()
		elif cursor==2 and (horizontal or accept):
			cpu = true
			_prefer_single()
			level = posmod(level+(horizontal if horizontal else 1),3)
		elif cursor == 4 and accept:
			training = true
			dummy = 0
			_start()
		elif cursor == 5 and accept: get_tree().quit()
		elif cursor == 0 and accept: _start()
	elif mode == "pause":
		cursor = posmod(cursor+vertical,4)
		if back or accept and cursor == 0: _pause()
		elif key == KEY_F1 or accept and cursor == 1: _show_guide()
		elif accept and cursor == 2: _start()
		elif accept and cursor == 3: _menu()
	elif mode == "result":
		cursor = posmod(cursor+vertical,3)
		if back or accept and cursor==2: _menu()
		elif accept:
			if cursor==1: swap = not swap
			_start()
	_sync()

# Real inputs through the same fixed-tick simulation as practice.
func _showcase(echo_first: bool):
	swap = echo_first
	showing = true
	training = true
	page_clock = 0
	demo_blocked = false
	_start()

func _contact_poses():
	if duel.events.is_empty(): return
	var impact := false
	for event in duel.events:
		if event.kind in ["swing","hit","guard","vow","charge"]: impact = true
		if event.kind=="hit" and duel.winner==1-event.i:
			var f = duel.fighters[duel.winner]
			bodies[f.index].hold_contact(f,event.get("attack","super"))
	if impact:
		for f in duel.fighters: bodies[f.index].show_pose(f,0.0)

func _show_step():
	page_clock += 1
	var a := 0
	var b := 0
	if not swap:
		if page_clock==24: a = Duel.SKILL
		if page_clock==218: a = Duel.HEAVY
	else:
		if page_clock==24: a = Duel.HEAVY | Duel.SKILL
		if page_clock==214: a = Duel.SKILL
		if page_clock>=220: b = Duel.GUARD
	duel.tick(a,b)
	_contact_poses()
	audio.play_events(duel.events)
	for event in duel.events:
		if swap and event.kind=="guard" and event.i==1 and page_clock>=214: demo_blocked=true
		fx.add_event(event)
	if page_clock>=330: _showcase(not swap)
	_sync()

func _show_guide():
	guide_page = 0
	mode = "guide"
	controls.clear()
	_sync()

func _dummy_input() -> int:
	var t = duel.fighters[1]
	match dummy:
		1: return Duel.GUARD
		2:
			if t.stun > 0 or t.move != "": return 0
			if absf(t.x-duel.fighters[0].x)>1.5: return Duel.LEFT if t.face<0 else Duel.RIGHT
			return Duel.LIGHT if clock%2 else 0
		3:
			if absf(t.x-duel.fighters[0].x)>2.16: return Duel.LEFT if t.face<0 else Duel.RIGHT
			if clock%66 == 1: return Duel.HEAVY
	return 0

func _physics_process(_dt):
	input_handoff = ""
	if settings_open or _preview_hold: return
	elapsed += 1
	if captures != "": _preview()
	if mode=="menu":
		pose_tick = (pose_tick+1)%300
		# Presentation only. The selection does not run any combat ticks.
		for f in duel.fighters:
			var beat: int = (pose_tick+(150 if f.id=="echo" else 0))%300
			var intro_pose := ""
			var offset := 0
			if f.id=="oath":
				if beat<35:
					intro_pose = "vow"
					offset = 0
				elif beat>=79 and beat<136:
					intro_pose = "break"
					offset = 79
			else:
				if beat<43:
					intro_pose = "upper"
					offset = 0
				elif beat>=82 and beat<111:
					intro_pose = "bank"
					offset = 82
			f.move = intro_pose
			f.state = "idle" if intro_pose=="" else intro_pose
			f.frame = beat if intro_pose=="" else mini(f.duration()-1,int((beat-offset)*0.64))
		return
	if mode in ["pause","guide","result"]: return
	if showing:
		_show_step()
		return
	clock += 1
	if mode == "intro":
		if clock == 49:
			banner = "开 战"
			audio.play("cue")
		if clock >= 64:
			banner = ""
			mode = "fight"
			edges.fill(0)
			clock = 0
	elif mode == "fight":
		var a: int = brains[0].choose(duel,0) if auto and not training else controls.sample(0)
		var b: int
		if training:
			# An idle dummy must never run the CPU planner or inherit its telegraph.
			for fighter in duel.fighters: fighter.warning = ""
			if reset_wait:
				reset_wait -= 1
				if reset_wait == 0: _reset(true)
				return
			b = _dummy_input()
			duel.remaining = Duel.TIME
			var user = duel.fighters[0]
			if user.move == "" and not user.timer and clock%60==0: user.meter = 3.0
		else:
			b = brains[1].choose(duel,1) if cpu else controls.sample(1)
		edges.fill(0)
		duel.tick(a,b)
		_contact_poses()
		audio.play_events(duel.events)
		if training and feedback: feedback.step()
		for e in duel.events:
			if not training and not auto and captures == "": recap.observe(e)
			fx.add_event(e)
			if e.kind == "hit" and captures != "" and not "hit" in shot_list: _capture("hit")
		if duel.winner != -1:
			if training:
				reset_wait = 42
				_sync()
				return
			last_winner = duel.winner
			if last_winner != 2: wins[last_winner] += 1
			match_point = wins.max() >= 2
			mode = "end"
			clock = 0
			banner = "平 局" if last_winner == 2 else ("时间到" if not duel.remaining else "K.O.")
			print("ROUND ",round_id," score ",wins," hp ",duel.fighters[0].hp,"/",duel.fighters[1].hp)
	elif mode == "end":
		for f in duel.fighters:
			f.frame += 1
			f.y = move_toward(f.y,0.0,0.064)
			f.flash = maxi(0,f.flash-1)
		if captures != "" and clock==52 and match_point: _capture("ko")
		if clock > 94:
			if match_point:
				mode = "result"
				cursor = 0
				banner = ""
				if auto:
					print("MATCH COMPLETE ",wins)
					if captures != "":
						_camera(1,true)
						_capture("result")
					else: get_tree().quit()
			else:
				round_id += 1
				_reset(true)
	_sync()

func _sync():
	if feedback: feedback.visible = training and not showing and mode=="fight" and not settings_open
	if not hud: return
	hud.visible = mode in ["intro","fight","end"]
	if not hud.visible: return
	# The finishing pose holds contact through end frame 4. Keep the verdict
	# immediate, but let the HUD reveal the KO banner after the fist is visible.
	var message := "" if mode=="end" and banner=="K.O." and clock<5 else banner
	var data := {"round":round_id,"time":ceili(duel.remaining/60.0),"message":message}
	for f in duel.fighters:
		var tag := ("CPU" if f.cpu and not showing else "%dP"%(f.index+1))
		data["p%d"%(f.index+1)] = {"name":tag+"  "+f.label(),"hp":f.hp,"meter":f.meter,"wins":wins[f.index],"mechanic":f.info(),"id":f.id,"combo":f.combo,"cpu":f.cpu}
	hud.refresh(data)

var _air_span := 0.0
var _raised_arm := 0.0
var _last_span := 0.0

func _camera(dt: float, snap := false):
	var a = duel.fighters[0]
	var b = duel.fighters[1]
	var selection := mode=="menu" or mode=="guide" and not fx.paused
	var spread := absf(a.x-b.x)
	# Stay on the performers until their separation needs a wider shot.
	var open:=clampf((spread-1.55)/1.55,0.,1.)
	var close_z:=4.98-.14*open
	# Forecast separation for a brief push or a simultaneous backstep.
	var extra:=0. if snap else clampf((spread-_last_span)*.110/maxf(.001,dt),0.,.83)
	_last_span=spread
	var z:=maxf(close_z,.93*(spread+1.25+extra))
	var cx: float = (a.x+b.x)*0.5
	# Forecast the upper and lower edges in metres. vy is per physics tick.
	var high := maxf(a.y+5.0*maxf(a.vy,0.0), b.y+5.0*maxf(b.vy,0.0))
	var low := minf(a.y+6.0*minf(a.vy,0.0), b.y+6.0*minf(b.vy,0.0))
	var rise := maxf(0.0,high-0.12)
	# Follow shared lift vertically, reserving a strip of stage under both feet.
	var shared := 0.40*clampf(low,0.0,rise)
	var release := 1.50 if maxf(a.y,b.y)>0.0 else 3.60
	_air_span = rise-shared if snap else maxf(rise-shared,_air_span-release*dt)
	# Reserve space during the wind-up of the overhead glove. Let the
	# reservation expire gradually so the camera does not snap in on release.
	var lift:=0.
	for fighter in duel.fighters:
		match fighter.state:
			"win": lift=maxf(lift,1.47)
			"pledge": lift=maxf(lift,.81)
			"ninth","rise": lift=maxf(lift,.54)
			"super": lift=maxf(lift,.27)
	_raised_arm=lift if snap else maxf(lift,_raised_arm-1.68*dt)
	z = maxf(z,close_z+2.82*_air_span+_raised_arm)
	var cy := 1.106-.049*open+(.258*maxf(0.,_raised_arm-.25)+.55*_air_span+shared)*clampf((12.3-z)/3.45,0.0,1.0)
	if selection:
		z = 5.07
		cx = -1.18
		cy = 1.03
	elif showing:
		z = maxf(6.70,z)
		cy = 0.87
	elif mode=="result":
		z = 5.85
		cx = duel.fighters[last_winner].x-1.15
		cy = 1.29
		for f in duel.fighters: bodies[f.index].visible = f.index==last_winner
	var k := 1.0 if snap else 1.0-exp(-10*dt)
	var target := Vector3(cx,cy+0.137*z,z)
	# After both fighters land, follow the boots down a little sooner.
	# Zoom and upward tracking keep the original timing.
	var next := camera.position.lerp(target,k)
	if mode=="fight" and not showing and not snap and high<=.001 and camera.position.y>target.y:
		next.y = lerpf(camera.position.y,target.y,1.0-exp(-13.5*dt))
	camera.position = next
	camera.rotation.x = -atan(0.137)
	var shake: float = fx.shake * (settings_panel.shake_scale if settings_panel else 1.0)
	camera.h_offset = shake*sin(elapsed*2.46)
	camera.v_offset = shake*cos(elapsed*2.16)*0.53

func _process(dt):
	# A screenshot must see its own page even when several physics ticks
	# precede a single presentation. Resume at the next physics batch.
	_preview_hold = false
	input_timer = maxf(0,input_timer-dt)
	switch_timer = maxf(0,switch_timer-dt)
	if not fx.paused:
		_camera(dt)
		var step: float = 0.0 if duel.freeze and mode=="fight" else dt
		for f in duel.fighters:
			bodies[f.index].reduce_flash = settings_panel!=null and settings_panel.reduce_flash
			bodies[f.index].show_pose(f,step)
	overlay.queue_redraw()

func _preview():
	match elapsed:
		6: _capture("menu")
		12: _show_guide()
		16: _capture("guide")
		17: guide_page = 1
		18: _capture("oath")
		19: guide_page = 2
		20: _capture("echo")
		22: _showcase(false)
		154: _capture("pledge")
		256: _capture("palm")
		398: _capture("barrage")
		466: _capture("retained")
		589: _capture("blocked")
		650:
			_menu(false) # _start below builds the two bodies once.
			auto = true
			rng.seed = 3814
			_start()
		690: _capture("opening")
		722: _capture("fight")
		840: _capture("action")
		1010: _capture("duel")
		16000: get_tree().quit(1)

func _capture(label: String):
	_preview_hold = true
	shot_list.append(label)
	await RenderingServer.frame_post_draw
	var err := get_viewport().get_texture().get_image().save_png(captures.path_join(label+".png"))
	print("CAPTURE ",label," ",err)
	if label == "result": get_tree().quit()
