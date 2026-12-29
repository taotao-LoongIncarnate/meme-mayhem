extends RefCounted
# Use Duel's exact move startup and run the normal hit and VFX path.
# Input decoding is separately covered by night_cues and local_controls.
const D=preload("res://combat/duel.gd")
var scene
var checks:=0
var failed:=0
var contacts:={}
var projected:={}

func check(ok:bool, name:String):
	checks+=1
	if not ok:
		failed+=1
		if failed<12: printerr("FAIL ",name)

func trial(role:String, move:String, face:int, block:bool, ko:bool):
	scene.swap=role=="echo"
	scene._reset(true)
	var duel=scene.duel
	var f=duel.fighters[0]
	var t=duel.fighters[1]
	var a=scene.bodies[0]
	var b=scene.bodies[1]
	var fx=scene.fx
	var tag:=role+"/"+move+("/block" if block else ("/ko" if ko else ""))
	var m:Array=D.MOVES[move]
	var travel:float=m[8]+(1.52 if move=="super" and role=="oath" else 0.)
	var gap:=.99 if move=="throw" else (1.90 if move=="sweep" else 1.35)
	f.x=0.
	f.face=face
	f.meter=3.
	t.face=-face
	t.x=face*(gap+travel*(m[0]-1.)/m[0])
	if move=="air": f.y=.74
	if move=="recall":
		f.plate=66
		f.plate_x=face*2.25
		f.plate_dir=face
		f.plate_hit=true
	if move=="release": f.stock=2
	if move=="ninth":
		f.stock=9
		f.timer=260
	if move=="super" and role=="oath": f.timer=300
	if ko: t.hp=1
	duel._start(f,move,false,false)
	var count:=0
	var expect:=1
	if move=="super" and not block: expect=8 if role=="echo" else 3
	var mask:=D.GUARD if block else 0
	if block and move=="sweep": mask|=D.DOWN
	for step in 130:
		duel.tick(0,mask)
		scene._contact_poses()
		for e in duel.events:
			if e.kind not in ["hit","guard"]: continue
			check(e.i==1 and e.kind==("guard" if block else "hit"),tag+" target")
			check(duel.freeze>0,tag+" missing hitstop")
			if count==0 and not ko and move not in ["slide","recall"]:
				check(f.frame==m[0],tag+" impact timing")
			fx.bursts.clear()
			fx.add_event(e)
			var burst:Dictionary=fx.bursts[0]
			var tip:Vector3=a.weapon(move)
			var goal:Vector3=burst.p
			var key:=tag+"/"+str(count)
			check(burst.move==move,key+" incorrect effect "+str(burst.move))
			check(goal.is_finite() and goal.y>.01 and absf(goal.x-t.x)<1.12,key+" impact origin")
			if move in ["slide","recall"]: check(absf(goal.y-.28)<.001,key+" disc height")
			if move=="throw": check(goal==b.socket("pelvis"),key+" throw")
			if move=="sweep":
				var l:Vector3=b.socket("shin.L").lerp(b.socket("foot.L"),.68)
				var r:Vector3=b.socket("shin.R").lerp(b.socket("foot.R"),.68)
				check(goal.y<.65 and is_equal_approx(goal.distance_to(tip),minf(l.distance_to(tip),r.distance_to(tip))),key+" nearest low sweep")
			if move=="ninth" and block: check(goal==b.weapon("guard"),key+" ninth guard")
			if burst.has("tip"): check(burst.tip==tip,key+" trail")
			var sample:=[Vector3((tip.x-f.x)*face,tip.y,tip.z),Vector3((goal.x-f.x)*face,goal.y,goal.z)]
			if face==1:
				contacts[key]=sample
				projected[key]=[step,snappedf(absf(f.x-t.x),.001),snappedf(sample[0].x,.001),snappedf(tip.y,.001),snappedf(sample[1].x,.001),snappedf(goal.y,.001),burst.has("tip")]
			else:
				check(contacts.has(key) and contacts[key][0].is_equal_approx(sample[0]) and contacts[key][1].is_equal_approx(sample[1]),key+" mirror")
			if ko:
				check(f.state=="win" and t.state=="ko",key+" verdict")
				for end_tick in 5:
					f.frame=end_tick
					a.show_pose(f,0.)
					check(tip==a.weapon(move),key+" KO hold")
				f.frame=5
				a.show_pose(f,0.)
				check(tip!=a.weapon(move),key+" KO release")
			count+=1
		if count>=expect: break
	check(count==expect,tag+" missing contacts "+str(count))

func upper_limit() -> void:
	const Sparks=preload("res://visual/sparks.gd")
	for side in 2:
		for steps in [26,27,28]:
			scene.swap=side==0
			scene._reset(true)
			var d=scene.duel
			var attacker=d.fighters[side]
			var target=d.fighters[1-side]
			for i in steps: d.tick(D.RIGHT if side==0 else 0,D.LEFT if side==1 else 0)
			var count:=0
			for i in 16:
				d.tick(D.HEAVY if side==0 and i==0 else 0,D.HEAVY if side==1 and i==0 else 0)
				scene._contact_poses()
				for e in d.events:
					if e.kind!="hit": continue
					count+=1
					scene.fx.bursts.clear()
					scene.fx.add_event(e)
					var burst:Dictionary=scene.fx.bursts[0]
					check(attacker.frame==10 and burst.move=="upper","upper timing")
					check(burst.get("plume",false) and burst.get("linger",0.)>=d.freeze/60.,"no continuous uppercut")
					if not burst.has("tip"): continue
					var origin:Vector2=scene.camera.unproject_position(burst.tip)
					var spark:Vector2=scene.camera.unproject_position(burst.p)
					var line:=Sparks.plume_curve(origin,spark,1.,0.)
					check(burst.tip==scene.bodies[side].socket("palm_socket.R"),"upper source")
					check(line[0].distance_to(origin)<.01 and line[-1].distance_to(spark)<.01,"upper ends")
					print("UPPER side=",side," walk=",steps," frame=",attacker.frame," gap=",absf(attacker.x-target.x)," stream=",origin.distance_to(spark))
			check(count==int(steps>26),"upper spacing")
			if steps==26: check(target.hp==100 and count==0,"whiff plume")

func review(tree: SceneTree) -> int:
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy":
		return 2
	tree.paused=true
	scene=load("res://main.tscn").instantiate()
	scene.captures="isolated"
	tree.root.add_child(scene)
	if not scene.asset_error.is_empty():
		return 2
	scene.captures=""
	for role in ["oath","echo"]:
		var actions:=["light","sweep","throw","super","air"]
		actions.append_array(["heavy","break","counter","evade","rush"] if role=="oath" else ["upper","seal","rise","slide","recall","release","ninth"])
		for face in [1,-1]:
			for move in actions:
				trial(role,move,face,false,false)
				if move!="throw": trial(role,move,face,true,false)
			trial(role,"light",face,false,true)
	upper_limit()
	var dir:=ProjectSettings.globalize_path("res://").path_join("../.runs/verification")
	DirAccess.make_dir_recursive_absolute(dir)
	var file:=FileAccess.open(dir.path_join("contacts.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify(projected,"  "))
	file.close()
	scene.free()
	print("CONTACTS pairs=",contacts.size()," checks=",checks," failures=",failed)
	return failed
