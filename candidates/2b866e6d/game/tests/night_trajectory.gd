extends SceneTree
const Body=preload("res://visual/body.gd")
const D=preload("res://combat/duel.gd")
const Probe=preload("res://tests/skin_probe.gd")
var errors := 0
var frames := 0
var floor_y := INF
var lowest := ""
var hits := {}
var covered := {}
var max_step := 0.
var max_drift := 0.
var worst := ""
var shifts := {}
var soles := {}
var ground := {}
var floors := {}

func _initialize():
	call_deferred("run")

func check(ok:bool, detail:String):
	if not ok:
		errors+=1
		if errors<=10: printerr("FAIL ",detail)

func pose(actor) -> Array:
	var arr:=[]
	for i in actor.skeleton.get_bone_count():
		var t:Transform3D=actor.skeleton.get_bone_global_pose(i)
		check(t.is_finite() and absf(t.basis.determinant()-1.)<.002,"invalid bone transform")
		arr.append(t)
	return arr

func play(id: String):
	var actor:=Body.new()
	var mirror:=Body.new()
	root.add_child(actor)
	root.add_child(mirror)
	if not actor.setup(id) or not mirror.setup(id):
		check(false,actor.error+" "+mirror.error)
		actor.free()
		mirror.free()
		return
	var f:=D.Fighter.new(id,0)
	var g:=D.Fighter.new(id,1)
	f.x=0
	g.x=0
	f.face=1
	g.face=-1
	var pair:=[f,g]
	actor.pair=pair
	mirror.pair=pair
	actor.show_pose(f,0)
	mirror.show_pose(g,0)
	check(actor.skeleton!=mirror.skeleton and actor.motion!=mirror.motion,"shared rig")
	var variant:=false
	var paint:ShaderMaterial
	for i in actor.meshes.size():
		for s in actor.meshes[i].mesh.get_surface_count():
			var a=actor.meshes[i].get_active_material(s)
			var b=mirror.meshes[i].get_active_material(s)
			if a is ShaderMaterial and b is ShaderMaterial:
				check(a!=b,"shared material "+id)
				paint=a
				if not a.get_shader_parameter("alternate") and b.get_shader_parameter("alternate"): variant=true
	check(variant,"missing second palette "+id)
	if paint:
		f.flash=4
		actor.show_pose(f,0)
		check(paint.get_shader_parameter("impact")==1.0,"missing impact "+id)
		actor.reduce_flash=true
		actor.show_pose(f,0)
		check(paint.get_shader_parameter("impact")==0.0,"reduce flash "+id)
		f.flash=0
		actor.reduce_flash=false
		actor.show_pose(f,0)
	var probe:=Probe.new()
	probe.bind(actor)
	print(id," vertices=",probe.count," blended=",probe.blended," joints=",probe.influences.size()," issues=",probe.problems)
	if not probe.problems.is_empty():
		check(false,str(probe.problems))
		actor.free()
		mirror.free()
		return
	check(probe.blended>0,"no blended skin "+id)
	for part in ["head","chest","forearm.L","forearm.R","shin.L","shin.R","glove.L" if id=="oath" else "prop_socket.L"]:
		check(probe.influences.has(actor.skeleton.get_bone_name(actor.bones[part])),id+" unweighted "+part)
	var ref:=probe.sample()
	var frozen:=pose(mirror)
	var forearm:int=actor.bones["forearm.L" if id=="oath" else "forearm.R"]
	var q:=actor.skeleton.get_bone_pose_rotation(forearm)
	actor.skeleton.set_bone_pose_rotation(forearm,q*Quaternion(Vector3.RIGHT,.45))
	var bent:=probe.sample()
	var moved:=0
	for i in ref.size():
		if ref[i].distance_to(bent[i])>.01: moved+=1
	check(moved>0 and pose(mirror)==frozen,"skin isolation "+id)
	print(id," skin samples=",ref.size()," moved=",moved)
	actor.skeleton.set_bone_pose_rotation(forearm,q)
	# All moves, both orientations and all states. Use matching absolute
	# spacing for the IK, even for targeted attacks crossing the opponent.
	for state in D.MOVES.keys()+["idle","walk","jump","guard","lowguard","block","crouch","hit","ko","win"]:
		var move:String=state if state in D.MOVES else ""
		if id=="echo" and move in ["heavy","rush","vow","pledge","break","parry","counter","evade"]: continue
		if id=="oath" and move in ["upper","seal","rise","slide","recall","bank","release","ninth"]: continue
		covered[state]=true
		f=D.Fighter.new(id,0)
		g=D.Fighter.new(id,1)
		var opp:=D.Fighter.new(id,1)
		var opp2:=D.Fighter.new(id,0)
		actor.pair=[f,opp]
		mirror.pair=[opp2,g]
		for who in [f,g]:
			who.state=state
			who.move=move
			who.x=0.
			who.face=1 if who==f else -1
			who.held=D.RIGHT if who==f else D.LEFT
			who.power=9 if move in ["break","rush","super","ninth"] else 1
		var start:=[]
		var last:={}
		var changed:=false
		for t in (int(f.duration()) if move!="" else 42):
			var tag:="%s %s %d"%[id,state,t]
			for who in [f,g]:
				who.frame=t
				who.y=.6 if state in ["air","jump"] else 0.
				who.walk_phase=.24*t
				who.flash=maxi(0,4-t) if state in ["block","hit"] else 0
				who.stun=maxi(0,18-t) if state in ["block","hit"] else 0
				if state=="walk": who.x+=.082*who.face
				if move!="" and t<D.MOVES[move][0]:
					who.x+=float(D.MOVES[move][8])*who.face/D.MOVES[move][0]
			opp.x=f.x+1.35
			opp2.x=g.x-1.35
			actor.show_pose(f,1./60)
			mirror.show_pose(g,1./60)
			frames+=2
			var now:=pose(actor)
			if t==0: start=now
			if now!=start: changed=true
			check(now==pose(mirror),tag+" reflection pose")
			var hand:=actor.weapon(move)
			check((hand*Vector3(-1,1,1)).distance_to(mirror.weapon(move))<.0001,tag+" socket mirror")
			for side in [".L",".R"]:
				var elbow:=actor.socket("forearm"+side)-actor.global_position
				var ankle:=actor.socket("foot"+side)
				if t>0:
					var step:=elbow.distance_to(last[side])
					if step>shifts.get(id+"/"+state,0.): shifts[id+"/"+state]=step
					if step>max_step:
						max_step=step
						worst=tag+side
					if state=="walk" and t>5 and ankle.y<.12 and last["foot"+side].y<.12:
						max_drift=maxf(max_drift,absf(ankle.x-last["foot"+side].x))
				last[side]=elbow
				last["foot"+side]=ankle
			var verts:=probe.sample()
			var sole:=INF
			for idx in verts.size():
				var v:=verts[idx]
				if probe.labels[idx].begins_with("foot") or probe.labels[idx].begins_with("toe"):
					sole=minf(sole,v.y)
				check(v.is_finite(),tag)
				if v.y<floors.get(id+"/"+state,0.): floors[id+"/"+state]=v.y
				if v.y<floor_y:
					floor_y=v.y
					lowest=tag+" "+probe.labels[idx]
			if state not in ["jump","air","ko","hit"]:
				var key:String=id+"/"+state
				ground[key]=minf(ground.get(key,INF),sole)
				soles[key]=maxf(soles.get(key,-INF),sole)
			if move!="" and t==D.MOVES[move][0]:
				hits[id+"/"+move]=[snappedf(hand.x-f.x,.001),snappedf(hand.y,.001),snappedf(hand.z,.001)]
				check(hand.is_finite() and hand.y>0.,tag+" invalid contact")
			actor.show_pose(f,0)
			mirror.show_pose(g,0)
			check(now==pose(actor) and now==pose(mirror),tag+" frozen")
		if move!="": check(changed,id+" static attack "+state)
	actor.free()
	mirror.free()

func run():
	if not Body.missing().is_empty():
		printerr("FAIL missing ",Body.missing())
		quit(2)
		return
	for id in Body.ROLES: play(id)
	for move in D.MOVES: check(covered.has(move),"untested "+move)
	var folder:=ProjectSettings.globalize_path("res://").path_join("../.runs/verification")
	DirAccess.make_dir_recursive_absolute(folder)
	var file:=FileAccess.open(folder.path_join("trajectory.json"),FileAccess.WRITE)
	var report:={"frames":frames,"states":covered.size(),"contacts":hits,"min_y":floor_y,"lowest":lowest,"worst":worst,"largest_elbow_step":shifts,"shoe_min":ground,"shoe_max":soles,"floors":floors,"elbow_step":max_step,"stance_shift":max_drift}
	file.store_string(JSON.stringify(report,"  "))
	file.close()
	print("TRAJECTORY ",frames," mirrored samples ",covered.size()," states contacts=",hits.size()," elbow=",max_step," ",worst," foot=",max_drift)
	check(floor_y>=-.03,"ground penetration "+lowest)
	check(max_step<=.4,"elbow discontinuity")
	errors+=preload("res://tests/fighter_contacts.gd").new().review(self)
	errors+=preload("res://tests/fighter_replay.gd").new().review(self)
	print("floor ",floor_y," ",lowest," errors ",errors)
	quit(int(errors>0))
