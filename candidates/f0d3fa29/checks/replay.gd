extends SceneTree
# Drive the real entry point with ordinary keys. No combat state is staged.
const DT=1.0/60.0
var g
var out: FileAccess
var steps:=0
var failed:=false
var stream:=HashingContext.new()
var visits:={}
var hits:=0
var demo_guard:=false
var local_hit:=false
var practice_hit:=false
var local_air:=false
var local_guard:=false
var local_block:=false

func _initialize():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or not OS.get_cmdline_user_args().is_empty():
		quit(2)
		return
	call_deferred("run")

func verify(ok:bool,name:String):
	if not ok:
		failed=true
		printerr("FAIL ",steps," ",name)

func key(k:Key,down:bool):
	var e:=InputEventKey.new()
	e.keycode=k
	e.physical_keycode=k
	e.pressed=down
	g._input(e)

func tap(k:Key):
	key(k,true)
	key(k,false)

func advance(n:int):
	for i in n:
		g._physics_process(DT)
		g._process(DT)
		g.fx._process(DT)
		steps+=1
		var mode:String="settings" if g.settings_open else ("demo" if g.showing else ("practice" if g.training and g.mode=="fight" else g.mode))
		visits[mode]=visits.get(mode,0)+1
		var d=g.duel
		if g.showing and g.demo_blocked: demo_guard=true
		if mode=="fight" and not g.cpu:
			if d.fighters[0].y>0.0: local_air=true
			if d.fighters[1].last & 128: local_guard=true
		if mode in ["fight","practice","demo"]:
			for e in d.events:
				if e.kind=="hit":
					hits+=1
					if mode=="fight" and not g.cpu: local_hit=true
					if mode=="practice": practice_hit=true
				if e.kind=="guard" and mode=="fight" and not g.cpu: local_block=true
		var state=[steps,mode,g.cursor,g.guide_page,g.cpu,g.fast,g.focused,g.muted,g.swap,g.dummy,g.elapsed,g.clock,g.page_clock,g.round_id,g.wins,g.banner,g.held,g.edges,d.remaining,d.freeze,d.winner,d.events,g.camera.position,g.camera.rotation,g.camera.h_offset,g.camera.v_offset,g.camera.fov,g.fx.shake,g.audio._tick,g.audio._serial,g.audio._recent]
		for f in d.fighters:
			state.append([f.id,f.x,f.y,f.vy,f.face,f.hp,f.meter,f.state,f.move,f.frame,f.stun,f.timer,f.vow,f.oath,f.stock,f.plate,f.plate_x,f.combo,f.last,f.buffer,f.command,f.warning,f.info()])
		var data:=var_to_bytes(state)
		stream.update(data)
		out.store_32(data.size())
		out.store_buffer(data)

func back_to_menu():
	tap(KEY_ESCAPE)
	advance(2)
	tap(KEY_UP)
	tap(KEY_ENTER)
	advance(2)
	verify(g.mode=="menu","return")

func run():
	var folder:=ProjectSettings.globalize_path("res://").path_join("../.runs/verification").simplify_path()
	DirAccess.make_dir_recursive_absolute(folder)
	out=FileAccess.open(folder.path_join("replay.bin"),FileAccess.WRITE)
	if not out:
		quit(3)
		return
	stream.start(HashingContext.HASH_SHA256)
	g=load("res://main.tscn").instantiate()
	root.add_child(g)
	g.rng.seed=3814
	paused=true
	verify(g.settings_panel!=null and not g.auto and g.mode=="menu","normal startup")
	advance(6)
	tap(KEY_F1)
	advance(3)
	tap(KEY_RIGHT)
	advance(2)
	tap(KEY_ESCAPE)
	advance(1)
	tap(KEY_F4)
	advance(4)
	tap(KEY_ESCAPE)
	advance(1)
	tap(KEY_F2)
	advance(3)
	tap(KEY_F2)
	tap(KEY_M)
	advance(3)
	tap(KEY_M)
	tap(KEY_F3)
	tap(KEY_RIGHT)
	advance(240)
	tap(KEY_ENTER)
	advance(4)
	tap(KEY_F5)
	tap(KEY_R)
	tap(KEY_J)
	advance(35)
	tap(KEY_T)
	tap(KEY_TAB)
	advance(8)
	back_to_menu()
	tap(KEY_RIGHT)
	tap(KEY_ENTER)
	advance(68)
	verify(not g.cpu and g.mode=="fight","two players")
	key(KEY_D,true)
	key(KEY_LEFT,true)
	advance(28)
	key(KEY_D,false)
	key(KEY_LEFT,false)
	key(KEY_KP_5,true)
	tap(KEY_J)
	advance(24)
	key(KEY_KP_5,false)
	tap(KEY_J)
	advance(9)
	tap(KEY_K)
	advance(40)
	key(KEY_W,true)
	advance(4)
	key(KEY_W,false)
	advance(45)
	key(KEY_D,true)
	advance(3)
	g.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	advance(17)
	verify(g.mode=="pause" and not g.focused and g.held[0]==0,"focus")
	key(KEY_D,false)
	g.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	tap(KEY_ESCAPE)
	advance(5)
	verify(g.mode=="fight","resume")
	tap(KEY_F1)
	advance(3)
	tap(KEY_ESCAPE)
	advance(1)
	tap(KEY_ESCAPE)
	advance(8)
	back_to_menu()
	tap(KEY_LEFT)
	tap(KEY_ENTER)
	advance(66)
	verify(g.mode=="fight" and g.cpu,"cpu")
	for i in 8:
		key(KEY_D,true)
		advance(18)
		key(KEY_D,false)
		tap(KEY_J if i%2==0 else KEY_K)
		advance(30)
	verify(local_guard and local_hit and local_air and local_block and practice_hit and demo_guard,"contacts")
	verify(Engine.max_fps==60 and Engine.physics_ticks_per_second==60 and ProjectSettings.get_setting("display/window/vsync/vsync_mode")==1,"limits")
	out.close()
	print("REPLAY steps=",steps," trace=",stream.finish().hex_encode()," visits=",visits)
	print("REPLAY hits=",hits," local_hit=",local_hit," local_block=",local_block," jump=",local_air," practice_hit=",practice_hit," demo_guard=",demo_guard," ok=",not failed)
	quit(int(failed))
