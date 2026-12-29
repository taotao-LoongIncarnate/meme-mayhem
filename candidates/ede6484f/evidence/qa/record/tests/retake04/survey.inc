# Captures only in the secondary headless job. Never changes position, status or pose.
var poses_dir
var traces
var written=0
var wall_hits=0
var low_fails=0
var low_peak=0.0
var rb_tape=[]
var tick_id=0
func save_pose(name,seat,idx,edges):
	tick_id=idx
	var doc=rb_full(h,seat)
	doc.input_edges=edges
	doc.combo_inputs="\n".join(edges).sha256_text()
	doc.battle_step=h.clock
	doc.output_px=[1280,720]
	doc.viewport=[1600,900]
	doc.case_id=name
	var dest=poses_dir.path_join("%s.%d.%d.json"%[name,idx,seat])
	var stream=FileAccess.open(dest,FileAccess.WRITE)
	stream.store_line(JSON.stringify(doc,"",true,true))
	stream.close()
	written+=1
func survey_scene(side):
	h=load("res://main.tscn").instantiate()
	root.add_child(h)
	h.rng.seed=3814
	h.set_process(false)
	h.set_physics_process(false)
	h.set_process_input(false)
	for node in [h.stage,h.fx,h.hud,h.overlay]:node.set_process(false)
	h._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	if h.cpu:tap(KEY_RIGHT)
	if h.swap!=bool(side):tap(KEY_TAB)
	tap(KEY_ENTER)
	masks=[0,0]
	check(h.mode=="intro" and h.fast and not h.training and not h.cpu,"intro")
func survey_clock():
	h._physics_process(DT)
	h._process(DT)
	for node in [h.stage,h.fx,h.hud,h.overlay]:
		if node.has_method("_process"):node._process(DT)
		node.set_process(false)
func survey_hero(side):
	survey_scene(side)
	var edges=[]
	for idx in range(1,239):
		var x=0
		var y=0
		var t=idx-64
		if t>=1 and t<=10:
			x=2
			y=1
		elif t>=11 and t<=16:
			x=1
			y=2
		elif t==17:x=1
		elif t==26:x=64
		elif t>=74 and t<=105:
			x=192 if t==81 else 0
			y=128
		elif t>=138 and t<154:y=1
		elif t==165:y=72
		var a=(3-x if side and x in [1,2] else x)
		var b=(3-y if side and y in [1,2] else y)
		if a!=masks[side] or b!=masks[1-side]:edges.append("versus,%d,%d,%d"%[idx,x,y])
		send(side,a,b)
		survey_clock()
		if (idx>=155 and idx<=159) or (idx>=234 and idx<=238):
			check(h.elapsed==idx and h.clock==t,"hero step")
			save_pose("trajectory.tsv",side,idx,edges)
	h.free()
func survey_bout(side,kind,n):
	survey_scene(side)
	for j in 64:step(j==63)
	var f=h.duel.fighters[side]
	var g=h.duel.fighters[1-side]
	check(f.id=="oath" and g.id=="echo" and h.mode=="fight","roles")
	var front=2 if not side else 1
	var back=3-front
	var wall=kind in ["wall","lightnext","sweepnext"]
	var chain=kind in ["pledge","rush"]
	var tag=kind+"_"+str(n)
	var edges=[]
	var prev=[]
	var end=226 if wall else (208 if chain else 150+n+(5 if kind=="lightlow" else 36))
	for idx in range(1,end+1):
		var x=0
		var y=0
		if idx<=150:
			x=front
			y=front
		elif idx<=150+n:x=back
		elif wall:
			y=128
			if idx==151:x=front|32
			if idx==195 and kind!="wall":x=16 if kind=="lightnext" else 40
		elif chain:
			if idx==157:x=16
			if idx==164:x=32
			if idx==181:x=64 if kind=="pledge" else 192|front
			if idx>=163:y=128
		else:
			if idx==151+n:x=40 if kind=="sweepguard" else 16
			y=136 if kind=="lightlow" else 128
		if masks[side]!=x or masks[1-side]!=y:edges.append("%d,%d,%d"%[idx,x if side==0 else y,y if side==0 else x])
		send(side,x,y)
		var locked=h.duel.freeze>0
		step()
		if idx<150+n:continue
		var pts=[]
		var deltas=[]
		for seat in [side,1-side]:
			for limb in ["forearm.L","forearm.R","fist_socket.L","palm_socket.R"]:
				var pt=h.bodies[seat].socket(limb)
				var rel=pt-h.bodies[seat].global_position
				var px=h.camera.unproject_position(pt)*.8
				var j=pts.size()
				var d=0. if prev.is_empty() else 1000.*rel.distance_to(prev[j][0])
				var uv=0. if prev.is_empty() else px.distance_to(prev[j][1])
				if locked and not prev.is_empty():check(d<.001,"survey freeze drift")
				pts.append([rel,px])
				deltas.append([d,uv,rel.x,rel.y,rel.z,px.x,px.y])
		if kind=="lightlow" and idx==151+n:
			var jump=deltas[5][0]
			check(f.move=="light" and f.frame==0 and g.state=="lowguard","low entry")
			if jump>400.:low_fails+=1
			low_peak=maxf(low_peak,jump)
		prev=pts
		var marks=[]
		if not locked:
			for ev in h.duel.events:marks.append([ev.kind,ev.i])
		var save=false
		if wall:
			save=idx>=184
			if idx==171:check(f.move=="throw" and f.frame==10,"throw")
			if idx==195:check(f.state==("idle" if kind=="wall" else ("light" if kind=="lightnext" else "sweep")),"after throw")
		elif chain:
			save=idx>=182 and idx<=(205 if kind=="pledge" else 196)
			if idx==186:check(f.move==("vow" if kind=="pledge" else "rush") and f.frame==0,"cancel")
		elif kind=="lightlow":save=n in [0,1,20] and idx<=152+n
		else:save=idx>=171 and idx<=181
		if save:save_pose(tag,side,idx,edges)
		traces.store_line(JSON.stringify([kind,side,n,idx,masks,absf(f.x-g.x),f.state,f.move,f.frame,g.state,g.frame,g.hp,h.duel.freeze,locked,marks,deltas,save],"",false,true))
	h.free()
func survey():
	poses_dir=OS.get_cmdline_user_args()[0].path_join("poses")
	check(DirAccess.make_dir_recursive_absolute(poses_dir)==OK,"poses folder")
	traces=FileAccess.open(poses_dir.path_join("trace.jsonl"),FileAccess.WRITE)
	for seat in 2:
		survey_hero(seat)
		await process_frame
		for name in ["wall","lightnext","sweepnext","pledge","rush","lightguard","sweepguard"]:
			survey_bout(seat,name,6 if name in ["pledge","rush"] else (15 if name in ["lightguard","sweepguard"] else 0))
			await process_frame
		for n in 21:
			survey_bout(seat,"lightlow",n)
			if n%3==0:await process_frame
	traces.close()
	print("SURVEY poses=",written," capture_errors=",problems," low_over400=",low_fails," peak_mm=",low_peak)
