extends SceneTree
# Full double KO-to-rematch path. No direct edits to combatants or round state.
const DT=1.0/60.0
var g
var errors=0
var ticks=0
var seen_light=false
var seen_throw=false
var hits=0
var held={}
func expect(ok,why):
	if not ok:
		printerr("FAIL ",why)
		errors+=1
func key(k,on):
	if held.get(k,false)==on:return
	held[k]=on
	var e:=InputEventKey.new()
	e.physical_keycode=k
	e.keycode=k
	e.pressed=on
	g._input(e)
func tap(k):
	key(k,true)
	key(k,false)
func release_all():
	for k in held.keys():key(k,false)
func tick():
	g._physics_process(DT)
	g._process(DT)
	g.fx._process(DT)
	ticks+=1
func intro():
	expect(g.mode=="intro" and not g.cpu and not g.training and not g.showing and not g.auto,"local intro")
	for i in 64:tick()
	expect(g.mode=="fight" and g.clock==0,"control")
	expect(g.duel.fighters[0].hp==100 and g.duel.fighters[1].hp==100 and g.duel.winner==-1,"full reset")
func _initialize():call_deferred("start")
func start():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	paused=true
	g=load("res://main.tscn").instantiate()
	root.add_child(g)
	g._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	tap(KEY_M)
	expect(g.mode=="menu","menu")
	if g.cpu:tap(KEY_RIGHT)
	tap(KEY_ENTER)
	for r in 2:
		intro()
		expect(g.wins==[r,0] and g.round_id==r+1,"round")
		var next=0
		var h0=hits
		for n in 1800:
			if g.mode!="fight":break
			var f=g.duel.fighters[0]
			var opponent=g.duel.fighters[1]
			key(KEY_D,true)
			key(KEY_LEFT,n<14)
			key(KEY_1,n==14)
			key(KEY_5,n>=30)
			var attack=n>=next and not g.duel.freeze and f.move=="" and absf(f.x-opponent.x)<1.06
			key(KEY_K,attack)
			if attack:next=n+46
			tick()
			if f.move=="throw":seen_throw=true
			if opponent.move=="light":seen_light=true
			for event in g.duel.events:
				if event.kind=="hit" and event.i==1:hits+=1
		release_all()
		print("LOCAL round=",r+1," score=",g.wins," input_hits=",hits-h0," tick=",ticks)
		expect(g.mode=="end" and g.duel.winner==0 and g.duel.fighters[1].hp==0 and g.duel.remaining>0,"natural KO")
		expect(g.wins==[r+1,0] and hits>h0,"KO score")
		if errors:break
		for i in 95:tick()
	expect(seen_light and seen_throw,"both players")
	expect(g.mode=="result" and g.wins==[2,0],"best of three")
	if errors==0:
		tap(KEY_ENTER)
		intro()
		expect(g.round_id==1 and g.wins==[0,0] and g.recap.counts==[{},{}],"rematch")
		tap(KEY_J)
		tap(KEY_2)
		tick()
		expect(g.duel.fighters[0].move=="light" and g.duel.fighters[1].move=="upper","both seats after restart")
		print("LOCAL rematch=",g.wins," hp=",g.duel.fighters[0].hp,"/",g.duel.fighters[1].hp," moves=",g.duel.fighters[0].move,"/",g.duel.fighters[1].move)
	print("LOCAL_SET ticks=",ticks," hits=",hits," errors=",errors)
	g.free()
	quit(int(errors>0))
