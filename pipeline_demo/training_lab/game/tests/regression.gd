extends SceneTree
const D = preload("res://combat/duel.gd")
const Brain = preload("res://combat/brain.gd")
var failures := 0
var cases := 0

func check(ok: bool, label: String):
	cases += 1
	if not ok:
		printerr("FAIL ",label)
		failures += 1

func duel(distance := 1.0, swap := false):
	var d = D.new(swap)
	d.fighters[0].x = 0
	d.fighters[1].x = distance
	return d

func advance(d, frames: int, a := 0, b := 0):
	for i in frames: d.tick(a,b)

func _init():
	var d = duel()
	advance(d,60,D.LIGHT)
	check(d.fighters[1].hp == 95,"no autofire")
	d = duel()
	advance(d,30,D.LIGHT,D.GUARD)
	check(d.fighters[1].hp == 100,"guard")
	d = duel()
	advance(d,30,D.HEAVY|D.DOWN,D.GUARD)
	check(d.fighters[1].hp == 92,"low beats high guard")
	d = duel()
	advance(d,30,D.HEAVY|D.DOWN,D.GUARD|D.DOWN)
	check(d.fighters[1].hp == 100,"low guard")
	d = duel()
	advance(d,32,D.HEAVY|D.RIGHT,D.GUARD)
	check(d.fighters[1].hp == 86,"throw")
	d = duel()
	advance(d,30,D.HEAVY|D.RIGHT,D.HEAVY|D.LEFT)
	check(d.fighters[1].hp == 100 and d.fighters[0].hp == 100,"tech")
	d = duel()
	advance(d,30,D.LIGHT,D.LIGHT)
	check(d.fighters[0].hp == 95 and d.fighters[1].hp == 95,"trade")
	# Always start facing right. These routes use the same taps as the player.
	for swap in [false,true]:
		d = duel(1.18,swap)
		advance(d,7,D.LIGHT)
		advance(d,17,D.HEAVY)
		advance(d,27,D.DOWN|D.SKILL if swap else D.RIGHT|D.GUARD|D.SKILL)
		check(d.fighters[0].combo == 3 and d.fighters[1].hp <= 76,"light-heavy-special %s"%swap)
		d = duel(1.18,swap)
		advance(d,7,D.LIGHT)
		advance(d,5)
		advance(d,8,D.LIGHT)
		advance(d,5)
		if swap:
			advance(d,10,D.LIGHT)
			advance(d,3)
		advance(d,25,D.HEAVY)
		check(d.fighters[0].combo == (4 if swap else 3),"light chain into heavy %s"%swap)
		check(d.fighters[1].y>0 if swap else d.fighters[1].x>1.36,"upper launch or push %s"%swap)
	d = duel(3.4)
	advance(d,15,D.HEAVY)
	advance(d,5,D.SKILL)
	check(d.fighters[0].move == "heavy" and d.fighters[1].hp == 100,"whiff recovery")
	# Four single-slot pledges and four distinct triggers.
	for kind in 4:
		d = duel(1.2)
		var cmd = [0,D.RIGHT,D.LEFT,D.DOWN][kind]
		advance(d,1,cmd|D.SKILL)
		advance(d,210)
		check(d.fighters[0].vow == 180 and d.fighters[0].oath==kind,"vow %d capped"%kind)
		var trigger = [D.HEAVY,D.RIGHT,D.LEFT,D.GUARD][kind]
		advance(d,1,trigger,D.LIGHT if kind>=2 else 0)
		check(d.fighters[0].move == D.BREAKS[kind] and d.fighters[0].vow<0,"break %d"%kind)
		advance(d,38)
		check(d.fighters[1].hp<=82 and d.fighters[0].hp==100,"empowered response %d"%kind)
	d = duel()
	advance(d,15,D.SKILL)
	advance(d,1)
	advance(d,15,D.LEFT|D.SKILL)
	check(d.fighters[0].oath==2 and d.fighters[0].vow<12,"one oath only")
	d = duel()
	advance(d,18,D.DOWN|D.SKILL)
	advance(d,14,D.GUARD)
	advance(d,23,0,D.HEAVY)
	check(d.fighters[0].hp<90,"bait parry and punish")
	for delay in [25,230,301]:
		d = duel(2.6)
		d.fighters[0].meter = 3
		advance(d,1,D.HEAVY|D.SKILL)
		advance(d,delay)
		if delay>300:
			check(d.fighters[0].meter==2 and d.fighters[0].timer==0,"refund")
		else:
			advance(d,70,D.HEAVY|D.SKILL)
			check(d.fighters[1].hp==(73 if delay==25 else 63),"timed oath super %d"%delay)
	d = duel(1.2,true)
	advance(d,7,D.LIGHT)
	advance(d,30,D.SKILL)
	check(d.fighters[0].stock == 1,"light bank")
	advance(d,1)
	advance(d,40,D.SKILL,D.GUARD)
	check(d.fighters[0].stock == 0 and d.fighters[1].hp == 93,"block release")
	d = duel(1.2,true)
	advance(d,15,D.HEAVY)
	advance(d,28,D.SKILL)
	check(d.fighters[0].stock == 2,"upper bank")
	advance(d,1)
	advance(d,30,D.SKILL)
	check(d.fighters[0].stock==0 and d.fighters[1].hp==73,"upper release")
	d = duel()
	advance(d,1,D.SKILL)
	advance(d,200)
	d.tick(D.RIGHT|D.SKILL,0)
	check(d.fighters[0].vow < 0 and not d.fighters[0].info().contains("3.0"),"switch clears charge immediately")
	advance(d,5)
	check(d.fighters[0].oath==1 and d.fighters[0].vow==0,"new vow starts at zero")
	for gap in [5,6,7]:
		d = duel(1.15)
		advance(d,6,D.LIGHT)
		advance(d,4,0,D.GUARD)
		advance(d,gap-1,0,D.GUARD)
		advance(d,12,D.HEAVY,D.GUARD)
		var victim = d.fighters[1]
		if gap<=6:
			check(victim.hp==84 and d.fighters[0].combo==2,"last locked tick %d"%gap)
		else:
			check(victim.hp==95 and victim.state=="block" and d.fighters[0].combo==1,"first free tick can guard")
	d = duel(1.0,true)
	d.tick(D.LEFT|D.SKILL,0)
	check(not d.events.is_empty() and d.events[0].text.contains("无盘"),"no plate cue")
	advance(d,40)
	check(d.fighters[1].hp==100 and not d.fighters[0].plate,"no return without plate")
	for swap in [false,true]:
		d = duel(1.19,swap)
		advance(d,7,D.LIGHT)
		advance(d,17,D.HEAVY)
		advance(d,28,D.SKILL)
		check(d.fighters[0].stock==2 if swap else d.fighters[0].vow>=0,"confirm into bank or vow %s"%swap)
		d = duel(1.19,swap)
		advance(d,7,D.LIGHT,D.GUARD)
		advance(d,8,D.HEAVY,D.GUARD)
		check(d.fighters[0].move=="light" and d.fighters[1].hp==100,"no cancel on block %s"%swap)
	d = duel(1.85,true)
	advance(d,12,D.LEFT,D.HEAVY)
	advance(d,7,D.RIGHT)
	advance(d,13,D.HEAVY)
	check(d.fighters[0].hp==100 and d.fighters[1].hp==87,"half-step whiff into punish")
	d = duel(1.19)
	advance(d,1,D.SKILL)
	advance(d,180)
	advance(d,40,D.HEAVY,D.GUARD)
	check(d.fighters[1].hp==98 and d.fighters[0].vow<0,"guard empowered palm")
	d = duel(2.8,true)
	advance(d,50,D.RIGHT|D.SKILL)
	check(d.fighters[1].hp==93 and d.fighters[0].plate>0,"plate outbound")
	advance(d,1)
	advance(d,52,D.LEFT|D.SKILL)
	check(d.fighters[1].hp==85 and not d.fighters[0].plate,"plate return")
	d = duel(1.3,true)
	advance(d,24,D.DOWN|D.SKILL,D.UP)
	check(d.fighters[1].hp==89,"anti-air steam")
	for response in [0,D.GUARD,-1]:
		d = duel(1.4,true)
		d.fighters[0].meter = 3
		advance(d,75,D.HEAVY|D.SKILL)
		check(d.fighters[0].stock == 9 and d.fighters[1].hp == 82 and d.fighters[0].meter == 0,"8 and bank 9")
		advance(d,1)
		if response == -1: advance(d,310)
		else: advance(d,45,D.SKILL,response)
		check(d.fighters[1].hp == (62 if response==0 else (80 if response==D.GUARD else 82)) and not d.fighters[0].stock,"ninth %d"%response)
	for swap in [false,true]:
		d = duel(1.0,swap)
		advance(d,1,D.SKILL)
		advance(d,31,D.GUARD|D.SKILL)
		check(d.fighters[1].hp <= 88 and d.fighters[0].meter == 0,"enhanced chord %s"%swap)
	d = duel()
	advance(d,1,D.UP|D.RIGHT)
	advance(d,50,D.RIGHT)
	check(d.fighters[0].x > d.fighters[1].x and d.fighters[0].face == -1 and d.fighters[0].y == 0,"cross up")
	d = duel()
	d.remaining = 1
	d.tick(0,0)
	check(d.winner == 2,"timeout draw")
	for key in [D.RIGHT,D.LEFT,D.GUARD]:
		var direction = D.DOWN if key==D.GUARD else key
		for delay in 5:
			d = duel(1.18)
			advance(d,1,direction|D.SKILL)
			advance(d,19)
			advance(d,6,D.LIGHT)
			advance(d,delay)
			d.tick(key,0)
			advance(d,4-delay)
			var expected = "rush" if key==D.RIGHT else ("evade" if key==D.LEFT else "parry")
			check(d.fighters[0].move==expected and d.fighters[0].vow<0,"stop input %s/%d"%[expected,delay])
		d = duel()
		advance(d,45,direction|D.SKILL)
		check(d.fighters[0].vow>0 and d.fighters[0].move=="","held vow chord does not break")
	for delay in [318,319,320]:
		d = duel(1.4,true)
		d.fighters[0].meter = 3
		advance(d,54,D.HEAVY|D.SKILL)
		advance(d,delay)
		var f = d.fighters[0]
		check(f.timer==320-delay and (not f.timer or not f.info().contains("0.0")),"timer display %d"%delay)
		d.tick(D.SKILL,0)
		check(f.move==("ninth" if delay<320 else "seal") and f.meter==0,"expiry decision %d"%delay)
	d = duel(1.4,true)
	d.fighters[0].meter = 3
	advance(d,75,D.HEAVY|D.SKILL)
	advance(d,1)
	advance(d,45,D.SKILL,D.UP)
	check(d.fighters[1].hp==82 and d.fighters[0].stock==0,"jump over ninth")
	for meter in 3:
		d = duel(1.4,true)
		d.fighters[0].meter = meter
		d.tick(D.HEAVY|D.SKILL,0)
		check(d.fighters[0].move=="" and d.fighters[0].meter==meter and not d.events.is_empty(),"no super meter %d"%meter)
	for key in [D.SKILL,D.HEAVY]:
		for delay in 4:
			d = duel(1.4,true)
			d.fighters[0].meter = 3
			advance(d,1+delay,key)
			d.tick(D.HEAVY|D.SKILL,0)
			check((d.fighters[0].move=="super")== (delay<2) and d.fighters[0].meter==(0 if delay<2 else 3),"super chord %d/%d"%[key,delay])
	var tally := [0,0,0]
	var seconds := 0.0
	var longest := 0
	for i in 90:
		d = D.new(i % 2 == 1)
		var a = Brain.new(i%3,4381+i)
		var b = Brain.new(int(i/3.0)%3,8459+i)
		var ticks := 0
		while d.winner < 0 and ticks < 6500:
			d.tick(a.choose(d,0),b.choose(d,1))
			ticks += 1
			for f in d.fighters:
				if absf(f.x) > 5.501 or f.y < 0 or f.meter < 0 or f.meter > 3.0 or f.hp < 0:
					check(false,"invalid state")
					quit(1)
					return
		check(d.winner >= 0,"deadlock seed %d"%i)
		tally[d.winner] += 1
		seconds += ticks/60.0
		longest = maxi(longest,ticks)
	print("RESULT cases=",cases," failures=",failures," cpu wins=",tally," mean seconds=",seconds/90," longest=",longest/60.0)
	quit(int(failures>0))
