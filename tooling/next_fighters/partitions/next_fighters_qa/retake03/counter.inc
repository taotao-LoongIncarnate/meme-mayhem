# Inserted after the unmodified fighter_replay.gd::review implementation.
var trace_file
var cover_file
var last_elbows={}
func cover_sample(body,seat,step):
	var sk=body.skeleton
	var pts={"glove":[],"head":[],"eyes":[],"jaw":[]}
	var depth={}
	var view=game.camera.get_camera_transform().affine_inverse()
	for node in body.meshes:
		var mats=[]
		var names=[]
		for i in node.skin.get_bind_count():
			var n=String(node.skin.get_bind_name(i))
			var j=sk.find_bone(n) if n else node.skin.get_bind_bone(i)
			mats.append(sk.global_transform*sk.get_bone_global_pose(j)*node.skin.get_bind_pose(i))
			names.append(String(sk.get_bone_name(j)).replace("_L",".L").replace("_R",".R"))
		for s in node.mesh.get_surface_count():
			var a=node.mesh.surface_get_arrays(s)
			var v=a[Mesh.ARRAY_VERTEX]
			var ids=a[Mesh.ARRAY_BONES]
			var weights=a[Mesh.ARRAY_WEIGHTS]
			var slots=int(weights.size()/v.size())
			for t in v.size():
				var p=Vector3.ZERO
				var lead=""
				var top=0.
				for k in range(t*slots,(t+1)*slots):
					if weights[k]<=0:continue
					p+=mats[ids[k]]*v[t]*weights[k]
					if weights[k]>top:
						top=weights[k]
						lead=names[ids[k]]
				var tag=""
				if lead=="glove.L" and top>=.9999:tag="glove"
				elif lead in ["eye.L","eye.R","lid.L","lid.R","brow.L","brow.R"]:tag="eyes"
				elif lead in ["head","jaw"]:tag=lead
				else:continue
				var pos=game.camera.unproject_position(p)*.8
				var d=-(view*p).z
				if not pos.is_finite() or d<=0:push_error("bad glove projection");return
				pts[tag].append(pos)
				if tag not in depth:depth[tag]=[d,d]
				depth[tag]=[minf(depth[tag][0],d),maxf(depth[tag][1],d)]
	for tag in ["glove","eyes","head","jaw"]:
		var hull=Geometry2D.convex_hull(PackedVector2Array(pts[tag]))
		var xy=[]
		for point in hull:xy.append([point.x,point.y])
		cover_file.store_line(JSON.stringify([seat+1,step,tag,pts[tag].size(),depth.get(tag,[]),xy]))

func observe_arm(seat,step):
	if step==1:last_elbows.clear()
	for slot in 2:
		var f=game.duel.fighters[slot]
		var body=game.bodies[slot]
		if body.role=="oath" and step>=1086 and step<=1090:cover_sample(body,seat,step)
		for suffix in [".L",".R"]:
			var key=body.role+suffix
			var p=body.socket("forearm"+suffix)
			var root_p=p-body.global_position
			var wrist=body.socket("hand"+suffix)
			var values=[seat+1,step,body.role,suffix,f.face,f.state,f.move,f.frame,game.duel.freeze,f.x,f.y,p.x,p.y,p.z,wrist.x,wrist.y,wrist.z]
			var old=last_elbows.get(key,[p,root_p,wrist])
			values.append_array([1000.*p.distance_to(old[0]),1000.*root_p.distance_to(old[1]),1000.*wrist.distance_to(old[2])])
			last_elbows[key]=[p,root_p,wrist]
			trace_file.store_csv_line(PackedStringArray(values),"\t")

func _initialize():begin_trace.call_deferred()
func begin_trace():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	paused=true
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://").path_join("../.runs/verification"))
	trace_file=FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
	cover_file=FileAccess.open(OS.get_cmdline_user_args()[0].get_base_dir().path_join("cover.jsonl"),FileAccess.WRITE)
	trace_file.store_line("oath_seat\tstep\trole\tarm\tface\tstate\tmove\tframe\tfreeze\tbody_x\tbody_y\tex\tey\tez\twx\twy\twz\telbow_mm\trelative_mm\twrist_mm")
	var result=review(self)
	trace_file.close()
	cover_file.close()
	quit(int(result!=0))
