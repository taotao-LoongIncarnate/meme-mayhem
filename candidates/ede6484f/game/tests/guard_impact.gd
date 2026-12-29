extends SceneTree
# Replay the 157th step of the actual local versus capture in both directions.
const D=preload("res://combat/duel.gd")
const DT=1./60.
const KEYS=[[KEY_A,KEY_D,KEY_W,KEY_S,KEY_J,KEY_K,KEY_L,KEY_I],
	[KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN,KEY_1,KEY_2,KEY_3,KEY_5]]
var g
var previous:=[0,0]
var checks:=0
var failures:=0
const Field=preload("res://visual/guard_field.gd")

func projection_cases():
	for facing in [1,-1]:
		var palm:=Vector2(708,428)
		var sign_x:=Vector2(facing,0)
		for unit in [.6,1.,1.15]:
			var last:=0.
			for gap in [6.,70.,155.,214.]:
				var view:=Field.layout(palm,palm-sign_x*gap*unit+Vector2.UP*52,facing,unit,palm+sign_x*90.*unit,true,false)
				var crouch:=Field.layout(palm,view.eyes,facing,unit,palm,false,true)
				var m:Transform2D=view.plane
				expect(m.is_finite() and absf(m.determinant())>100.,"finite shield")
				expect(view.rx>=last and view.ry>crouch.ry,"close shield")
				expect((view.center.x-view.eyes.x)*facing-view.half>26.*unit,"eye clearance")
				expect((m*Vector2.UP-view.center).x*facing<0,"tilt mirrored")
				last=view.rx


func expect(ok:bool,reason:String):
	checks+=1
	if not ok:
		printerr("FAIL ",reason)
		failures+=1

func key(code:int,pressed:bool):
	var event:=InputEventKey.new()
	event.physical_keycode=code
	event.keycode=code
	event.pressed=pressed
	g._input(event)

func tap(code:int):
	key(code,true)
	key(code,false)

func step(masks:Array):
	for pressed in [false,true]:
		for seat in 2:
			for i in 8:
				var bit:=1<<i
				if (masks[seat]^previous[seat])&bit and bool(masks[seat]&bit)==pressed:
					key(KEYS[seat][i],pressed)
	previous=masks
	g._physics_process(DT)
	g._process(DT)
	g.fx._process(DT)

func trial(side:int,guard:bool,dim:bool,walk:=10):
	previous=[0,0]
	g=load("res://main.tscn").instantiate()
	root.add_child(g)
	g._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	g.rng.seed=3814
	g.settings_panel.reduce_flash=dim
	tap(KEY_RIGHT)
	if side==1:tap(KEY_TAB)
	tap(KEY_ENTER)
	expect(g.mode=="intro" and not g.cpu and not g.training,"local intro")
	for i in 157:
		var masks:=[0,0]
		if g.mode=="fight":
			var t:int=g.clock+1
			if t<=walk:masks=[D.RIGHT,D.LEFT]
			if t==walk+2:masks[side]=D.SKILL
			if t==81:masks[side]=D.HEAVY
			if guard and t>=74:masks[1-side]=D.GUARD
		step(masks)
	var atk=g.duel.fighters[side]
	var target=g.duel.fighters[1-side]
	expect(g.elapsed==157 and g.clock==93 and atk.id=="oath" and atk.move=="break" and atk.frame==12 and target.id=="echo","exact replay")
	var fx=g.fx
	var b:Dictionary={}
	var tags:=[]
	for item in fx.bursts:
		if item.kind=="label" and item.age<item.life:
			tags.append(fx.label_box(item))
		if item.kind==("guard" if guard else "hit") and item.i==1-side:b=item
	# Hold the scene at the contact step while CanvasItem emits the actual geometry.
	await process_frame
	await process_frame
	expect(g.elapsed==157,"unscheduled advancement")
	var state:float=g.bodies[1-side].finish._paint[0].get_shader_parameter("impact")
	expect(target.flash>0 and state==(0. if guard or dim else 1.),"guard and accessibility flash")
	expect(not b.is_empty() and b.get("move","")=="break","burst move")
	if guard:
		expect(target.hp==98 and target.state=="block" and g.duel.freeze==4,"block timing")
		expect(tags.size()==2 and not tags[0].intersects(tags[1]),"separate callouts")
		for rect in tags:
			expect(rect.position.y>=130 and rect.position.x>=0 and rect.end.x<=1600,"caption safe")
			for body in g.bodies:
				var head:Vector2=g.camera.unproject_position(body.socket("head"))
				expect(not rect.grow(85.).has_point(head),"caption head")
		var field:Dictionary=fx.shield(target,b)
		if not field.is_empty() and b.has("fist"):
			var palm:Vector2=field.palm
			var center:Vector2=field.center
			var eyes:Vector2=field.eyes
			var tip:=Vector2(g.camera.unproject_position(b.fist))
			var contact:Vector2=fx.guard_contact(b)
			var margin:float=(center.x-eyes.x)*target.face-field.half
			expect(is_equal_approx(absf(atk.x-target.x),1.81 if walk==10 else .86),"spacing")
			expect(margin>50.,"shield overlaps eyes")
			expect(field.rx>30. if walk==10 else field.rx<30.,"shield perspective")
			expect(contact.x>=minf(tip.x,palm.x) and contact.x<=maxf(tip.x,palm.x),"spark beyond glove")
			var slate:Vector2=g.camera.unproject_position(g.bodies[1-side].socket("prop_socket.L"))
			for rect in tags:expect(not rect.grow(76.).has_point(slate),"caption covers tablet")
			if side==0:
				# Pin the two real camera routes in equivalent 1280x720 pixels.
				var tip_ref:=Vector2(741.2,344.3) if walk==10 else Vector2(640.9,342.3)
				var palm_ref:=Vector2(775.9,335.) if walk==10 else Vector2(702.5,337.9)
				expect((tip*.8).distance_to(tip_ref)<1.,"reference glove")
				expect((palm*.8).distance_to(palm_ref)<1.,"reference palm")
			expect((center.x-palm.x)*target.face>=0 and center.distance_to(palm)<83.,"shield palm distance")
			expect((center.x-tip.x)*target.face<23. and contact.distance_to(tip)<77.,"impact detached from glove")
			print("GUARD157 walk=",walk," seat=",side+1," dim=",dim," center=",center," palm=",palm," eyes=",eyes," glove=",tip," spark=",contact," margin=",margin," radii=",Vector2(field.rx,field.ry)," captions=",tags)
			for i in 4:
				step(previous)
				expect(g.bodies[side].weapon("break")==b.fist and g.bodies[1-side].weapon("guard")==b.p,"frozen sockets")
		else:expect(false,"missing guard geometry")
	else:
		expect(target.state=="hit" and target.hp<98 and fx.shield(target).is_empty(),"unblocked")
	# Run _draw on the Dummy renderer as well as testing the analytic layout.
	await process_frame
	await process_frame
	g.free()

func _initialize():run.call_deferred()

func run():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy":
		quit(2)
		return
	paused=true
	projection_cases()
	for side in 2:
		for dim in [false,true]:
			for guard in [true,false]:await trial(side,guard,dim)
			await trial(side,true,dim,16)
	print("GUARD_IMPACT cases=12 checks=",checks," failures=",failures)
	quit(int(failures>0))
