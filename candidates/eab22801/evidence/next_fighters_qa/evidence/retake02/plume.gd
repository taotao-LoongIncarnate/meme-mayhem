extends SceneTree
# Observe live match, including the entire burst lifetime. No writing to Duel.
const FX = preload("res://visual/sparks.gd")
const DT = 1./60.
var g
var report
var failures:=0
var draws:=0
func expect(ok,why):
	if not ok:
		failures+=1
		printerr("FAIL ",why)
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
func seen():
	draws+=1
func observe(side,walk,guard):
	g=load("res://main.tscn").instantiate()
	root.add_child(g)
	g._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	g.fx.draw.connect(seen)
	g.rng.seed=3814
	if g.cpu:tap(KEY_RIGHT)
	if g.swap!=(side==0):tap(KEY_TAB)
	tap(KEY_ENTER)
	tick(64)
	expect(g.mode=="fight" and not g.cpu and not g.training and g.fast,"local play")
	var forward=KEY_D if side==0 else KEY_LEFT
	if guard:key(KEY_5 if side==0 else KEY_I,true)
	key(forward,true)
	tick(walk)
	key(forward,false)
	tap(KEY_K if side==0 else KEY_2)
	tick(10)
	var seen_steps:=0
	var until:=0
	var life:=0.
	var face=1 if side==0 else -1
	var tag=str([side,walk,guard])
	for elapsed in 22:
		tick(1)
		var f=g.duel.fighters[side]
		var t=g.duel.fighters[1-side]
		var b={}
		for item in g.fx.bursts:
			if item.kind in ["hit","guard"] and item.age<item.life:
				expect(b.is_empty(),"duplicate "+tag)
				b=item
		if elapsed==0:
			expect(f.frame==10 and f.move=="upper" and f.face==face and f.id=="echo","frame "+tag)
			until=g.duel.freeze
			if walk>=27:
				expect(not b.is_empty() and (t.state=="block" if guard else t.hp<100),"event "+tag)
				life=b.get("life",0.)
		var active=walk>=27 and (elapsed+1)*DT<life
		expect(active==(not b.is_empty()),"lifetime "+tag+" "+str(elapsed))
		if b.is_empty():
			if elapsed==0:report.store_csv_line(PackedStringArray([side+1,face,walk,guard,walk+11,f.frame,g.duel.freeze,"whiff"]),"\t")
			continue
		expect(b.get("plume",false) and b.get("move","")=="upper" and b.kind==("guard" if guard else "hit") and b.i==1-side,"plume "+tag)
		if not b.has("tip"):continue
		var palm=g.camera.unproject_position(g.bodies[side].socket("palm_socket.R"))
		var origin=g.camera.unproject_position(b.tip)
		var end=g.camera.unproject_position(b.p)
		var spark=g.fx.guard_contact(b) if guard else end
		var fade=1.-smoothstep(b.linger,b.life,b.age)
		expect(origin.distance_to(end)>=2. and fade>0.,"visible span "+tag)
		if elapsed<=until:
			expect(palm.distance_to(origin)<.01 and fade==1. and f.frame==10,"freeze "+tag)
		var unit=b.power*clampf(6./g.camera.position.z,.63,1.28)
		for lane in [-1.,0.,1.]:
			var curve=FX.plume_curve(origin,end,unit,lane)
			expect(curve.size()==15 and curve[0].distance_to(origin)<.01 and curve[-1].distance_to(end)<.01,"ends "+tag)
			for point in curve:expect(point.is_finite(),"bad curve "+tag)
		seen_steps+=1
		var pre=draws
		await process_frame
		await process_frame
		report.store_csv_line(PackedStringArray([side+1,face,walk,guard,walk+11+elapsed,f.frame,g.duel.freeze,b.kind,b.age,fade,origin.x,origin.y,end.x,end.y,spark.x,spark.y,palm.x,palm.y,palm.distance_to(origin),end.distance_to(spark),origin.distance_to(end),draws-pre]),"\t")
	expect((seen_steps>0)==(walk>=27),"coverage "+tag)
	g.free()
func _initialize():go.call_deferred()
func go():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	paused=true
	report=FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
	report.store_line("seat\tface\twalk\tguard\ttick\tframe\tfreeze\tkind\tage\tfade\tstart_x\tstart_y\tend_x\tend_y\tspark_x\tspark_y\tpalm_x\tpalm_y\tstart_gap\tend_gap\tlength\tdraws")
	for side in 2:
		for guard in [false,true]:
			for walk in [26,27,28,35]:
				await observe(side,walk,guard)
	report.close()
	print("PLUME trials=16 draws=",draws," failures=",failures)
	quit(int(failures>0))
