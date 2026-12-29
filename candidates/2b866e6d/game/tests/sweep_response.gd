extends SceneTree
# godot --headless --path game --script tests/sweep_response.gd
const D = preload("res://combat/duel.gd")
const B = preload("res://combat/brain.gd")
const LOW = D.DOWN | D.HEAVY
var cases := 0
var failures := 0

func check(ok: bool, label: String):
	cases += 1
	if not ok:
		failures += 1
		printerr("FAIL ",label)

# Ignore the chosen inputs in this observer test. Only the attacker moves.
func observe_chain():
	for level in 3:
		var d = D.new()
		var cpu = B.new(level,8459)
		var t = d.fighters[0]
		var starts := 0
		for i in 41:
			if t.move=="sweep" and t.frame==0: starts+=1
			cpu.choose(d,1)
			if level<2:
				check(cpu.sweep_memory==0 and not cpu.jump_reply,"other levels unchanged")
			elif starts==1:
				check(not cpu.repeated_sweep,"one move cannot be a pattern")
			elif starts==2 and t.frame<5:
				check(cpu.repeated_sweep and not cpu.jump_reply and not cpu.reply_cooldown,"wait for startup")
			d.tick(LOW if i%6==0 else D.DOWN,0)
		check(starts==2,"adjacent sweep startups")
	var probe = B.new(2,5)
	var d = D.new()
	var t = d.fighters[0]
	for i in 32: d.tick(LOW if i==0 else 0,0)
	d.tick(LOW,0)
	probe._observe(t)
	check(probe.sweep_memory>0 and not probe.repeated_sweep,"first visible low")
	for i in 92:
		d.tick(0,0)
		probe._observe(t)
	d.tick(LOW,0)
	probe._observe(t)
	check(not probe.repeated_sweep,"long pause forgets pattern")
	for i in 32:
		d.tick(0,0)
		probe._observe(t)
	d.tick(D.LIGHT,0)
	probe._observe(t)
	check(probe.sweep_memory==0,"different attack breaks pattern")

func multi_hit():
	var d = D.new(true)
	d.fighters[0].meter = 3.0
	var cpu = B.new(2,36)
	var count := 0
	var active := 0
	for i in 34: d.tick(D.RIGHT,0)
	for i in 76:
		var frozen: bool = d.freeze>0 or d.barrage>0
		var before: int = cpu.reply_cooldown
		cpu.choose(d,1)
		if frozen: check(cpu.reply_cooldown==before,"stop and barrage preserve cooldown")
		if not frozen and d.fighters[0].move=="super" and d.fighters[0].frame==0:
			active+=1
			cpu.reply_cooldown = 80
		d.tick(D.SKILL|D.HEAVY if i==0 else 0,0)
		for e in d.events:
			if e.kind=="hit": count+=1
	check(count==8 and active==1 and d.fighters[0].stock==9,"one startup eight impacts")
	check(cpu.sweep_memory==0 and not cpu.repeated_sweep,"no phantom repeat")

func pressure():
	for echo in [false,true]:
		var wins := 0
		var jumps := 0
		var hits := 0
		var other_hits := 0
		var blocked := 0
		for gap in [6,12,18,30,36,48]:
			var cell := 0
			for seed_no in 5:
				var d = D.new(echo)
				var cpu = B.new(2,8459+seed_no)
				var ticks := 0
				var lockout_ok := true
				while d.winner<0 and ticks<6500:
					var old_cd: int = cpu.reply_cooldown
					var y: int = cpu.choose(d,1)
					if old_cd>1 and cpu.reply_cooldown>old_cd: lockout_ok = false
					d.tick(LOW if ticks%gap==0 else D.DOWN,y)
					for event in d.events:
						if event.i==1 and event.kind=="jump": jumps+=1
						if event.i==1 and event.kind=="hit": hits+=1
						if event.i==1 and event.kind=="guard": blocked+=1
						if event.i==0 and event.kind=="hit" and d.fighters[1].move!="air": other_hits+=1
					ticks+=1
				check(d.winner>=0 and d.remaining>0,"round ends without timeout")
				check(lockout_ok,"reply cooldown preserved")
				if d.winner==1: cell+=1
			wins+=cell
			print("Sweep attacker=", "echo" if echo else "oath"," gap=",gap," CPU wins=",cell,"/5")
		check(wins>0 and wins<30,"both players can win in sample")
		check(jumps>0 and hits>0 and blocked>0 and other_hits>0,"jump, mistakes, guard and grounded responses")

func _init():
	observe_chain()
	multi_hit()
	pressure()
	print("SWEEP_RESPONSE cases=%d failures=%d"%[cases,failures])
	quit(int(failures>0))
