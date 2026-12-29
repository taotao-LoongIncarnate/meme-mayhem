extends Node3D

const Duel = preload("res://combat/duel.gd")
var d = Duel.new()
var bodies = []
var cam := Camera3D.new()
var args := OS.get_cmdline_user_args()

func _ready():
	var arena := "res://stage/arena.tscn"
	var stage = load(arena).instantiate() if ResourceLoader.exists(arena) and not args.has("dojo") else preload("res://visual/dojo.gd").new()
	add_child(stage)
	stage.set_process(false)
	add_child(cam)
	cam.current = true
	cam.fov = 36
	cam.rotation.x = -atan(0.137)
	var script = load("res://visual/before.gd" if args.has("before") else "res://visual/body.gd")
	for f in d.fighters:
		var actor = script.new()
		add_child(actor)
		actor.setup(f.id)
		bodies.append(actor)
		f.x = -1.04*f.face
		actor.show_pose(f,0.0)
	cam.position = Vector3(0,1.04+0.137*4.32,4.32)
	await get_tree().process_frame
	await get_tree().process_frame
	if args.has("before"):
		await capture("proof/before")
	else:
		await run()
	get_tree().quit()

func capture(file: String):
	await RenderingServer.frame_post_draw
	var error := get_viewport().get_texture().get_image().save_png("res://"+file+".png")
	assert(error == OK)
	print(file)

func _pose(index: int, action: String, tick: int, dt: float, distance: float):
	var f = d.fighters[index]
	f.x = -f.face*distance
	f.move = action if Duel.MOVES.has(action) else ""
	f.state = action
	f.frame = tick
	f.stun = maxi(0,18-tick) if action == "hit" else 0
	f.flash = maxi(0,4-tick) if action in ["hit","block"] else 0
	f.y = .59 if action in ["air","jump"] else 0.0
	f.held = Duel.RIGHT if action == "walk" else 0
	f.walk_phase = tick*.24
	f.lights = 1
	bodies[index].show_pose(f,dt)

func still(file: String, a: String, b: String, t: int, u: int, dist := 1.04):
	for i in range(10):
		_pose(0,a,maxi(0,t-9+i),1.0/60,dist)
		_pose(1,b,maxi(0,u-9+i),1.0/60,dist)
	await capture("proof/"+file)

func run():
	if args.has("reel"):
		cam.position = Vector3(0,1.2+0.137*5.3,5.3)
		await reel()
		return
	await capture("proof/ready")
	await still("heavy_load","heavy","guard",5,5,.845)
	await still("heavy_strike","heavy","block",11,1,.845)
	await still("heavy_return","heavy","guard",23,10,.845)
	await still("jab","light","hit",5,4,.743)
	await still("upper","hit","upper",0,10,.716)
	await still("upper_follow","hit","upper",5,14,.716)
	await still("sweep","sweep","lowguard",10,10,.791)
	cam.position = Vector3(0,1.43+0.137*5.45,5.45)
	await still("air","air","slide",8,7,.89)
	cam.position = Vector3(0,1.21+0.137*5.25,5.25)
	await still("burst","break","release",13,17,1.452)
	await still("ko","win","ko",39,39,.62)
	await still("parry","parry","rise",4,8,1.02)
	await still("run","rush","recall",6,5,1.02)
	for f in d.fighters: f.face *= -1
	await still("swap","heavy","block",11,1,.845)

func reel():
	var n := 0
	# Each take starts a fresh duel. Input, hitstop, motion and reactions come from duel.gd.
	for take in [["light",1.38,Duel.LIGHT,0,30],["heavy",1.76,Duel.HEAVY,Duel.GUARD,42],["upper",1.59,0,Duel.HEAVY,44],["sweep",1.52,Duel.DOWN|Duel.HEAVY,Duel.GUARD,44],["finish",1.67,Duel.HEAVY,0,62]]:
		d = Duel.new()
		for f in d.fighters:
			f.x = -f.face*take[1]*.5
			if take[0]=="finish" and f.index==1: f.hp = 5
			for j in 12: bodies[f.index].show_pose(f,1.0/60)
		for tick in take[4]:
			if d.winner < 0:
				d.tick(take[2] if tick == 2 else 0,take[3] if tick == 2 or take[3]==Duel.GUARD else 0)
			else:
				for f in d.fighters:
					f.frame += 1
					f.y = move_toward(f.y,0,.064)
			for f in d.fighters:
				bodies[f.index].show_pose(f,0.0 if d.freeze and d.winner<0 else 1.0/60)
			if tick%2 == 0:
				await capture(".capture/%03d"%n)
				n += 1
		print("TAKE ",take[0]," HP ",d.fighters[0].hp," / ",d.fighters[1].hp)
	print("TOTAL ",n)
