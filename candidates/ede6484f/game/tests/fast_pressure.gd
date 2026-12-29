extends SceneTree
const D=preload("res://combat/duel.gd")
const B=preload("res://combat/brain.gd")
var cases=0
var bad=0
func check(ok,what):
	cases+=1
	if not ok:
		print("FAIL ",what)
		bad+=1

# A feeds real game commands; B's inputs are ignored for the observer test.
func observer():
	for lv in 3:
		var d=D.new()
		for i in 35:d.tick(D.RIGHT,0)
		var cpu=B.new(lv,42)
		var t=d.fighters[0]
		var starts=0
		var age=-1
		var observed=false
		for i in 86:
			var freeze=d.freeze>0
			var memory=cpu.fast_memory
			var pre_age=cpu.fast_age
			var pre_cd=cpu.turn_cooldown
			if not freeze:
				if t.move=="light" and t.frame==0:
					starts+=1
					if starts==2:age=0
				elif age>=0:age+=1
			cpu.choose(d,1)
			if lv<2:
				check(cpu.fast_memory==0 and cpu.fast_age<0 and not cpu.turn_cooldown,"unchanged")
			elif freeze:
				check(memory==cpu.fast_memory and pre_age==cpu.fast_age and pre_cd==cpu.turn_cooldown,"paused")
			elif starts<2:
				check(cpu.fast_age==-1 and not cpu.turn_cooldown,"one hit not enough")
			elif age<cpu.READ_DELAY:
				check(cpu.fast_age==age and not cpu.turn_cooldown,"reaction delay")
			if cpu.turn_cooldown>pre_cd:
				check(lv==2 and age>=cpu.READ_DELAY and pre_cd<=1,"no instant retry")
				observed=true
			d.tick(16 if i==0 or i==12 else 0,0)
		check(starts==2 and (observed==(lv==2)),"two starts and delayed opportunity")
		check(cpu.fast_memory==0 and cpu.fast_age==-1,"expired")
	for kind in [32,40,66]:
		var d=D.new()
		var cpu=B.new(2,14)
		for i in 49:
			cpu.choose(d,1)
			d.tick(16 if i==0 or i==18 else (kind if i==36 else 0),0)
		check(cpu.fast_memory==0 and cpu.fast_age<0,"changed action cancels pattern")
	var far=D.new()
	var far_ai=B.new(2,8)
	for i in 85:
		far_ai.choose(far,1)
		far.tick(16 if i%18==0 else 0,0)
		check(far_ai.turn_cooldown==0,"outside range")
func traces():
	var attempts=0
	var passes=0
	var chosen=[0,0,0]
	var mistakes=0
	var followed=0
	for echo in [false,true]:
		for slot in 2:
			for seed_id in range(9531,9541):
				var d=D.new(echo!=bool(slot))
				var ai=B.new(2,seed_id)
				var a=d.fighters[slot]
				var b=d.fighters[1-slot]
				var active=0
				var last=-100
				for i in 950:
					if d.winner!=-1:break
					var frozen=d.freeze>0 or d.barrage>0
					if not frozen:active+=1
					var pre=ai.turn_cooldown
					var status=b.state
					var roll=ai.rng.state
					var y=ai.choose(d,1-slot)
					var x=(2 if a.x<b.x else 1)|(16 if i%12==0 else 0)
					var tried=ai.turn_cooldown>pre
					if tried:
						check(not frozen and active-last>=ai.TURN_COOLDOWN and ai.fast_age>=ai.READ_DELAY,"cooldown")
						check(b.move=="" and not b.stun and b.y==0 and absf(a.x-b.x)<=2.031,"legal")
						last=active
						attempts+=1
						var random=RandomNumberGenerator.new()
						random.state=roll
						# First draw at a contest opportunity is its accept/decline roll.
						if random.randf()>=0.8:passes+=1
						else:
							check(y in [16,40,1,2],"ordinary reply")
							chosen[0 if y==16 else (1 if y==40 else 2)]+=1
							if status=="block" and y==16:followed+=1
					if slot:d.tick(y,x)
					else:d.tick(x,y)
					if tried and y in [16,40] and b.move not in ["light","sweep"]:mistakes+=1
	print("attempts ",attempts," declined ",passes," accepted jab/sweep/back ",chosen," from block jab ",followed," interrupted or alternate ",mistakes)
	check(attempts>0 and passes>0 and followed>0 and chosen.min()>0,"observed choices")
func _init():
	observer()
	traces()
	print("FAST_PRESSURE cases=",cases," failures=",bad)
	quit(int(bad>0))
