extends SceneTree
# Four one-step vows with no opponent input. Test all bones and a fixed skinned
# forearm point nearest its rest-pose pivot. Compare against the other three vows.
const DT=1./60.
var g
var file
var errors=0
func key(k,on):
	var e=InputEventKey.new()
	e.keycode=k
	e.physical_keycode=k
	e.pressed=on
	g._input(e)
func tap(k):
	key(k,true)
	key(k,false)
func tick(n):
	for i in n:
		g._physics_process(DT)
		g._process(DT)
		g.fx._process(DT)
func expect(ok,reason):
	if not ok:
		errors+=1
		printerr("FAIL ",reason)

func bind(body):
	var sk=body.skeleton
	var fore=body.bones["forearm.R"]
	var point=[]
	var best=INF
	for node in body.meshes:
		var ids=[]
		var local=[]
		for i in node.skin.get_bind_count():
			var n=String(node.skin.get_bind_name(i))
			var j=sk.find_bone(n) if n else node.skin.get_bind_bone(i)
			ids.append(j)
			local.append(node.skin.get_bind_pose(i))
		for s in node.mesh.get_surface_count():
			var a=node.mesh.surface_get_arrays(s)
			var w=a[Mesh.ARRAY_WEIGHTS]
			var idx=a[Mesh.ARRAY_BONES]
			var v=a[Mesh.ARRAY_VERTEX]
			var k=int(w.size()/v.size())
			for t in v.size():
				for i in range(t*k,(t+1)*k):
					if w[i]<.99 or ids[idx[i]]!=fore:continue
					var radius=(local[idx[i]]*v[t]).length()
					if radius>=best:continue
					best=radius
					var parts=[]
					for j in range(t*k,(t+1)*k):
						if w[j]>0:parts.append([ids[idx[j]],local[idx[j]]*v[t],w[j]])
					point=[s,t,parts]
	expect(not point.is_empty(),"forearm point")
	return point

func trial(side,direction):
	g=load("res://main.tscn").instantiate()
	root.add_child(g)
	g._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	if g.cpu:tap(KEY_RIGHT)
	if g.swap!=bool(side):tap(KEY_TAB)
	tap(KEY_ENTER)
	tick(64)
	var a=g.bodies[side]
	var f=g.duel.fighters[side]
	var sk=a.skeleton
	var point=bind(a)
	expect(g.mode=="fight" and g.fast and not g.cpu and f.id=="oath","local")
	var k=[[0,KEY_D,KEY_A,KEY_S],[0,KEY_LEFT,KEY_RIGHT,KEY_DOWN]][side][direction]
	if k:key(k,true)
	tap(KEY_L if not side else KEY_3)
	var prev=[]
	for frame in 11:
		tick(1)
		if not frame and k:key(k,false)
		expect(f.frame==frame and f.move=="vow" and direction==f.oath and g.duel.freeze==0,"input")
		var p=Vector3.ZERO
		for part in point[2]:p+=sk.global_transform*sk.get_bone_global_pose(part[0])*part[1]*part[2]
		var elbow=a.socket("forearm.R")
		var shoulder=a.socket("upper_arm.R")
		var hand=a.socket("hand.R")
		var screen=g.camera.unproject_position(p)
		expect(p.is_finite() and screen.is_finite(),"skin")
		var det=0.
		for j in sk.get_bone_count():
			var m=sk.get_bone_global_pose(j)
			det=maxf(det,absf(m.basis.determinant()-1.))
			expect(m.is_finite() and det<.002,"bone")
		file.store_csv_line(PackedStringArray([side+1,f.face,direction,frame,f.x,elbow.x,elbow.y,elbow.z,point[0],point[1],p.x,p.y,p.z,screen.x,screen.y,elbow.distance_to(shoulder),elbow.distance_to(hand),det,elbow.distance_to(prev[0]) if frame else 0.,hand.distance_to(prev[1]) if frame else 0.,p.distance_to(prev[2]) if frame else 0.,screen.distance_to(prev[3]) if frame else 0.]),"\t")
		prev=[elbow,hand,p,screen]
	g.free()
func _initialize():go.call_deferred()
func go():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	paused=true
	file=FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
	file.store_line("seat\tface\tvow\tframe\tbody_x\telbow_x\telbow_y\telbow_z\tsurface\tvertex\tx\ty\tz\tu\tv\tupper_m\tfore_m\tdet_error\telbow_step_m\thand_step_m\tmesh_step_m\tmesh_step_px")
	for side in 2:
		for direction in 4:
			trial(side,direction)
			await process_frame
	file.close()
	print("VOWS trials=8 frames=88 failures=",errors)
	quit(int(errors>0))
