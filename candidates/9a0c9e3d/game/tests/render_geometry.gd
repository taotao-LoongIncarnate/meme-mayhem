extends SceneTree
# godot --headless --path game --script tests/render_geometry.gd
# Small deterministic draw probes. No arena, imports, input replay or GPU timing.
const Duel = preload("res://combat/duel.gd")
const Sparks = preload("res://visual/sparks.gd")
var cases := 0
var failures := 0

class StarProbe extends "res://ui/hud.gd":
	var stars := 0
	var invalid := 0
	var draws := 0

	func _poly(points: PackedVector2Array, color: Color, edge := 0.0, rim := INK) -> void:
		stars += 1
		if Geometry2D.triangulate_polygon(points).size() != 3*(points.size()-2):
			invalid += 1
		super._poly(points,color,edge,rim)

	func _draw():
		draws += 1
		var p := Vector2(467,826)
		for r in [-1.0,0.0,1e-12,2.0,NAN,INF,2.01,4.0,24.0]:
			_star(p,r,4,0.27,CREAM)
		_star(p,8,2,0.25,CREAM)
		_star(p,8,4,0.0,CREAM)
		_star(p,8,4,1.0,CREAM)

class BoxProbe extends "res://visual/overlay.gd":
	var drawn := false

	func _draw():
		for frame in [0,1,329]:
			box(441,802,718*frame/330.0,4,GOLD,1)
		box(441,802,20,0,GOLD,1)
		box(441,802,NAN,4,GOLD,1)
		drawn = true

func check(ok: bool, label: String):
	cases += 1
	if not ok:
		failures += 1
		printerr("FAIL ",label)

func geometry(fx):
	var p := Vector2(1333,807)
	var rejected := 0
	var tails := 0
	for width in [-1.0,0.0,1e-12,NAN,INF]:
		check(Sparks._ray_points(p,Vector2.RIGHT,12,68,width).is_empty(),"base width")
	for finish in [11.0,12.0,12.000001,NAN,INF]:
		check(Sparks._ray_points(p,Vector2.RIGHT,12,finish,4).is_empty(),"ray length")
	check(Sparks._ray_points(Vector2(1e10,1e10),Vector2.RIGHT,12,68,4).is_empty(),"rounded vertices")
	check(Sparks._ray_points(p,Vector2.ZERO,12,68,4).is_empty(),"zero axis")
	for side in 2:
		for i in 19:
			var axis := Vector2.from_angle(2.4*i+0.48*side)
			var factor := 0.5+0.48*absf(sin(i*45.13))
			check(fx._hit_axes[side*19+i] == axis and fx._hit_factors[i] == factor,"hit cache")
			for t in [0.0,0.19,0.49,0.85,0.98,0.999,0.9995,0.9998,0.9999,0.99994,
					0.99995,0.99996,0.99997,0.99998,0.99999,0.999995,0.999999,1.0-1e-12]:
				var d := 121*factor*(0.15+1.73*sqrt(t))
				var w: float = (1-t)*(8 if i%3==0 else 3.5)
				var finish: float = d+121*(1-t)*0.5
				var pts := Sparks._ray_points(p,axis,d*0.68,finish,w)
				var a := p+axis*(d*0.68)
				var v := axis.orthogonal()*w
				var original := PackedVector2Array([a-v,a+v,p+axis*finish])
				if t > 0.99:
					# Exact rejection counts depend on engine precision. Even a collapsed
					# triangle can return indices, so assert the geometry before submission.
					tails += 1
					if Geometry2D.triangulate_polygon(original).is_empty(): rejected += 1
					if t > 0.999999: check(a-v == a+v,"reproduce collapsed tail")
					check(pts.is_empty(),"drop subpixel tail")
				else:
					check(pts == original and Geometry2D.triangulate_polygon(pts).size()==3,"visible triangle")
	print("Original triangulation rejected %d/%d synthetic tails" % [rejected,tails])
	for i in 8:
		check(fx._flash_axes[i] == Vector2.from_angle(PI*i*0.25+0.23),"flash cache")
	for phase in [7,7,6,2,1,1,7]:
		fx._update_ring(phase)
		for i in 8:
			var a: float = 0.72*phase+i*PI/4
			check(fx._ring_offsets[i] == Vector2(139*cos(a),41*sin(a)),"super ring cache")

func _initialize():
	call_deferred("run")

func run():
	var fx := Sparks.new()
	geometry(fx)
	var hud := StarProbe.new()
	var overlay := BoxProbe.new()
	var cam := Camera3D.new()
	cam.position = Vector3(0,1,5.65)
	root.add_child(cam)
	root.add_child(hud)
	root.add_child(overlay)
	fx.camera = cam
	fx.font = overlay.bold
	fx.paused = true
	fx.sim = Duel.new()
	fx.sim.fighters[1].move = "super"
	fx.sim.fighters[1].frame = 8
	fx.sim.barrage = 6
	for kind in ["hit","guard","cue","charge","vow","jump"]:
		fx.add_event({"i":0 if kind=="hit" else 1,"kind":kind,"power":1.0,"text":"Test" if kind=="hit" else ""})
	root.add_child(fx)
	for t in [0.1,0.1,1.0-1e-12]:
		for b in fx.bursts: b.age = b.life*t
		fx.queue_redraw()
		await process_frame
		await process_frame
		check(fx._ring_phase == 6 and fx.bursts[1].get("width",0.0)>0,"draw frozen super and label")
		check(fx.sim.barrage == 6 and fx.sim.fighters[1].frame == 8,"draw leaves combat unchanged")
	check(overlay.drawn,"progress bar probe")
	check(hud.draws > 0 and hud.stars == 3*hud.draws and hud.invalid == 0,"star fade and shape")
	print("RENDER cases=%d failures=%d" % [cases,failures])
	quit(1 if failures else 0)
