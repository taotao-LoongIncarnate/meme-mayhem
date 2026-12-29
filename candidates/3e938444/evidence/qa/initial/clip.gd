extends SceneTree
# Project every weighted vertex of Oath's actual mesh at the opening back-vow.
const DT=1./60.
var g
var report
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
func inspect(seat,frame):
	var a=g.bodies[seat]
	var f=g.duel.fighters[seat]
	var sk=a.skeleton
	var count=0
	var outside=0
	var low=INF
	var marker=[]
	var size=root.get_visible_rect().size
	if not (a.role=="oath" and f.move=="vow" and f.oath==2 and f.frame==frame and f.face==1-2*seat and g.fast and g.mode=="fight" and size==Vector2(1600,900)):errors+=1
	for node in a.meshes:
		var transforms=[]
		var names=[]
		for i in node.skin.get_bind_count():
			var n=String(node.skin.get_bind_name(i))
			var j=sk.find_bone(n) if n else node.skin.get_bind_bone(i)
			transforms.append(sk.global_transform*sk.get_bone_global_pose(j)*node.skin.get_bind_pose(i))
			names.append(sk.get_bone_name(j))
		for s in node.mesh.get_surface_count():
			var data=node.mesh.surface_get_arrays(s)
			var w=data[Mesh.ARRAY_WEIGHTS]
			var idx=data[Mesh.ARRAY_BONES]
			var v=data[Mesh.ARRAY_VERTEX]
			var k=int(w.size()/v.size())
			for t in v.size():
				var p=Vector3.ZERO
				var influence=0.
				var tag=""
				for i in range(t*k,(t+1)*k):
					if w[i]<=0:continue
					p+=transforms[idx[i]]*v[t]*w[i]
					if w[i]>influence:
						tag=names[idx[i]]
						influence=w[i]
				var pos=g.camera.unproject_position(p)
				if not pos.is_finite() or g.camera.is_position_behind(p):errors+=1
				count+=1
				var gap=minf(pos.x,size.x-pos.x)
				if gap<0:outside+=1
				if gap<low:
					low=gap
					marker=[s,t,tag,p.x,p.y,p.z,pos.x,pos.y]
	if count!=86238:errors+=1
	report.store_csv_line(PackedStringArray([seat+1,f.face,f.x,frame,count,outside,low]+marker),"\t")
func _initialize():go.call_deferred()
func go():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	paused=true
	report=FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
	report.store_line("seat\tface\tbody_x\tframe\ttotal\toutside\tmargin_px\tsurface\tvertex\tbone\tx\ty\tz\tu\tv")
	for side in 2:
		g=load("res://main.tscn").instantiate()
		root.add_child(g)
		g._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
		if g.cpu:tap(KEY_RIGHT)
		if g.swap!=bool(side):tap(KEY_TAB)
		tap(KEY_ENTER)
		tick(64)
		var k=KEY_A if not side else KEY_RIGHT
		key(k,true)
		tap(KEY_L if not side else KEY_3)
		for frame in 11:
			tick(1)
			if not frame:key(k,false)
			inspect(side,frame)
		g.free()
		await process_frame
	report.close()
	print("CLIP samples=22 capture_errors=",errors)
	quit(int(errors>0))
