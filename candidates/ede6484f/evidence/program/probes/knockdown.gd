extends SceneTree
# Actual light hit, then full skin evaluation at impact with the floor and rest.
const D=preload("res://combat/duel.gd")
var failures:=0
var samples:=0
var positions:=0
var baseline:={}

func expect(ok:bool,label:String):
	if not ok:
		printerr("FAIL ",label)
		failures+=1

func full_skin(body:Node3D, frame:int, face:int):
	var sk:Skeleton3D=body.skeleton
	var low:=INF
	var top:=-INF
	var where:=""
	var points:=0
	for mi in body.meshes:
		var transforms:Array[Transform3D]=[]
		var names:=PackedStringArray()
		for b in mi.skin.get_bind_count():
			var n:String=mi.skin.get_bind_name(b)
			var ix:int=sk.find_bone(n) if n else mi.skin.get_bind_bone(b)
			if ix<0:
				expect(false,"unbound "+n)
				return
			transforms.append(sk.global_transform*sk.get_bone_global_pose(ix)*mi.skin.get_bind_pose(b))
			names.append(sk.get_bone_name(ix))
		for surface in mi.mesh.get_surface_count():
			var arrays:Array=mi.mesh.surface_get_arrays(surface)
			var verts:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var weights:PackedFloat32Array=arrays[Mesh.ARRAY_WEIGHTS]
			var bones:PackedInt32Array=arrays[Mesh.ARRAY_BONES]
			var slots:=int(weights.size()/verts.size())
			points+=verts.size()
			for k in verts.size():
				var p:=Vector3.ZERO
				var first:=-1
				var strongest:=0.
				for j in range(k*slots,k*slots+slots):
					if weights[j]<=0.:continue
					p+=transforms[bones[j]]*verts[k]*weights[j]
					if weights[j]>strongest:
						first=bones[j]
						strongest=weights[j]
				if first<0 or not p.is_finite():
					expect(false,"skin")
					return
				if p.y<low:
					low=p.y
					where=names[first]
				top=maxf(top,p.y)
	var key:String=body.role+"/"+str(frame)
	var bounds:=Vector2(low,top)
	if face==1:
		baseline[key]=bounds
	else:
		expect(bounds.distance_to(baseline[key])<.0001,"mirror "+key)
	expect(points>0 and low>-.03 and low<.065 and top<1.65,"ground "+key)
	print("SAMPLE ",key," face=",face," vertices=",points," min=",low," max=",top," nearest=",where)
	samples+=1
	positions+=points

func _initialize():run.call_deferred()

func run():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy":
		quit(2)
		return
	paused=true
	var g=load("res://main.tscn").instantiate()
	g.captures="isolated"
	root.add_child(g)
	g.captures=""
	g.cpu=false
	g._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	for role in ["oath","echo"]:
		for face in [1,-1]:
			g.swap=role=="oath"
			g._reset(true)
			g.mode="fight"
			g.banner=""
			var d=g.duel
			var attacker=d.fighters[0]
			var target=d.fighters[1]
			target.hp=1
			attacker.face=-face
			target.face=face
			attacker.x=face*.57
			target.x=-face*.57
			expect(target.id==role,"setup")
			var impact:=false
			var frames:=[22 if role=="oath" else 18,25,41]
			for t in 100:
				if t<=1:
					var key:=InputEventKey.new()
					key.physical_keycode=KEY_J
					key.keycode=KEY_J
					key.pressed=t==0
					g._input(key)
				g._physics_process(1./60.)
				g._process(1./60.)
				if target.state!="ko":continue
				impact=true
				if target.frame in frames:
					var actor=g.bodies[1]
					actor.show_pose(target,0.)
					expect(target.face==face and attacker.state=="win","verdict")
					full_skin(actor,target.frame,face)
					frames.erase(target.frame)
				if frames.is_empty():break
			expect(impact and frames.is_empty(),"missing KO "+role)
	g.free()
	print("KNOCKDOWN frames=",samples," positions=",positions," failures=",failures)
	quit(int(failures>0 or samples!=12))
