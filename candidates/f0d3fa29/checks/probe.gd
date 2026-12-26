extends SceneTree
const Shell=preload("res://visual/body.gd")
const DT=1.0/60
var g
var f:FileAccess
var peak:=0
var stale:=0
var hits:=0
var max_reads:=0
var wrong_pages:=0
var slots0=[]
var bad:=false
var old=[]
var rr:=0
var mm:={}
var flags={}
var trace:=HashingContext.new()
var mode:String

func _initialize():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy":
		quit(2)
		return
	call_deferred("run")

func check(ok:bool,s:String):
	if not ok and not bad:
		printerr("FAIL ",s)
		bad=true

func sizes():
	var pcm:=0
	for x in g.audio.bank.values(): pcm+=x.data.size()
	print("AUDIO n=",g.audio.bank.size()," bytes=",pcm," voices=",g.audio.voices.size())
	var total:=0
	var count:=0
	for node in g.stage.get_children():
		if node is MeshInstance3D:
			var mesh=node.mesh
			var v:=0
			var idx:=0
			for s in mesh.get_surface_count():
				var arrays=mesh.surface_get_arrays(s)
				v+=arrays[Mesh.ARRAY_VERTEX].size()
				if arrays[Mesh.ARRAY_INDEX]!=null: idx+=arrays[Mesh.ARRAY_INDEX].size()
			print("STAGE ",node.name," surfaces=",mesh.get_surface_count()," v=",v," ix=",idx)
			total+=v
			count+=idx
			mm[node.name]=mesh.get_instance_id()
	print("STAGE_TOTAL verts=",total," indices=",count)
	for body in g.bodies:
		var batch_info=[]
		var triangles:=0
		for b in body.batches:
			var mesh=b.mesh
			var arrays=mesh.surface_get_arrays(0)
			var n:int=arrays[Mesh.ARRAY_VERTEX].size() if arrays[Mesh.ARRAY_INDEX]==null else arrays[Mesh.ARRAY_INDEX].size()
			batch_info.append([b.instance_count,b.visible_instance_count,n])
			triangles+=b.visible_instance_count*(n/3)
		print("SHELL capacity,visible,tri_vertices ",batch_info," triangles=",triangles)
		slots0.append(str(body.slots))

func summary(tag):
	print("STATE ",tag," t=",g.elapsed," builds=",Shell.built," nodes=",get_node_count()," objects=",Performance.get_monitor(Performance.OBJECT_COUNT)," resources=",Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT)," orphan=",Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)," static=",OS.get_static_memory_usage()," bursts=",g.fx.bursts.size()," old_live=",old.filter(func(x):return x.get_ref()!=null).size())

func remember():
	for b in g.bodies:
		old.append(weakref(b))
		for x in b.batches:
			old.append(weakref(x))
			old.append(weakref(x.mesh))
		old.append(weakref(b.finish))

func flushed():
	await process_frame
	await process_frame
	var remains:=0
	for ref in old:
		if ref.get_ref()!=null: remains+=1
	check(remains==0,"retained resources "+str(remains))
	rr+=old.size()
	old.clear()

func tap(k:Key):
	var e:=InputEventKey.new()
	e.keycode=k
	e.physical_keycode=k
	e.pressed=true
	g._input(e)
	e.pressed=false
	g._input(e)

func loops():
	g.training=true
	g._start()
	await flushed()
	summary("warm")
	for i in 60:
		remember()
		var n:=Shell.built
		tap(KEY_R if i%2==0 else KEY_TAB)
		check(Shell.built==n+2,"reset")
		g._physics_process(DT)
		g._process(DT)
		g.fx._process(DT)
		await flushed()
		if (i+1)%15==0: summary("reset"+str(i+1))
	remember()
	for i in 4: tap(KEY_TAB)
	print("INPUT_BATCH taps=4 nodes_before_flush=",get_node_count()," built=",Shell.built)
	await flushed()
	summary("batch")

func frame(n:int):
	var t0:=Time.get_ticks_usec()
	var w:int=Shell.writes
	var c:int=Shell.colors
	var k:int=Shell.built
	var before:int=g.reads.size()
	var old_id:int=g.bodies[0].get_instance_id()
	var events:=[]
	for i in n:
		remember()
		g._physics_process(DT)
		if Shell.built==k: old.clear()
		for e in g.duel.events:
			if g.mode=="fight" and not g.showing:
				events.append(e.kind)
				if e.kind=="hit": hits+=1
		if Shell.built!=k or g.mode=="result": break
	var t1:=Time.get_ticks_usec()
	g._process(n*DT)
	g.stage._process(n*DT)
	g.fx._process(n*DT)
	g.hud._process(n*DT)
	var t2:=Time.get_ticks_usec()
	g.audit_drawn.emit()
	var amount:int=g.reads.size()-before
	max_reads=maxi(max_reads,amount)
	var shots=[]
	for i in range(before,g.reads.size()):
		shots.append(g.reads[i][0])
		if g.reads[i][0] in ["guide","oath","echo"] and (g.reads[i][2]!="guide" or g.reads[i][3]!=["guide","oath","echo"].find(g.reads[i][0])): wrong_pages+=1
	var active:=0
	for b in g.fx.bursts:
		if b.age<b.life: active+=1
	peak=maxi(peak,g.fx.bursts.size())
	stale=maxi(stale,g.fx.bursts.size()-active)
	for node in g.stage.get_children():
		if node is MeshInstance3D: check(mm[node.name]==node.mesh.get_instance_id(),"stage mesh")
	var state=[g.elapsed,g.mode,g.guide_page,g.clock,g.round_id,g.duel.freeze,g.duel.remaining,g.duel.events,g.camera.position,g.camera.h_offset,g.camera.v_offset,active]
	for j in 2:
		var a=g.duel.fighters[j]
		state.append([a.id,a.x,a.y,a.hp,a.last,a.state,a.frame,a.meter])
		for b in g.bodies[j].batches: check(b.visible_instance_count<=b.instance_count,"slots")
	trace.update(var_to_bytes(state))
	var output=[g.elapsed,g.mode,g.round_id,g.clock,g.duel.freeze,g.duel.fighters[0].hp,g.duel.fighters[1].hp,"+".join(events),"+".join(shots),Shell.built-k,Shell.writes-w,Shell.colors-c,g.fx.bursts.size(),active,get_node_count(),Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT),t1-t0,t2-t1]
	f.store_csv_line(PackedStringArray(output))
	if old_id!=g.bodies[0].get_instance_id():
		summary("reset-pending")
		await flushed()
		summary("reset-ok")
	if g.elapsed%500==0: summary("match")

func run():
	if Engine.max_fps!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(3)
		return
	var args=OS.get_cmdline_user_args()
	mode=args[0]
	g=load("res://main.tscn").instantiate()
	if mode!="reset":
		g.auto=true
		g.captures="cpu_only"
	root.add_child(g)
	paused=true
	trace.start(HashingContext.HASH_SHA256)
	f=FileAccess.open(args[1],FileAccess.WRITE)
	f.store_line("t,mode,round,clock,freeze,hp0,hp1,events,shots,built,writes,colors,bursts,active,nodes,resources,us_logic,us_pose")
	sizes()
	summary("start")
	if mode=="reset": await loops()
	else:
		while g.mode!="result" and g.elapsed<9000 and not bad:
			var n:=1
			if mode=="batch" and g.elapsed==16: n=4
			if mode=="batch" and g.elapsed==20: n=2
			if mode=="batch" and g.elapsed>=30 and g.reads.size()>=4: break
			if mode=="batch" and g.elapsed>=74: break
			await frame(n)
		print("REQUESTS ",g.requests)
		print("READS simulated ",g.reads)
		if mode=="match": check(g.mode=="result" and hits>0,"complete")
	summary("finish")
	print("SUMMARY mode=",mode," t=",g.elapsed," resets=",g.reset_count," released_refs=",rr," bursts=",peak," expired=",stale," max_reads=",max_reads," wrong_pages=",wrong_pages," hits=",hits," trace=",trace.finish().hex_encode()," ok=",not bad)
	f.close()
	quit(int(bad))
