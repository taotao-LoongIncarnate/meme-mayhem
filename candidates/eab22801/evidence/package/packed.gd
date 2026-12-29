extends SceneTree
# External verifier mounted on a release EXE. No test script is exported.
var h
var failures := 0
var count := 0
var report
func check(ok, note):
	count += 1
	if not ok:
		failures += 1
		print("FAIL|",note)

func _initialize():
	if DisplayServer.get_name() != "headless" or AudioServer.get_driver_name() != "Dummy":
		quit(92)
		return
	call_deferred("run")

func tap(code):
	for down in [true,false]:
		var k := InputEventKey.new()
		k.keycode = code
		k.physical_keycode = code
		k.pressed = down
		root.push_input(k,true)

func step(n=1):
	for i in n:
		h._physics_process(1.0/60.0)
		h._process(1.0/60.0)

func person(i):
	var f=h.duel.fighters[i]
	var a=h.bodies[i]
	var id=f.id
	var meta=report.models[id]
	var painted=0
	var surfaces=0
	var vertices=0
	var tex={}
	var mesh_names=[]
	check(f.label()==("誓约" if id=="oath" else "回响"),id+" label")
	check(a.role==id and a.error=="" and a.imported.scene_file_path==load("res://fighters/"+id+".glb").resource_path,id+" imported")
	check(a.skeleton is Skeleton3D and a.skeleton.get_bone_count()==45 and a.bones.size()==45,id+" rig")
	for key in meta.bones:
		check(a.bones.has(key) and a.skeleton.get_bone_name(a.bones[key]) in [key,key.replace(".","_")],key)
	check(a.motion.get_script()==load("res://visual/fighter_motion.gd"),id+" pose module")
	check(a.shadow.fast and a.shadow.paint.shader==load("res://visual/cast_shadow.gdshader"),id+" shadow")
	for m in a.meshes:
		mesh_names.append(m.mesh.resource_name)
		check(m.skin!=null and m.skin.get_bind_count()==45 and m.get_node(m.skeleton)==a.skeleton,id+" binding")
		for s in m.mesh.get_surface_count():
			surfaces+=1
			var flags=m.mesh.surface_get_format(s)
			vertices+=m.mesh.surface_get_array_len(s)
			check((flags&Mesh.ARRAY_FORMAT_WEIGHTS)!=0 and (flags&Mesh.ARRAY_FORMAT_BONES)!=0,id+" skin weights")
			var mat=m.mesh.surface_get_material(s)
			var live=m.get_active_material(s)
			check(mat is BaseMaterial3D and mat.resource_name in meta.materials,id+" material "+str(mat.resource_name))
			if live is ShaderMaterial:
				painted+=1
				check(live.shader==load("res://visual/fighter_surface.gdshader"),id+" shader")
			if mat is BaseMaterial3D and mat.albedo_texture:
				var t=mat.albedo_texture
				tex[t.resource_path]=[t.get_width(),t.get_height()]
				check(t.resource_path in meta.textures,id+" texture "+str(t.resource_path))
				if live is ShaderMaterial:
					check(live.get_shader_parameter("cloth_map")==t,id+" texture uniform")
				else:
					check(live.albedo_texture==t,id+" texture material")
	for path in meta.textures:
		check(tex.has(path),id+" missing map "+path)
		if tex.has(path): check(tex[path][0]==meta.textures[path][0] and tex[path][1]==meta.textures[path][1],path+" size")
	if not report.subsets.is_empty():
		check(painted==(7 if id=="oath" else 5) and a.finish._accents.size()==(0 if id=="oath" else 2),id+" material v2")
	check(painted>0 and surfaces==meta.surfaces and vertices>10000,id+" geometry")
	print("PERSON|",id,"|",f.label(),"|bones=",a.bones.size(),"|meshes=",mesh_names,"|surfaces=",surfaces,"|vertices=",vertices,"|painted=",painted,"|maps=",tex)

func demo():
	tap(KEY_F3)
	check(h.showing and not h.swap,"demo start")
	for id in ["oath","echo"]:
		check(h.duel.fighters[0].id==id,id+" demo")
		var a=h.bodies[0]
		var bone="fist_socket.L" if id=="oath" else "palm_socket.R"
		var first=a.skeleton.get_bone_global_pose(a.bones[bone]).origin
		var delta=0.0
		var acts={}
		var hits=0
		for n in 329:
			step()
			var f=h.duel.fighters[0]
			if f.move!="":
				acts[f.move]=true
				var pt=a.skeleton.get_bone_global_pose(a.bones[bone]).origin
				delta=maxf(delta,first.distance_to(pt))
			for ev in h.duel.events:
				if ev.kind=="hit": hits+=1
		print("DEMO|",id,"|moves=",acts.keys(),"|socket=",bone,"|travel=",delta,"|hits=",hits,"|guard=",h.demo_blocked)
		check(delta>.05 and hits>0 and not acts.is_empty(),id+" actions")
		if id=="echo": check(h.demo_blocked and acts.has("ninth"),"delayed ninth guard")
		else: check(acts.has("break") and acts.has("vow"),"oath palm")
		if id=="oath":step()
	tap(KEY_ESCAPE)
	step()
	check(h.mode=="menu" and not h.showing and not h.swap,"demo back")

func match_pair():
	var knockouts=0
	for i in 7000:
		if h.mode=="result":break
		if h.mode=="fight":
			var p=h.duel.fighters[0]
			var q=h.duel.fighters[1]
			if p.move=="" and not p.stun:
				if absf(p.x-q.x)>1.45:tap(KEY_D if p.x<q.x else KEY_A)
				else: tap(KEY_K)
		var was_fighting=h.mode=="fight"
		h._physics_process(1.0/60.0)
		if was_fighting and h.mode=="end" and h.duel.fighters[1].hp==0:
			knockouts+=1
	check(knockouts==2,"two KOs")
	print("KOS|",knockouts)
	print("RESULT|",h.mode,"|",h.wins,"|round=",h.round_id)
	check(h.mode=="result" and h.wins==[2,0] and h.round_id==2,"completed two rounds")


func verify_fonts():
	var chars=FileAccess.get_file_as_string("res://fonts/coverage.txt").trim_suffix("\n").trim_suffix("\r")
	check(chars.length()==633,"coverage.txt length")
	for file in ["res://fonts/OFL.txt","res://fonts/NOTICE.txt"]:
		var text=FileAccess.get_file_as_string(file)
		check("Copyright" in text and ("SIL Open Font License" in text or "SIL OPEN FONT LICENSE" in text),file)
	var files=load("res://fonts/ui_fonts.gd")
	var theme=load("res://fonts/game_theme.tres")
	check(theme.default_font==files.BODY and ProjectSettings.get_setting("gui/theme/custom","")=="res://fonts/game_theme.tres","embedded theme")
	check(h.overlay.normal==files.BODY and h.overlay.bold==files.BOLD and h.overlay.display==files.DISPLAY,"menu fonts")
	check(h.hud._bold==files.BOLD and h.hud._display==files.DISPLAY,"hud fonts")
	check(h.settings_panel._font==files.BOLD and h.settings_panel._digits==files.DISPLAY and h.feedback.font==files.BOLD,"settings training fonts")
	for path in report.subsets:
		var font=load(path)
		check(font is FontFile and not font.allow_system_fallback and font.fallbacks.is_empty(),path+" isolated")
		var hash=HashingContext.new()
		hash.start(HashingContext.HASH_SHA256)
		hash.update(font.data)
		check(hash.finish().hex_encode()==report.subsets[path],path+" bytes")
		var missing=""
		for ch in chars:
			if not font.has_char(ch.unicode_at(0)):missing+=ch
		check(missing=="",path+" missing "+missing)
		print("EMBED|",path,"|family=",font.get_font_name(),"|bytes=",font.data.size(),"|glyphs=",chars.length()-missing.length(),"|system_fallback=",font.allow_system_fallback)

func run():
	report=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	var home=OS.get_user_data_dir().replace("\\","/").to_lower()
	check(home.begins_with(OS.get_environment("APPDATA").replace("\\","/").to_lower()+"/"),"APPDATA isolation")
	for asset in report.assets:
		check(ResourceLoader.exists(asset) and load(asset)!=null,asset)
	check(not ResourceLoader.exists("res://training/verify.gd"),"training test leak")
	print("LOAD|",report.assets.size(),"|headless=",DisplayServer.get_name(),"|audio=",AudioServer.get_driver_name())
	h=load("res://main.tscn").instantiate()
	root.add_child(h)
	if h.bodies.size()!=2 or h.asset_error!="":
		print("FAIL|asset setup ",h.asset_error)
		quit(8)
		return
	step(2)
	var cap=ProjectSettings.get_setting("application/run/max_fps",0)
	var vs=ProjectSettings.get_setting("display/window/vsync/vsync_mode",-1)
	var ticks=Engine.physics_ticks_per_second
	var msaa=h.get_viewport().msaa_3d
	print("MODE|",h.mode,"|cap=",cap,"|vsync=",vs,"|ticks=",ticks,"|fast=",h.fast,"|MSAA=",msaa,"|atlas=",load("res://ui/portraits.png").get_size())
	check(h.mode=="menu" and h.fast and h.cpu and vs==1 and cap==60 and ticks==60 and msaa==Viewport.MSAA_2X,"default mode")
	check(h.hud!=null and h.stage.name=="LanternQuay" and h.stage.has_method("set_performance_mode"),"scene HUD")
	var portrait=load("res://ui/portraits.png")
	check(portrait.get_width()==report.atlas[0] and portrait.get_height()==report.atlas[1],"atlas dimensions")
	if not report.subsets.is_empty(): verify_fonts()
	var font=h.overlay.bold
	var missing=""
	for ch in "誓约回响快递员技师重庆夜市格挡":
		if not font.has_char(ch.unicode_at(0)):missing+=ch
	print("FONT|",font.get_font_name(),"|missing=",missing)
	if report.subsets.is_empty():
		check(missing=="","local CJK coverage")
	else:
		var absent=""
		for ch in report.used:
			if not font.has_char(ch.unicode_at(0)):absent+=ch
		print("UI_LITERALS|",report.used.length(),"|missing=",absent)
		check(absent=="" and report.used.length()>=533,"runtime literal coverage")
	check(h.bodies[0].skeleton!=h.bodies[1].skeleton,"independent rigs")
	person(0)
	person(1)
	demo()
	tap(KEY_RIGHT)
	step()
	tap(KEY_ENTER)
	step(70)
	check(h.mode=="fight" and not h.cpu,"local versus")
	match_pair()
	tap(KEY_ENTER)
	step(70)
	check(h.mode=="fight" and h.round_id==1 and h.wins==[0,0] and not h.cpu,"rematch")
	print("REMATCH|",h.mode,"|",h.wins)
	match_pair()
	tap(KEY_DOWN)
	tap(KEY_DOWN)
	tap(KEY_ENTER)
	step()
	check(h.mode=="menu","return to menu")
	tap(KEY_TAB)
	step()
	tap(KEY_ENTER)
	step(70)
	check(h.mode=="fight" and h.wins==[0,0] and h.duel.fighters[0].id=="echo" and h.bodies[0].role=="echo","reselect")
	print("RESELECT|",h.mode,"|",h.bodies[0].role,"|",h.bodies[1].role)
	print("PACK_AUDIT|checks=",count,"|failures=",failures)
	quit(1 if failures else 0)
