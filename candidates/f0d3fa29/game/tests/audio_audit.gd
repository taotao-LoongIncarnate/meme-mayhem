extends SceneTree
# Use Dummy only. Nothing in this audit calls the speaker playback path.
const D = preload("res://combat/duel.gd")
const Brain = preload("res://combat/brain.gd")
const Sound = preload("res://visual/sound.gd")
const Options = preload("res://settings/panel.gd")
const J = D.LIGHT
const K = D.HEAVY
const L = D.SKILL
const I = D.GUARD
var directory := ProjectSettings.globalize_path("res://").path_join("../.runs/verification/audio").simplify_path()
var cases := {}
var name_id := ""
var frame := 0
var d
var checks := 0
var bad := 0
var report := {}
var revised

func check(ok: bool, label: String):
	checks += 1
	if not ok:
		printerr("FAIL ",label)
		bad += 1

func start(key: String, echo:=false, dist:=1.19):
	d = D.new(echo)
	name_id = key
	cases[key] = []
	frame = 0
	for f in d.fighters:
		f.x = -f.face * dist * 0.5
		f.meter = 3.0

func step(a:=0, b:=0):
	d.tick(a,b)
	for e in d.events:
		var copy: Dictionary = e.duplicate()
		copy.frame = frame
		cases[name_id].append(copy)
	frame += 1

func wait_ticks(n: int, b:=0):
	for i in n: step(0,b)

func strike(a:int):
	step(a)
	for i in 70:
		for e in d.events:
			if e.kind=="hit" and e.i==1: return
		step()
	check(false,"strike "+name_id)

func count(key:String, kind:String) -> int:
	var n := 0
	for e in cases[key]:
		if e.kind==kind: n+=1
	return n

func collect():
	for row in [["light",J],["heavy",K],["whiff",K],["block",K],["ko",K],["trade",J],["trade_ko",J],["ex",L|I],["jump",D.UP]]:
		var key: String = row[0]
		start(key,false,4.1 if key=="whiff" else 1.19)
		if key in ["ko","trade_ko"]:
			for f in d.fighters: f.hp = 1
		var b: int = I if key=="block" else (J if key.begins_with("trade") else 0)
		step(row[1],b)
		wait_ticks(70,I if key=="block" else 0)
	start("timeout")
	d.remaining=1
	step()
	start("punish")
	step(I,K)
	for n in 30:
		if d.fighters[0].stun==3: break
		step(I)
	strike(J)
	start("parry")
	step(D.DOWN|L)
	wait_ticks(20)
	step(0,K)
	wait_ticks(7)
	step(I)
	wait_ticks(55)
	for echo in [false,true]:
		start("combo_echo" if echo else "combo_oath",echo)
		for a in ([J,J,J,K] if echo else [J,J,K]): strike(a)
		start("chain_echo" if echo else "chain_oath",echo)
		for a in [J,K,(D.DOWN|L) if echo else (D.RIGHT|L|I)]: strike(a)
	start("bank",true)
	strike(J)
	step(L)
	wait_ticks(26)
	strike(L)
	start("seal",true)
	strike(L)
	wait_ticks(40)
	strike(L)
	for key in ["oath_f3","ninth_f3","ninth","ninth_ko","expired"]:
		var echo: bool = key!="oath_f3"
		start(key,echo)
		if key=="ninth_ko": d.fighters[1].hp=25
		for n in range(1,501):
			var a := 0
			if n==24: a = (K|L) if echo else L
			if n==218 and not echo: a=K
			if n==214 and echo and key!="expired": a=L
			step(a,I if n>=220 and key=="ninth_f3" else 0)
	start("need_meter")
	for f in d.fighters: f.meter=0.0
	for j in 120: step((K|L) if j%2==0 else 0,(K|L) if j%2==0 else 0)
	start("repeated_guard",false,0.98)
	for j in 36:
		d.fighters[0].x = -0.49
		d.fighters[1].x = 0.49
		step(J,I)
		wait_ticks(29,I)
	start("menu")
	for n in 15:
		cases[name_id].append({"frame":n*3,"kind":"click","power":1.0})
	for n in 12:
		start("cpu%02d"%n,n%2==0,4.10)
		var bots = [Brain.new(n%3,1023+n),Brain.new((n+1)%3,412+n)]
		for f in d.fighters: f.meter=1.0
		for j in 6000:
			step(bots[0].choose(d,0),bots[1].choose(d,1))
			if d.winner>=0: break
		check(d.winner>=0,"cpu end")
	check(count("block","guard")==1 and count("block","hit")==0,"guard")
	check(count("parry","guard")==1 and count("parry","hit")==1,"parry")
	check(count("trade_ko","hit")==2 and count("trade_ko","end")==1,"trade ko")
	check(count("whiff","swing")==1 and count("whiff","hit")==0,"whiff")
	check(count("ninth_f3","guard")==1 and count("ninth_f3","hit")==8,"demo guard")
	check(count("ninth","hit")==9 and count("ninth_ko","end")==1,"ninth")
	check(cases.punish.back().get("punish",false),"punish")
	check(count("combo_echo","hit")==4 and count("combo_oath","hit")==3,"combos")

class FakeHost extends Node:
	var fast:=true
	var muted:=false
	func set_fast(enabled): fast=enabled

func settings():
	var h=FakeHost.new()
	var panel=Options.new()
	h.add_child(panel)
	panel.setup(h)
	var bus := []
	var values=panel.draft.duplicate()
	for level in [100,70,40,10,0]:
		values.volume=level
		panel._apply(values)
		var gain:=db_to_linear(AudioServer.get_bus_volume_db(0))
		check(absf(gain-level/100.0)<0.00011,"volume %d"%level)
		check(revised._silent()==(level==0),"silent threshold")
		bus.append([level,gain])
	values.volume=40
	values.muted=true
	panel._apply(values)
	check(h.muted and AudioServer.is_bus_mute(0),"mute")
	check(revised._silent(),"mute gate")
	panel.open()
	panel.handle_key(KEY_M)
	panel.handle_key(KEY_ESCAPE)
	check(h.muted and AudioServer.is_bus_mute(0),"cancel preserves mute")
	h.muted=false
	AudioServer.set_bus_mute(0,false)
	panel.open()
	check(not panel.draft.muted and panel.draft.volume==40,"M then F4")
	check(not revised._silent(),"unmute gate")
	report.bus=bus
	AudioServer.set_bus_volume_db(0,0)
	h.free()

func dump_bank(sound, label):
	var path:String=directory.path_join(label)
	DirAccess.make_dir_recursive_absolute(path)
	for key in sound.bank:
		var wave:AudioStreamWAV=sound.bank[key]
		check(wave.save_to_wav(path.path_join(key+".wav"))==OK,"wave "+key)
		check(wave.mix_rate==24000 and not wave.stereo,"format")

func old_bank():
	var prior := GDScript.new()
	prior.source_code = FileAccess.get_file_as_string("res://tests/sound.18f972ef.gd.txt")
	if prior.reload()!=OK:
		check(false,"old synth fixture")
		return
	var old=prior.new()
	old._ready()
	dump_bank(old,"base")
	for key in cases:
		for e in cases[key]:
			if not old.bank.has(e.kind): check(false,"unknown event "+e.kind)
	old.free()

func candidate():
	revised=Sound.new()
	revised._ready()
	dump_bank(revised,"candidate")
	var keys := {}
	for id in cases:
		revised.clear_fight(true)
		var events: Array = cases[id]
		var offset := 0
		var tick := 0
		while offset < events.size():
			var batch := []
			while offset < events.size() and events[offset].frame == tick:
				batch.append(events[offset])
				offset+=1
			tick+=1
			if batch.is_empty():
				revised.play_events([])
				continue
			var plan := []
			if id=="menu":
				for e in batch: plan.append(revised._voice("click",1.0))
			else: plan = revised.route(batch)
			check(plan.size()==batch.size(),"dispatch count")
			for i in batch.size():
				var e:Dictionary=batch[i]
				var spec:Array=plan[i]
				e.route=spec
				if spec.is_empty():
					check(e.has("reason"),"missing "+e.kind)
				else:
					keys[spec[0]]=true
					check(revised.bank.has(spec[0]) and spec[1]>0 and spec[2]<0,"valid route")
	for key in ["jab","hit","guard","parry","punish","swing","bank","latch","unlatch","flurry","stored","unseal","ninth","end","deny","click"]:
		check(keys.has(key),"used "+key)
	for pair in [["light","jab"],["heavy","hit"],["block","guard"],["punish","punish"],["whiff","swing"],["ninth","ninth"],["ninth_f3","guard"],["ko","end"]]:
		check(cases[pair[0]].back().route[0]==pair[1],"route "+pair[0])
	revised.clear_fight()
	check(revised._tick==0 and revised._recent.is_empty() and revised._serial.is_empty(),"reset counters")
	report.patched=true

func _init():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy":
		printerr("Use --headless --audio-driver Dummy")
		quit(2)
		return
	var rerun := "rerun" in OS.get_cmdline_user_args()
	DirAccess.make_dir_recursive_absolute(directory)
	collect()
	candidate()
	settings()
	old_bank()
	revised.free()
	report.cases=cases
	report.checks=checks
	report.failures=bad
	var file=FileAccess.open(directory.path_join("events_recheck.json" if rerun else "events.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify(report,"",true,true))
	file.close()
	print("AUDIO cases=",cases.size()," checks=",checks," failures=",bad)
	quit(int(bad>0))
