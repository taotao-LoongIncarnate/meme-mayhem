extends SceneTree
## Exercise the real scene and event order with the silent driver only.
var checks:=0
var failed:=0
var main
var sound

func check(ok:bool,label:String):
	checks+=1
	if not ok:
		failed+=1
		printerr("FAIL ",label)

func tap(code:int):
	var event:=InputEventKey.new()
	event.keycode=code
	event.physical_keycode=code
	event.pressed=true
	main._input(event)
	event.pressed=false
	main._input(event)

func ticks(n:int):
	for i in n: main._physics_process(1.0/60)

func _initialize():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy":
		quit(2)
		return
	call_deferred("run")

func run():
	main=load("res://main.tscn").instantiate()
	root.add_child(main)
	main.set_physics_process(false)
	sound=main.audio
	var panel=main.settings_panel
	var folder:=ProjectSettings.globalize_path("res://").path_join("../.runs/verification").simplify_path()
	DirAccess.make_dir_recursive_absolute(folder)
	panel.storage_path=folder.path_join("audio-options-%d.json"%Time.get_ticks_usec())
	check(sound.voices.size()==10 and sound.bank.size()==22,"startup bank and voices")
	tap(KEY_DOWN)
	check(sound._serial.get("click")==1 and main.cursor==1,"menu click")
	tap(KEY_F3)
	ticks(230)
	check(sound._tick==230 and sound._serial.has("hit"),"showcase oath")
	tap(KEY_RIGHT)
	check(sound._tick==0,"demo switch")
	ticks(233)
	check(sound._serial.has("flurry") and not main.demo_blocked and not sound._serial.has("guard"),"eight and no early guard")
	ticks(1)
	check(sound._tick==234 and sound._serial.get("guard")==1 and main.demo_blocked,"demo guard on contact")
	tap(KEY_ESCAPE)
	ticks(1)
	check(main.mode=="menu" and sound._tick==0,"back clears combat")
	main.training=true
	main._start()
	tap(KEY_J)
	ticks(5)
	check(main.duel.fighters[1].hp==100 and not sound._serial.has("jab"),"no early sound")
	ticks(1)
	check(main.duel.fighters[1].hp==95 and sound._serial.get("jab")==1 and sound._tick==6,"match first impact")
	var freeze:int=main.duel.freeze
	tap(KEY_ESCAPE)
	check(main.mode=="pause" and sound._tick==0 and sound._serial.is_empty(),"pause flush")
	ticks(35)
	check(main.duel.freeze==freeze and sound._tick==0 and sound._serial.is_empty(),"paused ticks silent")
	tap(KEY_ESCAPE)
	ticks(13)
	check(not sound._serial.has("jab"),"resume no replay")
	tap(KEY_M)
	check(main.muted and sound._silent() and sound._tick==0,"mute flush")
	tap(KEY_F4)
	ticks(1)
	check(main.mode=="pause" and panel.draft.muted and sound._tick==0,"F4 during practice")
	tap(KEY_M)
	ticks(12)
	check(sound._tick==0 and not panel.draft.muted and main.muted,"draft does not unmute")
	tap(KEY_ESCAPE)
	ticks(1)
	check(main.mode=="fight" and sound._silent(),"cancel preserves mute")
	tap(KEY_M)
	check(not main.muted and not sound._silent(),"unmute")
	tap(KEY_R)
	check(sound._tick==0,"practice reset")
	tap(KEY_J)
	ticks(6)
	tap(KEY_F4)
	ticks(1)
	check(sound._tick==0 and sound._serial.is_empty(),"F4 clears live impact")
	for i in 6: tap(KEY_LEFT)
	for i in 4: tap(KEY_DOWN)
	tap(KEY_LEFT)
	tap(KEY_DOWN)
	tap(KEY_RIGHT)
	tap(KEY_DOWN)
	tap(KEY_DOWN)
	tap(KEY_ENTER)
	check(main.mode=="fight" and FileAccess.file_exists(panel.storage_path),"isolated settings save")
	check(panel.volume==40 and absf(db_to_linear(AudioServer.get_bus_volume_db(0))-.4)<.001,"bus gain")
	check(panel.shake_scale==.75 and panel.reduce_flash and main.fx.settings_panel==panel,"shake and flash independent")
	ticks(12)
	check(not sound._serial.has("jab"),"save does not replay")
	tap(KEY_R)
	tap(KEY_J)
	ticks(6)
	main._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	check(main.mode=="pause" and sound._tick==0 and sound._serial.is_empty(),"focus loss flush")
	main._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	ticks(1)
	tap(KEY_ESCAPE)
	ticks(13)
	check(not sound._serial.has("jab"),"focus return no replay")
	for voice in sound.voices: check(not voice.playing and voice.stream==null,"dummy no output")
	main.queue_free()
	await process_frame
	await process_frame
	print("AUDIO_HOOKS checks=",checks," failures=",failed)
	quit(int(failed>0))
