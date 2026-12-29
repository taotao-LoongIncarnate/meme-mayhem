func audit(label):
	var m={"name":label,"step":scene.elapsed,"cam_offset":[scene.camera.h_offset,scene.camera.v_offset],"bounds":{},"labels":[],"sparks":[]}
	var shield={}
	var f=scene.duel.fighters[1]
	for b in scene.fx.bursts:
		if b.age>=b.life:continue
		if b.kind=="guard":
			shield=scene.fx.shield(f,b)
			m.shield_center=[shield.center.x*.8,shield.center.y*.8]
			m.shield_axes=[shield.plane.x.x*.8,shield.plane.x.y*.8,shield.plane.y.x*.8,shield.plane.y.y*.8]
			var glint=scene.fx.guard_contact(b)
			m.guard_contact=[glint.x*.8,glint.y*.8]
		if b.kind=="label":
			var box=scene.fx.label_box(b)
			m.labels.append([b.text,box.position.x*.8,box.position.y*.8,box.end.x*.8,box.end.y*.8])
		if b.kind in ["guard","hit","swing","charge"]:
			m.sparks.append([b.kind,b.get("move",""),project(b.p),b.age,b.life])
	for body in scene.bodies:
		var sk=body.skeleton
		var groups={}
		var axes={}
		var margin=INF
		var arm_margin=INF
		for deg in range(-75,76,3):
			var angle=deg_to_rad(deg)
			var normal=Vector2(cos(angle),sin(angle))
			var supports={}
			if not shield.is_empty():
				var plane=shield.plane
				supports["shield"]=(plane.origin.dot(normal)+Vector2(plane.x.dot(normal),plane.y.dot(normal)).length()+5.*shield.unit)*.8
			axes[normal]=[INF,supports]
		for node in body.meshes:
			var transforms=[]
			var names=[]
			for i in node.skin.get_bind_count():
				var n=String(node.skin.get_bind_name(i))
				var j=sk.find_bone(n) if n else node.skin.get_bind_bone(i)
				transforms.append(sk.global_transform*sk.get_bone_global_pose(j)*node.skin.get_bind_pose(i))
				names.append(String(sk.get_bone_name(j)).replace("_L",".L").replace("_R",".R"))
			for s in node.mesh.get_surface_count():
				var a=node.mesh.surface_get_arrays(s)
				var w=a[Mesh.ARRAY_WEIGHTS]
				var v=a[Mesh.ARRAY_VERTEX]
				var idx=a[Mesh.ARRAY_BONES]
				var k=int(w.size()/v.size())
				for t in v.size():
					var p=Vector3.ZERO
					var lead=""
					var weight=0.
					var mitt=0.
					for i in range(t*k,(t+1)*k):
						if w[i]<=0:continue
						p+=transforms[idx[i]]*v[t]*w[i]
						if names[idx[i]]=="glove.L":mitt=w[i]
						if w[i]>weight:
							weight=w[i]
							lead=names[idx[i]]
					var pt=scene.camera.unproject_position(p)*.8
					if not pt.is_finite() or scene.camera.is_position_behind(p):fail("skin projection");return
					var tags=["all"]
					if lead.begins_with("foot.") or lead.begins_with("toe."):tags.append("shoe"+lead.right(1))
					if lead.split(".")[0] in ["eye","brow","lid","jaw","head"]:tags.append("face")
					if lead.split(".")[0] in ["eye","brow","lid"]:tags.append("eyes")
					if lead=="prop_socket.L":tags.append("tablet")
					if lead in ["hand.R","fingers.R","thumb.R","palm_socket.R","forearm.R"]:tags.append("right_arm")
					if lead in ["hand.L","forearm.L","glove.L","fist_socket.L"]:tags.append("left_arm")
					if mitt>.0001 and mitt<.9999:tags.append("spring_blend")
					if mitt>=.9999:tags.append("glove_rigid")
					if lead=="hand.L" and mitt==0:tags.append("wrist_rigid")
					for tag in tags:
						if tag not in groups:groups[tag]=[pt.x,pt.y,pt.x,pt.y,0]
						var r=groups[tag]
						r[0]=minf(r[0],pt.x)
						r[1]=minf(r[1],pt.y)
						r[2]=maxf(r[2],pt.x)
						r[3]=maxf(r[3],pt.y)
						r[4]+=1
					if body.role=="echo" and ("face" in tags or "tablet" in tags):
						for axis in axes:
							var item=axes[axis]
							var projection=pt.dot(axis)
							if "face" in tags:
								item[0]=minf(item[0],projection)
								item[1]["back"]=maxf(item[1].get("back",-INF),projection)
							if "tablet" in tags:item[1]["front"]=minf(item[1].get("front",INF),projection)
		if body.role=="echo":
			var best=-INF
			var prop=-INF
			for axis in axes:
				var info=axes[axis]
				if not shield.is_empty():best=maxf(best,info[0]-info[1].shield)
				if "front" in info[1]:prop=maxf(prop,info[1].front-info[1].back)
			m.face_to_prop=prop
			if not shield.is_empty():m.face_to_shield=best
		else:
			m.wrist=project(body.socket("hand.L"))
			m.glove=project(body.socket("glove.L"))
			m.spring_dx=m.glove[0]-m.wrist[0]
			m.spring_m=body.socket("hand.L").distance_to(body.socket("glove.L"))
		m.bounds[body.role]=groups
	print("GEOMETRY ",JSON.stringify(m))
