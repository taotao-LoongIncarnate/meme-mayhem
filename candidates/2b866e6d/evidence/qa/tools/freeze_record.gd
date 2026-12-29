extends RefCounted
static func mat(t):
	return [t.basis.x.x,t.basis.y.x,t.basis.z.x,t.origin.x,t.basis.x.y,t.basis.y.y,t.basis.z.y,t.origin.y,t.basis.x.z,t.basis.y.z,t.basis.z.z,t.origin.z]

static func snapshot(actor,f,cam,full=false):
	var sk=actor.skeleton
	var mats=[]
	var names=[]
	for node in actor.meshes:
		if not node.is_visible_in_tree():continue
		for i in node.skin.get_bind_count():
			var n=String(node.skin.get_bind_name(i))
			var j=sk.find_bone(n) if n else node.skin.get_bind_bone(i)
			mats.append(mat(sk.global_transform*sk.get_bone_global_pose(j)*node.skin.get_bind_pose(i)))
			names.append(String(sk.get_bone_name(j)).replace("_L",".L").replace("_R",".R"))
	var r={"role":actor.role,"state":f.state,"frame":f.frame,"move":f.move,"hp":f.hp,"ex":f.enhanced,"face":f.face,"x":f.x,"y":f.y,"m":mats,"names":names,"j":{}}
	for k in actor.bones:
		var pos=actor.socket(k)
		var xy=cam.unproject_position(pos)*.8
		r.j[k]=[pos.x,pos.y,pos.z,xy.x,xy.y]
	if full:
		r.skeleton_to_world=mat(sk.global_transform)
		r.pose={}
		r.rest={}
		for k in actor.bones:
			r.pose[k]=mat(sk.get_bone_global_pose(actor.bones[k]))
			r.rest[k]=mat(sk.get_bone_global_rest(actor.bones[k]))
	return r

static func frame(game,side,step,full=false):
	var data={"step":step,"oath_seat":side,"freeze":game.duel.freeze,"gap":absf(game.duel.fighters[0].x-game.duel.fighters[1].x),"camera":mat(game.camera.get_camera_transform()),"fov":game.camera.fov}
	for i in 2:
		var a=game.bodies[i]
		data[a.role]=snapshot(a,game.duel.fighters[i],game.camera,full)
	return data

static func save(game,side,step):
	var path=OS.get_cmdline_user_args()[0]+".%d.%d.json"%[step,side]
	var file=FileAccess.open(path,FileAccess.WRITE)
	file.store_line(JSON.stringify(frame(game,side,step,true),"",true,true))
	file.close()
