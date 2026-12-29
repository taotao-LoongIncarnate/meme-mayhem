extends "edges.gd"
# Observe one frame either side of contact through real lesson toggles.
func choose(goal:int):
	for i in 8:
		if h.feedback.coach.goal==goal: return
		tap(KEY_F5)
	assert(h.feedback.coach.goal==goal)

func reserve(what:String):
	if h.dummy==1:
		for i in 3: tap(KEY_T)
	assert(h.dummy==0)
	choose(6)
	tap(KEY_R)
	var p=h.duel.fighters[0]
	match what:
		"ninth":
			key(KEY_K,true)
			key(KEY_L,true)
			frames()
			key(KEY_K,false)
			key(KEY_L,false)
			frames(100)
			assert(p.stock==9 and p.timer>0 and h.duel.fighters[1].hp==82)
		"upper","light":
			tap(KEY_K if what=="upper" else KEY_J)
			for i in 25:
				frames()
				if p.connected: break
			assert(p.connected and p.move==what)
			tap(KEY_L)
			frames(84)
			assert(p.stock==(2 if what=="upper" else 1))
		"oath":
			tap(KEY_L)
			frames(202)
			assert(p.vow==180 and p.oath==0)
	assert(p.move=="" and h.feedback.coach.goal==6)

func variant(what:String,blocked:bool,phase:String):
	reserve(what)
	var p=h.duel.fighters[0]
	var t=h.duel.fighters[1]
	var coach=h.feedback.coach
	var goal=5 if what=="ninth" else 0
	var move:String={"oath":"break","ninth":"ninth","light":"release","upper":"release"}[what]
	var amount:int={"oath":21,"ninth":20,"light":13,"upper":17}[what]
	var pre:int=t.hp
	if blocked: tap(KEY_T)
	if phase=="ready": choose(goal)
	var hint:String=h.feedback.lesson_tip()
	if phase=="ready":
		expect(hint.contains("已留") or hint.contains("蓄力已满"),"ready hint "+what+" / "+hint)
	tap(KEY_K if what=="oath" else KEY_L)
	frames(D.MOVES[move][0])
	assert(p.move==move and not p.touched and t.hp==pre)
	if phase=="last":
		choose(goal)
		hint=h.feedback.lesson_tip()
		expect(hint.contains("等命中或格挡"),"committed cue "+what+" / "+hint)
		tap(KEY_F1)
		frames(12)
		tap(KEY_ESCAPE)
		frames(1)
		tap(KEY_ESCAPE)
		assert(h.mode=="fight" and t.hp==pre)
	frames()
	var kind:=""
	for e in h.duel.events:
		if e.i==1 and e.kind in ["guard","hit"]: kind=e.kind
	if phase=="post": choose(goal)
	var delta:int=pre-t.hp
	print("EVIDENCE ",what," ",phase," frame=",p.frame," event=",kind," hp=",pre,"->",t.hp," damage=",coach.last_damage," chip=",coach.chip," done=",coach.done," tip=",h.feedback.lesson_tip())
	expect(kind==("guard" if blocked else "hit") and delta==(2 if blocked else amount) and coach.last_damage==delta and coach.chip==blocked and coach.done==((not blocked) and phase!="post") and (not blocked or phase=="post" or h.feedback.lesson_tip().contains("被挡")),"contact type, damage, completion "+what+" "+phase)
	if phase=="post":
		frames(4)
		expect(not coach.done,"no inherited score in hitstop")

func run():
	if not gate(): return
	for what in ["ninth","light","upper","oath"]:
		fresh()
		if what!="oath": tap(KEY_TAB)
		practice()
		for phase in ["ready","last","post"]:
			for block in [false,true]: variant(what,block,phase)
		if what=="ninth":
			reserve(what)
			frames(h.duel.fighters[0].timer)
			choose(5)
			tap(KEY_L)
			frames(30)
			print("EXPIRED stock=",h.duel.fighters[0].stock," done=",h.feedback.coach.done," tip=",h.feedback.lesson_tip())
			expect(not h.feedback.coach.done and h.duel.fighters[1].hp>62,"expired ninth cannot count")
	h.free()
	print("LESSONS failures=",faults)
	quit(10 if faults else 0)
