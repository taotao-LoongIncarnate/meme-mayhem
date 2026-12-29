extends SceneTree
# End-of-screen throw and neutral light at both sides of the hit threshold.
const DT=1./60.
var h
var errors=0
var excess=0
var samples=0
func key(k,on):
	var e=InputEventKey.new()
	e.keycode=k
	e.physical_keycode=k
	e.pressed=on
	h._input(e)
func tap(k):
	key(k,true)
	key(k,false)
func trial(side,n):
	var grab=n==150
	var face=1 if side==0 else -1
	var ahead=KEY_D if side==0 else KEY_LEFT
	var retreat=KEY_RIGHT if side==0 else KEY_A
	var guard=KEY_5 if side==0 else KEY_I
	var button=(KEY_K if side==0 else KEY_2) if grab else (KEY_J if side==0 else KEY_1)
	h=load("res://main.tscn").instantiate()
	root.add_child(h)
	h._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	if h.cpu:tap(KEY_RIGHT)
	if h.swap!=(grab==bool(side)):tap(KEY_TAB)
	tap(KEY_ENTER)
	for j in 64:h._physics_process(DT)
	var body=h.bodies[side]
	var actor=h.duel.fighters[side]
	if h.mode!="fight" or h.cpu or h.training or not h.fast or actor.id!=("oath" if grab else "echo"):errors+=1
	key(ahead,true)
	if grab:key(retreat,true)
	var joint="forearm.L" if grab else "forearm.R"
	var old=Vector3.ZERO
	var previous_frame=-1
	var num=0
	for t in range(1,n+30):
		if t==n+1:
			if grab:
				key(retreat,false)
				key(guard,true)
			else:key(ahead,false)
			key(button,true)
		if t==n+2:
			key(button,false)
			if grab:key(ahead,false)
		h._physics_process(DT)
		if not grab or t>n:h._process(DT)
		var p=body.socket(joint)-Vector3(actor.x,actor.y,0.)
		if t==(171 if grab else n+4):
			if actor.move!=("throw" if grab else "light") or actor.frame!=(10 if grab else 3) or previous_frame!=actor.frame-1 or actor.face!=face or h.duel.freeze:errors+=1
			var dist=p.distance_to(old)
			if dist>.4:excess+=1
			print("BOUNDARY seat=",side+1," n=",n," tick=",t," frame=",actor.frame," move=",actor.move," arm=",joint," old=",old," now=",p," mm=",dist*1000.)
			num+=1
		previous_frame=actor.frame
		old=p
		h.fx._process(DT)
	if num!=1 or (h.duel.fighters[1-side].hp<100)!=(n!=30):errors+=1
	samples+=num
	if grab:key(guard,false)
	h.free()
func _initialize():go.call_deferred()
func go():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	paused=true
	for side in 2:
		for n in [150,30,31]:
			trial(side,n)
			await process_frame
	print("BOUNDARY samples=",samples," errors=",errors," above_400mm=",excess)
	quit(2 if errors or samples!=6 else int(excess>0))
