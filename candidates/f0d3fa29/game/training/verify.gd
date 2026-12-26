extends SceneTree
## Headless black-box exercises. Never inserts hit/guard events or forces combos.
const D = preload("res://combat/duel.gd")
const Feedback = preload("res://training/feedback.gd")
const Coach = preload("res://training/coach.gd")
const J = D.LIGHT
const K = D.HEAVY
const L = D.SKILL
const I = D.GUARD

class Host:
	var training := true
	var showing := false
	var settings_open := false
	var mode := "fight"
	var controls := {"seats":[-1,-1]}
	var duel

var host := Host.new()
var ui := Feedback.new()
var c = ui.coach
var d
var p
var t
var failures := 0
var checks := 0
var ticks := 0

func check(ok: bool, label: String):
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL ",label," | ",c.role," ",c.title()," ",c.tip()," ",c.inputs()," ",p.move," ",p.frame," ",p.combo," ",t.hp)

func setup(echo := false, goal := 0, reverse := false):
	d = D.new(echo)
	host.duel = d
	p = d.fighters[0]
	t = d.fighters[1]
	for f in d.fighters:
		f.meter = 3.0
		if reverse: f.face *= -1
		f.x = -0.595 * f.face
	ui.reset()
	for n in 7:
		if c.goal == goal: break
		ui.toggle()
	check(c.goal == goal, "goal select")

func tick(a := 0, b := 0):
	d.tick(a,b)
	ui.step()
	ticks += 1

func wait(frames: int, b := 0):
	for n in frames: tick(0,b)

func contact(a: int, b := 0):
	tick(a,b)
	for n in 75:
		for e in d.events:
			if e.i == 1 and e.kind in ["hit","guard"]: return
		tick(0,b)
	check(false,"expected contact")

func routes():
	for echo in [false,true]:
		for reverse in [false,true]:
			for goal in [1,2,3]:
				setup(echo,goal,reverse)
				var actions := [J,K]
				if goal == 2: actions = [J,J,J,K] if echo else [J,J,K]
				if goal == 3: actions.append((D.DOWN|L) if echo else ((D.LEFT if reverse else D.RIGHT)|L|I))
				var i := 0
				for action in actions:
					check(not c.done,"no partial credit")
					var hp: int = t.hp
					contact(action)
					i += 1
					check(c.hits == i and p.combo == i and c.total == 100-t.hp,"real combo total")
					check(c.last_damage == hp-t.hp,"actual HP delta")
				check(c.done and c.progress == actions.size(),"route passed")
				print(p.id," ",c.command(),"  hits=",p.combo," damage=",c.total)
				wait(100)
				check(c.done and c.total == 100-t.hp,"result persists through recovery")
				ui.reset()
				check(not c.done and c.history.is_empty() and c.last_damage == -1 and c.goal == goal,"reset clears attempt")
		setup(echo,1)
		tick(J)
		wait(1)
		tick(K)
		wait(45)
		check(p.combo==2 and not c.done and c.tip().contains("早"),"buffered before light connected")
		setup(echo,1)
		tick(J)
		wait(1)
		tick(K)
		wait(9)
		tick(K)
		wait(12)
		check(p.combo==2 and not c.done and c.tip().contains("早"),"mashing during heavy cannot fix early input")
		setup(echo,1)
		tick(J)
		wait(4)
		tick(K)
		wait(18)
		check(p.combo==2 and not c.done and c.tip().contains("早"),"same tick heavy is not a confirm")
		setup(echo,1)
		contact(J)
		wait(30)
		contact(K)
		check(c.tip().contains("晚") and not c.done and c.hits==1 and c.total==c.last_damage,"late restart")
		setup(echo,1)
		contact(J,I)
		check(c.chip and c.last_damage==0 and c.hits==0 and not c.done,"block has no combo")
		wait(24,I)
		check(not c.done and c.tip().contains("停手正确"),"blocked stop branch")
		setup(echo,1)
		contact(J,I)
		tick(K,I)
		check(not c.done and c.failed and c.tip().contains("攻击"),"blocked follow-up")
		setup(echo,2)
		p.x = -3.0
		t.x = 3.0
		tick(J)
		wait(22)
		check(c.tip().contains("太远") and not c.done and c.last_damage==-1,"whiff")
		setup(echo,3)
		contact(J)
		contact(K)
		tick(L)
		wait(20)
		check(c.failed and not c.done and p.combo==2,"J K L never counts as a three-hit combo")
		setup(echo,2)
		contact(J)
		contact(K)
		check(not c.done and c.failed,"different sequence")

func mechanics():
	setup(false,1)
	t.hp = 7
	ui.reset()
	contact(J)
	contact(K)
	check(d.winner==0 and c.last_damage==2 and c.total==7 and c.done,"KO records actual damage")
	setup(false,1)
	tick(0,K)
	wait(9)
	tick(J)
	wait(3)
	check(c.failed and not c.done and c.tip().contains("被击中") and c.last_damage==-1,"opponent hit interrupts")
	setup(true,1)
	contact(D.RIGHT|L)
	check(not c.done and c.progress==0 and c.hits==1,"plate not a light")
	setup(false,1)
	tick(J,I)
	tick(K,I)
	wait(20,I)
	check(not c.done and c.tip().contains("已输入"),"prebuffered block is not a stop")
	setup()
	tick(L)
	wait(194)
	check(not c.done and p.vow == 180,"vow charged")
	contact(K)
	check(c.done and c.last_damage==21,"charged break")
	setup()
	contact(L|I)
	check(not c.done,"EX palm without a vow")
	setup()
	tick(L)
	tick(K)
	wait(23)
	check(not c.done and c.tip().contains("早"),"buffer expired during vow")
	setup()
	tick(L)
	wait(16)
	contact(K,I)
	check(not c.done and c.chip and c.last_damage == 2,"blocked break")
	setup(true)
	contact(J)
	tick(L)
	wait(22)
	check(not c.done and p.stock==1 and p.combo==1,"bank not hit")
	contact(L)
	check(c.done and p.stock==0,"release after bank")
	setup(true)
	contact(L)
	wait(36)
	contact(L)
	check(c.done,"direct seal then release")
	for defend in [false,true]:
		setup(true,Coach.Goal.NINTH)
		tick(K|L)
		wait(189)
		check(p.stock==9 and c.hits==8 and c.total==18 and not c.done,"eight and hold")
		contact(L,I if defend else 0)
		check(c.done != defend and c.last_damage==(2 if defend else 20),"ninth hit / block")
		if defend:
			check(c.chip and c.total==0 and c.hits==0 and t.hp==80,"chip excluded")
		else:
			check(c.hits==1 and c.total==20 and t.hp==62,"new segment after eight plus delayed ninth")
		for compact in [0,1]:
			ui._compact_ticks = compact
			check(ui.rows().back()[2].ends_with("本段伤害 %d" % (0 if defend else 20)),"segment label")
	setup(true,Coach.Goal.NINTH)
	tick(K|L)
	wait(450)
	check(not c.done and p.stock==0 and c.tip().contains("过期"),"expired ninth")
	setup(true,Coach.Goal.NINTH)
	p.meter = 1.0
	tick(K|L)
	check(not c.done and c.tip().contains("三格气"),"observed meter cue")

func interface_checks():
	setup()
	check(ui.mouse_filter == Control.MOUSE_FILTER_IGNORE and ui.focus_mode==Control.FOCUS_NONE,"pass-through")
	for i in 12: tick(D.LEFT)
	check(c.history==[D.LEFT],"held is one edge")
	p.held = 0
	p.last = 0
	ui._on_visibility()
	tick(D.LEFT)
	check(c.history==[D.LEFT,D.LEFT],"same button usable after pause")
	for a in [J,K,L,I,J,L|I]: tick(a)
	check(c.history.size()==5 and c.inputs().ends_with("L+I"),"rolling history")
	host.controls.seats[0]=3
	tick()
	check(ui.rows()[1][2].begins_with("LS") and c.inputs(true).ends_with("Y+B"),"pad display")
	host.controls.seats[0]=-1
	for field in ["showing","settings_open","training","mode"]:
		var old = host.get(field)
		host.set(field,"pause" if field=="mode" else not old)
		var count: int = c._clock
		var previous: int = c.goal
		ui.step()
		ui.toggle()
		check(c._clock==count and c.goal==previous and ui.rows().is_empty(),"inactive "+field)
		host.set(field,old)
	for echo in [false,true]:
		setup(echo)
		for lesson in (6 if echo else 5):
			var rows: Array = ui.rows()
			check(rows.size()==7 and c.goal==lesson,"visible lesson")
			for row in rows:
				var rect: Rect2 = row[0]
				check(rect.end.y<=790 and (rect.end.x<=414 or rect.position.x>=1186) and rect.position.y>=690,"HUD bounds")
			ui._compact_ticks = 1
			var compact: Array = ui.rows()
			check(compact.size()==5,"compact mode")
			for row in compact:
				var r: Rect2 = row[0]
				check(r.position.y>=866 and r.end.y<=894 and r.end.x<=1450 and row[5]+row[6]+17<=r.size.x,"compact above bottom margin and below energy rails")
			ui._compact_ticks = 0
			ui.toggle()
		check(ui.rows().is_empty(),"off")
		ui.reset()
		check(ui.rows().is_empty(),"off across reset")
		ui.toggle()
		check(c.goal==0,"restore")
	setup(false,3)
	host.duel=D.new(true)
	ui.reset()
	check(c.role=="echo" and c.goal==0 and c.history.is_empty(),"swap restarts lessons")
	check(ui.near_panel(Vector2(420,721)) and ui.near_panel(Vector2(1200,725)),"foot collision")
	check(not ui.near_panel(Vector2(650,754)) and not ui.near_panel(Vector2(250,559)),"clear feet")

func repeat_super():
	for delay in [0,1,2]:
		for guard in [I,D.DOWN,0]:
			setup(true,Coach.Goal.NINTH)
			tick(K|L)
			wait(94)
			p.meter = 3.0
			for i in delay: tick(L,guard)
			tick(K|L,guard)
			check(c.tip().contains("作废") and not c.done and not p.stock,"old reserve removed from lesson")
			wait(103,guard)
			if guard:
				check(not c.done and not p.stock and not c.tip().contains("已留"),"no ninth lesson credit on guard or whiff")
			else:
				check(p.stock==9 and c.tip().contains("已留") and not c.done,"lesson sees replacement")
				contact(L)
				check(c.done and c.last_damage==20,"new reserve earns credit")
		setup(true,Coach.Goal.NINTH)
		tick(K|L)
		wait(94)
		p.meter = 1.0
		for i in delay: tick(L)
		contact(L|I)
		check(c.done and c.last_damage==25 and not p.stock and not p.meter,"EX ninth lesson credit")

func expect_plate(buttons: int, reason: String):
	var found := false
	# Allow the game to consume a buffered press during the returning hit's freeze.
	for n in 10:
		d.tick(buttons if n==0 else 0,0)
		for e in d.events:
			if e.kind=="cue" and e.i==0 and e.get("reason","")==reason:
				found = true
				e.text = "changed presentation"
		ui.step()
		ticks += 1
		if found or (not d.freeze and not p.buffer): break
	check(found and c.tip()==D.ACTION_HINT[reason] and not c.done,"stable event "+reason)

func plate_feedback():
	for reverse in [false,true]:
		var front := (D.LEFT if reverse else D.RIGHT)|L
		var back := (D.RIGHT if reverse else D.LEFT)|L
		setup(true,0,reverse)
		expect_plate(back,"plate_missing")
		wait(3)
		check(c.tip().contains("无盘可撤") and p.plate==0,"no false recall")
		setup(true,0,reverse)
		tick(front)
		wait(41)
		check(p.plate>0 and c.tip().contains("盘在外"),"plate out after 0.7 seconds")
		expect_plate(front,"plate_out")
		wait(1)
		tick(back)
		wait(19)
		check(p.plate<0 and c.tip().contains("回程中"),"plate on return after 0.33 seconds")
		expect_plate(back,"plate_returning")
		wait(1)
		expect_plate(front,"plate_returning")
		wait(60)
		check(p.plate==0 and c.tip().contains("已收回"),"return completed")
		tick(front)
		wait(18)
		check(p.plate>0 and c.tip().contains("盘在外"),"fresh throw after recall")

func counter_drill():
	for echo in [false,true]:
		setup(echo,Coach.Goal.COUNTER)
		tick(I,K)
		for n in 20:
			if p.stun: break
			tick(I)
		check(p.stun>0 and c.tip().contains("挡住了"),"guard heavy")
		for n in 24:
			if p.stun<=3: break
			tick(I)
		contact(J)
		check(c.done and c.last_damage==8,"guard then light punish")
		setup(echo,Coach.Goal.COUNTER)
		contact(J)
		check(not c.done,"ordinary hit cannot pass counter")
		setup(echo,Coach.Goal.COUNTER)
		tick(I,K)
		wait(50)
		check(not c.done,"no guard no credit")
		setup(echo,Coach.Goal.COUNTER)
		tick(I,K)
		for n in 55: tick(I)
		check(not c.done and c.tip().contains("已收招"),"missed punish")

func noninterference():
	var random := RandomNumberGenerator.new()
	random.seed = 1207
	for echo in [false,true]:
		setup(echo)
		var baseline = D.new(echo)
		for f in baseline.fighters:
			f.meter = 3.0
			f.x = -0.595 * f.face
		for n in 480:
			var a := random.randi_range(0,255) if n%6 == 0 else 0
			var b := random.randi_range(0,255) if n%9 == 0 else 0
			if n%60 == 0: ui.toggle()
			baseline.tick(a,b)
			tick(a,b)
			var same: bool = d.events==baseline.events and d.freeze==baseline.freeze and d.remaining==baseline.remaining and d.winner==baseline.winner and d.barrage==baseline.barrage
			for i in 2:
				for key in ["hp","combo","x","y","meter","move","state","stun","locked","vow","timer","stock","command","buffer","last","held","frame"]:
					same = same and d.fighters[i].get(key)==baseline.fighters[i].get(key)
			check(same,"observed vs untouched")

func _init():
	ui.setup(host)
	routes()
	mechanics()
	plate_feedback()
	repeat_super()
	counter_drill()
	interface_checks()
	noninterference()
	ui.free()
	print("TRAINING checks=",checks," failures=",failures," ticks=",ticks)
	quit(int(failures>0))
