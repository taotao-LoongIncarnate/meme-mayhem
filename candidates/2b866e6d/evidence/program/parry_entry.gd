extends SceneTree
# 1089-1090 lies between the normal replay samples. Use the same input plan.
const Playback=preload("res://tests/fighter_replay.gd")
const PARTS=["upper_arm.L","forearm.L","hand.L","upper_arm.R","forearm.R","hand.R"]
const EXPECT=[135.42193,147.42659,118.13854,199.34183,200.22377,263.65340]
var errors:=0
var seen:={}
func expect(ok:bool,why:String):
	if not ok:
		printerr("FAIL ",why)
		errors+=1
func _initialize():call_deferred("run")
func run():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy":
		quit(2)
		return
	for res in ["fighters/oath.glb","fighters/echo.glb","visual/fighter_motion.gd"]:
		print("PARITY ",res," ",FileAccess.get_sha256("res://"+res))
	for seat in 2:
		var replay=Playback.new()
		var g=load("res://main.tscn").instantiate()
		replay.game=g
		root.add_child(g)
		replay.tap(KEY_M)
		replay.tap(KEY_RIGHT)
		if seat:replay.tap(KEY_TAB)
		replay.tap(KEY_ENTER)
		var previous:=[]
		var locked:=[]
		for i in range(1,1100):
			for row in Playback.PLAN:
				if i!=row[0] and i!=row[1]+1:continue
				for k in row[2].split("+"):replay.key(Playback.KEYS[k][seat],i==row[0])
			g._physics_process(1./60)
			g._process(1./60)
			g.fx._process(1./60)
			if i<1089:continue
			var actor=g.bodies[seat]
			var player=g.duel.fighters[seat]
			var samples:=[]
			for part in PARTS:samples.append(actor.socket(part))
			if seat==0:seen[i]=samples
			else:
				for j in PARTS.size():
					expect((samples[j]*Vector3(-1,1,1)).distance_to(seen[i][j])<.0001,"mirror "+str(i))
			if i==1089:
				expect(player.move=="parry","parry 1089")
				previous=samples
			if i==1090:
				var delta:=[]
				for j in PARTS.size():
					var mm:float=previous[j].distance_to(samples[j])*1000.
					delta.append(mm)
					expect(absf(mm-EXPECT[j])<.1,"delta "+PARTS[j])
				print("ENTRY seat=",seat," move=",player.move," frame=",player.frame," freeze=",g.duel.freeze," mm=",delta)
				expect(player.move=="counter" and player.frame==0 and g.duel.freeze==6,"entry")
				locked=samples
			if i>=1091 and i<=1096:expect(locked==samples,"freeze "+str(i))
			if i==1099:expect(player.move=="counter" and player.frame==3 and g.duel.freeze==10,"impact")
		replay.game=null
		g.free()
	print("PARRY_ENTRY seats=2 frames=22 failures=",errors)
	quit(int(errors>0))
