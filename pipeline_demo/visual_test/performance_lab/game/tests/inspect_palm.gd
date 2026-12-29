extends SceneTree
const D = preload("res://combat/duel.gd")
const Body = preload("res://visual/body.gd")
class Stage extends Node3D:
	var duel = D.new()
class Probe extends Body:
	var area := ""
	var record := false
	var meshes := {}
	var stroke_m := 0.0
	var outer := -INF
	var guard_x := -INF
	var torso := -INF
	var helmet := -INF
	var bad := false
	func _torso(hip: Vector3,chest: Vector3,head: Vector3,lean: float,tilt: float):
		area = "body"
		super._torso(hip,chest,head,lean,tilt)
		area = ""
	func _arm(a: Vector3,b: Vector3,c: Vector3,near: float,angle: float,palm: bool,stroke: float):
		if near>0:
			area="attack"
			stroke_m=stroke
		else: area="guard"
		super._arm(a,b,c,near,angle,palm,stroke)
		area = ""
	func _put(p: Vector3, basis: Basis, size: Vector3, tint: Color, kind: int):
		if not p.is_finite() or not size.is_finite() or size[size.min_axis_index()]<=0 or not basis.is_finite() or basis.determinant()<=0: bad=true
		if record and area!="":
			if not meshes.has(kind): meshes[kind]=batches[kind].mesh.get_faces()
			var tx:=Transform3D(basis.scaled_local(size),p)
			for v in meshes[kind]:
				var w: Vector3=tx*v
				if area=="attack": outer=maxf(outer,w.x)
				if area=="guard" and absf(w.y-1.29)<.16: guard_x=maxf(guard_x,w.x)
				if area=="body" and w.y>1.55: helmet=maxf(helmet,w.x)
				if area=="body" and absf(w.y-1.29)<.16: torso=maxf(torso,w.x)
		super._put(p,basis,size,tint,kind)
var failures := 0
var count := 0
func check(ok: bool, label: String):
	count+=1
	if not ok:
		failures+=1
		if failures<6: printerr("FAIL ",label)
func _initialize():
	call_deferred("run")

func take(gap: float, guard: bool, direction: int, light: bool):
	var host = Stage.new()
	root.add_child(host)
	var f = host.duel.fighters[0]
	var t = host.duel.fighters[1]
	f.face=direction
	t.face=-direction
	f.x=-gap*.5*direction
	t.x=-f.x
	var a=Probe.new()
	var b=Probe.new()
	for actor in [a,b]:
		host.add_child(actor)
		actor.setup(f.id if actor==a else t.id)
		actor.show_pose(f if actor==a else t,0)
	var command := D.LIGHT if light else D.GUARD|D.SKILL
	for i in range(-7,52):
		host.duel.tick(command if i==0 else 0,D.GUARD if guard and i>=0 else 0)
		var sample := (i==4 if light else i==12)
		a.record=sample
		b.record=sample
		var dt:=0.0 if host.duel.freeze else 1.0/60
		a.show_pose(f,dt)
		b.show_pose(t,dt)
		check(not a.bad and not b.bad,"invalid transform")
		check(Array(a.slots)==[75,37,10,2] and Array(b.slots)==[72,38,15,3],"slots")
		check(a.joints.rear_elbow.distance_to(a.joints.rear_fist)<.46,"arm links")
		if i<=8 or i>=33 or light: check(a.stroke_m==0,"ram window")
		if sample:
			var separation: float=(t.x-f.x)*direction
			var heads: float=separation-a.helmet-b.helmet
			var air: float=separation-a.outer-b.torso
			if direction==1: print("start=",gap," guard=",guard," light=",light," gap=",separation," stroke=",a.stroke_m," face=",a.outer," torso clearance=",air," helmet clearance=",heads," guard clearance=",separation-a.outer-b.guard_x," state=",t.state)
			if light:
				check(heads>.01,"helmet separation")
			elif gap<=1.83:
				check(a.stroke_m==0,"no change near")
			elif gap>3.23:
				check(t.hp==100 and air>.05,"whiff")
			elif guard:
				check(t.state=="block" and air>.025,"avoid through guard")
				if a.stroke_m>.135: check(absf(separation-a.outer-b.guard_x)<.02,"guard contact")
			else:
				check(t.state=="hit" and absf(air)<.02,"palm reach")
	host.free()

func run():
	for side in [-1,1]:
		take(.86,false,side,true)
		for gap in [1.83,2.35,2.62,3.0,3.22,3.6]:
			for guard in [false,true]: take(gap,guard,side,false)
	print("PALM cases=26 checks=",count," failures=",failures)
	quit(int(failures>0))
