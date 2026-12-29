extends SceneTree
const D=preload("res://combat/duel.gd")
const C=preload("res://input/local_controls.gd")
const bits=["left","right","up","down","light","heavy","skill","guard"]
const padcode={"←":JOY_BUTTON_DPAD_LEFT,"→":JOY_BUTTON_DPAD_RIGHT,"↑":JOY_BUTTON_DPAD_UP,"↓":JOY_BUTTON_DPAD_DOWN,"A":JOY_BUTTON_A,"X":JOY_BUTTON_X,"Y":JOY_BUTTON_Y,"B":JOY_BUTTON_B}
const keycode={"←":KEY_LEFT,"→":KEY_RIGHT,"↑":KEY_UP,"↓":KEY_DOWN,"A":KEY_A,"D":KEY_D,"W":KEY_W,"S":KEY_S,"J":KEY_J,"K":KEY_K,"L":KEY_L,"I":KEY_I,"1":KEY_1,"2":KEY_2,"3":KEY_3,"5":KEY_5}
var data
var records
var output
var d
var a
var b
var ctrl
var side
var dir_a
var device
var held
var err=0
var runs=0
var keyerr=0
var seen={}
var turns=0
func setup_tick(x=0,y=0):
	tape.append([x,y])
	if side:d.tick(y,x)
	else:d.tick(x,y)
func hold(n,x=0,y=0):
	for j in n:setup_tick(x,y)
func prepare(role,st):
	d=D.new((role=="echo")!=bool(side))
	ctrl=C.new()
	ctrl.attach(8)
	ctrl.attach(9)
	held=0
	a=d.fighters[side]
	b=d.fighters[1-side]
	if a.face!=dir_a:
		var toward=2 if a.face==1 else 1
		hold(29,toward)
		hold(1,4|toward)
		hold(42,toward)
		hold(4)
		turns+=1
	var fwd=2 if dir_a==1 else 1
	var back=3-fwd
	hold(150,fwd,fwd)
	if st in ["near","sky"]:hold(6,back)
	if st in ["open","plate"]:hold(55,back)
	if st=="edge":hold(19,back)
	if st in ["full","enemy-super","ninth","charged9","far9"]:
		for j in 13:
			hold(1,40,136)
			hold(40,0,136)
		hold(20,fwd,fwd)
		if st=="enemy-super":
			for j in 3:
				hold(1,136,40)
				hold(40,136)
			hold(180,back,back)
			if b.id=="oath":
				hold(1,0,96)
				hold(25)
		elif st in ["ninth","charged9","far9"]:
			hold(1,96)
			hold(78)
			if st=="far9":hold(70,back)
			if st=="charged9":
				for i in 76:setup_tick(16 if i in [0,6,16] else 0)
	if st=="stored":
		hold(1,64)
		hold(53)
	if st=="stored2":
		hold(1,32)
		hold(10)
		hold(1,64)
		hold(46)
	if st=="plate":
		hold(1,64|fwd)
		hold(26)
	if st=="sky":
		hold(1,0,4)
		hold(21)
	if a.face!=dir_a or a.y>0 or a.hp==0 or b.hp==0:
		printerr("SETUP ",role," ",st," ",a.face," ",dir_a)
		err+=1
func read_input(mask):
	var scheme=data.controls.gamepad if device=="pad" else data.controls.keyboard["p"+str(side+1)]
	if held!=mask:
		for flag in [false,true]:
			for k in 8:
				if ((held^mask)&(1<<k))==0 or bool(mask&(1<<k))!=flag:continue
				var label=scheme[bits[k]]
				if device=="pad":
					var button=InputEventJoypadButton.new()
					button.device=8+side
					button.button_index=padcode[label]
					button.pressed=flag
					ctrl.gamepad(button,"fight",false,false)
				else:
					var key=InputEventKey.new()
					key.keycode=keycode[label]
					if device=="numpad" and side==1 and k>=4:
						key.keycode={"1":KEY_KP_1,"2":KEY_KP_2,"3":KEY_KP_3,"5":KEY_KP_5}[label]
					key.physical_keycode=key.keycode
					key.pressed=flag
					ctrl.keyboard(key,true)
		held=mask
	var actual=ctrl.sample(side)
	if actual!=mask or ctrl.sample(1-side)!=0:keyerr+=1
	ctrl.edges.fill(0)
	return actual
func defender(id,i,at):
	var jab=16 if i==1 else 0
	match id:
		"shared.duck":return jab
		"shared.guard","shared.air":return (4 if i==1 else (16 if i==29 else 0)) if id=="shared.guard" else 136
		"shared.lowguard":return 40 if i==1 else 0
		"shared.sweep","shared.throw":return 128
		"shared.counter","shared.whiff":return 32 if i==1 else 0
		"shared.tech":return (1 if dir_a==1 else 2)|32 if i==1 else 0
		"shared.catch":return 96 if i==1 else (128 if i>=23 else 0)
		"oath.vow-guard","oath.ex-parry":return 16 if i==int(at[-1][0]) else 0
		"echo.steam","echo.ex-steam":return 16 if i==7 else 0
	return 0
func one(row,role):
	var c=records[row.id]
	prepare(role,c.setup)
	start_at=tape.size()
	var at=c.at
	var before=a.meter
	var hp=b.hp
	var mine=a.hp
	var gap=absf(a.x-b.x)
	var stamps={}
	for j in at.size():
		var mask=0
		for token in row.steps[j]:
			var faces=data.controls.facing["right" if dir_a==1 else "left"]
			var k=faces.get(token,token)
			mask|=1<<bits.find(k)
		for frame in (int(at[j][1]) if at[j].size()>1 else 1):
			stamps[int(at[j][0])+frame]=mask
	var limit=int(at[-1][0])+92
	if row.id=="oath.refund":limit=305
	var highest=0
	var hit=0
	var events=[]
	var acts=[]
	var special=0
	var blocked=0
	var previous=""
	var charged=0
	for i in range(1,limit+1):
		var frozen=d.freeze>0 or d.barrage>0
		var opp=defender(row.id,i,at)
		if hit>0 and c.combo>1 and row.id!="echo.super-delay":opp=128
		setup_tick(read_input(stamps.get(i,0)),opp)
		if a.move!="" and a.frame==0 and not frozen:
			acts.append(a.move)
			if a.enhanced and a.move!="counter":charged+=1
		if a.state in ["walk","jump","crouch","guard","lowguard"] and a.state!=previous:acts.append(a.state)
		previous=a.state
		for e in d.events:
			if e.kind=="guard" and e.i==side:blocked+=1
			if e.kind=="guard" and e.text=="拆投":special+=1
			if e.kind=="hit" and e.i!=side:
				hit+=1
				highest=max(highest,a.combo)
			if e.kind in ["cue","charge","vow","hit","guard","jump","swing"]:
				events.append("%d%s%s.%s%s"%[i,"A" if e.i==side else "B",e.kind,e.move,e.text])
	var expected=c.want
	var ok=expected in acts
	match expected:
		"chain":ok=hit>0
		"tech":ok=special==1
		"bank1":ok=a.stock==1 and "bank" in acts
		"bank2":ok=a.stock==2 and "bank" in acts
		"switch":ok=a.oath==1 and a.vow>=0 and a.vow<110
		"refund":ok=a.meter==2 and not a.timer and "pledge" in acts
	if c.loss.size()>0:ok=ok and hp-b.hp==int(c.loss[-1] if role=="echo" else c.loss[0])
	if c.combo:ok=ok and highest==int(c.combo)
	if row.cost.begins_with("一格"):ok=ok and charged==1
	if row.id in ["echo.super","echo.combo-super"]:ok=ok and a.stock==9 and a.timer>0
	if row.id in ["echo.seal","echo.ex-seal"]:ok=ok and a.stock==1
	if expected in ["release","ninth"]:ok=ok and a.stock==0
	if row.id in ["shared.guard","shared.lowguard","shared.counter","shared.catch"]:ok=ok and blocked>=1
	if row.id=="oath.combo-pledge":ok=ok and a.oath==0 and a.vow>=0
	ok=ok and mine-a.hp==(2 if row.id=="shared.catch" else 0)
	var values=[row.id,role,side+1,dir_a,device,snappedf(gap,0.001),mine-a.hp,hp-b.hp,highest,before,a.meter,a.stock,a.timer,charged,",".join(acts),",".join(events),int(ok)]
	output.store_csv_line(PackedStringArray(values),"\t")
	if not ok:
		err+=1
		if not seen.has(row.id+role):print("FAIL ",values)
		seen[row.id+role]=true
	runs+=1
func expect(label,ok):
	extras+=1
	if not ok:
		err+=1
		print("CONDITION FAIL ",label," slot ",side," actor ",a.id," hp ",a.hp," / ",b.hp)
	extra_out.store_csv_line(PackedStringArray([side+1,a.id,label,a.hp,b.hp,a.meter,a.stock,a.timer,int(ok)]),"\t")
func trial(role,st,n,actions,enemy={},guard=0):
	prepare(role,st)
	for i in range(1,n+1):
		setup_tick(read_input(actions.get(i,0)),enemy.get(i,guard))
var extra_out
var extras=0
func conditions():
	device="key"
	for seat in 2:
		side=seat
		dir_a=1 if seat==0 else -1
		var fw=2 if dir_a==1 else 1
		var bk=3-fw
		for role in ["oath","echo"]:
			for button in [16,32,64]:
				trial(role,"near",53,{1:4,29:button},{},136)
				expect("air-low-"+str(button),b.hp==92)
				trial(role,"near",53,{1:4,29:button},{},128)
				expect("air-stand-"+str(button),b.hp==100)
			trial(role,"near",36,{1:40},{},136)
			expect("lowguard-sweep",b.hp==100)
			trial(role,"wall",36,{1:fw|32},{1:4})
			expect("jump-beats-throw",b.hp==100)
			trial(role,"wall",36,{1:fw|32},{1:16})
			expect("jab-beats-throw",a.hp==95 and b.hp==100)
			trial(role,"near",36,{1:16,8:32},{},128)
			expect("no-block-chain",b.hp==100 and a.meter<1.2)
			trial(role,"open",27,{1:16,8:32})
			expect("no-whiff-cancel",a.move=="" and b.hp==100)
			trial(role,"near",1,{1:96})
			expect("needs-meter",a.move=="" and not d.events.is_empty() and d.events.back().get("reason","")=="need_meter")
			trial(role,"near",28,{1:32},{},8)
			expect("crouch-vs-heavy",b.hp==(100 if role=="oath" else 90))
			trial(role,"full",35,{1:32,2:96})
			expect("overlap-super",a.meter==0 and (a.timer>0 if role=="oath" else d.barrage>0))
		trial("oath","wall",30,{1:200},{1:bk|32})
		expect("throw-parry",a.hp==86 and a.meter<1)
		trial("oath","wall",35,{1:200},{4:16})
		expect("bait-parry",a.hp==92)
		trial("oath","near",205,{1:64,192:192})
		expect("match-vow-ex",a.vow<0 and b.hp==74 and a.meter==0)
		trial("oath","near",220,{1:fw|64,192:fw},{},136)
		expect("guard-rush",b.hp==98)
		trial("oath","near",220,{1:64,192:32},{},8)
		expect("duck-palm",b.hp==100)
		trial("oath","near",220,{1:bk|64,192:bk},{},8)
		expect("duck-evade",b.hp==100)
		prepare("oath","near")
		for i in 48:setup_tick(read_input((fw|64) if not i else fw),0)
		expect("hold-no-break",a.vow>=0 and b.hp==100)
		trial("oath","full",40,{1:96,22:64})
		expect("super-no-vow",a.timer>0 and a.vow==-1)
		trial("oath","full",109,{1:96,22:96},{},128)
		expect("block-super",b.hp==98)
		trial("echo","near",25,{1:64},{},128)
		expect("seal-block-no-stock",a.stock==0 and b.hp==100)
		trial("echo","near",1,{1:bk|192})
		expect("recall-missing",a.move=="" and a.meter==1 and not d.events.is_empty() and d.events.back().get("reason","")=="plate_missing")
		trial("echo","plate",8,{1:fw|64})
		expect("outbound-busy",a.plate>0 and not d.events.is_empty() and d.events.back().get("reason","")=="plate_out")
		trial("echo","open",55,{1:fw|64,28:bk|64,55:bk|64})
		expect("return-busy",not d.events.is_empty() and d.events.back().get("reason","")=="plate_returning")
		trial("echo","open",85,{1:fw|64,28:bk|64},{},128)
		expect("guard-both-plate",b.hp==100)
		trial("echo","open",52,{1:fw|64},{17:4})
		expect("jump-plate",b.hp==100)
		trial("echo","stored",40,{1:64},{},128)
		expect("release-block-spends",not a.stock and b.hp==91)
		trial("echo","stored2",46,{1:64})
		expect("normal-upper-release",not a.stock and b.hp==73)
		trial("echo","stored",46,{1:192})
		expect("ex-light-release",not a.stock and b.hp==75)
		trial("echo","stored",46,{1:64},{1:4})
		expect("jump-release-spends",not a.stock and b.hp==93)
		trial("echo","stored",360,{})
		expect("normal-no-expiry",a.stock==1 and not a.timer)
		trial("echo","ninth",301,{})
		expect("expiry",not a.stock and not a.timer)
		trial("echo","ninth",47,{1:64},{10:4})
		expect("ninth-jump-early",b.hp==82)
		trial("echo","ninth",47,{1:64},{11:4})
		expect("ninth-jump-late",b.hp==62)
		trial("echo","ninth",47,{1:64},{},128)
		expect("ninth-block",b.hp==80 and not a.stock)
		trial("echo","charged9",56,{1:192},{},136)
		expect("ex-ninth-block",b.hp==66 and not a.stock)
		trial("echo","far9",78,{1:fw|64,28:64},{},128)
		expect("guard-disc-ninth",b.hp==80)
		trial("echo","full",60,{1:96},{},128)
		expect("guard-first-super",b.hp==98 and not a.stock)
		trial("echo","near",57,{1:72},{},128)
		expect("guard-rise",b.hp==100)
		trial("echo","near",57,{1:200},{},128)
		expect("guard-ex-rise",b.hp==98 and a.meter<1)

# Appended to a scratch copy of the pinned manual's setup/one functions.
# Record their input masks. The real scene receives keyboard events only.
var tape=[]
var start_at=0
const DT=1.0/60.0
const KEYS=[[KEY_A,KEY_D,KEY_W,KEY_S,KEY_J,KEY_K,KEY_L,KEY_I],
	[KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN,KEY_1,KEY_2,KEY_3,KEY_5]]
const POINTS=["pelvis","chest","head","forearm.L","forearm.R","hand.L","hand.R","fist_socket.L","palm_socket.R","prop_socket.L","shin.L","shin.R","foot.L","foot.R","toe.L","toe.R","neck","glove.L","palm_socket.L","fist_socket.R"]
var h
var out
var stage_mode
var masks=[0,0]
var visits=0
var fail=0
var sample_id=""
var focus=0
var tick_id=0
var prev_pose=[[],[]]
var skin

func check(ok,msg):
	if ok:return
	fail+=1
	if fail<20: print("BAD ",sample_id," ",focus," ",tick_id," ",msg)

func key(k,on):
	var e=InputEventKey.new()
	e.keycode=k
	e.physical_keycode=k
	e.pressed=on
	h._input(e)

func tap(k):
	key(k,true)
	key(k,false)

func send(next):
	for on in [false,true]:
		for i in 2:
			for j in 8:
				if ((masks[i]^next[i])&(1<<j)) and bool(next[i]&(1<<j))==on:
					key(KEYS[i][j],on)
	masks=next

func active():
	return h.mode=="fight" and not h.cpu and not h.training and not h.showing

func begin(swapped):
	send([0,0])
	if h.mode=="fight":
		tap(KEY_ESCAPE)
		h._physics_process(DT)
		tap(KEY_UP)
		tap(KEY_ENTER)
		h._physics_process(DT)
	check(h.mode=="menu","not menu")
	if h.cpu:tap(KEY_RIGHT)
	if h.swap!=swapped:tap(KEY_TAB)
	tap(KEY_ENTER)
	for i in 64:h._physics_process(DT)
	check(active() and h.swap==swapped and h.fast,"not local")
	prev_pose=[[],[]]
	tick_id=0
	rb_tape=[]

func vec(v):
	return [v.x,v.y,v.z]

func capture(i,events,locked,write_pose):
	var f=h.duel.fighters[i]
	var t=h.duel.fighters[1-i]
	var actor=h.bodies[i]
	var row={"id":sample_id,"role":f.id,"slot":i,"actor":focus,"tick":tick_id,"face":f.face,
		"x":f.x,"y":f.y,"target_x":t.x,"target_y":t.y,"state":f.state,"move":f.move,
		"frame":f.frame,"freeze":h.duel.freeze,"held":locked,"combo":f.combo,"hp":f.hp,"meter":f.meter,
		"stock":f.stock,"timer":f.timer,"ex":f.enhanced,"lights":f.lights,"oath":f.oath,"events":events,
		"input":masks,"plate":f.plate_x if f.plate else null,"phase":h.mode}
	if stage_mode!="baseline":
		var rig=actor.skeleton
		var pts={}
		for bone in POINTS:
			var w=rig.global_transform*rig.get_bone_global_pose(actor.bones[bone]).origin
			check(w.is_finite(),bone+" invalid")
			pts[bone]=vec(w)
		row["pts"]=pts
		row["weapon"]=vec(actor.weapon(f.move))
		check(absf(actor.global_position.x-f.x)<.0001 and absf(actor.root.global_position.y-f.y)<.0001,"body detached")
		check(actor.role==f.id and signf(rig.global_transform.basis.determinant())==f.face,"role or facing")
		if h.duel.freeze>0 or locked or (h.mode=="end" and f.frame<=4):
			var pose=[]
			var drift=0.0
			for j in rig.get_bone_count():
				var g=rig.global_transform*rig.get_bone_global_pose(j)
				pose.append(g)
				if locked and not prev_pose[i].is_empty():
					var before=prev_pose[i][j]
					drift=maxf(drift,before.origin.distance_to(g.origin))
					for axis in 3:drift=maxf(drift,before.basis[axis].distance_to(g.basis[axis]))
			row["drift"]=drift
			prev_pose[i]=pose
		else:prev_pose[i]=[]
		if skin!=null:
			row["surface"]=skin.sample(actor,not events.is_empty())
	if write_pose:out.store_line(JSON.stringify(row,"",false))

func step(pair,watch):
	var locked=h.duel.freeze>0 and active()
	send(pair)
	tick_id+=1
	rb_tape.append(masks.duplicate())
	h._physics_process(DT)
	var events=[]
	if h.mode!="end" or h.clock==0:
		for e in h.duel.events:
			if e.kind not in ["hit","guard","swing","charge","vow","jump","land"]:continue
			var event=e.duplicate()
			for k in range(h.fx.bursts.size()-1,-1,-1):
				var fx=h.fx.bursts[k]
				if fx.kind==e.kind and fx.i==e.i:
					event["anchor"]=vec(fx.p)
					event["fx_move"]=fx.get("move","")
					break
			events.append(event)
	if watch:
		h._process(DT)
		for i in 2:capture(i,events,locked,true)
		rb_scan(locked)
	h.fx._process(DT)

func snapshot(pair):
	var vals=[]
	for f in pair:
		vals.append([f.id,f.hp,f.meter,f.frame,f.state,f.move,f.stock,f.timer,f.x,f.y,f.face,f.combo])
	return vals

func replay(row,role,seat,cross):
	sample_id=("cross:" if cross else "")+row.id
	focus=seat
	side=seat
	dir_a=(1 if not side else -1)*(-1 if cross else 1)
	device="key"
	tape=[]
	one(row,role)
	var target=snapshot(d.fighters)
	begin((role=="echo")!=bool(side))
	for j in tape.size():
		if j==start_at:check(h.duel.fighters[side].face==dir_a,"entry facing")
		step([tape[j][side],tape[j][1-side]],j>=start_at or (cross and j<76))
	check(target==snapshot(h.duel.fighters),"replay differs "+str(target)+" "+str(snapshot(h.duel.fighters)))
	visits+=1

func spacing(role,seat,cmd,action):
	var forward=2 if seat==0 else 1
	var swapped=(role=="echo")!=bool(seat)
	var best=-1
	for n in range(46):
		var sim=D.new(swapped)
		for j in n:sim.tick(forward if not seat else 0,forward if seat else 0)
		for j in 30:
			sim.tick(cmd if not seat and not j else 0,cmd if seat and not j else 0)
			if sim.fighters[1-seat].hp<100 and sim.fighters[seat].move==action:
				best=n
				break
		if best>=0:break
	check(best>=1,"no boundary "+action)
	for n in [best-1,best]:
		sample_id=("tip:" if n==best else "miss:")+action
		focus=seat
		begin(swapped)
		var pair=[0,0]
		pair[seat]=forward
		for j in n:step(pair,true)
		pair=[0,0]
		pair[seat]=cmd
		step(pair,true)
		var selected=h.duel.fighters[seat].move
		for j in 29:step([0,0],true)
		var victim=h.duel.fighters[1-seat]
		check((selected==action and victim.hp<100)==(n==best),"tip/miss "+action)
		if action=="throw" and n!=best:check(selected==("heavy" if role=="oath" else "upper"),"throw fallback")
		visits+=1

func ko(role,seat):
	sample_id="finish"
	focus=seat
	begin((role=="echo")!=bool(seat))
	for j in 1800:
		var pair=[0,0]
		pair[seat]=(2 if not seat else 1)|(16 if j%12==0 else 0)
		step(pair,h.duel.fighters[1-seat].hp<=10)
		if h.mode=="end":break
	check(h.mode=="end" and h.duel.winner==seat and h.duel.fighters[1-seat].hp==0,"KO")
	for j in 62:step([0,0],true)
	for j in 98:
		if active():break
		h._physics_process(DT)
	check(active(),"round two")
	visits+=1

func _initialize():call_deferred("go")
func go():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	var args=OS.get_cmdline_user_args()
	stage_mode=args[3]
	rb_open(args[1])
	data=JSON.parse_string(FileAccess.get_file_as_string(args[0].path_join("moves.json")))
	records=JSON.parse_string(FileAccess.get_file_as_string(args[2].path_join("cases.json")))
	output=FileAccess.open(args[1].path_join("cases.tsv"),FileAccess.WRITE)
	out=FileAccess.open(args[1].path_join("frames.jsonl"),FileAccess.WRITE)
	h=load("res://main.tscn").instantiate()
	root.add_child(h)
	h.set_physics_process(false)
	for node in [h,h.stage,h.fx,h.overlay,h.hud]:node.set_process(false)
	for device_id in h.controls.devices.keys():h._joy_changed(device_id,false)
	h._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	tap(KEY_M)
	if stage_mode in ["preview","final"]:skin=SurfaceProbe.new()
	for row in data.moves:
		for role in (["oath","echo"] if row.fighter=="shared" else [row.fighter]):
			for seat in 2:
				replay(row,role,seat,false)
				if row.id=="shared.light-heavy":replay(row,role,seat,true)
		await process_frame
	for role in ["oath","echo"]:
		for seat in 2:
			for action in ["light","sweep","throw","heavy" if role=="oath" else "upper"]:
				spacing(role,seat,{"light":16,"sweep":40,"throw":32|(2 if not seat else 1),"heavy":32,"upper":32}[action],action)
			ko(role,seat)
			await process_frame
	out.close()
	rb_finish()
	output.close()
	h.free()
	print("COUNTS ",visits," ",runs," errors=",fail," ",keyerr," ",err)
	if visits==190 and runs==154 and fail==0 and err==0 and keyerr==0:
		print("TRACE COMPLETE")
		quit(0)
	else:quit(1)

# Keep the six rest-space extrema per dominant bone and surface, applying
# all original influences in world space. A sampled sole is not the full shoe.
class SurfaceProbe:
	var cache={}
	func build(actor):
		var parts={"sole":[],"arm":[],"torso":[]}
		var sk=actor.skeleton
		for mi in actor.meshes:
			if mi.skin==null or mi.get_node_or_null(mi.skeleton)!=sk:continue
			var binds=[]
			for bidx in mi.skin.get_bind_count():
				var idx=mi.skin.get_bind_bone(bidx)
				var name=String(mi.skin.get_bind_name(bidx))
				if not name.is_empty():idx=sk.find_bone(name)
				if idx<0:push_error("unknown skin bind "+name);return parts
				binds.append([idx,mi.skin.get_bind_pose(bidx),String(sk.get_bone_name(idx)).replace("_L",".L").replace("_R",".R")])
			for surface in mi.mesh.get_surface_count():
				var buf=mi.mesh.surface_get_arrays(surface)
				if buf.size()<=Mesh.ARRAY_WEIGHTS or buf[Mesh.ARRAY_WEIGHTS]==null:continue
				var verts=buf[Mesh.ARRAY_VERTEX]
				var ids=buf[Mesh.ARRAY_BONES]
				var ws=buf[Mesh.ARRAY_WEIGHTS]
				var count=int(ws.size()/verts.size())
				var spans={}
				for v in verts.size():
					var off=v*count
					var lead=off
					for j in range(1,count):
						if ws[off+j]>ws[lead]:lead=off+j
					var key=binds[ids[lead]][2]
					var group=""
					if key.begins_with("foot.") or key.begins_with("toe."):group="sole"
					elif key in ["head","neck","chest","spine","pelvis","thigh.L","thigh.R","shin.L","shin.R"]:group="torso"
					elif key in (["fist_socket.L","glove.L","hand.L"] if actor.role=="oath" else ["hand.R","palm_socket.R","fingers.R","thumb.R"]):group="arm"
					else:continue
					if not spans.has(key):spans[key]=[group,[v,v,v,v,v,v]]
					var ends=spans[key][1]
					for axis in 3:
						if verts[v][axis]<verts[ends[axis*2]][axis]:ends[axis*2]=v
						if verts[v][axis]>verts[ends[axis*2+1]][axis]:ends[axis*2+1]=v
				for key in spans:
					var taken={}
					for v in spans[key][1]:
						if taken.has(v):continue
						taken[v]=true
						var inf=[]
						for j in range(v*count,(v+1)*count):
							if ws[j]>0:
								var bind=binds[ids[j]]
								inf.append([bind[0],bind[1]*verts[v],ws[j]])
						parts[spans[key][0]].append([key,inf])
		print("SKIN ",actor.role," sole=",parts.sole.size()," arm=",parts.arm.size()," torso=",parts.torso.size())
		return parts

	func sample(actor,contact):
		var sk=actor.skeleton
		if not cache.has(actor.role):cache[actor.role]=build(actor)
		var bones={}
		var summary={}
		for group in (["sole","arm","torso"] if contact else ["sole"]):
			var bounds={}
			for probe in cache[actor.role][group]:
				var key=probe[0].right(1) if group=="sole" else group
				var pos=Vector3.ZERO
				for link in probe[1]:
					var j=link[0]
					if not bones.has(j):bones[j]=sk.global_transform*sk.get_bone_global_pose(j)
					pos+=(bones[j]*link[1])*link[2]
				if not bounds.has(key):bounds[key]=[pos.x,pos.x,pos.y,pos.y]
				var box=bounds[key]
				box[0]=minf(box[0],pos.x)
				box[1]=maxf(box[1],pos.x)
				box[2]=minf(box[2],pos.y)
				box[3]=maxf(box[3],pos.y)
			summary.merge(bounds)
		return summary

static func rb_mat(t):
	return [t.basis.x.x,t.basis.y.x,t.basis.z.x,t.origin.x,t.basis.x.y,t.basis.y.y,t.basis.z.y,t.origin.y,t.basis.x.z,t.basis.y.z,t.basis.z.z,t.origin.z]

static func rb_snapshot(actor,f,cam,full=false):
	var sk=actor.skeleton
	var mats=[]
	var names=[]
	for node in actor.meshes:
		if not node.is_visible_in_tree():continue
		for i in node.skin.get_bind_count():
			var n=String(node.skin.get_bind_name(i))
			var j=sk.find_bone(n) if n else node.skin.get_bind_bone(i)
			mats.append(rb_mat(sk.global_transform*sk.get_bone_global_pose(j)*node.skin.get_bind_pose(i)))
			names.append(String(sk.get_bone_name(j)).replace("_L",".L").replace("_R",".R"))
	var r={"role":actor.role,"state":f.state,"frame":f.frame,"move":f.move,"hp":f.hp,"ex":f.enhanced,"face":f.face,"x":f.x,"y":f.y,"m":mats,"names":names,"j":{}}
	for k in actor.bones:
		var pos=actor.socket(k)
		var xy=cam.unproject_position(pos)*.8
		r.j[k]=[pos.x,pos.y,pos.z,xy.x,xy.y]
	if full:
		r.skeleton_to_world=rb_mat(sk.global_transform)
		r.pose={}
		r.rest={}
		for k in actor.bones:
			r.pose[k]=rb_mat(sk.get_bone_global_pose(actor.bones[k]))
			r.rest[k]=rb_mat(sk.get_bone_global_rest(actor.bones[k]))
	return r

static func rb_frame(game,side,step,full=false):
	var data={"step":step,"oath_seat":side,"freeze":game.duel.freeze,"gap":absf(game.duel.fighters[0].x-game.duel.fighters[1].x),"camera":rb_mat(game.camera.get_camera_transform()),"fov":game.camera.fov}
	for i in 2:
		var a=game.bodies[i]
		data[a.role]=rb_snapshot(a,game.duel.fighters[i],game.camera,full)
	return data

func rb_full(scene,seat_oath):
	var cam=scene.camera
	var data=rb_frame(scene,seat_oath,tick_id,true)
	data.camera_global=rb_mat(cam.global_transform)
	data.world_to_camera=rb_mat(cam.get_camera_transform().affine_inverse())
	data.camera_offset=[cam.h_offset,cam.v_offset]
	data.near=cam.near
	data.far=cam.far
	data.viewport=[1600,900]
	data.output_px=[1280,720]
	data.masks=masks.duplicate()
	data.combo_inputs=JSON.stringify(rb_tape).sha256_text()
	data.clock=scene.clock
	data.mode=scene.mode
	data.round=scene.round_id
	data.events=[]
	for event in scene.duel.events:
		data.events.append([event.kind,event.i,event.get("attack","")])
	for body in scene.bodies:
		var r=data[body.role]
		var sk=body.skeleton
		r.actor_to_world=rb_mat(body.global_transform)
		r.root_to_world=rb_mat(body.root.global_transform)
		r.model_to_world=rb_mat(body.imported.global_transform)
		r.local_pose={}
		r.world={}
		r.parent={}
		r.bind=[]
		r.source_bones=[]
		for k in body.bones:
			var b=body.bones[k]
			var p=sk.get_bone_parent(b)
			r.world[k]=rb_mat(sk.global_transform*sk.get_bone_global_pose(b))
			r.local_pose[k]=rb_mat(sk.get_bone_pose(b))
			r.parent[k]="" if p<0 else String(sk.get_bone_name(p)).replace("_L",".L").replace("_R",".R")
		for i in sk.get_bone_count():r.source_bones.append(String(sk.get_bone_name(i)))
		for node in body.meshes:
			if not node.is_visible_in_tree(): continue
			r.mesh_to_world=rb_mat(node.global_transform)
			for i in node.skin.get_bind_count():r.bind.append(rb_mat(node.skin.get_bind_pose(i)))
		r.pelvis=r.j["pelvis"]
	return data

# Read-only callback. All ordinary probe data and result gates remain unchanged.
var rb_log
var rb_dir=""
var rb_best={}
var rb_scores={}
var rb_tape=[]
func rb_open(folder):
	rb_dir=folder
	rb_log=FileAccess.open(folder.path_join("rebound.jsonl"),FileAccess.WRITE)
	check(rb_log!=null,"rebound log")
func rb_scan(locked):
	if locked or not active():return
	var seat=0 if h.bodies[0].role=="oath" else 1
	var f=h.duel.fighters[seat]
	if f.state!="hit" or f.frame<1:return
	var body=h.bodies[seat]
	var sk=body.skeleton
	var head_idx=body.bones["head"]
	var head_tr=sk.global_transform*sk.get_bone_global_pose(head_idx)
	var rest_head=sk.get_bone_global_rest(head_idx)
	var view=h.camera.get_camera_transform().affine_inverse()
	var row={"id":sample_id,"actor":focus,"slot":seat,"tick":tick_id,"elapsed":h.elapsed,"frame":f.frame,"stun":f.stun,"face":f.face,"freeze":h.duel.freeze,"input":masks.duplicate(),"head":{},"world":{},"camera":{},"down_mm":[]}
	var distance=0.0
	var middle=0.0
	for suffix in [".L",".R"]:
		var lid_idx=body.bones["lid"+suffix]
		var rest_lid=rest_head.affine_inverse()*sk.get_bone_global_rest(lid_idx)
		var now_lid=head_tr.affine_inverse()*(sk.global_transform*sk.get_bone_global_pose(lid_idx))
		var down_mm=1000.0*(rest_lid.origin.y-now_lid.origin.y)
		row.down_mm.append(down_mm)
		distance=maxf(distance,maxf(0.0,maxf(12.0-down_mm,down_mm-20.0)))
		middle=maxf(middle,absf(down_mm-16.0))
		# The anatomical eye axis is bone +Y. World-up and head-up may diverge.
		var gaze=(sk.global_transform*sk.get_bone_global_pose(body.bones["eye"+suffix])).basis.y.normalized()
		row.head[suffix]=vec((head_tr.basis.inverse()*gaze).normalized())
		row.world[suffix]=vec(gaze)
		row.camera[suffix]=vec((view.basis*gaze).normalized())
	rb_log.store_line(JSON.stringify(row,"",true,true))
	var targets=[]
	for space in ["head","world"]:
		var up=minf(row[space][".L"][1],row[space][".R"][1])
		var rank=[int(distance>0.0 or up<=0.0),int(distance>0.0),distance,maxf(0.0,-up),middle,-up]
		var tag=space+str(seat)
		var better=not rb_scores.has(tag)
		if not better:
			for k in rank.size():
				if rank[k]!=rb_scores[tag][k]:
					better=rank[k]<rb_scores[tag][k]
					break
		if better:
			rb_scores[tag]=rank
			targets.append(tag)
	if not targets.is_empty():
		var record=rb_full(h,seat)
		record.expression=row
		record.key_masks=rb_tape.duplicate(true)
		record.elapsed=h.elapsed
		for tag in targets:rb_best[tag]=record
func rb_finish():
	rb_log.close()
	check(rb_best.size()==4,"two seats and gaze spaces")
	for tag in rb_best:
		var record=rb_best[tag]
		var fname="rebound.%s.%d.json"%[tag,record.step]
		var stream=FileAccess.open(rb_dir.path_join(fname),FileAccess.WRITE)
		stream.store_line(JSON.stringify(record,"",true,true))
		stream.close()
		print("REBOUND ",fname," ",record.expression.id," ",record.expression.frame," ",rb_scores[tag])
