extends SceneTree
# Invoked as an external SceneTree, never attached to a gameplay node.
const DT := 1.0 / 60.0
const KEYS := [[KEY_A,KEY_D,KEY_W,KEY_S,KEY_J,KEY_K,KEY_L,KEY_I],
	[KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN,KEY_1,KEY_2,KEY_3,KEY_5]]
const ALL := ["menu","opening","guard","echo","throw","ko","result"]
var wanted := PackedStringArray()
var done := PackedStringArray()
var scene
var dry := false
var last := [0,0]
var history := PackedStringArray()
var lane := ""
var failed := false
var result_ticks := 0


func _initialize():
	go.call_deferred()

func fail(why: String):
	failed = true
	push_error(why)
	quit(42)

func start_lane(name: String) -> bool:
	if scene:
		root.remove_child(scene)
		scene.queue_free()
	lane = name
	last = [0,0]
	history.clear()
	scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	if not scene.fast or not scene.hud or scene.bodies.size()!=2 or scene.stage.name!=&"LanternQuay":
		return false
	scene.rng.seed = 3814
	# Explicitly own the engine callbacks. No automatic tick can slip between pictures.
	scene.set_process(false)
	scene.set_physics_process(false)
	scene.set_process_input(false)
	for node in [scene.stage, scene.fx, scene.hud, scene.overlay]:
		node.set_process(false)
	for actor in scene.bodies:
		if actor.error!="" or not actor.skeleton or not actor.imported or actor.meshes.is_empty():
			return false
		print("ACTOR ",actor.role," bones=",actor.skeleton.get_bone_count()," meshes=",actor.meshes.size())
	return scene.bodies[0].role=="oath" and scene.bodies[1].role=="echo" and scene.mode=="menu"

func key(code: int, down: bool):
	var e:=InputEventKey.new()
	e.physical_keycode=code
	e.keycode=code
	e.pressed=down
	scene._input(e)

func tap(code: int):
	key(code,true)
	key(code,false)

func drive(a: int,b: int):
	var commands := [a,b] if seat_oath==0 else [flip(b),flip(a)]
	if commands==last: return
	for press in [false,true]:
		for seat in 2:
			for bit in 8:
				var flag:=1<<bit
				if (last[seat]^commands[seat]) & flag and bool(commands[seat]&flag)==press:
					key(KEYS[seat][bit],press)
	var edge := "%s,%d,%d,%d" % [lane,scene.elapsed+1,a,b]
	history.append(edge)
	print("INPUT ",edge)
	last=commands

func step():
	scene._physics_process(DT)
	scene._process(DT)
	for node in [scene.stage,scene.fx,scene.hud,scene.overlay]:
		if node.has_method("_process"): node._process(DT)
		node.set_process(false)

# Normalized pinhole projection at capture size. Includes real camera offsets.
func project(world: Vector3) -> Array:
	var local: Vector3 = scene.camera.get_camera_transform().affine_inverse()*world
	var factor: float = 360.0/(-local.z*tan(deg_to_rad(scene.camera.fov)*0.5))
	return [snappedf(640.0+local.x*factor,0.01),snappedf(360.0-local.y*factor,0.01)]

func battle_input():
	var a=scene.duel.fighters[0]
	var b=scene.duel.fighters[1]
	var t:int=scene.clock+1
	var gap:float=absf(b.x-a.x)
	var left:int=1 if b.face<0 else 2
	if scene.round_id==1 and t<=210:
		# Retake02 'guard,echo' only. 2.577 m at contact. First fight tick = step 65.
		if t<=10: drive(2,1)
		elif t<=16: drive(1,2)
		elif t==17: drive(1,0)
		elif t==26: drive(64,0)
		elif t>=74 and t<=105: drive(192 if t==81 else 0,128)
		elif t>=138 and t<154: drive(0,1)
		elif t==165: drive(0,72)
		else: drive(0,0)
		return
	# A local player walks into throw range. Never edit HP, stun, resource or time.
	if b.move!="" or b.stun>0 or scene.duel.freeze>0:
		drive(0,0)
	elif gap>1.00:
		drive(0,left)
	elif a.stun or a.y>0.0 or a.invul or last[1]&32:
		drive(0,0)
	else:
		drive(0,left|32)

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
