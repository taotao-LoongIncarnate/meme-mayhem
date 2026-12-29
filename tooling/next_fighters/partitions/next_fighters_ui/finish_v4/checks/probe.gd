extends SceneTree

# Isolated headless project. No importer and no production user://.
var failures := 0
var checks := 0
var hold := []
var base: String

class RiseProbe extends "res://visual/sparks.gd":
	var paths := 0
	func _draw():
		for side in [-1,1]:
			var a:=Vector2(700,290)
			for t in [0.0, .24, .47, .88, .99999]:
				_rise_mist(a,side,t,1.-t)
				for travel in [Vector2(side*2.01,0),Vector2(0,side*95.),Vector2(side*198.,145.)]:
					_rise_hit(a,a+travel,travel.orthogonal().normalized(),1.1,Color.AQUA,Color.WHITE)
					paths+=1

func _initialize():
	call_deferred("run")

func check(ok: bool, why: String):
	checks += 1
	if not ok:
		failures += 1
		print("FAIL ",why)

func run():
	base = OS.get_cmdline_user_args()[0]
	check(DisplayServer.get_name()=="headless","display")
	check(Engine.max_fps==60,"fps")
	check(ProjectSettings.get_setting("display/window/vsync/vsync_mode",1)==1,"vsync setting")
	for name in ["visual/fighter_surface.gdshader","stage/market.gd"]:
		print(name, " ",FileAccess.get_sha256("res://"+name))
	var surface: Shader = load("res://visual/fighter_surface.gdshader")
	var keys := []
	for p in surface.get_shader_uniform_list():
		keys.append(str(p.name))
	check(keys==["cloth_map","finish","alternate","impact"],"uniform order")
	print("uniforms ",keys)
	var code := surface.code
	check(code.count("texture(")==1 and code.count("sampler2D")==1 and code.count("fwidth(")==1,"cost")
	for forbidden in ["ALPHA","EMISSION","hint_screen_texture","SCREEN_TEXTURE","discard;","DEPTH ="]:
		check(not code.contains(forbidden),forbidden)
	var previews := []
	for role in ["echo","oath"]:
		var fixture := inspect_glb(role)
		var a = check_role(fixture,role,false)
		var b = check_role(fixture,role,true)
		check(a._paint[0]!=b._paint[0],"per-instance isolation")
		check(a._paint[0].get_shader_parameter("impact")==0.0,"flash leak")
		previews.append([a,b])
		fixture.free()
	# No PNG/JPG imports. Register distinct stand-ins for atlas identity and floor switching.
	for atlas in ["kitchens","lettering","wayfinding"]:
		var texture := GradientTexture2D.new()
		texture.take_over_path("res://stage/"+atlas+".png")
		hold.append(texture)
	var floor_mat := StandardMaterial3D.new()
	floor_mat.take_over_path("res://stage/baked.tres")
	hold.append(floor_mat)
	var a_stats := stage_check("res://stage/baseline.gd")
	var b_stats := stage_check("res://stage/market.gd")
	check(a_stats==b_stats and a_stats.size()==3,"stage layout")
	print("stage batching ",b_stats)
	print("visual/sparks.gd ",FileAccess.get_sha256("res://visual/sparks.gd"))
	var fx:=RiseProbe.new()
	fx.paused=true
	root.add_child(fx)
	await process_frame
	await process_frame
	check(fx.paths>=30 and fx.bursts.is_empty() and fx.shake==0.,"FX calls")
	print("Rise paths ",fx.paths)
	fx.free()
	print("V4 checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)

func stage_check(file: String) -> Dictionary:
	var market = load(file).new()
	var deck := MeshInstance3D.new()
	deck.name="Terrace"
	market.add_child(deck)
	var sun := DirectionalLight3D.new()
	sun.name="Sun"
	market.add_child(sun)
	market.set_performance_mode(true)
	root.add_child(market)
	check(not sun.shadow_enabled and deck.material_override==hold[3],"flow")
	market.set_performance_mode(false)
	check(sun.shadow_enabled and not deck.material_override,"quality")
	market.set_performance_mode(true)
	var stats := {}
	for label in ["RiverMarket","HillsideStation","Monorail"]:
		var mesh: ArrayMesh=market.get_node(label).mesh
		var indices:=0
		for i in mesh.get_surface_count():
			indices += mesh.surface_get_array_index_len(i)
			var m:=mesh.surface_get_material(i)
			check(m!=null and m.next_pass==null,"single-pass")
			if label=="RiverMarket" and m is StandardMaterial3D and m.albedo_texture==hold[2]:
				var arrays:=mesh.surface_get_arrays(i)
				var v:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
				check(v.size()==8,"exit pair")
				var span:=v[6].x-v[0].x
				var h:=v[0].y-v[2].y
				print(file," signs ",span," x ",h," y=",v[0].y,"..",v[2].y," uv=",arrays[Mesh.ARRAY_TEX_UV])
				check(is_equal_approx((v[1].x-v[0].x)/h,4.0),"atlas aspect")
				if file.ends_with("market.gd"):
					check(span<2.7 and span>2.55 and v[0].y<0.50 and v[2].y>0.15,"sign placement")
		stats[label]=[mesh.get_surface_count(),indices]
	var rail:MeshInstance3D=market.get_node("Monorail")
	var x:=rail.position.x
	market._process(1.0/60.0)
	check(is_equal_approx(rail.position.x-x,4.47/60.0),"train")
	market.free()
	return stats

func check_role(fixture: MeshInstance3D, role: String, alt: bool):
	var driver=load("res://visual/fighter_material.gd").new()
	var instance:=MeshInstance3D.new()
	instance.mesh=fixture.mesh
	var meshes:Array[MeshInstance3D]=[instance]
	driver.setup(meshes,role)
	check(driver._cloth.size()==1,"cloth")
	check(driver._paint.size()==(5 if role=="echo" else 7),"paint count")
	for flash in [NAN,-0.5,1.4,.21,1.0 if alt else 0.0]:
		driver.update(alt,flash)
		for mat in driver._paint:
			check(mat.get_shader_parameter("alternate")== (alt and mat in driver._cloth),"alt")
			check(is_equal_approx(mat.get_shader_parameter("impact"),clampf(flash,0.0,1.0) if is_finite(flash) else 0.0),"flash")
	if role=="echo":
		check(driver._accents.size()==2,"lens/led")
		for m in driver._accents:
			if m.transparency==BaseMaterial3D.TRANSPARENCY_ALPHA:
				check(m.depth_draw_mode==BaseMaterial3D.DEPTH_DRAW_DISABLED and m.albedo_color.a<=.121,"lens")
			else:
				check(m.emission_energy_multiplier<=.461,"LED")
	instance.free()
	return driver

# Extract uncompressed GLB data in-place, not via an importer.
func inspect_glb(role: String) -> MeshInstance3D:
	var file:=base+"/fighters/"+role+".glb"
	var data:=FileAccess.get_file_as_bytes(file)
	print(role," ",FileAccess.get_sha256(file))
	var count:=data.decode_u32(12)
	var doc:Dictionary=JSON.parse_string(data.slice(20,20+count).get_string_from_utf8())
	var mesh:=ArrayMesh.new()
	for p in doc.meshes[0].primitives:
		var material:Dictionary=doc.materials[p.material]
		var mat:=StandardMaterial3D.new()
		mat.resource_name=material.name
		if material.get("alphaMode","OPAQUE")=="BLEND":
			mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
		var arr:=[]
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3.ZERO,Vector3.UP,Vector3.RIGHT])
		arr[Mesh.ARRAY_COLOR]=PackedColorArray([Color.WHITE,Color.WHITE,Color.WHITE])
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
		mesh.surface_set_material(mesh.get_surface_count()-1,mat)
		var arrays:=[]
		for id in [p.attributes.POSITION,p.attributes.NORMAL,p.indices]:
			var ac:Dictionary=doc.accessors[id]
			var bv:Dictionary=doc.bufferViews[ac.bufferView]
			var start:=int(28+count+bv.get("byteOffset",0)+ac.get("byteOffset",0))
			check(not bv.has("byteStride"),"unpacked")
			# JSON numbers are floats; Array.has uses strict Variant type equality.
			var kind:=int(ac.componentType)
			check(float(kind)==float(ac.componentType),"integral accessor type")
			if kind==5126:
				arrays.append(data.slice(start,start+int(ac.count)*12).to_vector3_array())
			else:
				check(kind in [5123,5125],"index type")
				var step:=2 if kind==5123 else 4
				check(int(bv.byteLength)>=int(ac.count)*step,"index buffer length")
				var index:=PackedInt32Array()
				index.resize(int(ac.count))
				for i in index.size():
					index[i]=data.decode_u16(start+i*2) if step==2 else data.decode_u32(start+i*4)
				arrays.append(index)
		var v:PackedVector3Array=arrays[0]
		var n:PackedVector3Array=arrays[1]
		var ix:PackedInt32Array=arrays[2]
		var flipped:=0
		var tiny:=0
		var area:=0.0
		var bad:=0.0
		var bad_norm:=0
		for normal in n:
			if not normal.is_finite() or absf(normal.length()-1.0)>.01:
				bad_norm+=1
		for j in range(0,ix.size(),3):
			var a:=ix[j]
			var b:=ix[j+1]
			var c:=ix[j+2]
			var cross:=(v[b]-v[a]).cross(v[c]-v[a])
			var mass:=cross.length()
			area+=mass
			if mass<=1e-12:
				tiny+=1
			elif cross.dot(n[a]+n[b]+n[c])<0.0:
				flipped+=1
				bad+=mass
		check(bad_norm==0,"unit normals")
		print(material.name," ",material.get("alphaMode","OPAQUE")," tris=",ix.size()/3," tiny=",tiny," opposed=",flipped," area%=",snappedf(100*bad/area,.00001)," nonunit=",bad_norm)
	var out:=MeshInstance3D.new()
	out.mesh=mesh
	return out
