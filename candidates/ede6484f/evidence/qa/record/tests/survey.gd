extends SceneTree
# Isolate entry, continuous action, cancellation and unpause. No game state injection.
const DT=1./60.
const PAD=[[KEY_A,KEY_D,KEY_W,KEY_S,KEY_J,KEY_K,KEY_L,KEY_I],[KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN,KEY_1,KEY_2,KEY_3,KEY_5]]
var h
var masks=[0,0]
var problems=0
var held_steps=0
var count=0
var file
var paused_file
var label=""
func check(ok,msg):
	if not ok:
		problems+=1
		if problems<16:printerr("FAIL ",label," ",msg)
func key(k,on):
	var e=InputEventKey.new()
	e.keycode=k
	e.physical_keycode=k
	e.pressed=on
	h._input(e)
func tap(k):
	key(k,true)
	key(k,false)
func send(side,a,b):
	var target=[a,b] if side==0 else [b,a]
	for press in [false,true]:
		for ix in 2:
			for bit in 8:
				if ((masks[ix]^target[ix])&(1<<bit)) and bool(target[ix]&(1<<bit))==press:key(PAD[ix][bit],press)
	masks=target
func step(visual=true):
	h._physics_process(DT)
	if visual:h._process(DT)
	h.fx._process(DT)

static func rb_mat(t):
	return [t.basis.x.x,t.basis.y.x,t.basis.z.x,t.origin.x,t.basis.x.y,t.basis.y.y,t.basis.z.y,t.origin.y,t.basis.x.z,t.basis.y.z,t.basis.z.z,t.origin.z]

static func rb_snapshot(actor,f,cam,full=false):
	var sk=actor.skeleton
	var mats=[]
	var names=[]
	for node in actor.meshes:
		if not node.is_visible_in_tree():continue
		for i in node.skin.get_bind_count():
			var n=String(node.skin.get_bind_name(i))
			var j=sk.find_bone(n) if n else node.skin.get_bind_bone(i)
			mats.append(rb_mat(sk.global_transform*sk.get_bone_global_pose(j)*node.skin.get_bind_pose(i)))
			names.append(String(sk.get_bone_name(j)).replace("_L",".L").replace("_R",".R"))
	var r={"role":actor.role,"state":f.state,"frame":f.frame,"move":f.move,"hp":f.hp,"ex":f.enhanced,"face":f.face,"x":f.x,"y":f.y,"m":mats,"names":names,"j":{}}
	for k in actor.bones:
		var pos=actor.socket(k)
		var xy=cam.unproject_position(pos)*.8
		r.j[k]=[pos.x,pos.y,pos.z,xy.x,xy.y]
	if full:
		r.skeleton_to_world=rb_mat(sk.global_transform)
		r.pose={}
		r.rest={}
		for k in actor.bones:
			r.pose[k]=rb_mat(sk.get_bone_global_pose(actor.bones[k]))
			r.rest[k]=rb_mat(sk.get_bone_global_rest(actor.bones[k]))
	return r

static func rb_frame(game,side,step,full=false):
	var data={"step":step,"oath_seat":side,"freeze":game.duel.freeze,"gap":absf(game.duel.fighters[0].x-game.duel.fighters[1].x),"camera":rb_mat(game.camera.get_camera_transform()),"fov":game.camera.fov}
	for i in 2:
		var a=game.bodies[i]
		data[a.role]=rb_snapshot(a,game.duel.fighters[i],game.camera,full)
	return data

func rb_full(scene,seat_oath):
	var cam=scene.camera
	var data=rb_frame(scene,seat_oath,tick_id,true)
	data.camera_global=rb_mat(cam.global_transform)
	data.world_to_camera=rb_mat(cam.get_camera_transform().affine_inverse())
	data.camera_offset=[cam.h_offset,cam.v_offset]
	data.near=cam.near
	data.far=cam.far
	data.viewport=[1600,900]
	data.output_px=[1280,720]
	data.masks=masks.duplicate()
	data.combo_inputs=JSON.stringify(rb_tape).sha256_text()
	data.clock=scene.clock
	data.mode=scene.mode
	data.round=scene.round_id
	data.events=[]
	for event in scene.duel.events:
		data.events.append([event.kind,event.i,event.get("attack","")])
	for body in scene.bodies:
		var r=data[body.role]
		var sk=body.skeleton
		r.actor_to_world=rb_mat(body.global_transform)
		r.root_to_world=rb_mat(body.root.global_transform)
		r.model_to_world=rb_mat(body.imported.global_transform)
		r.local_pose={}
		r.world={}
		r.parent={}
		r.bind=[]
		r.source_bones=[]
		for k in body.bones:
			var b=body.bones[k]
			var p=sk.get_bone_parent(b)
			r.world[k]=rb_mat(sk.global_transform*sk.get_bone_global_pose(b))
			r.local_pose[k]=rb_mat(sk.get_bone_pose(b))
			r.parent[k]="" if p<0 else String(sk.get_bone_name(p)).replace("_L",".L").replace("_R",".R")
		for i in sk.get_bone_count():r.source_bones.append(String(sk.get_bone_name(i)))
		for node in body.meshes:
			if not node.is_visible_in_tree(): continue
			r.mesh_to_world=rb_mat(node.global_transform)
			for i in node.skin.get_bind_count():r.bind.append(rb_mat(node.skin.get_bind_pose(i)))
		r.pelvis=r.j["pelvis"]
	return data


# Captures only in the secondary headless job. Never changes position, status or pose.
var poses_dir
var traces
var written=0
var wall_hits=0
var low_fails=0
var low_peak=0.0
var rb_tape=[]
var tick_id=0
func save_pose(name,seat,idx,edges):
	tick_id=idx
	var doc=rb_full(h,seat)
	doc.input_edges=edges
	doc.combo_inputs="\n".join(edges).sha256_text()
	doc.battle_step=h.clock
	doc.output_px=[1280,720]
	doc.viewport=[1600,900]
	doc.case_id=name
	var dest=poses_dir.path_join("%s.%d.%d.json"%[name,idx,seat])
	var stream=FileAccess.open(dest,FileAccess.WRITE)
	stream.store_line(JSON.stringify(doc,"",true,true))
	stream.close()
	written+=1
func survey_scene(side):
	h=load("res://main.tscn").instantiate()
	root.add_child(h)
	h.rng.seed=3814
	h.set_process(false)
	h.set_physics_process(false)
	h.set_process_input(false)
	for node in [h.stage,h.fx,h.hud,h.overlay]:node.set_process(false)
	h._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	if h.cpu:tap(KEY_RIGHT)
	if h.swap!=bool(side):tap(KEY_TAB)
	tap(KEY_ENTER)
	masks=[0,0]
	check(h.mode=="intro" and h.fast and not h.training and not h.cpu,"intro")
func survey_bout(side,kind,n):
	survey_scene(side)
	for j in 64:step(j==63)
	var f=h.duel.fighters[side]
	var g=h.duel.fighters[1-side]
	check(f.id=="oath" and g.id=="echo" and h.mode=="fight","roles")
	var front=2 if not side else 1
	var back=3-front
	var wall=kind in ["wall","lightnext","sweepnext"]
	var chain=kind in ["pledge","rush"]
	var tag=kind+"_"+str(n)
	var edges=[]
	var prev=[]
	var end=226 if wall else (208 if chain else 150+n+(5 if kind=="lightlow" else 36))
	for idx in range(1,end+1):
		var x=0
		var y=0
		if idx<=150:
			x=front
			y=front
		elif idx<=150+n:x=back
		elif wall:
			y=128
			if idx==151:x=front|32
			if idx==195 and kind!="wall":x=16 if kind=="lightnext" else 40
		elif chain:
			if idx==157:x=16
			if idx==164:x=32
			if idx==181:x=64 if kind=="pledge" else 192|front
			if idx>=163:y=128
		else:
			if idx==151+n:x=40 if kind=="sweepguard" else 16
			y=136 if kind=="lightlow" else 128
		if masks[side]!=x or masks[1-side]!=y:edges.append("%d,%d,%d"%[idx,x if side==0 else y,y if side==0 else x])
		send(side,x,y)
		var locked=h.duel.freeze>0
		step()
		if idx<150+n:continue
		var pts=[]
		var deltas=[]
		for seat in [side,1-side]:
			for limb in ["forearm.L","forearm.R","fist_socket.L","palm_socket.R"]:
				var pt=h.bodies[seat].socket(limb)
				var rel=pt-h.bodies[seat].global_position
				var px=h.camera.unproject_position(pt)*.8
				var j=pts.size()
				var d=0. if prev.is_empty() else 1000.*rel.distance_to(prev[j][0])
				var uv=0. if prev.is_empty() else px.distance_to(prev[j][1])
				if locked and not prev.is_empty():check(d<.001,"survey freeze drift")
				pts.append([rel,px])
				deltas.append([d,uv,rel.x,rel.y,rel.z,px.x,px.y])
		if kind=="lightlow" and idx==151+n:
			var jump=deltas[5][0]
			check(f.move=="light" and f.frame==0 and g.state=="lowguard","low entry")
			if jump>400.:low_fails+=1
			low_peak=maxf(low_peak,jump)
		prev=pts
		var marks=[]
		if not locked:
			for ev in h.duel.events:marks.append([ev.kind,ev.i])
		var save=false
		if wall:
			save=idx>=184
			if idx==171:check(f.move=="throw" and f.frame==10,"throw")
			if idx==195:check(f.state==("idle" if kind=="wall" else ("light" if kind=="lightnext" else "sweep")),"after throw")
		elif chain:
			save=idx>=182 and idx<=(205 if kind=="pledge" else 196)
			if idx==186:check(f.move==("vow" if kind=="pledge" else "rush") and f.frame==0,"cancel")
		elif kind=="lightlow":save=n in [0,1,20] and idx<=152+n
		else:save=idx>=171 and idx<=181
		if save:save_pose(tag,side,idx,edges)
		traces.store_line(JSON.stringify([kind,side,n,idx,masks,absf(f.x-g.x),f.state,f.move,f.frame,g.state,g.frame,g.hp,h.duel.freeze,locked,marks,deltas,save],"",false,true))
	h.free()
func survey():
	poses_dir=OS.get_cmdline_user_args()[0].path_join("poses")
	check(DirAccess.make_dir_recursive_absolute(poses_dir)==OK,"poses folder")
	traces=FileAccess.open(poses_dir.path_join("trace.jsonl"),FileAccess.WRITE)
	for seat in 2:
		for name in ["wall","lightnext","sweepnext","pledge","rush","lightguard","sweepguard"]:
			survey_bout(seat,name,6 if name in ["pledge","rush"] else (15 if name in ["lightguard","sweepguard"] else 0))
			await process_frame
		for n in 21:
			survey_bout(seat,"lightlow",n)
			if n%3==0:await process_frame
	traces.close()
	print("SURVEY poses=",written," capture_errors=",problems," low_over400=",low_fails," peak_mm=",low_peak)

func _initialize():call_deferred("collect_missing")
func collect_missing():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	paused=true
	await survey()
	check(written==398,"capture coverage")
	quit(int(problems>0))
