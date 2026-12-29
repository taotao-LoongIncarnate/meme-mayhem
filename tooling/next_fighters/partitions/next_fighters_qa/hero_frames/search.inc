func move_in(t,n,b):
	var x=ceili(n*.5)
	var y=n-x
	var r=ceili(b*.5)
	var s=b-r
	if t<=x:drive(2,1 if t<=y else 0)
	elif t<=x+r:drive(1,2 if t<=x+s else 0)
	else:drive(0,0)
func measure(test:String):
	var a=scene.bodies[0]
	var b=scene.bodies[1]
	var f=scene.duel.fighters[0]
	var g=scene.duel.fighters[1]
	var hit={}
	var labels=[]
	for e in scene.fx.bursts:
		if e.kind in ["guard","hit"] and e.age<e.life:hit=e
		if e.kind=="label" and e.age<e.life:
			var rect=scene.fx.label_box(e)
			labels.append([e.text,rect.position.x*.8,rect.position.y*.8,rect.size.x*.8,rect.size.y*.8])
	var p=project(a.socket("hand.L"))
	var q=project(a.socket("glove.L"))
	var vals={"id":test,"step":scene.elapsed,"gap":g.x-f.x,"a":[f.move,f.frame,f.power,f.enhanced,f.hp],"b":[g.move,g.frame,g.power,g.enhanced,g.hp],"labels":labels,"wrist":p,"glove":q,"coil_dx":q[0]-p[0],"tip":project(a.socket("fist_socket.L")),"palm":project(b.socket("palm_socket.R")),"tab":project(b.socket("prop_socket.L")),"a_eye":project(a.socket("eye.L").lerp(a.socket("eye.R"),.5)),"b_eye":project(b.socket("eye.L").lerp(b.socket("eye.R"),.5)),"hit":hit.get("kind","none"),"freeze":scene.duel.freeze}
	if hit.get("kind","")=="guard":
		var shield=scene.fx.shield(g,hit)
		vals.shield=[shield.center.x*.8,shield.center.y*.8]
		vals.margin=((shield.center.x-shield.eyes.x)*g.face-shield.half)*.8
		var spark=scene.fx.guard_contact(hit)
		vals.glint=[spark.x*.8,spark.y*.8]
	print("METRICS ",JSON.stringify(vals))
func go():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:quit(2);return
	for spec in [[20,0,32,81],[14,0,32,81],[13,0,32,81],[11,0,192,81],[10,0,192,81],[15,6,192,81],[20,13,192,81],[25,20,192,81],[25,20,192,216],[15,6,192,216],[11,0,192,216],[11,0,192,31],[11,0,192,0],[15,6,192,0]]:
		if not start_lane("versus"):fail("assets");return
		tap(KEY_RIGHT)
		tap(KEY_ENTER)
		var act=spec[3] if spec[3] else 81
		for j in act+12+64:
			var t=scene.clock+1
			if scene.mode!="fight":drive(0,0)
			elif t>=act-7:drive(spec[2] if t==act else 0,128)
			elif t==26 and spec[3] and spec[1]+spec[0]!=20:drive(64,0)
			elif t==12 and spec[0]==20 and spec[1]==0:drive(64,0)
			else:move_in(t,spec[0],spec[1])
			step()
		measure(str(spec))
		await process_frame
	print("DONE SEARCH")
	quit(0)
