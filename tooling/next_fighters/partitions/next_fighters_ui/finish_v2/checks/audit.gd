extends SceneTree
func _initialize():
	if DisplayServer.get_name()!="headless":
		quit(2)
		return
	var failures := 0
	for version in ["old","fighters"]:
		for role in ["echo","oath"]:
			var path := "res://%s/%s.glb"%[version,role]
			var scene = load(path).instantiate()
			print("ASSET ",path," ",FileAccess.get_sha256(path))
			for mi in scene.find_children("*","MeshInstance3D",true,false):
				var mesh: ArrayMesh = mi.mesh
				for s in mesh.get_surface_count():
					var m := mesh.surface_get_material(s) as BaseMaterial3D
					var arrays := mesh.surface_get_arrays(s)
					var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
					var mean := Vector3.ZERO
					for c in colors: mean+=Vector3(c.r,c.g,c.b)
					mean/=float(colors.size())
					print("SOURCE ",m.resource_name," ",colors.size()," color_mean=",mean," paint=",m.vertex_color_use_as_albedo," sRGB=",m.vertex_color_is_srgb," albedo=",m.albedo_color," tex=",m.albedo_texture!=null," transparency=",m.transparency," cull=",m.cull_mode," depth=",m.depth_draw_mode," rough=",m.roughness," metal=",m.metallic," emit=",m.emission," energy=",m.emission_energy_multiplier," lod=",mesh._get_surfaces()[s].get("lods",[]).size() if mesh.has_method("_get_surfaces") else -1)
					if colors.is_empty(): failures+=1
			scene.free()
	print("AUDIT failures=",failures)
	quit(int(failures>0))
