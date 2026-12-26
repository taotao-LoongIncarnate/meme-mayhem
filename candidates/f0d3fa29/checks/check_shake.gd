extends SceneTree
# Run on an imported copy. No settings files or sound devices.
func _initialize():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy":
		quit(2)
		return
	call_deferred("run")

func run():
	var g=load("res://main.tscn").instantiate()
	root.add_child(g)
	if g.settings_panel==null:
		printerr("Missing settings panel")
		quit(1)
		return
	paused=true
	g.training=true
	g._start()
	var event:=InputEventKey.new()
	event.keycode=KEY_J
	event.physical_keycode=KEY_J
	event.pressed=true
	g._input(event)
	event.pressed=false
	g._input(event)
	for i in 6: g._physics_process(1./60)
	var ok:bool=g.fx.shake>0. and g.duel.fighters[1].hp==95 and g.audio._serial.get("jab")==1
	var tests:=0
	for y in [0.,1.5]:
		g.duel.fighters[0].y=y
		g.settings_panel.shake_scale=1.
		g._camera(1./60,true)
		var pos:Vector3=g.camera.position
		var offset:=Vector2(g.camera.h_offset,g.camera.v_offset)
		ok=ok and offset.length()>.001
		for ratio in [0.,.25,.5,.75,1.]:
			g.settings_panel.shake_scale=ratio
			g._camera(1./60,true)
			var actual:=Vector2(g.camera.h_offset,g.camera.v_offset)
			ok=ok and actual.distance_to(offset*ratio)<0.000001 and g.camera.position.is_equal_approx(pos)
			ok=ok and g.audio._serial.get("jab")==1 and g.audio._tick==6
			tests+=1
		print("height=",y," max_offset=",offset," camera=",pos)
	print("SHAKE tests=",tests," ok=",ok)
	quit(int(not ok))
