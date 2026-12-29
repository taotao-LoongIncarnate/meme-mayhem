extends SceneTree
# Real opening walk, measure the SAME skinned vertex on consecutive steps.
const DT=1./60.
var g
var out
var errors=0
var samples=0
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
func require(ok,why):
	if not ok:
		errors+=1
		printerr("FAIL ",why)

# Retain all weights, skip only points not bound to the boots at all.
func bind(actor):
	var indices=[]
	var poses=[]
	var labels=[]
	var points=[]
	var sk=actor.skeleton
	for node in actor.meshes:
		var base=indices.size()
		for i in node.skin.get_bind_count():
			var n=String(node.skin.get_bind_name(i))
			var j=sk.find_bone(n) if n else node.skin.get_bind_bone(i)
			require(j>=0,"missing bind")
			indices.append(j)
			poses.append(node.skin.get_bind_pose(i))
			labels.append(String(sk.get_bone_name(j)).replace("_L",".L").replace("_R",".R"))
		for s in node.mesh.get_surface_count():
			var a=node.mesh.surface_get_arrays(s)
			var w=a[Mesh.ARRAY_WEIGHTS]
			var idx=a[Mesh.ARRAY_BONES]
			var v=a[Mesh.ARRAY_VERTEX]
			var k=int(w.size()/v.size())
			for t in v.size():
				var leg=""
				for i in range(t*k,(t+1)*k):
					var tag=labels[base+idx[i]]
					if w[i]>0 and (tag.begins_with("toe.") or tag.begins_with("foot.")):leg=tag.right(1)
				if not leg:continue
				var parts=[]
				for i in range(t*k,(t+1)*k):
					if w[i]>0:parts.append([base+idx[i],w[i]])
				points.append([leg,s,t,v[t],parts])
	require(points.size()>0,"no sole")
	return [indices,poses,points]

func trial(role,seat,dir):
	g=load("res://main.tscn").instantiate()
	root.add_child(g)
	g._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	if g.cpu:tap(KEY_RIGHT)
	if g.swap!=((role=="echo")!=bool(seat)):tap(KEY_TAB)
	tap(KEY_ENTER)
	tick(64)
	var a=g.bodies[seat]
	var f=g.duel.fighters[seat]
	require(g.mode=="fight" and not g.cpu and not g.training and g.fast and f.id==role,"local")
	var face=f.face
	key([[KEY_A,KEY_D],[KEY_LEFT,KEY_RIGHT]][seat][int(dir*face>0)],true)
	var data=bind(a)
	var sk=a.skeleton
	var prev=PackedVector3Array()
	var last_x=f.x
	var count=0
	for step in range(1,22):
		tick(1)
		require(f.state=="walk" and f.face==face,"walking")
		var transforms=[]
		for j in data[0].size():transforms.append(sk.global_transform*sk.get_bone_global_pose(data[0][j])*data[1][j])
		var now=PackedVector3Array()
		var low={"L":INF,"R":INF}
		var grounded={}
		for i in data[2].size():
			var r=data[2][i]
			var p=Vector3.ZERO
			for part in r[4]:p+=transforms[part[0]]*r[3]*part[1]
			now.append(p)
			require(p.is_finite(),"skin")
			low[r[0]]=minf(low[r[0]],p.y)
			if step==1:continue
			var height=maxf(absf(p.y),absf(prev[i].y))
			if height<=.001 and (not grounded.has(r[0]) or height<grounded[r[0]][0]):
				grounded[r[0]]=[height,i]
		if grounded.is_empty():
			out.store_csv_line(PackedStringArray([role,seat+1,face,dir,step,f.x,f.x-last_x,low.L,low.R]),"\t")
		for leg in grounded:
			var idx=grounded[leg][1]
			var info=data[2][idx]
			var p=now[idx]
			var q=prev[idx]
			count+=1
			samples+=1
			out.store_csv_line(PackedStringArray([role,seat+1,face,dir,step,f.x,f.x-last_x,low.L,low.R,leg,info[1],info[2],q.x,q.y,q.z,p.x,p.y,p.z,(p.x-q.x)*face,a.imported.scale.x]),"\t")
		last_x=f.x
		prev=now
	require(count>0,"no support steps")
	g.free()

func _initialize():go.call_deferred()
func go():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	paused=true
	out=FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
	out.store_line("role\tseat\tface\tdir\tstep\tbody_x\tdx\tlow_L\tlow_R\tleg\tsurface\tvertex\tx0\ty0\tz0\tx1\ty1\tz1\tdx_forward\tscale_x")
	for role in ["oath","echo"]:
		for side in 2:
			for dir in [1,-1]:
				trial(role,side,dir)
				await process_frame
	out.close()
	print("STEPS trials=8 samples=",samples," failures=",errors)
	quit(int(errors>0))
