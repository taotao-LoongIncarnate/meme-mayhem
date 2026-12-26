extends SceneTree

const Body = preload("res://visual/body.gd")
const D = preload("res://combat/duel.gd")
var problems: Array[String] = []
var checks := 0
var ticks := 0
var metrics := {}
var d
var f
var actor
var before
var report_dir := ProjectSettings.globalize_path("res://").path_join("../.runs/verification")

class LampReader extends Body:
	var lit := 0
	var angle := 0.0
	func _badge(at: Vector3):
		lit = 0
		super._badge(at)
	func _led(p: Vector3, size: Vector3, a: float, on: bool):
		if on: lit += 1
		angle = a
		super._led(p,size,a,on)

func check(ok: bool, tag: String):
	checks += 1
	if not ok:
		problems.append(tag)
		if problems.size() <= 5: printerr(tag)

func _initialize():
	call_deferred("run")

func start(id: String, facing: int, distance: float):
	if actor: actor.free()
	d = D.new(id == "echo")
	f = d.fighters[0]
	d.fighters[1].x = distance*facing
	d.fighters[1].face = -facing
	f.face = facing
	f.x = 0.0
	f.meter = 3.0
	actor = LampReader.new()
	root.add_child(actor)
	actor.setup(id)
	actor.show_pose(f,0.0)
	check(actor.lit == 0,"empty rack")
	check(actor.batches.size()==4,"batch count")

func tick(input: int, n := 1, opponent := 0):
	for i in n:
		d.tick(input,opponent)
		var prior := [f.state,f.move,f.frame,f.stock,f.timer,f.power,f.vow,f.oath,f.x,f.face,f.y,f.combo,f.flash,f.hp]
		actor.show_pose(f,0.0 if d.freeze else 1.0/60)
		ticks += 1
		check(prior==[f.state,f.move,f.frame,f.stock,f.timer,f.power,f.vow,f.oath,f.x,f.face,f.y,f.combo,f.flash,f.hp],"wrote to fighter")
		if f.id=="oath":
			var sealed: bool = (f.vow>=0 or f.timer>0) and f.state not in ["win","ko"]
			check(actor.engaged==sealed and (actor.lit>0)==sealed,"latch out of sync")
			if sealed and f.vow >= 0:
				check(actor.lit==1+int(f.vow/60),"charge windows")
		else:
			check(actor.stored==f.stock,"stored mismatch")
			check(actor.lit==(9 if f.stock==9 else (1 if f.stock>0 else 0)),"wrong lamp count")
		if d.freeze:
			var held := [actor.lit,actor.angle,actor.latch,actor.joints.duplicate(),actor.phase]
			actor.show_pose(f,0.0)
			check(held==[actor.lit,actor.angle,actor.latch,actor.joints,actor.phase],"hitstop moved")

func exercise(face: int):
	var forward := D.RIGHT if face==1 else D.LEFT
	var back := D.LEFT if face==1 else D.RIGHT
	var poses := []
	for k in 4:
		start("oath",face,1.35)
		tick(D.SKILL | [0,forward,back,D.DOWN][k])
		tick(0,4)
		check(not actor.engaged,"early lock")
		tick(0)
		check(actor.engaged and actor.latch==0 and f.vow==0,"missing vow")
		for other in poses: check(actor.joints.lead_fist.distance_to(other)>.07,"same vow pose")
		poses.append(actor.joints.lead_fist)
		tick(0,183)
		check(actor.lit==4,"unfilled vow")
		tick([D.HEAVY,forward,back,D.GUARD][k])
		check(f.move==D.BREAKS[k] and f.vow<0 and f.power==9 and actor.lit==0,"broken vow")
		tick(0,8)
		check(actor.latch>.99,"shackle did not open")
	start("oath",face,1.35)
	tick(D.SKILL)
	tick(0,80)
	tick(D.SKILL|forward)
	check(not actor.engaged and actor.lit==0,"stale lock on switch")
	tick(0,5)
	check(actor.engaged and actor.lit==1,"switch inherited charge")
	start("oath",face,1.4)
	tick(D.HEAVY|D.SKILL)
	check(actor.engaged,"ultimate vow missing")
	tick(0,301)
	check(not actor.engaged,"expired ultimate")
	for kind in [1,2]:
		start("echo",face,1.2)
		tick(D.LIGHT if kind==1 else D.HEAVY)
		tick(0,10 if kind==1 else 14)
		tick(D.SKILL)
		tick(0,29)
		check(f.stock==kind and is_equal_approx(actor.angle,0.0 if kind==1 else 1.18),"pointer angle")
		tick(D.SKILL)
		check(f.move=="release" and f.power==kind and actor.stored==0,"release failed")
		tick(0,35)
	for fire in [false,true]:
		start("echo",face,1.35)
		tick(D.HEAVY|D.SKILL)
		tick(0,86)
		check(f.stock==9 and actor.lit==9,"ninth missing")
		if fire:
			tick(D.SKILL)
			check(f.move=="ninth" and actor.lit==0,"consumed ninth")
			tick(0,24,D.GUARD)
		else:
			tick(0,301)
			check(f.stock==0 and actor.lit==0,"expired ninth")

	for guard in [D.GUARD,0]:
		start("echo",face,1.35)
		tick(D.HEAVY|D.SKILL)
		tick(0,86)
		f.meter=3
		tick(D.HEAVY|D.SKILL,1,guard)
		check(not actor.lit and not actor.stored,"old lamps extinguished at commit")
		tick(0,86,guard)
		check(actor.lit==(0 if guard else 9),"only a fresh eight relights badge")

func compare(id: String):
	start(id,1,1.4)
	var base = before.new()
	root.add_child(base)
	base.setup(id)
	base.show_pose(f,0)
	var original := Array(base.slots)
	var current := Array(actor.slots)
	var totals := [0,0]
	for i in 4:
		var triangles := int(actor.batches[i].mesh.get_faces().size()/3.0)
		check(triangles>0 and triangles*3==base.batches[i].mesh.get_faces().size(),"topology budget")
		totals[0] += original[i]*triangles
		totals[1] += current[i]*triangles
	check(totals[1]<=totals[0],"triangle budget")
	var spans := {}
	for st in ["idle","guard","lowguard","block","light","heavy","upper","break","ninth"]:
		f.state = st
		f.move = st if D.MOVES.has(st) else ""
		var end := int(D.MOVES[st][0]) if f.move!="" else 10
		for i in range(end+1):
			f.frame = i
			base.show_pose(f,1.0/60)
			actor.show_pose(f,1.0/60)
			for part in ["lead_ankle","rear_ankle"]:
				check(base.joints[part].distance_to(actor.joints[part]) < .00001,"changed foot target")
		var a: float = base.joints.head.y-base.joints.rear_shoulder.y
		var b: float = actor.joints.head.y-actor.joints.rear_shoulder.y
		spans[st]=[a,b]
		check(b>a+.045,"head-shoulder center separation "+st)
	metrics[id]={"baseline_slots":original,"candidate_slots":current,"visible_triangles_before_after":totals,"head_minus_near_shoulder_y_before_after_m":spans}
	base.free()

func path_samples():
	start("echo",1,1.4)
	var samples := {}
	for kind in [1,2]:
		f.state = "release"
		f.move = "release"
		f.power = kind
		for i in f.duration():
			f.frame = i
			actor.show_pose(f,1.0/60)
			if i==19:
				samples[str(kind)] = [actor.joints.lead_fist.x,actor.joints.lead_fist.y]
	check(samples["2"][1]>samples["1"][1]+.35,"no upward release")
	check(samples["1"][0]>samples["2"][0]+.12,"no forward release")
	metrics["release_xy_m"]=samples
	start("oath",1,1.4)
	var prep := {}
	for st in ["light","heavy"]:
		f.state = st
		f.move = st
		var low := INF
		for i in range(D.MOVES[st][0]+1):
			f.frame=i
			actor.show_pose(f,1.0/60)
			low=minf(low,actor.joints.hip.y)
		prep[st]=low
	check(prep.heavy<prep.light-.09,"heavy does not load")
	metrics["min_hip_y_windup_m"]=prep

func run():
	before = GDScript.new()
	DirAccess.make_dir_recursive_absolute(report_dir)
	before.source_code=FileAccess.get_file_as_string("res://tests/body.a98dc15.gd.txt")
	if before.reload()!=OK: quit(1);return
	for id in ["oath","echo"]: compare(id)
	for facing in [1,-1]: exercise(facing)
	path_samples()
	actor.free()
	var report := {"metrics":metrics,"errors":problems.slice(0,10),"failures":problems.size(),"assertions":checks,"ticks":ticks}
	var file := FileAccess.open(report_dir.path_join("cues.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify(report,"  "))
	file.close()
	print("CUES assertions=",checks," ticks=",ticks," failures=",problems.size())
	quit(0 if problems.is_empty() else 1)
