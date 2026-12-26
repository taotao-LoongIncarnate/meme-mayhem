extends SceneTree
# A separate player path. No movebook, controller map or scenario file is loaded.
var host
var checks := 0
var errors := 0
var classes := 0
var trace := []
var down := []
const PAD_ID = 14

func expect(ok, label):
	checks += 1
	if not ok:
		errors += 1
		print("FAIL ", label, " mode=", host.mode, " events=", trace)

func send(code, on):
	var e = InputEventKey.new()
	e.physical_keycode = code
	e.keycode = code
	e.pressed = on
	host._input(e)

func tap(code):
	send(code, true)
	send(code, false)

func pad(code):
	for on in [true, false]:
		var e = InputEventJoypadButton.new()
		e.device = PAD_ID
		e.button_index = code
		e.pressed = on
		host._input(e)

func play(ticks, keys=[]):
	for k in down:
		if not k in keys: send(k, false)
	for k in keys:
		if not k in down: send(k, true)
	down = keys
	for n in ticks:
		host._physics_process(1.0/60.0)
		for e in host.duel.events:
			if e.kind in ["hit","guard","jump","cue","vow"]:
				trace.append("%s/%s/%s"%[e.i,e.kind,e.text])

func route(length, commands):
	trace.clear()
	for frame in range(1,length+1):
		play(1,commands.get(frame,[]))
	play(0)

func lesson(title, damage):
	var coach = host.feedback.coach
	var hp_loss = 100-host.duel.fighters[1].hp
	print("F5 ",coach.role," ",coach.title()," ",coach.command()," lost=",hp_loss," ",coach.feedback)
	expect(coach.title()==title and coach.done and not coach.failed, title+" completed")
	expect(hp_loss==damage,title+" damage")
	classes += 1

func reset():
	play(0)
	tap(KEY_R)
	trace.clear()

func next():
	tap(KEY_F5)
	reset()

func training(echo):
	var coach=host.feedback.coach
	var role="echo" if echo else "oath"
	expect(host.training and not host.showing and host.mode=="fight" and host.dummy==0, "training entry")
	expect(coach.role==role and host.duel.fighters[0].meter==3,"role and meter")
	if echo:
		route(70,{1:[KEY_J],9:[KEY_L],34:[KEY_L]})
		lesson("留击再放",18)
	else:
		route(222,{1:[KEY_L],194:[KEY_K]})
		lesson("立誓反悔",21)
	next()
	route(35,{1:[KEY_J],9:[KEY_K]})
	lesson("命中确认",15 if echo else 16)
	tap(KEY_T)
	reset()
	route(40,{1:[KEY_J]})
	expect(host.dummy==1 and host.duel.fighters[1].hp==100 and not coach.done and coach.feedback.contains("停手"),"stop on block")
	for j in 3: tap(KEY_T)
	next()
	if echo: route(56,{1:[KEY_J],9:[KEY_J],19:[KEY_J],29:[KEY_K]})
	else: route(48,{1:[KEY_J],9:[KEY_J],19:[KEY_K]})
	lesson("连段 01",21 if echo else 20)
	next()
	route(52,{1:[KEY_J],9:[KEY_K],26:[KEY_L]})
	expect(not coach.done and coach.hits==2 and host.duel.fighters[1].hp==(85 if echo else 84),"neutral skill not a third hit")
	expect(host.duel.fighters[0].stock==2 if echo else host.duel.fighters[0].vow>=0,"stored or pledged")
	reset()
	route(54,{1:[KEY_J],9:[KEY_K],26:[KEY_S,KEY_L] if echo else [KEY_D,KEY_L,KEY_I]})
	lesson("连段 02",25 if echo else 28)
	next()
	for i in 3: tap(KEY_T)
	reset()
	play(26,[KEY_I])
	play(1,[KEY_J])
	play(14)
	lesson("挡后反打",8)
	expect(host.duel.fighters[0].hp==100 and trace.has("1/hit/惩罚"),"true punish")
	tap(KEY_T)
	if echo:
		next()
		route(135,{1:[KEY_K,KEY_L],102:[KEY_L]})
		lesson("第九击",38)
	next()
	expect(coach.title().is_empty(),"end of courses hides lesson")
	tap(KEY_F5)
	expect(coach.goal==0,"cycle to first lesson")

func back_to_menu():
	play(0)
	tap(KEY_ESCAPE)
	play(1) # page: fight -> pause
	tap(KEY_UP)
	tap(KEY_ENTER)
	expect(host.mode=="menu" and not host.training,"return to menu")
	play(1) # page: pause -> menu

func start_duel():
	tap(KEY_ENTER)
	play(64)
	expect(not host.training and not host.cpu and host.mode=="fight","local two-player")
	trace.clear()

func restart():
	play(0)
	tap(KEY_ESCAPE)
	play(1) # page: fight -> pause
	tap(KEY_DOWN)
	tap(KEY_DOWN)
	start_duel()

func duel():
	tap(KEY_RIGHT)
	start_duel()
	play(37,[KEY_D])
	play(1,[KEY_D,KEY_K,KEY_LEFT,KEY_2])
	play(9)
	expect(trace.has("0/guard/拆投") and host.duel.fighters[0].hp==100 and host.duel.fighters[1].hp==100,"two-sided throw tech")
	restart()
	play(37,[KEY_D])
	play(1,[KEY_D,KEY_K,KEY_DOWN,KEY_5])
	play(12,[KEY_DOWN,KEY_5])
	expect(host.duel.fighters[1].hp==86,"throw beats crouch guard")
	restart()
	play(35,[KEY_D])
	play(1,[KEY_S,KEY_K,KEY_KP_5])
	play(17,[KEY_KP_5])
	expect(host.duel.fighters[1].hp==92,"sweep beats high guard")
	restart()
	play(35,[KEY_D])
	play(1,[KEY_S,KEY_K,KEY_DOWN,KEY_5])
	play(17,[KEY_DOWN,KEY_5])
	expect(host.duel.fighters[1].hp==100 and trace.has("1/guard/格挡"),"low guard stops sweep")
	restart()
	play(35,[KEY_D])
	play(1,[KEY_W])
	play(27,[KEY_DOWN,KEY_5])
	play(1,[KEY_J,KEY_DOWN,KEY_5])
	play(16,[KEY_DOWN,KEY_5])
	expect(host.duel.fighters[1].hp==92,"jump attack beats crouch guard")
	restart()
	play(35,[KEY_D])
	play(1,[KEY_S,KEY_L])
	play(23)
	play(1,[KEY_I,KEY_1])
	play(23)
	expect(trace.has("0/guard/抓到了！") and host.duel.fighters[1].hp<100 and host.duel.fighters[0].hp==100,"oath guard counter")
	restart()
	play(37,[KEY_D])
	play(1,[KEY_S,KEY_L])
	play(23)
	play(1,[KEY_I,KEY_LEFT,KEY_2])
	play(20)
	expect(host.duel.fighters[0].hp==86,"throw stops guard counter")
	restart()
	play(29,[KEY_D])
	play(1,[KEY_D,KEY_W])
	play(42,[KEY_D])
	play(4)
	expect(host.duel.fighters[0].face==-1 and host.duel.fighters[1].face==1,"cross sides")
	play(1,[KEY_A,KEY_L,KEY_RIGHT,KEY_3])
	expect(host.duel.fighters[0].move=="vow" and host.duel.fighters[0].oath==1 and host.duel.fighters[1].move=="slide","both face-relative moves after crossing")
	restart()
	play(1,[KEY_RIGHT,KEY_KP_3])
	expect(host.duel.fighters[1].move=="" and trace.has("1/cue/无盘可撤 · 先按前＋技"),"no plate")
	play(1)
	play(1,[KEY_LEFT,KEY_KP_3])
	play(26)
	play(1,[KEY_RIGHT,KEY_KP_3])
	play(54)
	expect(host.duel.fighters[0].hp==85 and host.duel.fighters[1].plate==0,"returning disc")
	restart()
	# Earn meter by sweeping into low guard. No setup writes to fighter state.
	play(90,[KEY_A,KEY_LEFT])
	for j in 13:
		play(1,[KEY_S,KEY_I,KEY_DOWN,KEY_2])
		play(40,[KEY_S,KEY_I])
	play(22,[KEY_A,KEY_LEFT])
	expect(host.duel.fighters[1].meter==3 and host.duel.fighters[0].hp==100,"meter through blocks")
	play(1,[KEY_2,KEY_3,KEY_I])
	play(38,[KEY_I])
	play(1,[KEY_D,KEY_K,KEY_5])
	play(18,[KEY_5])
	expect(host.duel.fighters[0].hp==98 and host.duel.fighters[1].hp==83 and host.duel.fighters[1].stock==0,"block super, throw at wall")
	restart()
	play(90,[KEY_A,KEY_LEFT])
	for j in 13:
		play(1,[KEY_S,KEY_I,KEY_DOWN,KEY_2])
		play(40,[KEY_S,KEY_I])
	play(22,[KEY_A,KEY_LEFT])
	play(1,[KEY_2,KEY_3])
	play(94)
	expect(host.duel.fighters[0].hp==82 and host.duel.fighters[1].stock==9,"eight and a reserve")
	play(1,[KEY_3,KEY_I])
	play(35,[KEY_I])
	expect(host.duel.fighters[0].hp==80 and host.duel.fighters[1].stock==0,"guard ninth")
	restart()
	play(90,[KEY_D,KEY_RIGHT])
	for j in 13:
		play(1,[KEY_S,KEY_K,KEY_DOWN,KEY_5])
		play(40,[KEY_DOWN,KEY_5])
	play(22,[KEY_D,KEY_RIGHT])
	play(1,[KEY_K,KEY_L])
	play(80)
	expect(host.duel.fighters[0].timer==220 and host.duel.fighters[1].hp==100,"pledge is not the strike")
	play(1,[KEY_K,KEY_L,KEY_5])
	play(28,[KEY_5])
	expect(host.duel.fighters[1].hp==98,"block delayed super")
	play(0)

func _initialize():
	call_deferred("go")

func go():
	if DisplayServer.get_name()!="headless":
		quit(1)
		return
	host=load("res://main.tscn").instantiate()
	root.add_child(host)
	host.set_physics_process(false)
	host.set_process(false)
	for id in host.controls.devices.keys(): host._joy_changed(id,false)
	host._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	expect(host.mode=="menu" and host.cpu and host.level==0,"default menu")
	tap(KEY_F1)
	for n in 3:
		expect(host.mode=="guide" and host.guide_page==n,"guide page "+str(n))
		tap(KEY_RIGHT)
	tap(KEY_ESCAPE)
	expect(host.mode=="menu","guide exits")
	play(1) # page: guide -> menu
	tap(KEY_F3)
	expect(host.showing and not host.swap,"oath demo")
	tap(KEY_RIGHT)
	play(240)
	expect(host.showing and host.swap and host.demo_blocked and host.duel.fighters[1].hp==80,"echo demo blocked at 80")
	tap(KEY_LEFT)
	tap(KEY_ENTER)
	play(1) # page: demo -> practice
	training(false)
	await process_frame
	tap(KEY_TAB)
	training(true)
	await process_frame
	tap(KEY_TAB)
	back_to_menu()
	host._joy_changed(PAD_ID,true)
	pad(JOY_BUTTON_X)
	expect(host.mode=="guide","pad guide")
	pad(JOY_BUTTON_B)
	play(1) # page: guide -> menu
	pad(JOY_BUTTON_Y)
	expect(host.showing,"pad demo")
	pad(JOY_BUTTON_A)
	expect(host.training and not host.showing,"pad takeover")
	play(1) # page: demo -> practice
	pad(JOY_BUTTON_LEFT_STICK)
	expect(host.feedback.coach.title()=="命中确认","LS lesson")
	pad(JOY_BUTTON_RIGHT_SHOULDER)
	pad(JOY_BUTTON_LEFT_SHOULDER)
	expect(host.dummy==1 and host.feedback.coach.title()=="命中确认","RB target + LB reset")
	pad(JOY_BUTTON_RIGHT_STICK)
	expect(host.swap and host.feedback.coach.title()=="留击再放","RS swap")
	pad(JOY_BUTTON_RIGHT_STICK)
	pad(JOY_BUTTON_BACK)
	expect(host.mode=="guide","fight Back")
	play(1) # page: practice -> guide
	pad(JOY_BUTTON_B)
	play(1) # page: guide -> pause
	pad(JOY_BUTTON_START)
	expect(host.mode=="fight","resume")
	play(1) # page: pause -> practice
	back_to_menu()
	host._joy_changed(PAD_ID,false)
	await process_frame
	duel()
	expect(classes==11,"all lessons")
	print("Independent checks=",checks," lessons=",classes," errors=",errors)
	if not errors:print("INDEPENDENT PASS")
	host.queue_free()
	quit(int(errors>0))
