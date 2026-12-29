extends SceneTree
## Regression for the second-super lifetime, including both seats. The wall
## replay builds the first reserve and the second meter entirely through inputs.
const D = preload("res://combat/duel.gd")
const U = D.HEAVY | D.SKILL
var d
var a
var b
var side := 0
var cases := 0
var failures := 0
var steps := 0
var lifetime_ok := true

func check(ok: bool, label: String):
	cases += 1
	if not ok:
		failures += 1
		printerr("FAIL slot ",side," ",label," state ",a.move," hp ",b.hp," stock ",a.stock," ticks ",a.timer)

func reset():
	d = D.new(side==0)
	a = d.fighters[side]
	b = d.fighters[1-side]
	lifetime_ok = true

func step(x := 0, y := 0):
	if side: d.tick(y,x)
	else: d.tick(x,y)
	steps += 1
	if (a.stock==9)!=(a.timer>0):
		lifetime_ok = false

func wait(n: int, guard := 0):
	for i in n: step(0,guard)

func wall():
	reset()
	var toward := D.RIGHT if side==0 else D.LEFT
	for i in 90: step(toward,toward)
	for i in 13:
		step(D.DOWN|D.HEAVY,D.DOWN|D.GUARD)
		wait(40,D.DOWN|D.GUARD)
	for i in 20: step(toward,toward)
	step(U)
	wait(78)
	check(a.stock==9 and a.timer==295 and b.hp==82,"earned first ninth")
	for i in 124: step(D.LIGHT if i%6==0 else 0)
	wait(30)
	check(a.meter==3 and b.hp==35 and a.timer==181 and lifetime_ok,"legal meter rebuild")

func replace(first: int, delay: int, guard: int):
	wall()
	for i in delay: step(first,guard)
	step(U,guard)
	check(a.move=="super" and not a.stock and not a.timer and not a.buffer and a.meter==0 and d.freeze==10,"commit clears old reserve")
	check(not a.info().contains("8/9"),"commit clears HUD")
	wait(10,guard)
	check(not a.stock and not a.timer and a.frame==0,"startup freeze")
	if guard:
		wait(340,guard)
		var hp := 33 if guard==D.GUARD else 35
		check(b.hp==hp and not a.stock and not a.timer and lifetime_ok,"block or duck cannot revive")
		step(D.SKILL)
		check(a.move=="seal" and not a.buffer,"normal seal after invalidated ninth")
		wait(30)
		check(b.hp==hp-7 and a.stock==1,"seven damage and ordinary reserve")
	else:
		for i in 80:
			if a.stock: break
			step()
		check(a.combo==8 and b.hp==17 and a.stock==9 and a.timer==300 and lifetime_ok,"eighth hit awards new ninth")
		check(a.info().contains("5.0") and d.freeze==10,"fresh HUD during freeze")
		wait(20)
		check(not d.freeze and a.move=="" and a.timer==300,"recovery does not age new stock")
		wait(299)
		check(a.timer==1 and a.info().contains("0.1"),"new stock last tick")
		step(D.SKILL)
		check(a.move=="ninth" and not a.stock and not a.timer and lifetime_ok,"fresh ninth can be spent")
		wait(23)
		check(b.hp==0 and d.winner==side,"new ninth can KO")

func boundaries():
	wall()
	step(D.SKILL|D.HEAVY)
	wait(425)
	check(b.hp==17 and not a.stock and not a.timer and lifetime_ok,"new reserve also expires")
	step(D.SKILL)
	check(a.move=="seal","late input after new reserve")
	for locked in [false,true]:
		wall()
		wait(180)
		# Isolate the command boundary during hitstop and one locked step.
		d.freeze=3
		if locked: a.stun=1
		step(D.SKILL)
		wait(2)
		check(a.timer==1 and a.stock==9 and a.buffer==7,"hitstop stores edge and pauses expiry")
		step()
		check(not a.stock and not a.timer and not a.buffer and lifetime_ok,"resolve exactly once")
		if locked:
			check(a.move=="" and not a.command and d.events.any(func(e): return e.text=="第九击过期"),"locked final step discards buffered skill")
			wait(8)
			check(a.move=="" and b.hp==35,"no delayed seal")
		else:
			check(a.move=="ninth","buffered release wins on last step")
			wait(22)
			check(b.hp==15,"twenty actual damage")
	wall()
	wait(180)
	step(U,D.GUARD)
	check(a.move=="super" and not a.stock and not a.timer and lifetime_ok,"super on last step")
	wait(74,D.GUARD)
	step(D.SKILL)
	check(a.move=="seal","no old ninth after recovery")
	wall()
	wait(181)
	step(D.SKILL)
	check(a.move=="seal" and lifetime_ok,"one step past expiry")
	for delay in 3:
		wall()
		for i in delay: step(D.SKILL)
		step(D.SKILL|D.GUARD)
		check(a.move=="ninth" and a.enhanced and a.meter==2 and not a.stock and not a.timer and lifetime_ok,"EX consumes once")
		wait(65)
		check(b.hp==10 and a.meter==2,"EX ninth deals 25")
		step(D.SKILL)
		check(a.move=="seal","no duplication after EX")
	for kind in [1,2]:
		reset()
		a.stock=kind
		a.meter=3
		step(U)
		wait(70)
		check(a.stock==kind and not a.timer and lifetime_ok,"whiff preserves ordinary stock")
		step(D.SKILL)
		check(a.move=="release" and a.power==kind,"ordinary release intact")
	wall()
	a.meter=2
	step(U)
	check(a.stock==9 and a.timer==180 and a.move=="" and not a.buffer,"denied super preserves old lifetime")

func _init():
	for slot in 2:
		side=slot
		for guard in [D.GUARD,D.DOWN,0]:
			replace(0,0,guard)
			for first in [D.SKILL,D.HEAVY]:
				for delay in [1,2]: replace(first,delay,guard)
		boundaries()
	print("NINTH cases=",cases," steps=",steps," failures=",failures)
	quit(int(failures>0))
