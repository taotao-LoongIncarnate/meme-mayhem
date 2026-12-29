# Appended to a scratch copy of the pinned manual's setup/one functions.
# Record their input masks. The real scene receives keyboard events only.
var tape=[]
var start_at=0
const DT=1.0/60.0
const KEYS=[[KEY_A,KEY_D,KEY_W,KEY_S,KEY_J,KEY_K,KEY_L,KEY_I],
	[KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN,KEY_1,KEY_2,KEY_3,KEY_5]]
const POINTS=["pelvis","chest","head","forearm.L","forearm.R","hand.L","hand.R","fist_socket.L","palm_socket.R","prop_socket.L","shin.L","shin.R","foot.L","foot.R","toe.L","toe.R","neck","glove.L","palm_socket.L","fist_socket.R"]
var h
var out
var stage_mode
var masks=[0,0]
var visits=0
var fail=0
var sample_id=""
var focus=0
var tick_id=0
var prev_pose=[[],[]]
var skin

func check(ok,msg):
	if ok:return
	fail+=1
	if fail<20: print("BAD ",sample_id," ",focus," ",tick_id," ",msg)

func key(k,on):
	var e=InputEventKey.new()
	e.keycode=k
	e.physical_keycode=k
	e.pressed=on
	h._input(e)

func tap(k):
	key(k,true)
	key(k,false)

func send(next):
	for on in [false,true]:
		for i in 2:
			for j in 8:
				if ((masks[i]^next[i])&(1<<j)) and bool(next[i]&(1<<j))==on:
					key(KEYS[i][j],on)
	masks=next

func active():
	return h.mode=="fight" and not h.cpu and not h.training and not h.showing

func begin(swapped):
	send([0,0])
	if h.mode=="fight":
		tap(KEY_ESCAPE)
		h._physics_process(DT)
		tap(KEY_UP)
		tap(KEY_ENTER)
		h._physics_process(DT)
	check(h.mode=="menu","not menu")
	if h.cpu:tap(KEY_RIGHT)
	if h.swap!=swapped:tap(KEY_TAB)
	tap(KEY_ENTER)
	for i in 64:h._physics_process(DT)
	check(active() and h.swap==swapped and h.fast,"not local")
	prev_pose=[[],[]]
	tick_id=0

func vec(v):
	return [v.x,v.y,v.z]

func capture(i,events,locked,write_pose):
	var f=h.duel.fighters[i]
	var t=h.duel.fighters[1-i]
	var actor=h.bodies[i]
	var row={"id":sample_id,"role":f.id,"slot":i,"actor":focus,"tick":tick_id,"face":f.face,
		"x":f.x,"y":f.y,"target_x":t.x,"target_y":t.y,"state":f.state,"move":f.move,
		"frame":f.frame,"freeze":h.duel.freeze,"held":locked,"combo":f.combo,"hp":f.hp,"meter":f.meter,
		"stock":f.stock,"timer":f.timer,"ex":f.enhanced,"lights":f.lights,"oath":f.oath,"events":events,
		"input":masks,"plate":f.plate_x if f.plate else null,"phase":h.mode}
	if stage_mode!="baseline":
		var rig=actor.skeleton
		var pts={}
		for bone in POINTS:
			var w=rig.global_transform*rig.get_bone_global_pose(actor.bones[bone]).origin
			check(w.is_finite(),bone+" invalid")
			pts[bone]=vec(w)
		row["pts"]=pts
		row["weapon"]=vec(actor.weapon(f.move))
		check(absf(actor.global_position.x-f.x)<.0001 and absf(actor.root.global_position.y-f.y)<.0001,"body detached")
		check(actor.role==f.id and signf(rig.global_transform.basis.determinant())==f.face,"role or facing")
		if h.duel.freeze>0 or locked or (h.mode=="end" and f.frame<=4):
			var pose=[]
			var drift=0.0
			for j in rig.get_bone_count():
				var g=rig.global_transform*rig.get_bone_global_pose(j)
				pose.append(g)
				if locked and not prev_pose[i].is_empty():
					var before=prev_pose[i][j]
					drift=maxf(drift,before.origin.distance_to(g.origin))
					for axis in 3:drift=maxf(drift,before.basis[axis].distance_to(g.basis[axis]))
			row["drift"]=drift
			prev_pose[i]=pose
		else:prev_pose[i]=[]
		if skin!=null:
			row["surface"]=skin.sample(actor,not events.is_empty())
	if write_pose:out.store_line(JSON.stringify(row,"",false))

func step(pair,watch):
	var locked=h.duel.freeze>0 and active()
	send(pair)
	tick_id+=1
	h._physics_process(DT)
	var events=[]
	if h.mode!="end" or h.clock==0:
		for e in h.duel.events:
			if e.kind not in ["hit","guard","swing","charge","vow","jump","land"]:continue
			var event=e.duplicate()
			for k in range(h.fx.bursts.size()-1,-1,-1):
				var fx=h.fx.bursts[k]
				if fx.kind==e.kind and fx.i==e.i:
					event["anchor"]=vec(fx.p)
					event["fx_move"]=fx.get("move","")
					break
			events.append(event)
	if watch:
		h._process(DT)
		for i in 2:capture(i,events,locked,true)
	h.fx._process(DT)

func snapshot(pair):
	var vals=[]
	for f in pair:
		vals.append([f.id,f.hp,f.meter,f.frame,f.state,f.move,f.stock,f.timer,f.x,f.y,f.face,f.combo])
	return vals

func replay(row,role,seat,cross):
	sample_id=("cross:" if cross else "")+row.id
	focus=seat
	side=seat
	dir_a=(1 if not side else -1)*(-1 if cross else 1)
	device="key"
	tape=[]
	one(row,role)
	var target=snapshot(d.fighters)
	begin((role=="echo")!=bool(side))
	for j in tape.size():
		if j==start_at:check(h.duel.fighters[side].face==dir_a,"entry facing")
		step([tape[j][side],tape[j][1-side]],j>=start_at or (cross and j<76))
	check(target==snapshot(h.duel.fighters),"replay differs "+str(target)+" "+str(snapshot(h.duel.fighters)))
	visits+=1

func spacing(role,seat,cmd,action):
	var forward=2 if seat==0 else 1
	var swapped=(role=="echo")!=bool(seat)
	var best=-1
	for n in range(46):
		var sim=D.new(swapped)
		for j in n:sim.tick(forward if not seat else 0,forward if seat else 0)
		for j in 30:
			sim.tick(cmd if not seat and not j else 0,cmd if seat and not j else 0)
			if sim.fighters[1-seat].hp<100 and sim.fighters[seat].move==action:
				best=n
				break
		if best>=0:break
	check(best>=1,"no boundary "+action)
	for n in [best-1,best]:
		sample_id=("tip:" if n==best else "miss:")+action
		focus=seat
		begin(swapped)
		var pair=[0,0]
		pair[seat]=forward
		for j in n:step(pair,true)
		pair=[0,0]
		pair[seat]=cmd
		step(pair,true)
		var selected=h.duel.fighters[seat].move
		for j in 29:step([0,0],true)
		var victim=h.duel.fighters[1-seat]
		check((selected==action and victim.hp<100)==(n==best),"tip/miss "+action)
		if action=="throw" and n!=best:check(selected==("heavy" if role=="oath" else "upper"),"throw fallback")
		visits+=1

func ko(role,seat):
	sample_id="finish"
	focus=seat
	begin((role=="echo")!=bool(seat))
	for j in 1800:
		var pair=[0,0]
		pair[seat]=(2 if not seat else 1)|(16 if j%12==0 else 0)
		step(pair,h.duel.fighters[1-seat].hp<=10)
		if h.mode=="end":break
	check(h.mode=="end" and h.duel.winner==seat and h.duel.fighters[1-seat].hp==0,"KO")
	for j in 62:step([0,0],true)
	for j in 98:
		if active():break
		h._physics_process(DT)
	check(active(),"round two")
	visits+=1

func _initialize():call_deferred("go")
func go():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	var args=OS.get_cmdline_user_args()
	stage_mode=args[3]
	data=JSON.parse_string(FileAccess.get_file_as_string(args[0].path_join("moves.json")))
	records=JSON.parse_string(FileAccess.get_file_as_string(args[2].path_join("cases.json")))
	output=FileAccess.open(args[1].path_join("cases.tsv"),FileAccess.WRITE)
	out=FileAccess.open(args[1].path_join("frames.jsonl"),FileAccess.WRITE)
	h=load("res://main.tscn").instantiate()
	root.add_child(h)
	h.set_physics_process(false)
	for node in [h,h.stage,h.fx,h.overlay,h.hud]:node.set_process(false)
	for device_id in h.controls.devices.keys():h._joy_changed(device_id,false)
	h._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	tap(KEY_M)
	if stage_mode in ["preview","final"]:skin=SurfaceProbe.new()
	for row in data.moves:
		for role in (["oath","echo"] if row.fighter=="shared" else [row.fighter]):
			for seat in 2:
				replay(row,role,seat,false)
				if row.id=="shared.light-heavy":replay(row,role,seat,true)
		await process_frame
	for role in ["oath","echo"]:
		for seat in 2:
			for action in ["light","sweep","throw","heavy" if role=="oath" else "upper"]:
				spacing(role,seat,{"light":16,"sweep":40,"throw":32|(2 if not seat else 1),"heavy":32,"upper":32}[action],action)
			ko(role,seat)
			await process_frame
	out.close()
	output.close()
	h.free()
	print("COUNTS ",visits," ",runs," errors=",fail," ",keyerr," ",err)
	if visits==190 and runs==154 and fail==0 and err==0 and keyerr==0:
		print("TRACE COMPLETE")
		quit(0)
	else:quit(1)

# Keep the six rest-space extrema per dominant bone and surface, applying
# all original influences in world space. A sampled sole is not the full shoe.
class SurfaceProbe:
	var cache={}
	func build(actor):
		var parts={"sole":[],"arm":[],"torso":[]}
		var sk=actor.skeleton
		for mi in actor.meshes:
			if mi.skin==null or mi.get_node_or_null(mi.skeleton)!=sk:continue
			var binds=[]
			for bidx in mi.skin.get_bind_count():
				var idx=mi.skin.get_bind_bone(bidx)
				var name=String(mi.skin.get_bind_name(bidx))
				if not name.is_empty():idx=sk.find_bone(name)
				if idx<0:push_error("unknown skin bind "+name);return parts
				binds.append([idx,mi.skin.get_bind_pose(bidx),String(sk.get_bone_name(idx)).replace("_L",".L").replace("_R",".R")])
			for surface in mi.mesh.get_surface_count():
				var buf=mi.mesh.surface_get_arrays(surface)
				if buf.size()<=Mesh.ARRAY_WEIGHTS or buf[Mesh.ARRAY_WEIGHTS]==null:continue
				var verts=buf[Mesh.ARRAY_VERTEX]
				var ids=buf[Mesh.ARRAY_BONES]
				var ws=buf[Mesh.ARRAY_WEIGHTS]
				var count=int(ws.size()/verts.size())
				var spans={}
				for v in verts.size():
					var off=v*count
					var lead=off
					for j in range(1,count):
						if ws[off+j]>ws[lead]:lead=off+j
					var key=binds[ids[lead]][2]
					var group=""
					if key.begins_with("foot.") or key.begins_with("toe."):group="sole"
					elif key in ["head","neck","chest","spine","pelvis","thigh.L","thigh.R","shin.L","shin.R"]:group="torso"
					elif key in (["fist_socket.L","glove.L","hand.L"] if actor.role=="oath" else ["hand.R","palm_socket.R","fingers.R","thumb.R"]):group="arm"
					else:continue
					if not spans.has(key):spans[key]=[group,[v,v,v,v,v,v]]
					var ends=spans[key][1]
					for axis in 3:
						if verts[v][axis]<verts[ends[axis*2]][axis]:ends[axis*2]=v
						if verts[v][axis]>verts[ends[axis*2+1]][axis]:ends[axis*2+1]=v
				for key in spans:
					var taken={}
					for v in spans[key][1]:
						if taken.has(v):continue
						taken[v]=true
						var inf=[]
						for j in range(v*count,(v+1)*count):
							if ws[j]>0:
								var bind=binds[ids[j]]
								inf.append([bind[0],bind[1]*verts[v],ws[j]])
						parts[spans[key][0]].append([key,inf])
		print("SKIN ",actor.role," sole=",parts.sole.size()," arm=",parts.arm.size()," torso=",parts.torso.size())
		return parts

	func sample(actor,contact):
		var sk=actor.skeleton
		if not cache.has(actor.role):cache[actor.role]=build(actor)
		var bones={}
		var summary={}
		for group in (["sole","arm","torso"] if contact else ["sole"]):
			var bounds={}
			for probe in cache[actor.role][group]:
				var key=probe[0].right(1) if group=="sole" else group
				var pos=Vector3.ZERO
				for link in probe[1]:
					var j=link[0]
					if not bones.has(j):bones[j]=sk.global_transform*sk.get_bone_global_pose(j)
					pos+=(bones[j]*link[1])*link[2]
				if not bounds.has(key):bounds[key]=[pos.x,pos.x,pos.y,pos.y]
				var box=bounds[key]
				box[0]=minf(box[0],pos.x)
				box[1]=maxf(box[1],pos.x)
				box[2]=minf(box[2],pos.y)
				box[3]=maxf(box[3],pos.y)
			summary.merge(bounds)
		return summary
