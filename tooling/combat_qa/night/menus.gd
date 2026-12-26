extends SceneTree
const A=JOY_BUTTON_A
const B=JOY_BUTTON_B
const X=JOY_BUTTON_X
const Y=JOY_BUTTON_Y
const LS=JOY_BUTTON_LEFT_STICK
const RS=JOY_BUTTON_RIGHT_STICK
const LB=JOY_BUTTON_LEFT_SHOULDER
const RB=JOY_BUTTON_RIGHT_SHOULDER
const UP=JOY_BUTTON_DPAD_UP
const DN=JOY_BUTTON_DPAD_DOWN
const LT=JOY_BUTTON_DPAD_LEFT
const RT=JOY_BUTTON_DPAD_RIGHT
const START=JOY_BUTTON_START
const BACK=JOY_BUTTON_BACK
var h
var panel
var path: String
var phase: String
var count:=0
var fails:=0

func _initialize():
	call_deferred("run")

func redirect(node):
	var s=node.get_script()
	if s and s.resource_path=="res://settings/panel.gd":
		node.storage_path=path

func check(id,ok,detail=""):
	count+=1
	if not ok: fails+=1
	print("PASS|" if ok else "FAIL|",phase,".",id,"|",detail)

func frames(n):
	for i in n: h._physics_process(1.0/60)

func key(k,down):
	var ev=InputEventKey.new()
	ev.keycode=k
	ev.physical_keycode=k
	ev.pressed=down
	root.push_input(ev,true)

func tap(k):
	key(k,true)
	key(k,false)

func attach(id, plugged=true):
	Input.joy_connection_changed.emit(id,plugged)

func button(b,pressed,id=3):
	var ev=InputEventJoypadButton.new()
	ev.device=id
	ev.button_index=b
	ev.pressed=pressed
	root.push_input(ev,true)

func pad(b,id=3):
	button(b,true,id)
	button(b,false,id)

func axis(x,id=3):
	var ev=InputEventJoypadMotion.new()
	ev.device=id
	ev.axis=JOY_AXIS_LEFT_X
	ev.axis_value=x
	root.push_input(ev,true)

func live(volume, muted, fast):
	return panel.volume==volume and h.muted==muted and AudioServer.is_bus_mute(0)==muted and absf(AudioServer.get_bus_volume_db(0)-linear_to_db(volume/100.0))<0.01 and h.fast==fast and h.stage.get_node("Sun").shadow_enabled!=fast

func save():
	check("defaults",live(100,false,true) and not FileAccess.file_exists(path))
	tap(KEY_M)
	tap(KEY_F2)
	tap(KEY_F4)
	check("runtime_to_draft",h.settings_open and panel.draft.muted and not panel.draft.fast and live(100,true,false),panel.draft)
	tap(KEY_M)
	tap(KEY_F2)
	tap(KEY_LEFT)
	check("preview_isolated",not panel.draft.muted and panel.draft.fast and panel.draft.volume==90 and live(100,true,false))
	tap(KEY_ESCAPE)
	check("cancel",not h.settings_open and not FileAccess.file_exists(path) and live(100,true,false))
	attach(3)
	pad(RB)
	for i in 3: pad(LT)
	pad(UP)
	pad(A)
	check("pad_commit",FileAccess.file_exists(path) and not h.settings_open and live(70,true,false),panel.volume)
	if not FileAccess.file_exists(path): return
	var original=FileAccess.get_file_as_string(path)
	tap(KEY_F4)
	tap(KEY_UP)
	tap(KEY_UP)
	tap(KEY_ENTER)
	check("default_staged",panel.cursor==7 and panel.draft.volume==100 and live(70,true,false))
	pad(B)
	check("cancel_default",live(70,true,false) and original==FileAccess.get_file_as_string(path) and not h.settings_open)
	tap(KEY_F2)
	tap(KEY_M)
	check("unsaved_shortcuts",live(70,false,true) and original==FileAccess.get_file_as_string(path))

func restart():
	check("read_saved_on_process_start",live(70,true,false),[panel.volume,h.muted,h.fast])
	tap(KEY_F4)
	tap(KEY_F2)
	tap(KEY_M)
	tap(KEY_UP)
	tap(KEY_ENTER)
	check("keyboard_commit",live(70,false,true) and not h.settings_open)
	tap(KEY_RIGHT)
	tap(KEY_ENTER)
	frames(65)
	var t=h.duel.remaining
	tap(KEY_F4)
	frames(30)
	check("freeze_f4",h.settings_open and h.mode=="pause" and t==h.duel.remaining)
	tap(KEY_F4)
	check("return_f4",h.mode=="fight" and not h.settings_open)
	tap(KEY_F4)
	h.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	tap(KEY_ESCAPE)
	check("unfocused_reject",h.settings_open and h.mode=="pause")
	h.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	tap(KEY_ESCAPE)
	check("focus_stays_paused",h.mode=="pause" and not h.settings_open)
	tap(KEY_ESCAPE)
	attach(3)
	tap(KEY_F4)
	attach(3,false)
	tap(KEY_ESCAPE)
	check("unplug_stays_paused",h.mode=="pause" and not h.settings_open)
	tap(KEY_ESCAPE)
	frames(2)
	check("continue_keyboard",h.mode=="fight" and h.duel.remaining==t-2)

func run():
	var args=OS.get_cmdline_user_args()
	phase=args[0]
	path=args[1]
	if DisplayServer.get_name()!="headless" or not path.is_absolute_path() or path.get_file()!="preferences.json" or not path.get_base_dir().get_file().begins_with("NightExternal-"):
		quit(2)
		return
	node_added.connect(redirect)
	h=load("res://main.tscn").instantiate()
	root.add_child(h)
	h.set_process(false)
	h.set_physics_process(false)
	panel=h.settings_panel
	if panel.storage_path!=path or not h.controls.devices.is_empty():
		quit(3)
		return
	match phase:
		"save": save()
		"restart": restart()
		"pad": pad_session()
		"coach": course()
		"match": match_session()
		"cue": cues()
	h.queue_free()
	await process_frame
	await process_frame
	print("MENU_DONE|",phase,"|cases=",count," failures=",fails)
	quit(int(fails>0))

func pad_session():
	attach(3)
	pad(Y)
	pad(RT)
	frames(115)
	var retained=h.duel.fighters[0].stock
	pad(A)
	frames(2)
	check("demo_to_practice",retained==9 and h.training and h.swap and not h.showing and not h.duel.fighters[0].stock and h.duel.fighters[0].meter==3 and h.duel.fighters[1].hp==100)
	pad(LS)
	pad(LB)
	frames(1)
	check("ls_lesson_lb_reset",h.feedback.coach.goal==1 and h.feedback._pad and h.feedback.visible,h.feedback.coach.command(true))
	pad(A)
	frames(6)
	pad(X)
	frames(24)
	check("pad_confirm",h.feedback.coach.done and h.duel.fighters[1].hp==85,[h.feedback.coach.tip(),h.feedback.coach.inputs(true)])
	pad(LB)
	button(X,true)
	pad(Y)
	button(X,false)
	frames(97)
	var saved=h.duel.fighters[0].stock
	pad(Y)
	frames(35)
	check("xy_ninth",saved==9 and h.duel.fighters[1].hp==62 and not h.duel.fighters[0].stock,[saved,h.duel.fighters[1].hp])
	pad(RS)
	button(RT,true)
	button(Y,true)
	pad(B)
	button(Y,false)
	button(RT,false)
	frames(1)
	var p=h.duel.fighters[0]
	check("forward_yb",p.move=="rush" and p.enhanced and p.meter==2,[p.move,p.enhanced,p.meter])
	pad(LB)
	pad(RB)
	frames(1)
	check("rs_swap_rb_dummy",not h.swap and h.dummy==1 and h.feedback.coach.goal==0)
	pad(BACK)
	pad(RT)
	check("guide",h.mode=="guide" and h.guide_page==1 and not h.feedback.visible)
	pad(B)
	pad(RB)
	check("pause_settings",h.settings_open)
	pad(B)
	pad(UP)
	pad(A)
	check("return_menu",h.mode=="menu" and not h.training)
	pad(RT)
	pad(LS)
	check("swap_seats",not h.cpu and h.controls.seats==[-1,3],h.controls.seats)
	attach(7)
	pad(A)
	frames(65)
	check("hotplug_other_slot",h.mode=="fight" and h.controls.seats==[7,3],h.controls.seats)
	pad(Y,7)
	button(LT,true)
	pad(Y)
	frames(1)
	check("opposite_slots",h.duel.fighters[0].move=="vow" and h.duel.fighters[1].move=="slide",[h.duel.fighters[0].move,h.duel.fighters[1].move])
	attach(3,false)
	check("disconnect_p2",h.mode=="pause" and h.controls.seats==[7,-1] and h.held==[0,0],h.controls.seats)
	pad(A,7)
	frames(60)
	pad(A,3)
	frames(1)
	check("removed_cannot_attack",not h.duel.fighters[1].move)
	tap(KEY_1)
	frames(1)
	check("keyboard_after_loss",h.duel.fighters[1].move=="light",h.duel.fighters[1].move)
	attach(3)
	axis(-0.9,7)
	frames(30)
	h.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	pad(START,7)
	frames(12)
	check("pad_while_unfocused",h.mode=="pause")
	h.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	pad(START,7)
	axis(-0.9,7)
	frames(2)
	var before=h.held[0]
	axis(0.0,7)
	axis(-0.9,7)
	frames(1)
	check("center_required",before==0 and h.held[0]==1,[before,h.held[0]])
	axis(0.0,7)
	tap(KEY_ESCAPE)
	tap(KEY_UP)
	tap(KEY_ENTER)
	attach(7,false)
	tap(KEY_RIGHT)
	check("single_pad_auto_first",h.cpu and h.controls.seats==[3,-1],h.controls.seats)
	tap(KEY_RIGHT)
	check("single_pad_restore_second",not h.cpu and h.controls.seats==[-1,3],h.controls.seats)

func practice():
	for i in 4: tap(KEY_DOWN)
	tap(KEY_ENTER)

func link(sequence):
	for cmd in sequence:
		for k in cmd: key(k,true)
		frames(1)
		for k in cmd: key(k,false)
		frames(1)
		for n in 48:
			if h.duel.fighters[0].connected and not h.duel.freeze: break
			frames(1)

func course():
	practice()
	var c=h.feedback.coach
	check("initial",h.training and c.goal==0 and h.dummy==0 and h.feedback.visible)
	for role in ["oath","echo"]:
		if role=="echo": tap(KEY_TAB)
		c=h.feedback.coach
		if role=="oath":
			tap(KEY_L)
			frames(190)
			tap(KEY_K)
			frames(36)
		else:
			tap(KEY_J)
			frames(7)
			tap(KEY_L)
			frames(26)
			tap(KEY_L)
			frames(35)
		check(role+"_mechanic",c.goal==0 and c.done and h.duel.fighters[1].hp==(79 if role=="oath" else 82),[c.tip(),c.hits,c.total])
		tap(KEY_F5)
		tap(KEY_R)
		tap(KEY_J)
		frames(4)
		tap(KEY_K)
		frames(28)
		check(role+"_no_early_credit",not c.done and c.failed and c.hits==2,[c.tip(),c.hits])
		tap(KEY_R)
		tap(KEY_T)
		tap(KEY_J)
		frames(40)
		check(role+"_stop_on_block",not c.done and c.tip().contains("停手") and h.duel.fighters[1].hp==100,c.tip())
		for i in 3: tap(KEY_T)
		tap(KEY_R)
		link([[KEY_J],[KEY_K]])
		check(role+"_confirm",c.goal==1 and c.done and c.total==(16 if role=="oath" else 15),[c.tip(),c.total])
		tap(KEY_F5)
		tap(KEY_R)
		link([[KEY_J],[KEY_J],[KEY_K]] if role=="oath" else [[KEY_J],[KEY_J],[KEY_J],[KEY_K]])
		check(role+"_route1",c.goal==2 and c.done and c.total==(20 if role=="oath" else 21),[c.tip(),c.total])
		tap(KEY_F5)
		tap(KEY_R)
		link([[KEY_J],[KEY_K]])
		tap(KEY_L)
		frames(22)
		check(role+"_no_bank_credit",not c.done and c.failed and c.hits==2,[c.tip(),c.hits])
		tap(KEY_R)
		link([[KEY_J],[KEY_K],[KEY_D,KEY_L,KEY_I] if role=="oath" else [KEY_S,KEY_L]])
		check(role+"_route2",c.goal==3 and c.done and c.total==(28 if role=="oath" else 25),[c.tip(),c.total])
		tap(KEY_F5)
		for i in 3: tap(KEY_T)
		tap(KEY_R)
		key(KEY_I,true)
		frames(26)
		tap(KEY_J)
		frames(16)
		key(KEY_I,false)
		check(role+"_punish",c.goal==4 and c.done and c.total==8 and h.duel.fighters[0].hp==100,[c.tip(),c.total,h.duel.fighters[0].hp])
		tap(KEY_T)
		tap(KEY_F5)
		if role=="echo":
			tap(KEY_R)
			key(KEY_K,true)
			tap(KEY_L)
			key(KEY_K,false)
			frames(97)
			check("bank_eight",c.goal==5 and not c.done and c.total==18 and c.hits==8 and h.duel.fighters[0].stock==9,[c.tip(),c.total])
			tap(KEY_L)
			frames(35)
			check("ninth",c.done and h.duel.fighters[1].hp==62 and c.last_damage==20,[c.tip(),c.last_damage])
			tap(KEY_F5)
		tap(KEY_R)
		check(role+"_hide",c.goal==6)
		tap(KEY_F5)
		check(role+"_restore",c.goal==0 and not c.done)
	tap(KEY_F5)
	tap(KEY_T)
	tap(KEY_ESCAPE)
	tap(KEY_UP)
	tap(KEY_ENTER)
	practice()
	check("new_session",h.feedback.coach.goal==0 and h.dummy==0 and h.feedback.coach.history.is_empty())

func match_session():
	attach(3)
	attach(7)
	pad(RT)
	pad(A)
	frames(65)
	key(KEY_D,true)
	button(LT,true,7)
	frames(13)
	button(LT,false,7)
	tap(KEY_W)
	frames(38)
	key(KEY_D,false)
	frames(10)
	var p=h.duel.fighters[0]
	var q=h.duel.fighters[1]
	check("jump_cross",p.x>q.x and p.face==-1 and q.face==1,[p.x,q.x,p.face,q.face])
	key(KEY_A,true)
	tap(KEY_L)
	key(KEY_A,false)
	frames(40)
	tap(KEY_A)
	frames(55)
	check("oath_after_cross",q.hp<100 and p.vow<0,[q.hp,p.vow])
	button(RT,true,7)
	pad(Y,7)
	button(RT,false,7)
	frames(42)
	var hp=p.hp
	button(LT,true,7)
	pad(Y,7)
	button(LT,false,7)
	frames(48)
	check("p2_return_after_cross",hp==93 and p.hp==85 and q.plate==0,[hp,p.hp,q.plate])
	# Finish both rounds from game inputs only. Guard against menu/round deadlock.
	for n in 5000:
		if h.mode=="result": break
		p=h.duel.fighters[0]
		q=h.duel.fighters[1]
		var forward=KEY_D if p.x<q.x else KEY_A
		if h.mode=="fight" and p.move=="" and not p.stun:
			if absf(p.x-q.x)>1.45: tap(forward)
			else: tap(KEY_K)
		frames(1)
	check("real_result",h.mode=="result" and h.wins==[2,0] and h.round_id==2,[h.mode,h.wins,h.round_id])
	if h.mode!="result": return
	pad(DN,7)
	pad(A,7)
	frames(66)
	p=h.duel.fighters[0]
	q=h.duel.fighters[1]
	check("swap_after_result",h.mode=="fight" and h.wins==[0,0] and h.round_id==1 and p.id=="echo" and q.id=="oath" and p.meter==1 and q.meter==1 and not p.plate and q.vow<0,[p.id,q.id,h.wins])
	button(RT,true)
	pad(Y)
	button(RT,false)
	tap(KEY_3)
	frames(12)
	check("rematch_both_skills",p.plate>0 and q.oath==0 and q.vow>=0,[p.plate,q.vow])
	pad(START)
	pad(DN)
	pad(DN)
	pad(A)
	frames(67)
	check("restart_clears",h.mode=="fight" and not h.duel.fighters[0].plate and h.duel.fighters[1].vow<0 and h.duel.fighters[1].hp==100)

func plate_command(direction):
	key(direction,true)
	tap(KEY_L)
	key(direction,false)
	frames(1)
	for e in h.duel.events:
		if e.kind=="cue" and e.i==0: return e.text
	return ""

func cues():
	practice()
	tap(KEY_TAB)
	var c=h.feedback.coach
	var p=h.duel.fighters[0]
	var note=plate_command(KEY_A)
	check("empty_recall",not p.plate and note.contains("无盘可撤") and c.tip().contains("无盘可撤") and not c.done,[note,c.tip(),p.plate])
	frames(2)
	plate_command(KEY_D)
	frames(42)
	note=plate_command(KEY_D)
	check("second_slide",p.plate>0 and note.contains("盘在外") and c.tip().contains("盘在外") and not c.done,[note,c.tip(),p.plate])
	frames(2)
	plate_command(KEY_A)
	frames(19)
	note=plate_command(KEY_A)
	check("second_recall",p.plate<0 and note.contains("回程") and c.tip().contains("回程") and not c.done,[note,c.tip(),p.plate])
	frames(60)
	check("recovered",h.mode=="fight" and h.training and not p.plate and h.duel.fighters[1].hp==85,[p.plate,h.duel.fighters[1].hp])
