func go():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:quit(2);return
	for spec in [[13,200],[12,200],[16,72],[15,72],[17,72],[20,72],[14,32]]:
		if not start_lane("versus"):fail("assets");return
		tap(KEY_RIGHT)
		tap(KEY_ENTER)
		for j in 64+176:
			var t=scene.clock+1
			if scene.mode!="fight":drive(0,0)
			elif t<=10:drive(2,1)
			elif t<=16:drive(1,2)
			elif t==17:drive(1,0)
			elif t==26:drive(64,0)
			elif t>=74 and t<=105:drive(192 if t==81 else 0,128)
			elif t>=138 and t<138+spec[0]:drive(0,1)
			elif t==165:drive(0,spec[1])
			else:drive(0,0)
			step()
			if j==156 and spec[0]==13:measure("hero")
			if j==235 and spec[1]!=32 or j==238 and spec[1]==32:measure("reply"+str(spec))
		await process_frame
	print("DONE REPLY")
	quit(0)
