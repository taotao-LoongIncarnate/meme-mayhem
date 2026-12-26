extends SceneTree
# Additional release checks. Run independently of tests/regression.gd and external QA.
const D = preload("res://combat/duel.gd")
var cases := 0
var failures := 0

func check(ok: bool, name: String):
	cases += 1
	if not ok:
		failures += 1
		printerr("FAIL ", name)

func press(d, slot: int, keys: int, opponent := 0):
	if slot == 0: d.tick(keys, opponent)
	else: d.tick(opponent, keys)

func charged(slot: int, face: int, direction: int):
	var d = D.new(slot == 1)
	d.fighters[slot].x = 0.0
	d.fighters[1-slot].x = face * 1.1
	press(d, slot, direction | D.SKILL)
	for i in 190: press(d, slot, 0)
	return d

func matrix(slot: int, face: int):
	var directions = [0, D.RIGHT if face == 1 else D.LEFT, D.LEFT if face == 1 else D.RIGHT, D.DOWN]
	for kind in 4:
		var dir: int = directions[kind]
		var skill := dir | D.SKILL
		for guard_first in [false, true]:
			for lag in [0, 1, 2]:
				var tag := "slot=%d face=%d type=%d guard_first=%s lag=%d" % [slot,face,kind,guard_first,lag]
				var d = charged(slot, face, dir)
				var f = d.fighters[slot]
				f.meter = 2.0
				for i in lag: press(d, slot, D.GUARD if guard_first else skill)
				press(d, slot, skill | D.GUARD, D.LIGHT if kind >= 2 else 0)
				check(f.move == D.BREAKS[kind] and f.power == 9 and f.enhanced and f.vow == -1 and f.meter == 1.0, "open "+tag)
				if kind == 3 and guard_first: check(f.frame == lag, "no parry restart "+tag)
				for i in 60: press(d, slot, skill | D.GUARD)
				check(d.fighters[1-slot].hp == [74,77,74,71][kind] and f.hp == 100 and f.meter == 1.0, "result "+tag)

func boundaries():
	for guard_first in [true,false]:
		var d = charged(0,1,D.DOWN)
		var f = d.fighters[0]
		for i in 3: press(d,0,D.GUARD if guard_first else D.DOWN | D.SKILL)
		press(d,0,D.DOWN | D.SKILL | D.GUARD)
		check(f.meter == 1 and not f.enhanced and f.move == ("parry" if guard_first else "vow"),"third tick too late")
		d = charged(0,1,D.DOWN)
		f = d.fighters[0]
		f.meter = 0.99
		press(d,0,D.GUARD if guard_first else D.DOWN | D.SKILL)
		press(d,0,D.DOWN | D.SKILL | D.GUARD)
		check(is_equal_approx(f.meter,0.99) and not f.enhanced,"no overspend")
	for lag in [1,2]:
		var d = charged(0,1,D.RIGHT)
		var f = d.fighters[0]
		for i in lag: press(d,0,D.LEFT | D.SKILL)
		press(d,0,D.LEFT | D.SKILL | D.GUARD)
		check(f.move=="evade" and f.power==0 and f.oath==1 and f.vow==180 and f.meter==0,"no cross-charge")
		d = charged(0,-1,D.DOWN)
		f = d.fighters[0]
		f.meter = 3
		for i in lag: press(d,0,D.SKILL)
		press(d,0,D.HEAVY | D.SKILL | D.GUARD)
		check(f.move=="pledge" and not f.enhanced and f.meter==0 and f.vow<0,"super priority")
	for offset in [2,3]:
		var d = charged(0,1,D.DOWN)
		var f = d.fighters[0]
		for i in 10:
			press(d,0,D.GUARD if i<2 else D.DOWN | D.SKILL | D.GUARD,D.LIGHT if i==offset else 0)
		check((f.move=="counter") == (offset==2) and f.meter < 1, "parry ends after original eighth tick")
	var d = charged(0,1,0)
	var f = d.fighters[0]
	for i in 4: press(d,0,0,D.LIGHT)
	press(d,0,D.RIGHT | D.SKILL)
	press(d,0,D.RIGHT | D.SKILL)
	check(f.stun>0 and f.vow<0 and f.previous_vow<0 and f.meter>1,"interrupted switch cannot restore")

func _init():
	for slot in 2:
		for face in [-1,1]: matrix(slot,face)
	boundaries()
	print("CHORD cases=",cases," failures=",failures)
	quit(int(failures>0))
