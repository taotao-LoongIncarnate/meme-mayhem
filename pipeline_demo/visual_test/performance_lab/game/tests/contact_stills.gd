extends SceneTree
# One real battle tick per displayed pose. The same headless run gates the capture.
const D = preload("res://combat/duel.gd")
const STEP = 1.0/60
const RES = Vector2i(1280,720)
const SETS = [
	["close",false,.86,D.LIGHT,0,100,{4:"01-close-pre",5:"02-close-hit"}],
	["guard",true,1.19,D.LIGHT,D.GUARD,100,{4:"03-guard-pre",5:"04-guard"}],
	["limit",true,1.59,D.LIGHT,0,100,{4:"05-tip-pre",5:"06-tip-hit"}],
	["palm",false,3.0,D.SKILL|D.GUARD,0,100,{5:"07-support",8:"08-transfer",12:"09-palm-hit"}],
	["throw",false,1.02,D.RIGHT|D.HEAVY,0,100,{4:"10-grab",5:"11-throw-hit",18:"12-throw-send"}],
	["escape",false,1.1,D.RIGHT|D.HEAVY,D.UP,100,{8:"13-escape",12:"14-empty-grab"}],
	["heavy",false,3.0,D.HEAVY,0,100,{11:"15-miss",19:"16-recover"}],
	["ko",false,1.67,D.HEAVY,0,3,{10:"17-ko-pre",11:"18-ko",15:"19-ko-hold",40:"20-down"}],
	["palm",false,1.83,D.SKILL|D.GUARD,0,100,{11:"21-palm-pre",12:"22-palm-close"}],
]
var render := false
var main
var folder := ProjectSettings.globalize_path("res://").path_join("../stills")
var frames := 0
var shots := 0
var started := 0
var expected := {}
var manifest := {}
var bad := false

func _initialize():
	call_deferred("run")

func stop(why: String):
	bad=true
	printerr("STOP ",why)
	quit(1)

func protected_mode() -> bool:
	if Engine.max_fps != 60 or Engine.physics_ticks_per_second != 60: return false
	if ProjectSettings.get_setting("display/window/vsync/vsync_mode") != 1: return false
	if render and (DisplayServer.window_get_size()!=RES or DisplayServer.window_get_vsync_mode()!=DisplayServer.VSYNC_ENABLED): return false
	if main and (main.bench or main.settings_panel or not main.fast or root.msaa_3d!=Viewport.MSAA_DISABLED): return false
	return true

func run():
	started=Time.get_ticks_msec()
	render=DisplayServer.get_name()!="headless"
	if not protected_mode(): stop("initial limits");return
	if DirAccess.make_dir_recursive_absolute(folder)!=OK: stop("stills directory");return
	if render:
		if OS.get_cmdline_user_args()!=PackedStringArray(["--approved-contact-stills"]): stop("missing window allocation");return
		if not FileAccess.file_exists(folder.path_join("rehearsal.json")): stop("no rehearsal");return
		expected=JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("rehearsal.json")))
		if expected.size()!=22 or FileAccess.file_exists(folder.path_join("01-close-pre.png")): stop("invalid rehearsal or already collected");return
	main=load("res://main.tscn").instantiate()
	# Bypass the settings component during scene setup. Never open the user's file.
	main.captures="isolated"
	root.add_child(main)
	main.captures=""
	main.cpu=false
	main.set_process(false)
	main.set_physics_process(false)
	main.set_process_input(false)
	main.fx.set_process(false)
	print("LIMITS cap=",Engine.max_fps," vsync=",DisplayServer.window_get_vsync_mode() if render else 1," size=",DisplayServer.window_get_size()," fast=",main.fast," render=",render)
	for spec in SETS:
		if not protected_mode(): stop("mode");return
		main.swap=spec[1]
		main._reset(true)
		main.mode="fight"
		main.banner=""
		var f=main.duel.fighters[0]
		var t=main.duel.fighters[1]
		f.x=-spec[2]*.5
		t.x=spec[2]*.5
		t.hp=spec[5]
		main._camera(1,true)
		for i in range(-7,spec[6].keys().max()+1):
			await process_frame
			frames+=1
			if bad or frames>200 or Time.get_ticks_msec()-started>18000 or not protected_mode() or main.fx.paused: stop("frame guard");return
			main.held[0]=spec[3] if i==0 else 0
			main.held[1]=spec[4] if i==0 or (i>0 and spec[4]==D.GUARD) else 0
			main._physics_process(STEP)
			main._process(STEP)
			main.fx._process(STEP)
			if not spec[6].has(i): continue
			var key=spec[6][i]
			var j=main.bodies[0].joints
			var hand: Vector3=j.rear_fist if spec[0] in ["heavy","ko","palm"] else j.lead_fist
			var rec=str(spec[0]," T",i," ",f.state," F",f.frame," vs ",t.state," HP",t.hp," freeze=",main.duel.freeze," xy_mm=",roundi(hand.x*1000),",",roundi(hand.y*1000)," sole_mm=",roundi(j.lead_sole_y*1000),",",roundi(j.rear_sole_y*1000))
			manifest[key]=rec
			if render:
				if expected.get(key)!=rec: stop("rehearsal mismatch "+rec);return
				await RenderingServer.frame_post_draw
				if not protected_mode(): stop("capture mode");return
				var image=root.get_texture().get_image()
				if image==null or image.get_size()!=RES: stop("unexpected viewport");return
				if image.save_png(folder.path_join(key+".png"))!=OK: stop("PNG write");return
			shots+=1
			print(key," ",rec)
	if shots!=22: stop("incomplete");return
	var file=FileAccess.open(folder.path_join("captured.json" if render else "rehearsal.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify(manifest,"  "))
	file.close()
	print("DONE shots=",shots," frames=",frames," cap=",Engine.max_fps," fast=",main.fast," guard=",protected_mode())
	quit(0)
