extends SceneTree

const Body = preload("res://visual/body.gd")
const D = preload("res://combat/duel.gd")
var problems: Array[String] = []
var checks := 0
var ticks := 0
var d
var f
var actor
const Sparks = preload("res://visual/sparks.gd")

func freeze_pose() -> Array:
	var pose := []
	for i in actor.skeleton.get_bone_count():
		pose.append(actor.skeleton.get_bone_global_pose(i))
	return pose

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
	actor = Body.new()
	root.add_child(actor)
	check(actor.setup(id),actor.error)
	actor.pair=d.fighters
	actor.show_pose(f,0.0)
	check(Sparks.indicator(f) == 0,"empty rack")
	check(actor.meshes.size()>0 and actor.bones.size()==45,"rig")

func tick(input: int, n := 1, opponent := 0):
	for i in n:
		d.tick(input,opponent)
		var prior := [f.state,f.move,f.frame,f.stock,f.timer,f.power,f.vow,f.oath,f.x,f.face,f.y,f.combo,f.flash,f.hp]
		actor.show_pose(f,0.0 if d.freeze else 1.0/60)
		ticks += 1
		check(prior==[f.state,f.move,f.frame,f.stock,f.timer,f.power,f.vow,f.oath,f.x,f.face,f.y,f.combo,f.flash,f.hp],"wrote to fighter")
		if f.id=="oath":
			var sealed: bool = (f.vow>=0 or f.timer>0) and f.state not in ["win","ko"]
			check((Sparks.indicator(f)>0)==sealed,"latch out of sync")
			if sealed and f.vow >= 0:
				check(Sparks.indicator(f)==1+int(f.vow/60),"charge windows")
		else:
			check(actor.weapon("bank")==actor.socket("prop_socket.L"),"tablet socket")
			check(Sparks.indicator(f)==(f.stock if f.state not in ["ko","win"] else 0),"wrong arc count")
		if d.freeze:
			var held := freeze_pose()
			actor.show_pose(f,0.0)
			check(held==freeze_pose(),"hitstop moved")

func exercise(face: int):
	var forward := D.RIGHT if face==1 else D.LEFT
	var back := D.LEFT if face==1 else D.RIGHT
	var poses := []
	for k in 4:
		start("oath",face,1.35)
		tick(D.SKILL | [0,forward,back,D.DOWN][k])
		tick(0,4)
		check(Sparks.indicator(f)==0,"early lock")
		tick(0)
		check(Sparks.indicator(f)==1 and f.vow==0,"missing vow")
		for other in poses: check(actor.weapon("vow").distance_to(other)>.07,"same vow pose")
		poses.append(actor.weapon("vow"))
		tick(0,183)
		check(Sparks.indicator(f)==4,"unfilled vow")
		tick([D.HEAVY,forward,back,D.GUARD][k])
		check(f.move==D.BREAKS[k] and f.vow<0 and f.power==9 and Sparks.indicator(f)==0,"broken vow")
		tick(0,8)
		check(Sparks.indicator(f)==0,"stale wrist indicator")
	start("oath",face,1.35)
	tick(D.SKILL)
	tick(0,80)
	tick(D.SKILL|forward)
	check(Sparks.indicator(f)==0,"stale lock on switch")
	tick(0,5)
	check(Sparks.indicator(f)==1,"switch inherited charge")
	start("oath",face,1.4)
	tick(D.HEAVY|D.SKILL)
	check((Sparks.indicator(f)>0),"ultimate vow missing")
	tick(0,301)
	check(Sparks.indicator(f)==0,"expired ultimate")
	for kind in [1,2]:
		start("echo",face,1.2)
		tick(D.LIGHT if kind==1 else D.HEAVY)
		tick(0,10 if kind==1 else 14)
		tick(D.SKILL)
		tick(0,29)
		check(f.stock==kind and Sparks.indicator(f)==kind,"tablet charge")
		tick(D.SKILL)
		check(f.move=="release" and f.power==kind and Sparks.indicator(f)==0,"release failed")
		tick(0,35)
	for fire in [false,true]:
		start("echo",face,1.35)
		tick(D.HEAVY|D.SKILL)
		tick(0,86)
		check(f.stock==9 and Sparks.indicator(f)==9,"ninth missing")
		if fire:
			tick(D.SKILL)
			check(f.move=="ninth" and Sparks.indicator(f)==0,"consumed ninth")
			tick(0,24,D.GUARD)
		else:
			tick(0,301)
			check(f.stock==0 and Sparks.indicator(f)==0,"expired ninth")

	for guard in [D.GUARD,0]:
		start("echo",face,1.35)
		tick(D.HEAVY|D.SKILL)
		tick(0,86)
		f.meter=3
		tick(D.HEAVY|D.SKILL,1,guard)
		check(not Sparks.indicator(f) and f.stock==0,"stale ninth at commit")
		tick(0,86,guard)
		check(Sparks.indicator(f)==(0 if guard else 9),"only a fresh eight relights badge")

func run():
	if not Body.missing().is_empty():
		quit(2)
		return
	for face in [-1,1]: exercise(face)
	actor.free()
	print("CUES assertions=%d ticks=%d failures=%d"%[checks,ticks,problems.size()])
	quit(int(not problems.is_empty()))
