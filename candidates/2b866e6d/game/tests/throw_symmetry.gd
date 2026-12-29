extends SceneTree
# godot --headless --path game --script tests/throw_symmetry.gd
# Input relative to A on the left. 1P/2P slot and facing vary independently.
const Duel = preload("res://combat/duel.gd")
const FRONT = Duel.RIGHT
const BACK = Duel.LEFT
const GRAB = FRONT | Duel.HEAVY
const OTHER_GRAB = BACK | Duel.HEAVY
var cases := 0
var failures := 0

func check(ok: bool, label: String):
	cases += 1
	if not ok:
		failures += 1
		printerr("FAIL ",label)

func reflected(keys: int) -> int:
	return (keys & ~(FRONT | BACK)) | ((keys & FRONT) >> 1) | ((keys & BACK) << 1)

func pair(echo: bool, slot: int, face: int, gap: float):
	var d = Duel.new(echo != bool(slot))
	var a = d.fighters[slot]
	var b = d.fighters[1-slot]
	# Set only initial position/orientation. A zero anchor avoids cancellation at 1.10.
	a.x = 0.0
	b.x = face * gap
	a.face = face
	b.face = -face
	return d

func feed(d, slot: int, face: int, frames: int, x := 0, y := 0):
	if face < 0:
		x = reflected(x)
		y = reflected(y)
	for i in frames:
		if slot == 0: d.tick(x,y)
		else: d.tick(y,x)

func boundaries(echo: bool, slot: int, face: int, label: String):
	var normal := "upper" if echo else "heavy"
	var other := "heavy" if echo else "upper"
	for gap in [0.86,1.066,1.0999,1.1,1.1001,1.12,1.148,1.23]:
		var close: bool = gap <= 1.10
		for y in [0,BACK,FRONT,Duel.HEAVY,OTHER_GRAB,Duel.UP]:
			var d = pair(echo,slot,face,gap)
			var a = d.fighters[slot]
			var b = d.fighters[1-slot]
			feed(d,slot,face,1,GRAB,y)
			var tag := "%s gap=%.4f B=%d" % [label,gap,y]
			check(a.move == ("throw" if close else normal),tag+" A selection")
			if y == OTHER_GRAB:
				check(b.move == ("throw" if close else other),tag+" B selection")
				feed(d,slot,face,5)
				if close:
					check(a.hp==100 and b.hp==100 and a.state=="block" and b.state=="block" and d.events.any(func(e): return e.kind=="guard" and e.text=="拆投"),tag+" tech")
			if close and y in [0,BACK,FRONT,Duel.UP]:
				feed(d,slot,face,7)
				# Choice is locked, but actual contact still checks the moved target.
				var miss: bool = y==Duel.UP or (y==FRONT and gap+0.059>1.12)
				check(a.hp==100 and b.hp==(100 if miss else 86),tag+" moved target")
	for y in [BACK,FRONT]:
		var gap := 1.148 if y==BACK else 1.066
		var d = pair(echo,slot,face,gap)
		feed(d,slot,face,1,0,y)
		feed(d,slot,face,1,GRAB,0)
		check(d.fighters[slot].move==("throw" if y==BACK else normal),label+" completed movement")
	for key in [Duel.LIGHT,Duel.DOWN|Duel.HEAVY]:
		var d = pair(echo,slot,face,1.0)
		feed(d,slot,face,14,key,key)
		var hp := 95 if key==Duel.LIGHT else 92
		check(d.fighters[0].hp==hp and d.fighters[1].hp==hp and d.fighters[0].combo==1 and d.fighters[1].combo==1,label+" simultaneous strikes")
	var strike = pair(echo,slot,face,1.0)
	feed(strike,slot,face,8,GRAB,Duel.LIGHT)
	check(strike.fighters[slot].hp==95 and strike.fighters[1-slot].hp==100,label+" strike vs throw")

func live(slot: int):
	# No field assignments. Reproduce both roles from the actual round start.
	var face := 1 if slot==0 else -1
	for ex in [false,true]:
		var d = Duel.new(slot==1)
		var a = d.fighters[slot]
		var b = d.fighters[1-slot]
		feed(d,slot,face,37,FRONT)
		feed(d,slot,face,1,BACK|Duel.SKILL)
		feed(d,slot,face,190)
		check(is_equal_approx(absf(a.x-b.x),1.066) and a.vow==180,"live charged")
		feed(d,slot,face,1,(BACK|Duel.SKILL|Duel.GUARD) if ex else BACK,OTHER_GRAB)
		check(a.move=="evade" and b.move=="throw","live evade vs throw slot=%d ex=%s"%[slot,ex])
		feed(d,slot,face,60)
		check(a.hp==100 and b.hp==(74 if ex else 79) and a.vow<0 and is_equal_approx(a.meter,0.0 if ex else 1.35),"live punish slot=%d ex=%s"%[slot,ex])
	var d = Duel.new(slot==1)
	feed(d,slot,face,35,FRONT)
	feed(d,slot,face,4,0,Duel.HEAVY)
	feed(d,slot,face,1,GRAB,0)
	check(d.fighters[slot].move=="heavy","late front heavy slot=%d"%slot)
	feed(d,slot,face,20)
	check(d.fighters[slot].hp==90 and d.fighters[1-slot].hp==100,"upper wins slot=%d"%slot)

func _init():
	for slot in 2:
		for face in [-1,1]:
			for echo in [false,true]:
				boundaries(echo,slot,face,"slot=%d face=%d echo=%s"%[slot,face,echo])
		live(slot)
	print("THROW_SYMMETRY cases=%d failures=%d"%[cases,failures])
	quit(int(failures>0))
