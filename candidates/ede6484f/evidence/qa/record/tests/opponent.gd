extends SceneTree
# Two 1200-tick keyboard replays. Native window input and GPU are not involved.
const KEYS:={"D":[KEY_D,KEY_LEFT],"W":[KEY_W,KEY_UP],"S":[KEY_S,KEY_DOWN],
	"J":[KEY_J,KEY_1],"K":[KEY_K,KEY_2],"L":[KEY_L,KEY_3],"I":[KEY_I,KEY_5],
	"LEFT":[KEY_LEFT,KEY_D],"RIGHT":[KEY_RIGHT,KEY_A],
	"1":[KEY_1,KEY_J],"2":[KEY_2,KEY_K],"3":[KEY_3,KEY_L],"5":[KEY_5,KEY_I]}
const PLAN:=[
	[76,79,"L"],[100,105,"LEFT+3"],[112,187,"I"],[155,159,"RIGHT+3"],
	[193,211,"D"],[204,220,"LEFT"],[270,274,"K"],[345,375,"LEFT"],[362,371,"D"],
	[398,400,"1"],[408,411,"3"],[471,473,"3"],[550,572,"D"],[572,607,"5"],
	[583,585,"K"],[609,611,"1"],[665,667,"1"],[674,677,"2"],[730,741,"LEFT"],
	[750,753,"2+3"],[874,879,"3"],[877,906,"I"],[962,978,"D"],[1000,1003,"S+L"],
	[1080,1082,"2"],[1086,1089,"I"]]
const PROOF:=["2afeb90111c94fa319c3bb87bc43e443e2bd49d9224aa0412dc2df6999e3b407","0bda686fc18c990afe4b94ca0cfb98667edad854e59541f06ac800f36d12fbdf"]
var failures:=0
var seen:={}
var frames:=[]
var checks:=0
var hold:=[]
var game

func check(ok:bool,label:String):
	checks+=1
	if not ok:
		if failures<10: printerr("FAIL ",label)
		failures+=1

func key(k:int,press:bool):
	var event:=InputEventKey.new()
	event.physical_keycode=k
	event.keycode=k
	event.pressed=press
	game._input(event)

func tap(k:int):
	key(k,true)
	key(k,false)

func metric(i:int,side:int):
	var a=game.bodies[side]
	var b=game.bodies[1-side]
	var first=game.duel.fighters[side]
	var second=game.duel.fighters[1-side]
	var d:float=first.face
	var gap:float=absf(first.x-second.x)
	check(a.pair==game.duel.fighters and b.pair==game.duel.fighters,"opponent feed")
	var wrist:Vector3=a.socket("hand.L")
	var glove:Vector3=a.socket("glove.L")
	var tip:Vector3=a.socket("fist_socket.L")
	var palm:Vector3=b.socket("palm_socket.R")
	var neck:Vector3=b.socket("neck")
	var chest:Vector3=b.socket("chest")
	var near:=minf(Geometry3D.get_closest_point_to_segment(neck,wrist,glove).distance_to(neck),Geometry3D.get_closest_point_to_segment(chest,wrist,glove).distance_to(chest))
	var past:float=(tip.x-neck.x)*d
	var palm_offset:float=(palm.x-a.socket("chest").x)*-d
	var shoulders:Vector3=(b.socket("upper_arm.L")-b.socket("upper_arm.R")).normalized()
	var eyes:Vector3=(b.socket("eye.L")+b.socket("eye.R"))*.5
	var facing:float=-d*shoulders.x
	var gaze:float=(eyes-b.socket("head")).normalized().z
	var name:="%d / %d"%[side,i]
	var snapshot:=[wrist,glove,tip,palm,chest,neck]
	if i in [282,894,1099]: hold=snapshot
	elif i in range(283,293) or i in range(895,899) or i in range(1100,1110):
		check(snapshot==hold,"drift during freeze "+name)
	if side==0: seen[i]=snapshot
	else:
		for j in snapshot.size():
			check(seen.has(i) and (seen[i][j]*Vector3(-1,1,1)).distance_to(snapshot[j])<.0001,"mirror "+name)
	if i in [281,282,283,1099]:
		check(past<=.10 and near>=.115,"punch through torso "+name)
		if i==282:
			check(first.move=="break" and first.frame==12 and second.hp==79 and game.duel.freeze==10,"break timing")
			check(past>=-.38 and absf(tip.y-neck.y)<.47,"missing punch "+name)
	if i in [403,617,670,685]:
		check(second.move in ["light","upper"] and first.state=="hit","palm timing")
		check(palm_offset>=-.41 and palm_offset<=.12 and absf(palm.y-a.socket("chest").y)<.49,"missed palm "+name)
	if i==894:
		check(second.move=="ninth" and first.state=="block" and first.hp==39 and game.duel.freeze==4,"ninth timing")
		check(facing>=.22 and gaze>=.20,"ninth turned away "+name)
	frames.append([i,side,first.move,second.move,first.frame,second.frame,game.duel.freeze,gap,past,near,palm_offset,facing,gaze])

func review(tree: SceneTree) -> int:
	for side in 2:
		game=load("res://main.tscn").instantiate()
		tree.root.add_child(game)
		if game.asset_error!="": return 1
		tap(KEY_M)
		tap(KEY_RIGHT)
		if side: tap(KEY_TAB)
		tap(KEY_ENTER)
		check(game.mode=="intro" and not game.cpu and game.fast,"menu")
		var proof:=HashingContext.new()
		proof.start(HashingContext.HASH_SHA256)
		var held:={}
		for i in range(1,1201):
			for row in PLAN:
				if i!=row[0] and i!=row[1]+1: continue
				for k in row[2].split("+"):
					if i==row[0]: held[k]=true
					else: held.erase(k)
					key(KEYS[k][side],i==row[0])
			game._physics_process(1./60)
			game._process(1./60)
			game.fx._process(1./60)
			observe_arm(side,i)
			var p=game.duel.fighters[0]
			var q=game.duel.fighters[1]
			var ev:=[]
			for e in game.duel.events: ev.append("%s%d:%s:%s"%[e.kind,e.i,e.get("attack",""),e.text])
			var line:="%04d|%s|%s|%s|%s|%d,%d|%.2f,%.2f|%.2f,%.2f|%d,%d,%d,%d|%s"%[i,"+".join(held.keys()),p.move if p.move else p.state,q.move if q.move else q.state,game.mode,p.hp,q.hp,p.meter,q.meter,p.x,q.x,p.vow,p.power,q.stock,game.duel.freeze,",".join(ev)]
			proof.update((line+"\n").to_utf8_buffer())
			if i in range(278,299) or i in range(891,902) or i in range(1098,1111) or i in [403,487,594,617,670,685,771,803]: metric(i,side)
		var digest:=proof.finish().hex_encode()
		check(digest==PROOF[side],"replay digest "+str(side)+" "+digest)
		game.free()
	var path:=ProjectSettings.globalize_path("res://").path_join("../.runs/verification/replay.csv")
	var file:=FileAccess.open(path,FileAccess.WRITE)
	file.store_line("step,mirror,oath,echo,a_frame,b_frame,freeze,gap,tip_past_neck,coil_clearance,palm_past_chest,front_chest,front_face")
	for row in frames: file.store_csv_line(PackedStringArray(row))
	file.close()
	print("REPLAY steps=2400 checks=",checks," failures=",failures)
	return failures

# Inserted after the unmodified fighter_replay.gd::review implementation.
var trace_file
var cover_file
var last_elbows={}
func cover_sample(body,seat,step):
	var sk=body.skeleton
	var pts={"glove":[],"head":[],"eyes":[],"jaw":[]}
	var depth={}
	var view=game.camera.get_camera_transform().affine_inverse()
	for node in body.meshes:
		var mats=[]
		var names=[]
		for i in node.skin.get_bind_count():
			var n=String(node.skin.get_bind_name(i))
			var j=sk.find_bone(n) if n else node.skin.get_bind_bone(i)
			mats.append(sk.global_transform*sk.get_bone_global_pose(j)*node.skin.get_bind_pose(i))
			names.append(String(sk.get_bone_name(j)).replace("_L",".L").replace("_R",".R"))
		for s in node.mesh.get_surface_count():
			var a=node.mesh.surface_get_arrays(s)
			var v=a[Mesh.ARRAY_VERTEX]
			var ids=a[Mesh.ARRAY_BONES]
			var weights=a[Mesh.ARRAY_WEIGHTS]
			var slots=int(weights.size()/v.size())
			for t in v.size():
				var p=Vector3.ZERO
				var lead=""
				var top=0.
				for k in range(t*slots,(t+1)*slots):
					if weights[k]<=0:continue
					p+=mats[ids[k]]*v[t]*weights[k]
					if weights[k]>top:
						top=weights[k]
						lead=names[ids[k]]
				var tag=""
				if lead=="glove.L" and top>=.9999:tag="glove"
				elif lead in ["eye.L","eye.R","lid.L","lid.R","brow.L","brow.R"]:tag="eyes"
				elif lead in ["head","jaw"]:tag=lead
				else:continue
				var pos=game.camera.unproject_position(p)*.8
				var d=-(view*p).z
				if not pos.is_finite() or d<=0:push_error("bad glove projection");return
				pts[tag].append(pos)
				if tag not in depth:depth[tag]=[d,d]
				depth[tag]=[minf(depth[tag][0],d),maxf(depth[tag][1],d)]
	for tag in (["glove"] if body.role=="oath" else ["eyes","head","jaw"]):
		var hull=Geometry2D.convex_hull(PackedVector2Array(pts[tag]))
		var xy=[]
		for point in hull:xy.append([point.x,point.y])
		cover_file.store_line(JSON.stringify([seat+1,step,tag,pts[tag].size(),depth.get(tag,[]),xy]))

func observe_arm(seat,step):
	if step==1:last_elbows.clear()
	for slot in 2:
		var f=game.duel.fighters[slot]
		var body=game.bodies[slot]
		if step>=1086 and step<=1090:cover_sample(body,seat,step)
		for suffix in [".L",".R"]:
			var key=body.role+suffix
			var p=body.socket("forearm"+suffix)
			var root_p=p-body.global_position
			var wrist=body.socket("hand"+suffix)
			var values=[seat+1,step,body.role,suffix,f.face,f.state,f.move,f.frame,game.duel.freeze,f.x,f.y,p.x,p.y,p.z,wrist.x,wrist.y,wrist.z]
			var old=last_elbows.get(key,[p,root_p,wrist])
			values.append_array([1000.*p.distance_to(old[0]),1000.*root_p.distance_to(old[1]),1000.*wrist.distance_to(old[2])])
			last_elbows[key]=[p,root_p,wrist]
			trace_file.store_csv_line(PackedStringArray(values),"\t")

func _initialize():begin_trace.call_deferred()
func begin_trace():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	paused=true
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://").path_join("../.runs/verification"))
	trace_file=FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
	cover_file=FileAccess.open(OS.get_cmdline_user_args()[0].get_base_dir().path_join("cover.jsonl"),FileAccess.WRITE)
	trace_file.store_line("oath_seat\tstep\trole\tarm\tface\tstate\tmove\tframe\tfreeze\tbody_x\tbody_y\tex\tey\tez\twx\twy\twz\telbow_mm\trelative_mm\twrist_mm")
	var result=review(self)
	trace_file.close()
	cover_file.close()
	quit(int(result!=0))
