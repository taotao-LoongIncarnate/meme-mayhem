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

func _init():
	var args=OS.get_cmdline_user_args()
	var path=args[0]
	data=JSON.parse_string(FileAccess.get_file_as_string(path.path_join("moves.json")))
	records=JSON.parse_string(FileAccess.get_file_as_string(args[2].path_join("cases.json")))
	output=FileAccess.open(args[1].path_join("inputs.tsv"),FileAccess.WRITE)
	output.store_line("id\trole\tseat\tfacing\tdevice\tgap\tlostA\tlostB\tcombo\tbefore\tafter\tstock\ttimer\tex\tacts\tevents\tpass")
	for row in data.moves:
		for role in (["oath","echo"] if row.fighter=="shared" else [row.fighter]):
			for slot in 2:
				side=slot
				for dir in [1,-1]:
					dir_a=dir
					for dev in (["key","numpad","pad"] if side else ["key","pad"]):
						device=dev
						one(row,role)
	output.close()
	extra_out=FileAccess.open(args[1].path_join("conditions.tsv"),FileAccess.WRITE)
	extra_out.store_line("seat\trole\tcase\tA_hp\tB_hp\tmeter\tstock\ttimer\tpass")
	conditions()
	if extras!=114:err+=1
	extra_out.close()
	print("CONDITIONS ",extras)
	print("MOVEBOOK moves=",data.moves.size()," runs=",runs," turns=",turns," key_errors=",keyerr," failures=",err)
	quit(int(err>0 or keyerr>0))
