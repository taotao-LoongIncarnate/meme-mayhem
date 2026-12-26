extends SceneTree

# Intercept the game's own captions without drawing in a graphical window.
class Captions:
	extends "res://visual/overlay.gd"
	var lines := []
	func box(_x,_y,_w,_h,_c,_slant=0): pass
	func txt(s,_x,_y,_sz,_c=PAPER,_align=0,_font=bold,_outline=0):
		lines.append(s)
	func read():
		lines.clear()
		demonstration()
		return lines.duplicate()

var h
var cap
var count:=0
var failures:=0

func _initialize():
	call_deferred("run")

func check(id,ok,observed=""):
	count+=1
	if not ok: failures+=1
	print("PASS|" if ok else "FAIL|","extra.",id,"|",observed)

func step(n=1):
	for i in n: h._physics_process(1.0/60)

func key(k,down):
	var e=InputEventKey.new()
	e.keycode=k
	e.physical_keycode=k
	e.pressed=down
	root.push_input(e,true)

func tap(k):
	key(k,true)
	key(k,false)

func pad(k):
	for down in [true,false]:
		var e=InputEventJoypadButton.new()
		e.device=3
		e.button_index=k
		e.pressed=down
		root.push_input(e,true)

func row_text():
	var out=[]
	for r in h.feedback.rows(): out.append(r[2])
	return " | ".join(out)

func resources(list_path):
	var list=JSON.parse_string(FileAccess.get_file_as_string(list_path))
	var missing=[]
	for resource in list.assets:
		if not ResourceLoader.exists(resource) or load(resource)==null: missing.append(resource)
	var leaked=[]
	if list.packed:
		for resource in list.exclude:
			if ResourceLoader.exists(resource): leaked.append(resource)
	print("PACK|",OS.has_feature("template"),"|",OS.has_feature("release"),"|",OS.has_feature("x86_64"),"|assets=",list.assets.size(),"|excluded_scripts=",list.exclude.size())
	check("assets",list.assets.size()>20 and missing.is_empty() and leaked.is_empty(),[missing,leaked])

func demo():
	tap(KEY_F3)
	step(24)
	var lines=cap.read()
	var p=h.duel.fighters[0]
	var q=h.duel.fighters[1]
	check("oath_input",h.showing and not h.swap and lines[1]=="L" and p.move=="vow",lines.slice(1,3))
	step(193)
	check("oath_wait",cap.read()[1]=="等 3 秒" and p.vow==180 and q.hp==100,p.vow)
	step()
	lines=cap.read()
	step(38)
	check("oath_damage",lines[1]=="K" and lines[2].contains("推掌") and q.hp==79,[lines[1],q.hp])
	tap(KEY_RIGHT)
	p=h.duel.fighters[0]
	q=h.duel.fighters[1]
	step(24)
	lines=cap.read()
	check("eight_start",h.swap and p.move=="super" and lines[1]=="K + L" and not h.demo_blocked,lines.slice(1,3))
	step(60)
	lines=cap.read()
	check("eight_finish",p.stock==9 and q.hp==82 and p.combo==8,[lines[2],p.stock,q.hp,p.combo])
	var ready_at=0
	var premature=[]
	var status=[h.page_clock,h.duel.freeze,p.move,q.locked,q.stun]
	var prompt_at=0
	var stored_label=true
	while h.page_clock<214:
		lines=cap.read()
		var free=not h.duel.freeze and not h.duel.barrage and not p.move and not p.locked and not p.stun and not q.move and not q.locked and not q.stun
		if free and not ready_at: ready_at=h.page_clock
		var announced=lines[2].contains("双方都能行动")
		if announced and not prompt_at: prompt_at=h.page_clock
		if announced and not free: premature.append(h.page_clock)
		stored_label=stored_label and lines[1]=="8 / 9" and (announced if free else lines[2].contains("等收招和硬直结束"))
		step()
	check("both_free",ready_at>0 and ready_at==prompt_at and stored_label and premature.is_empty(),[status,ready_at,prompt_at,premature])
	lines=cap.read()
	check("ninth_prompt",lines[1]=="1P  L" and lines[2]=="2P 按 5 防御第九击" and p.move=="ninth" and not h.demo_blocked and q.hp==82,lines.slice(1,3))
	var guard_frame=0
	var sync=true
	for i in 60:
		var before=q.hp
		step()
		lines=cap.read()
		for e in h.duel.events:
			if e.kind=="guard" and e.i==1:
				guard_frame=h.page_clock
				sync=sync and before==82 and q.hp==80
		sync=sync and h.demo_blocked==(guard_frame>0) and lines[2].contains("只掉 2 点血")==h.demo_blocked
	check("ninth_guard",sync and guard_frame>0 and q.hp==80,[guard_frame,q.hp,lines[2]])
	Input.joy_connection_changed.emit(3,true)
	lines=cap.read()
	check("one_pad",lines[1]=="1P  Y" and lines[2].contains("2P 按 5 "),lines.slice(1,3))
	Input.joy_connection_changed.emit(7,true)
	lines=cap.read()
	check("two_pads",lines[1]=="1P  Y" and lines[2].contains("2P 按 B "),lines.slice(1,3))
	step(56)
	check("cycle",not h.swap and not h.demo_blocked and h.page_clock==0 and cap.read()[1]=="Y" and h.duel.fighters[1].hp==100)
	tap(KEY_ESCAPE)
	Input.joy_connection_changed.emit(7,false)
	Input.joy_connection_changed.emit(3,false)

func lessons():
	for i in 4: tap(KEY_DOWN)
	tap(KEY_ENTER)
	var silent=true
	for i in 360:
		step()
		var q=h.duel.fighters[1]
		silent=silent and q.warning=="" and h.overlay.warning_label(q)=="" and not h.brains[1].planned and not h.brains[1].tell and not q.move
	check("idle",silent and h.training and h.dummy==0 and h.duel.fighters[0].hp==100,h.overlay.training_prompt())
	var fb=h.feedback
	for role in ["oath","echo"]:
		var echo_role=role=="echo"
		if echo_role:
			tap(KEY_TAB)
			Input.joy_connection_changed.emit(3,true)
			step()
		var hint="LS " if echo_role else "F5 "
		var good=true
		var last=5 if echo_role else 4
		for i in last+1:
			var tag=hint+("隐藏" if i==last else "换课")
			good=good and fb.coach.goal==i and row_text().contains(tag) and h.overlay.training_prompt().ends_with(tag)
			if i==4:
				var advice=fb.lesson_tip()
				tap(KEY_T)
				tap(KEY_T)
				tap(KEY_T)
				step()
				check(role+"_dummy",advice.begins_with("RB " if echo_role else "T ") and fb.lesson_tip().contains("等重击") and h.dummy==3,[advice,fb.lesson_tip()])
				tap(KEY_T)
			if echo_role: pad(JOY_BUTTON_LEFT_STICK)
			else: tap(KEY_F5)
		check(role+"_hide",good and fb.coach.goal==6 and fb.rows().is_empty() and h.overlay.training_prompt().ends_with(hint+"显示"),h.overlay.training_prompt())
		if echo_role: pad(JOY_BUTTON_LEFT_STICK)
		else: tap(KEY_F5)
		check(role+"_restore",fb.coach.goal==0 and row_text().contains(hint+"换课") and h.overlay.training_prompt().ends_with(hint+"换课"),h.overlay.training_prompt())
	Input.joy_connection_changed.emit(3,false)
	check("practice_disconnect",h.mode=="pause" and h.training)
	tap(KEY_ESCAPE)
	tap(KEY_R)
	for item in [[KEY_A,"plate_missing",0],[KEY_D,"",42],[KEY_D,"plate_out",2],[KEY_A,"",19],[KEY_A,"plate_returning",0]]:
		key(item[0],true)
		tap(KEY_L)
		key(item[0],false)
		step()
		if item[1]!="":
			var matches=0
			for e in h.duel.events:
				if e.kind=="cue" and e.i==0 and e.get("reason","")==item[1] and e.text==fb.lesson_tip() and row_text().contains(e.text): matches+=1
			check(item[1],matches==1 and fb.coach.failed and not fb.coach.done,fb.lesson_tip())
		step(item[2]+(2 if item[1]=="plate_missing" else 0))

func run():
	var args=OS.get_cmdline_user_args()
	if DisplayServer.get_name()!="headless" or args.size()!=1:
		quit(2)
		return
	resources(args[0])
	h=load("res://main.tscn").instantiate()
	root.add_child(h)
	h.set_process(false)
	h.set_physics_process(false)
	cap=Captions.new()
	cap.host=h
	check("modules",h.mode=="menu" and h.controls.devices.is_empty() and h.stage.name=="LanternQuay" and h.hud!=null and h.feedback!=null and h.settings_panel!=null and h.controls!=null)
	tap(KEY_F4)
	tap(KEY_M)
	check("f4",h.settings_open and h.settings_panel.draft.muted and not h.muted)
	tap(KEY_ESCAPE)
	demo()
	lessons()
	tap(KEY_ESCAPE)
	tap(KEY_UP)
	tap(KEY_ENTER)
	tap(KEY_DOWN)
	tap(KEY_DOWN)
	tap(KEY_RIGHT)
	tap(KEY_RIGHT)
	tap(KEY_UP)
	tap(KEY_UP)
	tap(KEY_ENTER)
	step(100)
	check("challenge",h.mode=="fight" and not h.training and h.cpu and h.brains[1].level==2 and "sweep_memory" in h.brains[1],h.level)
	cap.free()
	h.queue_free()
	await process_frame
	await process_frame
	print("EXTRA_DONE|cases=",count," failures=",failures)
	quit(int(failures>0))
