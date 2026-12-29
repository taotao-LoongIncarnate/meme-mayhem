extends SceneTree
const Finish := preload("res://visual/fighter_material.gd")
const Motion := preload("res://visual/fighter_motion.gd")
const Duel := preload("res://combat/duel.gd")
var total := 0
var failed := 0
var cases := 0

func check(ok: bool, detail: String):
	total += 1
	if not ok:
		failed += 1
		push_error(detail)

func _initialize():
	if DisplayServer.get_name() != "headless":
		quit(2)
		return
	verify.call_deferred()

func verify():
	var uniforms := []
	for field in Finish.SURFACE.get_shader_uniform_list():
		uniforms.append(field.name)
	print("Shader reflection ", uniforms)
	for key in ["finish", "alternate", "cloth_map", "impact"]:
		check(key in uniforms, "Missing uniform " + key)
	var dirs := OS.get_cmdline_user_args()
	if dirs.is_empty(): dirs.append("res://fighters")
	for folder in dirs:
		for role in ["echo", "oath"]:
			var path := folder.path_join(role + ".glb")
			var scene: Node3D
			if path.begins_with("res://"):
				scene = load(path).instantiate()
			else:
				var doc := GLTFDocument.new()
				var state := GLTFState.new()
				check(doc.append_from_file(path, state) == OK, path)
				scene = doc.generate_scene(state)
			print("ASSET ", role, " ", FileAccess.get_sha256(path))
			run_pair(scene, role)
			scene.free()
	check(cases == dirs.size()*2, "incomplete test run")
	check(preload("res://body_test.gd").new().run(root), "Body integration")
	check(preload("res://pose_probe.gd").new().capture(root), "skin probes")
	print("FINISH pairs=",cases," checks=",total," failures=",failed)
	quit(int(failed > 0))

func run_pair(scene: Node3D, role: String):
	var clone := scene.duplicate() as Node3D
	# Match Body's lifecycle, including mesh registration before applying overrides.
	root.add_child(scene)
	root.add_child(clone)
	var left: Array[MeshInstance3D] = []
	var right: Array[MeshInstance3D] = []
	left.assign(scene.find_children("*","MeshInstance3D",true,false))
	right.assign(clone.find_children("*","MeshInstance3D",true,false))
	check(not left.is_empty() and left.size()==right.size(), "meshes")
	var a := Finish.new()
	var b := Finish.new()
	a.setup(left,role)
	b.setup(right,role)
	var count := 0
	for i in left.size():
		var mesh := left[i].mesh
		check(mesh == right[i].mesh, "test must share GLB")
		for s in mesh.get_surface_count():
			var base := mesh.surface_get_material(s) as BaseMaterial3D
			var m := right[i].get_surface_override_material(s)
			check(m != null and m != base and m != left[i].get_active_material(s), "override " + base.resource_name)
			if not m: continue
			count += 1
			check(m.next_pass == null, "extra pass")
			if m is ShaderMaterial:
				check(m.get_shader_parameter("cloth_map") == base.albedo_texture, "texture " + base.resource_name)
				check(m.get_shader_parameter("finish") is Vector4, "profile")
				var profile: Vector4 = m.get_shader_parameter("finish")
				check((profile.x==6) == (base.resource_name=="echo.Enamel"), "glint isolation")
				check((profile.x==5) == (base.resource_name in ["echo.Alloy","03 Brushed"]), "metal isolation")
			elif base.resource_name.contains("Citrine"):
				check(m.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA and m.depth_draw_mode == BaseMaterial3D.DEPTH_DRAW_DISABLED and not m.no_depth_test and m.albedo_color.a <= .121, "lens depth")
				check(m.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED and not m.vertex_color_use_as_albedo, "anti-glare lens")
				check(base.transparency != m.transparency and base.vertex_color_use_as_albedo, "lens untouched")
			else:
				check(base.resource_name.contains("Signal") and m.emission_enabled and m.emission_energy_multiplier < .47 and base.emission_energy_multiplier > 1, "LED")
	check(count == 7 and b._cloth.size() == 1 and b._paint.size() == (5 if role=="echo" else 7), "coverage")
	var motion := Motion.new()
	var sk := clone.find_children("*","Skeleton3D",true,false)[0] as Skeleton3D
	motion.setup(sk,role)
	var fighter := Duel.Fighter.new(role,1)
	var original := b._paint.duplicate()
	for action in ["idle","walk","jump","crouch","guard","light","heavy","hit","ko","win"]:
		fighter.state = action
		fighter.move = action if Duel.MOVES.has(action) else ""
		for face in [-1,1]:
			fighter.face = face
			clone.scale = Vector3(face,1,1)
			for tick in 8:
				fighter.frame = tick
				motion.apply_pose(fighter, 1.0/60.0, 2.5)
				var flash: float = [-1.,0.,.25,.5,1.,2.,NAN,0.][tick]
				var expected: float = [0.,0.,.25,.5,1.,1.,0.,0.][tick]
				var alt := tick < 7
				b.update(alt,flash)
				b.update(alt,flash)
				check(sk.get_bone_global_pose(0).is_finite() and original == b._paint, "pose or material changed")
				for m in b._paint:
					check(m.get_shader_parameter("impact")==expected and m.get_shader_parameter("alternate")== (alt and b._cloth.has(m)), "flash or alt")
				for m in a._paint:
					check(m.get_shader_parameter("impact")==0.0 and not m.get_shader_parameter("alternate"), "shared colour")
	b.update(true,1.0)
	b.setup(right,role)
	check(b._paint.size()==original.size() and b._cloth.size()==1 and not b._alt and b._flash==0.0, "reset")
	print("Pair ",role," slots=",count," poses=160 draw_overrides=",b._paint.size()," cloth=",b._cloth.size())
	clone.free()
	cases += 1
