extends SceneTree
# Compile the delivered unified diff in memory against either unmodified snapshot.
# Never add Main to the tree, run _ready on it or start a graphical scene.
var checks:=0
var failed:=0
var base:String=OS.get_cmdline_user_args()[0]

func check(ok:bool,label:String):
	checks+=1
	if not ok:
		failed+=1
		printerr("FAIL ",label)

func patched_main() -> String:
	var content:=FileAccess.get_file_as_string("res://main.gd").replace("\r","")
	var patch:=FileAccess.get_file_as_string(base.path_join("candidate/main.patch")).replace("\r","")
	for chunk in patch.split("\n@@ "):
		if chunk.begins_with("---"): continue
		var old:=""
		var replacement:=""
		for line in chunk.substr(chunk.find("\n")+1).split("\n"):
			if line.is_empty(): continue
			if line.left(1) in ["-"," "]: old+=line.substr(1)+"\n"
			if line.left(1) in ["+"," "]: replacement+=line.substr(1)+"\n"
		check(content.count(old)==1,"patch context")
		content=content.replace(old,replacement)
	return content.replace("res://visual/sound.gd",base.path_join("candidate/visual/sound.gd"))

func key(main, code:int):
	var event:=InputEventKey.new()
	event.keycode=code
	event.pressed=true
	main._input(event)
	event.pressed=false
	main._input(event)

func _init():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy":
		quit(2)
		return
	var script=GDScript.new()
	script.source_code=patched_main()
	if script.reload()!=OK:
		quit(3)
		return
	var m=script.new()
	m.audio._ready()
	m._reset(false)
	key(m,KEY_DOWN)
	check(m.audio._serial.get("click")==1 and m.cursor==1,"menu")
	key(m,KEY_F3)
	for n in 230: m._show_step()
	check(m.audio._tick==230 and m.audio._serial.has("hit"),"showcase oath")
	key(m,KEY_RIGHT)
	for n in 234: m._show_step()
	check(m.audio._serial.has("flurry") and m.audio._serial.has("guard") and m.demo_blocked,"showcase echo")
	key(m,KEY_ESCAPE)
	check(m.mode=="menu" and m.audio._tick==0,"back clears combat")
	m.training=true
	m._start()
	key(m,KEY_J)
	for n in 7: m._physics_process(1.0/60)
	check(m.audio._serial.get("jab")==1 and m.audio._tick==7,"single impact")
	key(m,KEY_ESCAPE)
	check(m.mode=="pause" and m.audio._tick==0 and m.audio._serial.is_empty(),"pause flush")
	for n in 35: m._physics_process(1.0/60)
	check(m.audio._tick==0 and m.audio._serial.is_empty(),"paused ticks silent")
	key(m,KEY_ESCAPE)
	for n in 13: m._physics_process(1.0/60)
	check(not m.audio._serial.has("jab"),"no replay")
	key(m,KEY_M)
	check(m.muted and m.audio._silent() and m.audio._tick==0,"mute flush")
	key(m,KEY_M)
	check(not m.muted and not m.audio._silent(),"unmute")
	key(m,KEY_R)
	check(m.audio._tick==0,"reset")
	for voice in m.audio.voices: check(not voice.playing,"dummy idle")
	m.fx.free()
	m.overlay.free()
	m.audio.free()
	m.camera.free()
	m.free()
	print("HOOKS checks=",checks," failures=",failed)
	quit(int(failed>0))
