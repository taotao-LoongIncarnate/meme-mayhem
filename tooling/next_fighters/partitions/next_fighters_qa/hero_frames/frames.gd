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
	var commands := [a,b]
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

func shot(label: String):
	if failed or label not in wanted or label in done:return
	var actors: Array = []
	for f in scene.duel.fighters:
		actors.append({"role":f.id,"hp":f.hp,"x":f.x,"y":f.y,"face":f.face,"state":f.state,"attack":f.move,"frame":f.frame,"power":f.power})
	var events: Array=[]
	if scene.mode=="fight":
		for e in scene.duel.events:
			events.append([e.kind,e.i,e.get("attack","")])
	var record: Dictionary={"name":label,"lane":lane,"step":scene.elapsed,"mode":scene.mode,"round":scene.round_id,"clock":scene.clock,"wins":scene.wins.duplicate(),"freeze":scene.duel.freeze,"players":actors,"events":events,"combo_inputs":"\n".join(history).sha256_text(),"camera":[scene.camera.position.x,scene.camera.position.y,scene.camera.position.z],"fov":scene.camera.fov}
	record["sockets_px"]={}
	for actor in scene.bodies:
		var sockets: Dictionary={}
		for bone in ["head","fist_socket.L","palm_socket.R","prop_socket.L","foot.L","foot.R"]:
			sockets[bone]=project(actor.socket(bone))
		record.sockets_px[actor.role]=sockets
	record["rail_clock"]=scene.stage.get("_clock")
	print("RECORD ",JSON.stringify(record))
	# Dummy has no readable texture. Only the Linux guest enters the readback path.
	if dry:
		await process_frame
	else:
		await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		if img==null or img.get_size()!=Vector2i(1280,720):
			fail("missing or invalid viewport "+label)
			return
		var v := img.get_pixel(0,0)
		var different := 0
		for y in range(0,720,24):
			for x in range(0,1280,24):
				if img.get_pixel(x,y)!=v: different+=1
		if different<100 or img.save_png("/tmp/"+label+".png")!=OK:
			fail("blank or unsaved "+label)
			return
		img=null
		print("VIEWPORT_READY ",label)
		await process_frame
	if record.step!=scene.elapsed or record.mode!=scene.mode:
		fail("uncontrolled simulation step")
		return
	done.append(label)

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

func play_match():
	if not start_lane("versus"):
		fail("versus assets")
		return
	tap(KEY_RIGHT)
	tap(KEY_ENTER)
	if scene.mode!="intro" or scene.cpu or scene.training:
		fail("expected menu to enter 2P match")
		return
	while scene.elapsed<2400 and not failed and done.size()<wanted.size():
		var previous:String=scene.mode
		if previous=="fight": battle_input()
		else: drive(0,0)
		step()
		if previous=="fight" and scene.mode=="fight":
			for e in scene.duel.events:
				if e.kind=="guard" and e.i==1 and scene.duel.fighters[0].move=="break" and scene.duel.fighters[1].state=="block":
					await shot("guard")
				if e.kind=="hit" and e.i==0:
					if e.get("attack","")=="rise": await shot("echo")
					if e.get("attack","")=="throw": await shot("throw")
		if scene.mode=="end" and scene.match_point and scene.clock==28 and scene.banner=="K.O.":
			await shot("ko")
		if scene.mode=="result":
			result_ticks+=1
			if result_ticks==32:
				await shot("result")
				break

func go():
	dry=DisplayServer.get_name().to_lower()=="headless"
	if Engine.max_fps!=60 or ProjectSettings.get_setting("application/run/max_fps")!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		fail("frame settings")
		return
	if not dry:
		var gpu:=RenderingServer.get_video_adapter_name()
		if OS.get_name()!="Linux" or DisplayServer.get_name().to_lower()!="x11" or not gpu.to_lower().begins_with("llvmpipe") or RenderingServer.get_current_rendering_method()!="gl_compatibility":
			fail("only CPU guest allowed")
			return
		print("CPU_DEVICE ",gpu," cap=60 vsync_requested=1 vsync_observed=",DisplayServer.window_get_vsync_mode())
	var args:=OS.get_cmdline_user_args()
	if args.size()!=1:
		fail("one list required")
		return
	wanted=args[0].split(",")
	if wanted.size()<1 or (not dry and wanted.size()>4):
		fail("invalid batch size")
		return
	for label in wanted:
		if label not in ALL or wanted.count(label)!=1:
			fail("unknown or repeated tag")
			return
	print("MODE ",DisplayServer.get_name()," dry=",dry," wanted=",wanted)
	if "menu" in wanted:
		if not start_lane("select"):
			fail("menu assets")
			return
		for j in 18:step()
		await shot("menu")
	if "opening" in wanted:
		if not start_lane("original"):
			fail("opening assets")
			return
		# Match opening.gd exactly, including the original single pose update.
		scene._start()
		for i in 64:scene._physics_process(DT)
		scene._process(DT)
		scene._sync()
		if scene.mode!="fight" or scene.elapsed!=64 or not scene.hud.visible:
			fail("invalid opening")
			return
		await shot("opening")
	if done.size()<wanted.size() and not failed:await play_match()
	if failed:return
	if done.size()!=wanted.size():
		fail("requested condition did not occur "+str(done))
		return
	print("BATCH_OK ",",".join(done))
	quit(0)

