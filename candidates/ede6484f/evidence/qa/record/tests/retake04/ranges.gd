extends SceneTree
# Isolate entry, continuous action, cancellation and unpause. No game state injection.
const DT=1./60.
const PAD=[[KEY_A,KEY_D,KEY_W,KEY_S,KEY_J,KEY_K,KEY_L,KEY_I],[KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN,KEY_1,KEY_2,KEY_3,KEY_5]]
var h
var masks=[0,0]
var problems=0
var held_steps=0
var count=0
var file
var paused_file
var label=""
func check(ok,msg):
	if not ok:
		problems+=1
		if problems<16:printerr("FAIL ",label," ",msg)
func key(k,on):
	var e=InputEventKey.new()
	e.keycode=k
	e.physical_keycode=k
	e.pressed=on
	h._input(e)
func tap(k):
	key(k,true)
	key(k,false)
func send(side,a,b):
	var target=[a,b] if side==0 else [b,a]
	for press in [false,true]:
		for ix in 2:
			for bit in 8:
				if ((masks[ix]^target[ix])&(1<<bit)) and bool(target[ix]&(1<<bit))==press:key(PAD[ix][bit],press)
	masks=target
func step(visual=true):
	h._physics_process(DT)
	if visual:h._process(DT)
	h.fx._process(DT)
func snapshot():
	var state=[h.round_id,h.clock,h.duel.remaining,h.duel.freeze,h.camera.global_transform,h.camera.fov,h.camera.h_offset,h.camera.v_offset,h.fx.shake,h.fx.bursts.size()]
	for b in h.fx.bursts:state.append([b.age,b.kind,b.life])
	for body in h.bodies:
		state.append(body.global_transform)
		var sk=body.skeleton
		check(sk.get_bone_count()==45,"bone count")
		for j in sk.get_bone_count():state.append(sk.get_bone_global_pose(j))
	for f in h.duel.fighters:state.append([f.state,f.move,f.frame,f.x,f.y,f.combo,f.hp,f.meter,f.timer,f.stock,f.vow,f.power,f.lights])
	return var_to_bytes(state)
func hold_still(n,before):
	for j in n:
		step()
		check(h.fx.paused and h.mode in ["pause","guide"] and before==snapshot(),"drift "+str(j))
		held_steps+=1
func interrupt(style,side,t):
	var before=snapshot()
	var freeze=h.duel.freeze
	var clk=h.clock
	var f=h.duel.fighters[side]
	var action=f.move
	var frame=f.frame
	match style:
		"menu":tap(KEY_ESCAPE)
		"guide":tap(KEY_F1)
		"settings":tap(KEY_F4)
		"focus":h._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
		"pad":
			h._joy_changed(8,true)
			h._joy_changed(9,true)
			h._joy_changed(8+side,false)
	# These inputs share the page change's physics step and must not select another page.
	tap(KEY_UP)
	tap(KEY_J)
	tap(KEY_K)
	check(h.fx.paused and h.cursor==0,"handoff")
	if style=="guide":check(h.mode=="guide","guide")
	elif style=="settings":check(h.settings_open,"settings")
	else:check(h.mode=="pause","pause")
	hold_still(60,before)
	if style=="focus":h._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	if style=="pad":h._joy_changed(8+side,true)
	if style=="guide":
		tap(KEY_ESCAPE)
		hold_still(1,before)
	if style=="settings":tap(KEY_ESCAPE)
	else:tap(KEY_ENTER)
	check(not h.settings_open and h.mode=="fight" and not h.fx.paused and before==snapshot(),"resume state")
	check(h.input_handoff!="","resume must fence the current step")
	tap(KEY_J)
	tap(KEY_1)
	send(side,0,0)
	check(h.controls.sample(0)==0 and h.controls.sample(1)==0,"leaked input")
	paused_file.store_csv_line(PackedStringArray([label,side+1,t,style,action,frame,freeze,clk,h.clock,h.mode,problems]),"\t")
func trial(side,kind,n,style="",at=0):
	var role="oath" if kind in ["throw","palm"] else "echo"
	var front=2 if not side else 1
	var back=3-front
	var wall=kind!="open"
	label=kind+"-"+str(n)+"-"+style+"-"+str(at)
	if h.mode=="fight":
		tap(KEY_ESCAPE)
		step(false)
		tap(KEY_UP)
		tap(KEY_ENTER)
		step(false)
	check(h.mode=="menu","menu")
	if h.cpu:tap(KEY_RIGHT)
	if h.swap!=((role=="echo")!=bool(side)):tap(KEY_TAB)
	tap(KEY_ENTER)
	for j in 64:step(j==63)
	check(h.mode=="fight" and not h.cpu and not h.training and h.fast,"local")
	masks=[0,0]
	var a=h.duel.fighters[side]
	var b=h.duel.fighters[1-side]
	var actor=h.bodies[side]
	check(a.id==role,"role")
	for j in (150 if wall else n):
		send(side,front,front if wall else 0)
		step()
	if wall:
		for j in n:
			send(side,back,0)
			step()
	var gap=absf(a.x-b.x)
	var span=80 if kind in ["palm","chain"] else 32
	var last_move=""
	var last_frame=-1
	var elbows=[]
	var hits=0
	var max_combo=0
	var chosen=""
	var trace=[]
	for t in range(1,span+1):
		var cmd=0
		var target=0
		match kind:
			"throw":
				if t==1:cmd=front|32
				target=128
			"open","wall":
				if t==1:cmd=16
			"palm":
				cmd={1:16,7:16,17:32}.get(t,0)
				if n==6:cmd={1:16,8:16,17:32}.get(t,0)
			"chain":
				cmd={1:16,7:16,17:16,27:32,44:72}.get(t,0)
				if n==6:cmd={1:16,8:16,18:16,27:32,44:72}.get(t,0)
		# Matched paused and plain trials. Keep the intentional resume-step J and 1
		# probes inside interrupt(), then separate the actual follow-up by one tick.
		if at>0 and t==at+1:check(cmd==0 and h.input_handoff!="","handoff tick")
		if at>0 and t==at+2:check(h.input_handoff=="","handoff did not clear")
		send(side,cmd,target)
		var frozen=h.duel.freeze>0
		step()
		if t==1:chosen=a.move
		if not frozen:
			for e in h.duel.events:
				if e.kind=="hit":hits+=1
		max_combo=maxi(max_combo,a.combo)
		var pts=[]
		for arm in [".L",".R"]:
			pts.append(actor.socket("forearm"+arm)-actor.global_position)
		var same=last_move!="" and last_move==a.move
		var phase="advance" if same and a.frame==last_frame+1 else ("hold" if frozen else ("link" if same and a.frame==0 else "change"))
		var d=[0.,0.]
		for j in 2:
			if elbows:d[j]=1000.*pts[j].distance_to(elbows[j])
			if frozen and elbows:check(d[j]<.001,"hitstop drift")
		trace.append([t,cmd,target,a.move,a.frame,h.duel.freeze,frozen,phase,a.x,b.x,b.hp,a.combo,d[0],d[1],pts[0].x,pts[0].y,pts[0].z,pts[1].x,pts[1].y,pts[1].z])
		last_move=a.move
		last_frame=a.frame
		elbows=pts
		if t==at:interrupt(style,side,t)
	if kind=="throw":check((chosen=="throw")== (gap<=1.1) and ((b.hp==86)==(chosen=="throw")),"throw boundary")
	if kind=="open":check((b.hp<100)==(n>=31),"light boundary")
	if n==6 and kind=="palm":check(max_combo==3 and b.hp==80,"palm chain")
	if n==6 and kind=="chain":check(max_combo==5 and b.hp==72,"echo chain")
	for row in trace:
		file.store_csv_line(PackedStringArray([label,side+1,kind,n,style,at,gap,chosen,hits,max_combo,b.hp]+row),"\t")
	send(side,0,0)
	count+=1
func _initialize():go.call_deferred()
func go():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	paused=true
	h=load("res://main.tscn").instantiate()
	root.add_child(h)
	h._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	var dest=OS.get_cmdline_user_args()[0]
	file=FileAccess.open(dest.path_join("ranges.tsv"),FileAccess.WRITE)
	file.store_line("label\tseat\tkind\tn\tstyle\tat\tgap\tchosen\thits\tmax_combo\tfinal_hp\tt\tcmd\ttarget\tmove\tframe\tfreeze\theld\tphase\tx\topponent_x\thp\tcombo\tleft_mm\tright_mm\tlx\tly\tlz\trx\try\trz")
	paused_file=FileAccess.open(dest.path_join("pause.tsv"),FileAccess.WRITE)
	paused_file.store_line("label\tseat\tt\tstyle\tmove\tframe\tfreeze\tclock\tresume_clock\tmode\terrors")
	for side in 2:
		for n in range(0,7):trial(side,"throw",n)
		await process_frame
		for n in range(25,39):trial(side,"open",n)
		await process_frame
		for n in range(0,14):trial(side,"wall",n)
		await process_frame
		for n in [0,3,6,8,10]:
			trial(side,"chain",n)
			trial(side,"palm",n)
		await process_frame
		trial(side,"throw",0,"menu",6)
		trial(side,"throw",0,"focus",20)
		trial(side,"open",30,"guide",3)
		trial(side,"open",31,"pad",3)
		trial(side,"chain",6,"settings",6)
		trial(side,"chain",6,"menu",16)
		trial(side,"palm",6,"focus",6)
		await process_frame
	file.close()
	paused_file.close()
	h.free()
	print("RANGE trials=",count," paused=",held_steps," errors=",problems)
	quit(int(problems>0))
