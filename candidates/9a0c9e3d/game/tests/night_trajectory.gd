extends SceneTree

const Body = preload("res://visual/body.gd")
const Duel = preload("res://combat/duel.gd")
# The headless dummy renderer cannot read back MultiMesh transforms.
# Observe matrices before they are sent to the renderer instead.
class Measured extends Body:
	var floor_y := INF
	var index := -1
	var bad := false
	func _put(p: Vector3, basis: Basis, size: Vector3, tint: Color, kind: int):
		var tr := basis.scaled_local(size)
		if not tr.is_finite() or tr.determinant() <= 0 or not p.is_finite(): bad = true
		var axis := tr.transposed().y.abs()
		var radius: float = Vector2(axis.x,axis.z).length() if kind%2==1 else maxf(axis.x,axis.z)+.65*minf(axis.x,axis.z)
		var y := p.y-.5*maxf(axis.y+radius*(.84 if kind%2==1 else .76),axis.y*(.78 if kind%2==1 else .72)+radius)
		if y < floor_y: floor_y=y; index=1000*kind+slots[kind]
		super._put(p,basis,size,tint,kind)
var errors: Array[String] = []
var max_gap := 0.0
var min_sole := INF
var max_step := 0.0
var step_code := ""
var min_floor := INF
var floor_code := ""
var frames := 0
var slots := {}
var worst_arm := {}
var worst_foot := {}
var drift := 0.0
var extent := {}
var penetrations := {}
func _initialize():
	call_deferred("run")

func worst(dest: Dictionary, state: String, n: int, shift: float):
	if not state in dest or shift > dest[state][0]:
		dest[state] = [snappedf(shift,.001),n]

func run():
	for id in ["oath","echo"]:
		var actor = Measured.new()
		root.add_child(actor)
		actor.setup(id)
		for face in [1,-1]:
			var f = Duel.Fighter.new(id,0 if face==1 else 1)
			var states := Duel.MOVES.keys()+["idle","crouch","guard","lowguard","block","hit","walk","jump","win","ko"]
			for st in states:
				f.move = st if Duel.MOVES.has(st) else ""
				f.state = st
				f.face = face
				f.x = 0
				f.held = Duel.RIGHT if face == 1 else Duel.LEFT
				var prev := {}
				var total := int(f.duration()) if f.move != "" else 42
				for i in total:
					f.frame = i
					f.y = .6 if st in ["jump","air"] else 0.
					f.walk_phase = .24*i
					f.flash = maxi(0,4-i) if st in ["block","hit"] else 0
					f.stun = maxi(0,18-i) if st in ["block","hit"] else 0
					if st=="walk": f.x += .082*face
					if f.move!="" and i < Duel.MOVES[st][0]: f.x += float(Duel.MOVES[st][8])*face/Duel.MOVES[st][0]
					actor.floor_y = INF
					actor.show_pose(f,1.0/60)
					frames += 1
					var points: Dictionary = actor.joints
					var tag := "%s/%s/%d/%d"%[id,st,face,i]
					if not slots.has(id): slots[id]=Array(actor.slots)
					if slots[id] != Array(actor.slots): errors.append(tag+" slots")
					for k in ["lead","rear"]:
						var delta := maxf(points[k+"_fist"].distance_to(points[k+"_elbow"]),points[k+"_elbow"].distance_to(points[k+"_shoulder"]))
						max_gap = maxf(max_gap,delta)
						min_sole = minf(min_sole,points[k+"_sole_y"])
						if i > 0:
							var shift: float = points[k+"_elbow"].distance_to(prev[k+"_elbow"])
							if shift>max_step: max_step = shift; step_code = tag+k
							worst(worst_arm,st,i,shift)
							worst(worst_foot,st,i,points[k+"_ankle"].distance_to(prev[k+"_ankle"]))
							if st=="walk" and i>5 and points[k+"_sole_y"] < .002 and prev[k+"_sole_y"] < .002:
								drift = maxf(drift,absf(points[k+"_ankle"].x-prev[k+"_ankle"].x+.082))
					if st in ["light","heavy","sweep","upper"] and i==Duel.MOVES[st][0]:
						extent[id+"_"+st] = [points.lead_fist.x,points.rear_fist.x,points.lead_ankle.x]
					if actor.bad: errors.append(tag+" invalid transform")
					if actor.floor_y+f.y < -.0001:
						var label := "%s/%s:%d"%[id,st,actor.index]
						penetrations[label] = minf(0, minf(actor.floor_y+f.y,penetrations.get(label,0.0)))
					if actor.floor_y+f.y < min_floor:
						min_floor = actor.floor_y+f.y
						floor_code = tag+":"+str(actor.index)
					prev = points.duplicate()
					actor.show_pose(f,0.0)
					if prev != actor.joints: errors.append(tag+" changed in freeze")
		actor.free()
	if min_floor < -.0001 or min_sole < -.0001 or drift>.0002 or max_gap>.46 or max_step>.40: errors.append("motion bounds exceeded")
	var report = {"errors":errors.slice(0,6),"samples":frames,"moves":Duel.MOVES.size(),"slots":slots,"max_arm_link":max_gap,"min_sole":min_sole,"walk_stance_drift_m":drift,"max_elbow_step":max_step,"elbow_pose":step_code,"max_elbow_by_state":worst_arm,"max_ankle_by_state":worst_foot,"lower_bound":min_floor,"lowest_pose":floor_code,"extent":extent}
	var dir := ProjectSettings.globalize_path("res://").path_join("../.runs/verification")
	DirAccess.make_dir_recursive_absolute(dir)
	var file := FileAccess.open(dir.path_join("trajectory.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify(report,"  "))
	file.close()
	print("floor ",min_floor," ",floor_code," ",penetrations," errors ",errors.size())
	quit(0 if errors.is_empty() else 1)


