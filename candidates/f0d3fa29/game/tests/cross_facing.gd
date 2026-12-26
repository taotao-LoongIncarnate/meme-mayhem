extends SceneTree
# godot --headless --path game --script tests/cross_facing.gd
const D = preload("res://combat/duel.gd")
var cases := 0
var failures := 0
var mirror_count := 0

func check(ok: bool, label: String):
	cases += 1
	if not ok:
		if failures<8: printerr("FAIL ",label)
		failures += 1

func flip(k: int) -> int:
	return (k & ~3) | ((k & D.LEFT)<<1) | ((k & D.RIGHT)>>1)

func feed(d, side: int, a: int, b: int):
	if side: d.tick(flip(b),flip(a))
	else: d.tick(a,b)

func start(echo: bool, side: int, walk: int):
	var d = D.new(echo != bool(side))
	for i in walk: feed(d,side,D.RIGHT,0)
	return d

func trace(echo: bool, side: int, walk: int, key: int, tick: int):
	var d = start(echo,side,walk)
	var a = d.fighters[side]
	var b = d.fighters[1-side]
	var sign_x := 1 if side==0 else -1
	var result := []
	for i in range(1,66):
		var motion := (D.RIGHT if i<=35 else 0) | (D.UP if i==1 else 0)
		feed(d,side,motion,key if i==tick else 0)
		if i==tick: result.append_array([b.move,b.face*sign_x])
	result.append_array([a.hp,b.hp,a.face*sign_x,b.face*sign_x,a.meter,b.meter,b.stock,b.combo])
	return result

func directed(side: int):
	var sign_x := 1 if side==0 else -1
	var d = start(false,side,25)
	var a = d.fighters[side]
	var b = d.fighters[1-side]
	for i in range(1,36):
		var dx: float = a.x-b.x
		feed(d,side,D.RIGHT | (D.UP if i==1 else 0),D.GUARD|D.RIGHT)
		if i==27:
			check(dx*sign_x<0 and (a.x-b.x)*sign_x>0,"actually crossed")
			check(a.face==sign_x and b.face==-sign_x,"keep starting sides for crossing tick")
		if i==28:
			check(a.face==-sign_x and b.face==sign_x,"turn next free tick")
		check(b.state=="guard","direction plus guard stays guard")
	for i in 20: feed(d,side,0,D.GUARD|D.LEFT)
	for i in 16: feed(d,side,D.LIGHT,D.GUARD|D.LEFT)
	check(b.hp==100 and b.meter>1.0,"post-cross back plus guard blocks actual hit")

	# Crossing tick vs next tick: fixed physical direction becomes forward only after crossing.
	for t in [27,28]:
		d = start(false,side,25)
		b = d.fighters[1-side]
		for i in range(1,t+1):
			feed(d,side,D.RIGHT|(D.UP if i==1 else 0),(D.RIGHT|D.HEAVY) if i==t else 0)
		check(b.move==("upper" if t==27 else "throw"),"crossing command direction")
		var facing: int = b.face
		for i in 6: feed(d,side,D.RIGHT,0)
		check(b.face==facing,"committed move cannot auto-turn")
		if t==28: check(d.fighters[side].hp==100,"airborne target escapes throw")

	# After landing, Echo's multi-hit attack and banked ninth must work in reverse.
	d = start(false,side,25)
	a = d.fighters[side]
	b = d.fighters[1-side]
	b.meter = 3.0
	for i in range(1,56):
		feed(d,side,(D.RIGHT if i<=35 else 0)|(D.UP if i==1 else 0),0)
	feed(d,side,0,D.HEAVY|D.SKILL)
	for i in 75: feed(d,side,0,0)
	check(b.face==sign_x and b.stock==9 and b.combo==8 and a.hp==82,"mirrored eight hits")
	feed(d,side,D.GUARD,D.SKILL)
	for i in 44: feed(d,side,D.GUARD,0)
	check(a.hp==80 and b.stock==0,"mirrored ninth blocked")
	d = start(false,side,0)
	a = d.fighters[side]
	b = d.fighters[1-side]
	a.x = b.x
	a.y = 1.3
	feed(d,side,0,0)
	check(a.face==sign_x and b.face==-sign_x,"coincident X keeps last facing")

func _init():
	for echo in [false,true]:
		for walk in [25,32,37]:
			for key in [16,32,33,40,65,66,72,194,193]:
				for tick in range(9,32):
					mirror_count += 1
					check(trace(echo,0,walk,key,tick)==trace(echo,1,walk,key,tick),
						"echo=%s walk=%d key=%d tick=%d"%[echo,walk,key,tick])
	for s in 2:
		directed(s)
		check(trace(false,s,25,D.LIGHT,27)[2]==100,"jab before turn")
		check(trace(false,s,25,D.DOWN|D.SKILL,28)[2]==89,"anti-air after turn")
	print("CROSS pairs=%d cases=%d failures=%d"%[mirror_count,cases,failures])
	quit(int(failures>0))
