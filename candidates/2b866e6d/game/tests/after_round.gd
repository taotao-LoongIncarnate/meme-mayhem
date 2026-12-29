extends SceneTree
# Run with Godot --headless --path game --script tests/after_round.gd
const D = preload("res://combat/duel.gd")
const Layout = preload("res://visual/overlay.gd")
const Report = preload("res://after_round/recap.gd")
const Controls = preload("res://input/local_controls.gd")
var cases := 0
var failures := 0
var main

class ResultProbe extends "res://visual/overlay.gd":
	var labels := []
	var buttons := []

	func box(x,y,w,h,c,slant=0):
		if x==97 and w==488: buttons.append([y,h])

	func txt(s,x,y,sz,c=PAPER,align=0,font=bold,outline=0):
		if x==117: labels.append([s,y,sz])

func check(ok: bool, label: String):
	cases += 1
	if not ok:
		failures += 1
		printerr("FAIL ", label)

func _initialize():
	call_deferred("run")

func step(d, report, a: int, b: int, n := 1):
	for frame in n:
		d.tick(a,b)
		for e in d.events: report.observe(e)

func close_duel(swap := false):
	var d = D.new(swap)
	d.fighters[0].x = -0.47
	d.fighters[1].x = 0.47
	return d

func mechanics():
	var r := Report.new()
	var d = close_duel()
	step(d,r,D.DOWN|D.HEAVY,D.DOWN|D.GUARD,30)
	d = close_duel()
	step(d,r,D.RIGHT|D.HEAVY,D.LEFT|D.HEAVY,30)
	check(r.counts == [{},{}] and d.fighters[0].hp==100 and d.fighters[1].hp==100,"guard and tech")
	d = close_duel()
	step(d,r,D.LIGHT,D.LIGHT,20)
	check(r.counts == [{"light":1},{"light":1}],"simultaneous trade")
	check(r.advice(1,false,[]).is_empty(),"one hit isn't a trend")
	# Resolve a plate and a jab on the same tick, on either side of lethal.
	# The second contact should count only when it actually removed HP.
	for hp in [7,8]:
		r.reset()
		d = close_duel(true)
		d.fighters[1].hp = hp
		step(d,r,D.LIGHT,0,5)
		d.fighters[0].plate = 30
		d.fighters[0].plate_x = d.fighters[1].x
		step(d,r,0,0)
		check(d.winner==0 and d.fighters[1].hp==0 and d.events.filter(func(e):return e.kind=="hit").size()==2,"same tick plate and jab")
		check(r.counts[1]==({"slide":1} if hp==7 else {"slide":1,"light":1}),"no recap for zero damage")
	r.reset()
	d = close_duel(true)
	d.fighters[0].meter = 3.0
	step(d,r,D.HEAVY|D.SKILL,0,105)
	check(d.fighters[1].hp==82 and r.counts[1]=={"super":1},"eight impacts are one super")
	d = close_duel(true)
	step(d,r,D.HEAVY|D.SKILL,0,30)
	check(r.counts[1]=={"super":1},"insufficient meter")
	r.reset()
	for i in 2:
		d = D.new(true)
		step(d,r,D.RIGHT|D.SKILL,0,45)
	check(r.counts[1]=={"slide":2},"late projectile after launch")
	r.reset()
	for i in 2:
		d = close_duel()
		step(d,r,D.UP,D.DOWN|D.GUARD,34)
		step(d,r,D.LIGHT,D.DOWN|D.GUARD,15)
	check(r.counts[1]=={"air":2},"jump hit on crouch guard")
	print("AIR ", r.advice(0,false,[-1,2]))
	d = close_duel()
	step(d,r,D.UP,D.GUARD,34)
	step(d,r,D.LIGHT,D.GUARD,15)
	check(d.fighters[1].hp==100 and r.counts[1]=={"air":2},"stand guard answer")
	d = close_duel()
	step(d,r,D.RIGHT|D.HEAVY,D.UP,24)
	check(d.fighters[1].hp==100,"early jump escapes throw")
	r.reset()
	for attack in [D.LIGHT,D.DOWN|D.HEAVY]:
		d = close_duel()
		if attack==D.LIGHT: step(d,r,D.HEAVY,D.GUARD,29)
		else: step(d,r,D.HEAVY,D.DOWN,19)
		step(d,r,0,attack,24)
	check(r.recoveries[0]==2,"punish flags")
	print("RECOVERY ",r.advice(1,true,[-1,-1]))
	check(r.advice(1,true,[-1,-1]).size()==2,"mixed block and whiff punish")
	r.reset()
	for i in 2:
		d = close_duel(i==1)
		step(d,r,D.UP|D.RIGHT,0,29)
		step(d,r,0,0,30)
		check(d.fighters[0].x>d.fighters[1].x and d.fighters[0].face==-1,"jump over")
		step(d,r,D.DOWN|D.HEAVY,0,20)
	check(r.counts[1]=={"sweep":2} and r.counts[0].is_empty(),"seat stable after crossing")
	var low := r.advice(0,false,[2,4])
	check(low.size()==2 and "↓＋5" in low[1] and "↓＋B" in low[1],"mixed input on 2P")
	check(r.advice(0,false,[4,-1]).size()==2 and "手柄" not in r.advice(0,false,[4,-1])[1],"pad detached")
	r.reset()
	d = D.new()
	step(d,r,0,0,D.TIME)
	check(d.winner == 2 and r.advice(d.winner,false,[]).is_empty(),"draw")
	d = D.new()
	step(d,r,D.RIGHT,0,37)
	for i in 3:
		step(d,r,D.DOWN|D.HEAVY,D.GUARD,50)
		step(d,r,D.RIGHT,0,8)
	step(d,r,0,0,D.TIME)
	print("TIME hp=", d.fighters[0].hp,"/",d.fighters[1].hp," ",r.advice(d.winner,false,[-1,-1]))
	check(d.remaining==0 and d.winner==0 and d.fighters[1].hp==76 and r.counts[1]=={"sweep":3},"timeout")
	var timeout := r.advice(d.winner,false,[-1,-1])
	check(timeout.size()==2 and "2P" in timeout[0] and "↓＋5" in timeout[1],"timeout advises human loser")
	check(r.advice(0,true,[]).is_empty() and r.advice(2,false,[]).is_empty(),"cpu loser or draw")
	for i in 3: r.observe({"kind":"hit","attack":"throw","i":1})
	check(r.advice(0,false,[]).is_empty(),"tie")
	for k in ["air","ninth","rush","slide","rise"]:
		r.observe({"kind":"hit","attack":k,"i":1})
	r.observe({"kind":"hit","attack":"throw","i":1})
	for k in ["light","release"]: r.observe({"kind":"hit","attack":k,"i":1})
	check(r.advice(0,false,[]).is_empty(),"diffuse")
	r.reset()
	for e in [{},{"kind":"hit","i":1},{"kind":"hit","i":3,"attack":"air"},{"kind":"guard","attack":"heavy","i":0},{"kind":"hit","i":0,"attack":"?"}]:
		r.observe(e)
	check(r.counts==[{},{}],"unknown event data")

func key(code: int, down: bool):
	var e := InputEventKey.new()
	e.keycode = code
	e.physical_keycode = code
	e.pressed = down
	main._input(e)

func tap(code: int):
	key(code,true)
	key(code,false)

func frames(n: int):
	for i in n: main._physics_process(1.0/60.0)

# No combat state edits in these matches. Send ordinary physical key events
# from title through KO, end, next round and victory.
func play_match(seat: int, throws: bool):
	var previous := [0,0]
	var verdicts := 0
	var end_steps := 0
	for tick in 3000:
		if main.mode=="result": break
		var keys := [0,0]
		if main.mode=="fight":
			var f = main.duel.fighters[seat]
			var t = main.duel.fighters[1-seat]
			var forward := D.RIGHT if f.x < t.x else D.LEFT
			var finisher: bool = not throws and t.hp <= 4
			keys[1-seat] = 0 if finisher else D.GUARD
			if absf(f.x-t.x)>1.04:
				keys[seat] = forward
			elif not f.move and not main.duel.freeze and t.y==0 and not t.stun and not t.invul:
				keys[seat] = D.LIGHT if finisher else D.HEAVY | (forward if throws else D.DOWN)
		for side in 2:
			for bit in 8:
				if (previous[side] ^ keys[side]) & (1<<bit):
					key(Controls.MAP[side][bit],bool(keys[side] & (1<<bit)))
		previous = keys
		frames(1)
		if main.mode=="end":
			end_steps+=1
			if main.clock==0: verdicts+=1
			if main.clock<=5:
				check(main.last_winner==seat and main.banner=="K.O." and main.hud._banner==("" if main.clock<5 else "K.O."),"KO verdict and unobstructed contact "+str(main.clock))
	check(verdicts==2 and end_steps==190,"95 end ticks per KO")
	check(main.mode=="result" and main.wins[seat]==2,"full BO3")
	print("RESULT ", main.wins," ", main.recap.counts," ",main.recap.advice(main.last_winner,main.cpu,main.controls.seats))

func integration():
	main = load("res://main.tscn").instantiate()
	root.add_child(main)
	main.set_physics_process(false)
	tap(KEY_F3)
	frames(254)
	check(main.showing and main.duel.fighters[1].hp<100 and main.recap.counts==[{},{}],"demo excluded")
	tap(KEY_ENTER)
	frames(1)
	tap(KEY_J)
	frames(20)
	check(main.training and main.duel.fighters[1].hp<100 and main.recap.counts==[{},{}],"practice excluded")
	tap(KEY_ESCAPE)
	frames(1)
	tap(KEY_UP)
	tap(KEY_ENTER)
	frames(1)
	tap(KEY_RIGHT)
	tap(KEY_ENTER)
	check(not main.cpu and main.mode=="intro","local setup")
	play_match(0,false)
	check(main.recap.counts[1]=={"sweep":24,"light":2},"all rounds; final hit isn't the trend")
	var note: Array = main.recap.advice(0,false,[-1,-1])
	check(note.size()==2 and "24" in note[0] and "↓＋5" in note[1],"2P keyboard")
	var probe := ResultProbe.new()
	probe.host = main
	probe.victory()
	check(probe.buttons==[[539,63],[620,63],[701,63]],"existing buttons")
	check(probe.labels==[[note[0],479,21],[note[1],521,24]],"actual victory text")
	probe.free()
	tap(KEY_DOWN)
	tap(KEY_ENTER)
	check(main.swap and main.recap.counts==[{},{}] and main.mode=="intro","swapped rematch")
	play_match(1,true)
	check(main.recap.counts[0]=={"throw":16},"both KO throws included")
	note = main.recap.advice(1,true,[0,-1])
	check(note.size()==2 and "1P" in note[0] and "W" in note[1] and "手柄 ↑" in note[1],"1P pad and keyboard")
	tap(KEY_ENTER)
	frames(1)
	check(main.recap.counts==[{},{}] and main.mode=="intro","immediate rematch")
	tap(KEY_ESCAPE)
	frames(1)
	tap(KEY_UP)
	tap(KEY_ENTER)
	frames(1)
	main.rng.seed = 3814
	tap(KEY_RIGHT)
	tap(KEY_ENTER)
	for tick in 13000:
		if main.mode == "result": break
		frames(1)
	note = main.recap.advice(main.last_winner,main.cpu,main.controls.seats)
	print("CPU ",main.wins," ",main.recap.counts," ",note)
	check(main.cpu and main.mode=="result" and main.wins[1]==2,"CPU match")
	check(note.size()==2 and "1P" in note[0] and "I" in note[1],"CPU winner advises 1P")
	tap(KEY_UP)
	tap(KEY_ENTER)
	check(main.mode=="menu" and main.recap.counts==[{},{}],"return to selection")
	frames(1)
	main.rng.seed = 3814
	tap(KEY_ENTER)
	var prev := 0
	for tick in 12000:
		if main.mode=="result": break
		var keys := 0
		if main.mode=="fight":
			var p=main.duel.fighters[0]
			var target=main.duel.fighters[1]
			keys = D.RIGHT if target.x>=p.x else D.LEFT
			if main.clock%12==0: keys |= D.LIGHT
		for bit in 8:
			if (prev^keys)&(1<<bit): key(Controls.MAP[0][bit],bool(keys&(1<<bit)))
		prev=keys
		frames(1)
	note=main.recap.advice(main.last_winner,main.cpu,main.controls.seats)
	print("PLAYER ",main.wins," ",main.recap.counts," ",note)
	check(main.mode=="result" and main.wins[0]==2 and main.cpu and not main.recap.counts[1].is_empty(),"human defeats CPU")
	check(note.is_empty(),"do not coach CPU after loss")
	tap(KEY_UP)
	tap(KEY_ENTER)

func layout():
	var face: Font = main.overlay.bold
	var widest := [0.0,0.0]
	var longest := ["",""]
	for seat in 2:
		for attack in Report.NAMES.keys()+["recovery"]:
			var r := Report.new()
			if attack=="recovery":
				r.counts[seat] = {"light":501,"heavy":498}
				r.recoveries[seat] = 999
			else: r.counts[seat][attack] = 999
			for pads in [[-1,-1],[0,1]]:
				var note := r.advice(1-seat,false,pads)
				check(note.size()==2,"advice: "+attack)
				for i in note.size():
					var width := face.get_string_size(note[i],HORIZONTAL_ALIGNMENT_LEFT,-1,[21,24][i]).x
					if width>widest[i]:
						widest[i] = width
						longest[i] = note[i]
					check(width<=468,"fit: "+note[i])
	print("FONT ",face.get_font_name()," max width ",widest," ",longest)
	for size in [100,21,24]: print("METRICS ",size," ",face.get_ascent(size)," / ",face.get_descent(size))
	check(Layout.RESULT_WIN+face.get_descent(100)<Layout.RESULT_REASON-face.get_ascent(21),"space below win")
	check(Layout.RESULT_REASON+face.get_descent(21)<Layout.RESULT_TIP-face.get_ascent(24),"advice lines")
	check(Layout.RESULT_TIP+face.get_descent(24)<Layout.RESULT_ACTIONS,"space above buttons")

func run():
	mechanics()
	integration()
	layout()
	print("AFTER_ROUND cases=",cases," failures=",failures)
	main.queue_free()
	await process_frame
	await process_frame
	quit(int(failures>0))
