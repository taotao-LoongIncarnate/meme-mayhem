extends SceneTree
const D = preload("res://combat/duel.gd")
const NewBody = preload("res://visual/body.gd")
var old := GDScript.new()
var errors := []
var rows := {}
var frames := 0
var checks := 0
var folder := ProjectSettings.globalize_path("res://").path_join("../reports")
class Stage extends Node3D:
	var duel

func _initialize():
	call_deferred("run")

func check(value: bool, tag: String):
	checks += 1
	if not value:
		errors.append(tag)
		if errors.size() <= 8: printerr(tag)

func desc(f):
	return [f.state,f.move,f.frame,f.hp,f.x,f.y,f.face,f.stun,f.connected,f.touched,f.stock,f.timer,f.vow,f.combo,f.flash]

func sample(actor,f,t, hand: String):
	var j = actor.joints
	var gap: float = (t.x-f.x)*f.face
	return {
		"f":f.frame,"state":f.state,"gap":gap,"hp":t.hp,"enemy":t.state,
		"x":j[hand+"_fist"].x,"y":j[hand+"_fist"].y,"other_x":j[("rear" if hand=="lead" else "lead")+"_fist"].x,
		"hip_x":j.hip.x,"hip_y":j.hip.y,"head_y":j.head.y,
		"front_x":f.x*f.face+j.lead_ankle.x,"rear_x":f.x*f.face+j.rear_ankle.x,
		"front_y":j.lead_sole_y+f.y,"rear_y":j.rear_sole_y+f.y,"root_y":f.y,
		"wrist_gap_y":j.lead_fist.y-j.rear_fist.y,
		"depth_x":j[hand+"_fist"].x-gap,"chest_x":j.chest.x
	}

func glove_distance(a,b,f,t,hand: String):
	var glove = a.joints[hand+"_fist"]+Vector3(0,f.y,0)
	var closest := INF
	for key in ["lead_fist","rear_fist"]:
		var opp = b.joints[key]
		var center := Vector3((t.x-f.x)*f.face-opp.x,t.y+opp.y,opp.z)
		closest = minf(closest,glove.distance_to(center))
	return closest

func take(label: String, echo: bool, gap: float, key: int, defend: int, ticks: int, hand: String, mirrored: bool, lethal:=false):
	var host = Stage.new()
	host.duel = D.new(echo)
	root.add_child(host)
	var duel = host.duel
	var f = duel.fighters[0]
	var t = duel.fighters[1]
	var dir := -1 if mirrored else 1
	f.x=0.0
	f.face=dir
	t.face=-dir
	t.x=gap*dir
	if lethal: t.hp=3
	if mirrored:
		key=reflect(key)
		defend=reflect(defend)
	var actors = [old.new(),NewBody.new(),old.new(),NewBody.new()]
	for i in 4:
		var a = actors[i]
		var who = f if i<2 else t
		host.add_child(a)
		a.setup(who.id)
		a.show_pose(who,0.0)
	var timeline := []
	for i in ticks:
		if duel.winner<0:
			duel.tick(key if i==0 else 0,defend if i==0 or defend & D.GUARD else 0)
		else:
			for who in duel.fighters:
				who.frame += 1
				who.y=move_toward(who.y,0,.064)
				who.flash=maxi(0,who.flash-1)
		var dt := 0.0 if duel.freeze and duel.winner<0 else 1.0/60
		var data := [desc(f),desc(t)]
		for k in 4:
			var who = f if k<2 else t
			actors[k].show_pose(who,dt)
			if k%2==1:
				var j=actors[k].joints
				check(actors[k].batches.size()==4,label+" batches")
				for side in ["lead","rear"]:
					check(j[side+"_sole_y"]>=-.0001,label+" sole")
					var arm = j[side+"_elbow"].distance_to(j[side+"_shoulder"])
					var fore = j[side+"_elbow"].distance_to(j[side+"_fist"])
					check(arm<.47 and fore<.47,"%s %d %d %s links %.4f %.4f"%[label,i,k,side,arm,fore])
				if dt==0:
					var prev=j.duplicate()
					actors[k].show_pose(who,0.0)
					check(prev==actors[k].joints,label+" hitstop")
		check(data==[desc(f),desc(t)],label+" wrote combat")
		var before = sample(actors[0],f,t,hand)
		var after = sample(actors[1],f,t,hand)
		before["gloves"]=glove_distance(actors[0],actors[2],f,t,hand)
		after["gloves"]=glove_distance(actors[1],actors[3],f,t,hand)
		before["defender_lead"]=actors[2].joints.lead_fist.x
		after["defender_lead"]=actors[3].joints.lead_fist.x
		before["defender_head_y"]=actors[2].joints.head.y+t.y
		after["defender_head_y"]=actors[3].joints.head.y+t.y
		if mirrored:
			var original = rows[label][i].candidate
			for field in ["x","y","hip_x","hip_y","front_y","rear_y"]:
				check(is_equal_approx(original[field],after[field]),label+" mirror "+field)
		else:
			timeline.append({"tick":i,"freeze":duel.freeze,"base":before,"candidate":after})
		frames += 1
	if not mirrored: rows[label]=timeline
	host.free()

func reflect(keys:int)->int:
	return (keys & ~(D.LEFT|D.RIGHT)) | ((keys&D.RIGHT)>>1) | ((keys&D.LEFT)<<1)

func run():
	old.source_code=FileAccess.get_file_as_string(ProjectSettings.globalize_path("res://").path_join("../integrated.gd.txt"))
	if old.reload()!=OK: quit(1);return
	for mirror in [false,true]:
		for echo in [false,true]:
			var who := "echo_" if echo else "oath_"
			take(who+"close",echo,.86,D.LIGHT,0,27,"lead",mirror)
			take(who+"guard",echo,1.19,D.LIGHT,D.GUARD,28,"lead",mirror)
			take(who+"throw",echo,1.02,D.RIGHT|D.HEAVY,0,48,"lead",mirror)
			take(who+"tech",echo,.94,D.RIGHT|D.HEAVY,D.LEFT|D.HEAVY,30,"lead",mirror)
			take(who+"miss",echo,1.1,D.RIGHT|D.HEAVY,D.UP,38,"lead",mirror)
			take(who+"jump",echo,2.4,D.UP|D.RIGHT,0,56,"lead",mirror)
			take(who+"hit",echo,1.38,D.LIGHT,0,28,"lead",mirror)
			take(who+"ko",echo,1.38,D.LIGHT,0,53,"lead",mirror,true)
		take("step",false,3.0,D.SKILL|D.GUARD,0,44,"rear",mirror)
		take("step_close",false,.86,D.SKILL|D.GUARD,D.GUARD,44,"rear",mirror)
		take("step_mid",false,1.32,D.SKILL|D.GUARD,0,44,"rear",mirror)
		take("evade",false,2.0,D.SKILL|D.GUARD|D.LEFT,0,48,"rear",mirror)
		take("heavy_miss",false,3.0,D.HEAVY,0,40,"rear",mirror)
		take("heavy_hit",false,1.67,D.HEAVY,0,48,"rear",mirror)
		take("heavy_guard",false,1.34,D.HEAVY,D.GUARD,47,"rear",mirror)
		take("heavy_ko",false,1.67,D.HEAVY,0,59,"rear",mirror,true)
		take("upper",true,1.19,D.HEAVY,0,45,"rear",mirror)
	var file := FileAccess.open(folder.path_join("takes.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify({"ticks":frames,"checks":checks,"errors":errors.slice(0,8),"takes":rows}))
	file.close()
	print("Replay takes=",rows.size()," both faces ticks=",frames," checks=",checks," failures=",errors.size())
	quit(int(not errors.is_empty()))
