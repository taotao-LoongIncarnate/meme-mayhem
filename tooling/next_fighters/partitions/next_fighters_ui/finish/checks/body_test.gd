extends SceneTree
## Optional integration test for a copy with the material hook already in Body.
const Body := preload("res://visual/body.gd")
const Duel := preload("res://combat/duel.gd")
var errors := 0
var calls := 0

func _initialize():
	if DisplayServer.get_name() != "headless":
		quit(2)
		return
	run.call_deferred()

func run():
	for role in ["echo", "oath"]:
		var body := Body.new()
		root.add_child(body)
		if not body.setup(role):
			push_error(body.error)
			quit(1)
			return
		var fighter := Duel.Fighter.new(role, 1)
		for same in [false, true, false]:
			var opponent := Duel.Fighter.new(role if same else ("echo" if role=="oath" else "oath"), 0)
			body.reset_pose([opponent, fighter])
			for facing in [-1, 1]:
				fighter.face = facing
				for reduced in [false,true,false]:
					body.reduce_flash = reduced
					for value in [0,4,3,2,1,0]:
						fighter.flash = value
						fighter.state = "hit" if value > 0 else "idle"
						body.show_pose(fighter,1.0/60.0)
						var target: float = 0.0 if reduced else 0.25*value
						if body.finish._cloth.size()!=1 or body.finish._paint.is_empty():
							errors += 1
						for mat in body.finish._paint:
							if mat.get_shader_parameter("alternate") != (same and mat in body.finish._cloth): errors += 1
							if mat.get_shader_parameter("impact") != target: errors += 1
						calls += 1
		print("BODY ",role," ",FileAccess.get_sha256("res://fighters/"+role+".glb"))
		body.free()
	print("BODY calls=",calls," errors=",errors)
	quit(int(errors!=0 or calls!=216))
