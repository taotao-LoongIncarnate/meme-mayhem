extends SceneTree
var host
var p
var q
var count := 0
var failed := 0

func _initialize():
	call_deferred("run")

func key(code, pressed=true, physical=0, repeat=false):
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = physical if physical else code
	event.pressed = pressed
	event.echo = repeat
	root.push_input(event,true)

func tap(code, physical=0):
	key(code,true,physical)
	key(code,false,physical)

func frames(n):
	for i in n:
		host._physics_process(1.0/60)

func test(id, ok, evidence):
	count+=1
	if not ok: failed+=1
	print("PASS|" if ok else "FAIL|",id,"|",evidence)

func start(swap=false):
	host._menu()
	if host.swap != swap: tap(KEY_TAB)
	if host.cpu: tap(KEY_RIGHT)
	tap(KEY_ENTER)
	frames(64)
	p=host.duel.fighters[0]
	q=host.duel.fighters[1]

func walk(n):
	key(KEY_D)
	key(KEY_LEFT)
	frames(n)
	key(KEY_D,false)
	key(KEY_LEFT,false)

func simultaneous():
	for swap in [false,true]:
		start(swap)
		walk(20)
		key(KEY_A)
		frames(7)
		key(KEY_A,false)
		key(KEY_D)
		frames(2)
		key(KEY_D,false)
		var dist=q.x-p.x
		for code in [KEY_D,KEY_K,KEY_LEFT,KEY_2]: tap(code)
		frames(1)
		var first=[p.move,q.move]
		frames(14)
		test("dual_throw_outside_"+p.id, (first[0]=="throw")==(first[1]=="throw"),[dist,first,p.hp,q.hp])
		start(swap)
		walk(19)
		for code in [KEY_D,KEY_K,KEY_LEFT,KEY_2]: tap(code)
		frames(9)
		test("dual_throw_inside_"+p.id,p.hp==100 and q.hp==100 and p.stun and q.stun,[p.hp,q.hp,p.stun,q.stun])

func keyboard():
	for held in [KEY_5,KEY_KP_5]:
		for overlap in [false,true]:
			start()
			walk(18)
			key(held)
			frames(2)
			if overlap: tap(KEY_KP_5 if held==KEY_5 else KEY_5)
			frames(2)
			var before=q.state
			tap(KEY_J)
			frames(8)
			test("dual_guard_%s_%s"%[held,overlap],q.hp==100 and q.state in ["guard","block"],[before,q.state,q.hp])
			key(held,false)
	start()
	walk(18)
	tap(KEY_AMPERSAND,KEY_1)
	frames(8)
	print("OBS|physical_digit1_logical_ampersand|",[q.move,p.hp])
	start()
	walk(18)
	tap(KEY_1)
	frames(8)
	test("top_row_digit1",p.hp==95,[q.move,p.hp])
	start()
	walk(18)
	key(KEY_Q,true,KEY_A)
	frames(2)
	key(KEY_A,true,KEY_Q)
	frames(1)
	key(KEY_A,false,KEY_Q)
	frames(2)
	print("OBS|physical_A_held_after_logical_A_released|",[p.state,host.held])
	key(KEY_Q,false,KEY_A)

func run():
	host=load("res://main.tscn").instantiate()
	root.add_child(host)
	host.set_process(false)
	host.set_physics_process(false)
	simultaneous()
	keyboard()
	layouts_and_overlap()
	pause_check()
	defense_boundaries()
	switch_modes()
	host.queue_free()
	await process_frame
	await process_frame
	print("NIGHT_DONE|cases=",count," failures=",failed)
	quit()

func layouts_and_overlap():
	for digit in [KEY_1,KEY_2,KEY_3,KEY_5]:
		start()
		var idx = [KEY_1,KEY_2,KEY_3,KEY_5].find(digit)
		var shifted = [KEY_AMPERSAND,KEY_AT,KEY_QUOTEDBL,KEY_PERCENT][idx]
		key(shifted,true,digit)
		frames(1)
		print("OBS|physical_top_%d"%digit,"|",[q.state,host.held[1]])
		key(shifted,false,digit)
		start()
		key(digit)
		frames(1)
		test("top_row_%d"%digit,q.state==["light","upper","seal","guard"][idx],[q.state,host.held[1]])
		key(digit,false)
	start()
	var initial = p.x
	key(KEY_Z,true,KEY_W)
	frames(1)
	test("logical_Z_physical_W",p.y>0,[p.x-initial,p.state])
	key(KEY_Z,false,KEY_W)
	start()
	var axis = InputEventJoypadMotion.new()
	axis.axis=JOY_AXIS_LEFT_X
	axis.axis_value=1.0
	root.push_input(axis,true)
	var button = InputEventJoypadButton.new()
	button.button_index=JOY_BUTTON_A
	button.pressed=true
	root.push_input(button,true)
	frames(8)
	print("OBS|pad_axis_button|",[host.held,p.state,q.state])
	axis.axis_value=0.0
	button.pressed=false
	root.push_input(axis,true)
	root.push_input(button,true)
	start()
	walk(19)
	key(KEY_LEFT)
	key(KEY_RIGHT)
	frames(1)
	var opposed = q.state
	tap(KEY_2)
	frames(1)
	print("OBS|p2_left_right_2|",[opposed,q.move])
	key(KEY_LEFT,false)
	key(KEY_RIGHT,false)
	start()
	walk(19)
	tap(KEY_LEFT)
	key(KEY_RIGHT)
	tap(KEY_2)
	frames(1)
	print("OBS|p2_left_tap_then_right_2_same_tick|",[host.held[1],q.move])
	key(KEY_RIGHT,false)
	start()
	walk(19)
	tap(KEY_LEFT)
	frames(1)
	key(KEY_RIGHT)
	tap(KEY_2)
	frames(1)
	test("p2_right_2_one_tick_later",q.move=="upper",[host.held[1],q.move])
	key(KEY_RIGHT,false)
	start()
	walk(19)
	key(KEY_RIGHT)
	tap(KEY_2)
	frames(1)
	test("p2_back_2",q.move=="upper",q.move)
	key(KEY_RIGHT,false)
	start()
	tap(KEY_2)
	tap(KEY_3)
	frames(1)
	print("OBS|separate_taps_same_tick|",[q.move,q.meter,host.duel.events])
	start()
	for code in [KEY_D,KEY_L,KEY_I,KEY_LEFT,KEY_3,KEY_5]:
		key(code)
	frames(1)
	test("six_key_dual_ex",p.move=="rush" and q.move=="slide" and p.meter==0 and q.meter==0,[p.move,q.move,p.meter,q.meter])
	for code in [KEY_D,KEY_L,KEY_I,KEY_LEFT,KEY_3,KEY_5]:
		key(code,false)

func focus_loss():
	host.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	host.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)

func pause_check():
	for focus in [false,true]:
		start()
		walk(18)
		key(KEY_5)
		frames(2)
		var before=host.duel.remaining
		if focus: focus_loss()
		else: tap(KEY_ESCAPE)
		frames(8)
		tap(KEY_K)
		tap(KEY_2)
		frames(10)
		test("pause_frozen_%s"%focus,host.mode=="pause" and host.duel.remaining==before,[host.mode,before,host.duel.remaining])
		tap(KEY_ESCAPE)
		key(KEY_5,true,KEY_5,true)
		frames(2)
		test("no_menu_leak_%s"%focus,not p.move and not q.move and host.mode=="fight",[p.move,q.move])
		var stance=q.state
		tap(KEY_J)
		frames(10)
		print("OBS|guard_held_resume_focus_%s"%focus,"|",[stance,q.hp])
		key(KEY_5,false)
		start()
		walk(18)
		tap(KEY_J)
		frames(6)
		tap(KEY_K)
		frames(1)
		var queued = [host.duel.freeze,p.buffer]
		if focus: focus_loss()
		else: tap(KEY_ESCAPE)
		frames(60)
		tap(KEY_ESCAPE)
		frames(22)
		print("OBS|combo_buffer_resume_focus_%s"%focus,"|",[queued,p.move,q.hp,p.combo])
		start()
		walk(18)
		tap(KEY_J)
		frames(6)
		if focus: focus_loss()
		else: tap(KEY_ESCAPE)
		tap(KEY_K)
		tap(KEY_ESCAPE)
		frames(24)
		test("no_pause_buffer_%s"%focus,q.hp==95,[q.hp,p.combo])
	start()
	walk(18)
	tap(KEY_F1)
	tap(KEY_RIGHT)
	tap(KEY_2)
	focus_loss()
	tap(KEY_ESCAPE)
	tap(KEY_ESCAPE)
	frames(20)
	test("guide_focus_exit",host.mode=="fight" and p.hp==100 and q.hp==100 and not p.move and not q.move,[host.mode,p.hp,q.hp])
	start()
	walk(18)
	key(KEY_5)
	frames(1)
	tap(KEY_ESCAPE)
	key(KEY_5,false)
	tap(KEY_ESCAPE)
	key(KEY_5)
	tap(KEY_J)
	frames(10)
	test("guard_repress_on_resume",q.hp==100,[q.hp,q.state])
	key(KEY_5,false)

func defense_boundaries():
	for delay in [5,6]:
		start()
		walk(19)
		tap(KEY_D)
		tap(KEY_K)
		frames(delay)
		tap(KEY_UP)
		frames(8)
		test("jump_throw_tick_%d"%delay,q.hp==(100 if delay==5 else 86),[q.hp,q.state])
	for late in [0,1]:
		start()
		walk(19)
		tap(KEY_D)
		tap(KEY_K)
		frames(late)
		tap(KEY_LEFT)
		tap(KEY_2)
		frames(10)
		test("tech_lag_%d"%late,p.hp==100 and q.hp==(100 if late==0 else 86),[p.hp,q.hp,p.state,q.state])
	for delay in [2,3]:
		for intent in ["light","throw"]:
			start()
			walk(19)
			tap(KEY_S)
			tap(KEY_L)
			frames(40)
			key(KEY_I)
			frames(2)
			tap(KEY_S)
			tap(KEY_L)
			frames(delay-2)
			if intent=="throw": tap(KEY_LEFT)
			tap(KEY_2 if intent=="throw" else KEY_1)
			frames(45)
			var ok = (p.hp==100 and q.hp<100) if intent=="light" and delay==2 else (p.hp<100 and q.hp==100)
			test("ex_parry_%s_f%d"%[intent,delay+6],ok and p.meter<1,[p.hp,q.hp,p.meter])
			key(KEY_I,false)

func neutral_training():
	if not host.training or host.showing or host.mode!="fight": return false
	if host.duel.barrage or host.duel.freeze or host.held!=[0,0] or host.edges!=[0,0]: return false
	for f in host.duel.fighters:
		if f.meter!=3 or f.hp!=100 or f.move or f.stun or f.combo or f.buffer or f.stock or f.timer or f.plate or f.vow!=-1: return false
	return true

func switch_modes():
	host._menu()
	if host.swap: tap(KEY_TAB)
	for n in 4: tap(KEY_DOWN)
	tap(KEY_ENTER)
	tap(KEY_K)
	tap(KEY_L)
	frames(2)
	var f = host.duel.fighters[0]
	print("OBS|practice_nonoverlap_same_tick|",[f.move,f.timer,f.meter])
	tap(KEY_R)
	tap(KEY_K)
	frames(1)
	tap(KEY_L)
	frames(1)
	f=host.duel.fighters[0]
	test("practice_nonoverlap_next_tick",f.move=="heavy" and f.timer==0 and f.meter==3,[f.move,f.timer,f.meter])
	tap(KEY_R)
	key(KEY_K)
	frames(1)
	tap(KEY_L)
	key(KEY_K,false)
	frames(1)
	f=host.duel.fighters[0]
	test("practice_real_overlap_next_tick",f.move=="pledge" and f.timer==300 and f.meter==0,[f.move,f.timer,f.meter])
	for order in [[KEY_K,KEY_L],[KEY_L,KEY_K]]:
		for release_first in [false,true]:
			tap(KEY_R)
			key(order[0])
			frames(1)
			key(order[1])
			if release_first: key(order[0],false)
			frames(1)
			f=host.duel.fighters[0]
			test("practice_overlap_first_%s_release_%s"%[order[0],release_first],f.move=="pledge" and f.timer==300 and f.meter==0,[f.move,f.timer,f.meter])
			if not release_first: key(order[0],false)
			key(order[1],false)
	tap(KEY_R)
	key(KEY_L)
	frames(60)
	var charged=host.duel.fighters[0].vow>=0
	tap(KEY_TAB)
	key(KEY_L,true,KEY_L,true)
	frames(40)
	test("tab_held_skill",charged and neutral_training(),host.held)
	key(KEY_L,false)
	key(KEY_K)
	key(KEY_L)
	frames(40)
	var active=host.duel.barrage>0
	tap(KEY_R)
	key(KEY_K,true,KEY_K,true)
	key(KEY_L,true,KEY_L,true)
	frames(20)
	test("reset_during_barrage",active and neutral_training(),[active,host.duel.fighters[0].meter,host.duel.fighters[1].hp])
	key(KEY_K,false)
	key(KEY_L,false)
	tap(KEY_T)
	tap(KEY_T)
	tap(KEY_ESCAPE)
	tap(KEY_UP)
	tap(KEY_ENTER)
	for n in 4: tap(KEY_DOWN)
	tap(KEY_ENTER)
	frames(16)
	print("OBS|practice_reentry_dummy|",[host.dummy,host.duel.fighters[0].hp])
	tap(KEY_ESCAPE)
	tap(KEY_UP)
	tap(KEY_ENTER)
	if not host.swap: tap(KEY_TAB)
	tap(KEY_F3)
	frames(106)
	active=host.duel.fighters[0].stock==9
	key(KEY_J)
	key(KEY_3)
	key(KEY_D)
	frames(2)
	focus_loss()
	tap(KEY_ENTER)
	for code in [KEY_J,KEY_3,KEY_D]: key(code,true,code,true)
	frames(35)
	test("demo_enter_held_after_focus",active and neutral_training() and host.dummy==0 and host.swap,[active,host.held,host.dummy,host.duel.fighters[0].x])
	for code in [KEY_J,KEY_3,KEY_D]: key(code,false)
	tap(KEY_ESCAPE)
	tap(KEY_UP)
	tap(KEY_ENTER)
	tap(KEY_F3)
	key(KEY_LEFT)
	frames(75)
	key(KEY_3)
	tap(KEY_ESCAPE)
	tap(KEY_ENTER)
	frames(85)
	test("demo_to_match_held",host.mode=="fight" and not host.training and not host.showing and host.swap and host.held==[0,0] and host.duel.fighters[1].meter==1 and not host.duel.fighters[1].move,[host.mode,host.held,host.duel.fighters[1].meter])
	key(KEY_LEFT,false)
	key(KEY_3,false)
