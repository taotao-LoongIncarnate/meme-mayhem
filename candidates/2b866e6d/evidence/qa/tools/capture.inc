var seat_oath=0
func flip(bits):
	return (bits & ~3) | ((bits & 1)<<1) | ((bits & 2)>>1)
func sample_now():
	var cam=scene.camera
	var data=frame(scene,seat_oath,scene.elapsed,true)
	data.camera_global=mat(cam.global_transform)
	data.world_to_camera=mat(cam.get_camera_transform().affine_inverse())
	data.camera_offset=[cam.h_offset,cam.v_offset]
	data.near=cam.near
	data.far=cam.far
	data.viewport=[1600,900]
	data.output_px=[1280,720]
	data.masks=last.duplicate()
	data.combo_inputs="\n".join(history).sha256_text()
	data.clock=scene.clock
	data.mode=scene.mode
	data.round=scene.round_id
	data.events=[]
	for event in scene.duel.events:
		data.events.append([event.kind,event.i,event.get("attack","")])
	for body in scene.bodies:
		var r=data[body.role]
		var sk=body.skeleton
		r.actor_to_world=mat(body.global_transform)
		r.root_to_world=mat(body.root.global_transform)
		r.model_to_world=mat(body.imported.global_transform)
		r.local_pose={}
		r.world={}
		r.parent={}
		r.bind=[]
		r.source_bones=[]
		for k in body.bones:
			var b=body.bones[k]
			var p=sk.get_bone_parent(b)
			r.world[k]=mat(sk.global_transform*sk.get_bone_global_pose(b))
			r.local_pose[k]=mat(sk.get_bone_pose(b))
			r.parent[k]="" if p<0 else String(sk.get_bone_name(p)).replace("_L",".L").replace("_R",".R")
		for i in sk.get_bone_count():r.source_bones.append(String(sk.get_bone_name(i)))
		for node in body.meshes:
			if not node.is_visible_in_tree(): continue
			r.mesh_to_world=mat(node.global_transform)
			for i in node.skin.get_bind_count():r.bind.append(mat(node.skin.get_bind_pose(i)))
		r.pelvis=r.j["pelvis"]
	var output=OS.get_cmdline_user_args()[0].path_join("trajectory.tsv.%d.%d.json"%[scene.elapsed,seat_oath])
	var f=FileAccess.open(output,FileAccess.WRITE)
	f.store_line(JSON.stringify(data,"",true,true))
	f.close()
func go():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	dry=true
	for side in 2:
		seat_oath=side
		if not start_lane("versus"):fail("incorrect start");return
		tap(KEY_RIGHT)
		if side:tap(KEY_TAB)
		tap(KEY_ENTER)
		if scene.mode!="intro" or scene.cpu or scene.training:fail("wrong mode");return
		for i in range(1,239):
			if scene.mode=="fight":battle_input()
			else:drive(0,0)
			step()
			if scene.elapsed!=i:fail("elapsed");return
			if (i>=155 and i<=159) or (i>=234 and i<=238):sample_now()
			if i in [157,236]:await process_frame
		await process_frame
	print("BONES_OK 20")
	quit(0)
