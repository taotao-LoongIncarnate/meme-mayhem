extends SceneTree
# End-to-end settings exercise with a scratch directory supplied after "--".
# The real user:// path is never read or written.
const Pref = preload("res://settings/preferences.gd")
const Page = preload("res://settings/panel.tscn")
var checks := 0
var failures := 0
var scratch: String


func _initialize() -> void:
	call_deferred("run")


func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL ",label)


func _write(path: String, body: String) -> void:
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_string(body)
	f.close()


func exercise_disk() -> void:
	var path := scratch.path_join("disk.json")
	var initial := Pref.defaults()
	check(initial == {"fast":true,"volume":100,"shake":100,"fullscreen":false,"muted":false,"reduce_flash":false},"defaults")
	check(Pref.load_settings(path)==initial and not FileAccess.file_exists(path),"missing does not write")
	for s in ["", "{", "[]", "null", "true", "{\"version\":1,\"settings\":null}",
			"{\"version\":\"1\",\"settings\":{\"fast\":false}}",
			"{\"version\":9,\"settings\":{\"volume\":0}}", "x".repeat(5000), "坏文件"]:
		_write(path,s)
		check(Pref.load_settings(path)==initial,"corrupt document")
		check(FileAccess.get_file_as_string(path)==s, "read preserves data")
	var dirty := {"volume":-5,"shake":101,"muted":"true","fast":0,"fullscreen":true,
			"reduce_flash":null,"max_fps":240,"vsync":false}
	_write(path,JSON.stringify({"version":1,"settings":dirty}))
	var clean := Pref.load_settings(path)
	check(clean.volume==0 and clean.shake==100,"clamping")
	check(clean.fast and not clean.muted and not clean.reduce_flash and clean.fullscreen,"type validation")
	check(clean.size()==6 and not clean.has("max_fps") and not clean.has("vsync"),"whitelist")
	check(Pref.sanitize({"volume":NAN,"shake":INF})==initial,"nonfinite")
	for i in 4:
		var config := {"volume":i*30,"shake":i*25,"fast":i%2==0,"muted":i%2==1,
			"reduce_flash":i%2==0,"fullscreen":i==3}
		check(Pref.save_settings(config,path)==OK,"replace existing")
		check(Pref.load_settings(path)==config,"roundtrip")
		check(not FileAccess.file_exists(path+".tmp") and not FileAccess.file_exists(path+".bak"),"no residual")
	var last := Pref.load_settings(path)
	check(DirAccess.rename_absolute(path,path+".bak")==OK,"simulate interrupted replacement")
	check(Pref.load_settings(path)==last,"fallback backup")
	check(Pref.save_settings(initial,path)==OK and Pref.load_settings(path)==initial,"repair")
	check(DirAccess.make_dir_absolute(path+".tmp")==OK,"block temp")
	check(Pref.save_settings(last,path)!=OK and Pref.load_settings(path)==initial,"failed save preserves prior file")


class FakeEffects extends RefCounted:
	var reduce_flash := false


class Host extends Node:
	var mode := "menu"
	var muted := false
	var fast := true
	var fx := FakeEffects.new()
	var changed := 0
	var exits := 0
	var panel
	var cursor := 3
	var paused := false
	func set_fast(enabled: bool):
		fast = enabled
		changed += 1
	func attach(view: Control, path: String):
		panel = view
		add_child(panel)
		panel.hide()
		panel.storage_path = path
		panel.setup(self)
		panel.closed.connect(func():
			exits += 1
			panel.hide())
	func key(k: int):
		if panel.visible:
			panel.handle_key(k)
			return
		if k == KEY_F4 and mode in ["menu","pause"]:
			panel.open()
			panel.show()
		elif k == KEY_M: muted = not muted
		elif k == KEY_F2: set_fast(not fast)


func exercise_scene() -> void:
	var path := scratch.path_join("menu.json")
	var host := Host.new()
	root.add_child(host)
	# Test the optional scene first, then the direct script instance used by main.
	var page = Page.instantiate()
	host.attach(page,path)
	check(not page.visible and not page.command("up"),"closed")
	host.mode="fight"
	host.key(KEY_F4)
	check(not page.visible,"fight does not open")
	host.mode="menu"
	host.key(KEY_F2)
	host.key(KEY_M)
	host.key(KEY_F4)
	var current := Pref.defaults()
	current.fast=false
	current.muted=true
	check(page.size.is_equal_approx(Vector2(1600,900)) and page.cursor==0 and page.visible and page.draft==current,"F4 reads live F2 and M")
	check(not page.handle_key(KEY_F3) and not page.command("unknown"),"irrelevant input")
	host.key(KEY_A)
	check(page.draft.volume==90 and page.volume==100 and page.draft.muted,"volume keeps mute")
	host.key(KEY_M)
	host.key(KEY_F2)
	check(not page.draft.muted and page.draft.fast and host.muted and not host.fast,"staged shortcuts")
	host.key(KEY_ESCAPE)
	check(host.exits==1 and not page.visible and page.draft==current and not FileAccess.file_exists(path),"cancel")
	check(host.mode=="menu" and host.cursor==3,"menu restored")
	host.mode="pause"
	host.paused=true
	host.key(KEY_F4)
	for i in 15: host.key(KEY_LEFT)
	check(page.draft.volume==0,"volume minimum")
	for i in 15: host.key(KEY_D)
	check(page.draft.volume==100,"volume maximum")
	host.key(KEY_LEFT)
	host.key(KEY_S)
	host.key(KEY_SPACE)
	host.key(KEY_DOWN)
	host.key(KEY_J)
	page.command("down")
	page.command("right")
	page.command("down")
	for i in 7: page.command("left")
	check(page.draft.shake==0, "shake minimum")
	page.command("right")
	page.command("down")
	page.command("accept")
	var expected := {"volume":90,"muted":false,"fast":true,"fullscreen":true,"shake":25,"reduce_flash":true}
	check(page.draft==expected and not FileAccess.file_exists(path),"draft only")
	page.command("down")
	page.command("right")
	check(page.cursor==7,"action navigation")
	host.key(KEY_KP_ENTER)
	check(host.exits==2 and Pref.load_settings(path)==expected and not page.visible,"save and close")
	check(host.mode=="pause" and host.paused and host.cursor==3,"pause preserved")
	check(is_equal_approx(page.shake_scale,0.25) and page.reduce_flash and host.fx.reduce_flash,"visual outputs")
	check(host.fast and not host.muted and host.changed==2 and page.volume==90,"applied")
	check(is_equal_approx(AudioServer.get_bus_volume_db(0),linear_to_db(0.9)) and not AudioServer.is_bus_mute(0),"audio bus")
	check(not page.handle_key(KEY_ENTER) and host.exits==2,"closed once")
	host.queue_free()
	await process_frame
	host=Host.new()
	root.add_child(host)
	page=preload("res://settings/panel.gd").new()
	host.attach(page,path)
	host.key(KEY_F4)
	check(page.draft==expected and host.fx.reduce_flash and host.changed==0,"restart settings")
	host.key(KEY_W)
	check(page.cursor==7,"wrap")
	host.key(KEY_LEFT)
	host.key(KEY_ENTER)
	check(page.draft==Pref.defaults() and page.cursor==7 and Pref.load_settings(path)==expected,"restore needs save")
	host.key(KEY_F4)
	check(host.exits==1 and Pref.load_settings(path)==expected,"cancel reset")
	host.key(KEY_F4)
	host.key(KEY_UP)
	host.key(KEY_UP)
	host.key(KEY_ENTER)
	host.key(KEY_ENTER)
	check(Pref.load_settings(path)==Pref.defaults() and host.exits==2 and page.shake_scale==1 and not page.reduce_flash,"save reset")
	page.storage_path=scratch
	host.key(KEY_F4)
	host.key(KEY_M)
	host.key(KEY_UP)
	host.key(KEY_ENTER)
	check(page.visible and page._error and page.draft.muted and not host.muted and host.exits==2,"write error stays open")
	await process_frame
	page.storage_path=path
	host.key(KEY_ENTER)
	check(host.exits==3 and AudioServer.is_bus_mute(0) and host.muted and Pref.load_settings(path).muted,"retry")
	host.key(KEY_M)
	host.key(KEY_F2)
	host.key(KEY_F4)
	check(not page.draft.muted and not page.draft.fast,"live shortcut state on reentry")
	for i in 10: host.key(KEY_LEFT)
	host.key(KEY_UP)
	host.key(KEY_ENTER)
	check(page.volume==0 and not host.muted and AudioServer.get_bus_volume_db(0)<=-79.9,"zero volume independent of mute")
	host.key(KEY_F4)
	host.key(KEY_UP)
	host.key(KEY_UP)
	host.key(KEY_ENTER)
	host.key(KEY_ENTER)
	host.queue_free()
	await process_frame


class LayoutProbe extends "res://settings/panel.gd":
	var frames := 0
	var lines := 0
	var boxes: Array[Rect2] = []
	var errors := {}
	var min_px := 1000.0
	var max_width_ratio := 0.0
	var scale_px := 1.0
	func _draw() -> void:
		frames += 1
		boxes.clear()
		super._draw()

	func _line(s: String, box: Rect2, px: int, color: Color, align := 0.0, latin := false) -> void:
		lines += 1
		var face := _digits if latin else _font
		var w := face.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,px).x
		var h := face.get_ascent(px)+face.get_descent(px)
		var glyphs := Rect2((box.position+Vector2((box.size.x-w)*align,(box.size.y-h)*0.5)).round(),Vector2(w,h))
		min_px = minf(min_px,px*scale_px)
		max_width_ratio = maxf(max_width_ratio,w/box.size.x)
		if w>box.size.x+0.5 or h>box.size.y+0.5:
			errors["overflow "+s+" "+str(glyphs.size)+" in "+str(box.size)] = true
		for ch in s:
			if not face.has_char(ch.unicode_at(0)):
				errors["missing glyph "+ch] = true
		# Title has a deliberate 6 px offset shadow and a shear transform.
		if s=="游戏设置":
			if color!=PAPER:
				super._line(s,box,px,color,align,latin)
				return
			glyphs=Rect2(84,70,w+28,102)
		if not Rect2(Vector2.ZERO,DESIGN).encloses(glyphs):
			errors["outside "+s] = true
		for other in boxes:
			if other.intersects(glyphs):
				errors["collision "+s+" "+str(glyphs)+" "+str(other)] = true
		boxes.append(glyphs)
		super._line(s,box,px,color,align,latin)


func exercise_layout() -> void:
	var p := LayoutProbe.new()
	root.add_child(p)
	p.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var holder := Host.new()
	p.storage_path = scratch.path_join("layout.json")
	p.setup(holder)
	p.open()
	for width in [1280,1600,1920]:
		root.size=Vector2i(width,width*9/16)
		await process_frame
		p.scale_px=width/1600.0
		var n := p.frames
		p.min_px = 1000.0
		for state in [Pref.defaults(),{"volume":0,"shake":0,"fast":false,"muted":true,"fullscreen":true,"reduce_flash":true},
				{"volume":10,"shake":25,"muted":true},{"volume":0,"shake":50},{"volume":99,"shake":75}]:
			p.open()
			p.draft = Pref.sanitize(state)
			for i in 8:
				check(p.cursor==i,"focus order")
				await process_frame
				p.command("down")
		p.open()
		p.storage_path = scratch
		p.command("up")
		p.command("accept")
		await process_frame
		check(p.frames-n>=41 and p.min_px >=18,"drawn frames")
		print("LAYOUT window=",root.size," page=",p.size," draws=",p.frames-n," min_px=",p.min_px)
	for area in [Vector2(1280,720),Vector2(1600,900),Vector2(1920,1080),Vector2(1440,900),Vector2(1920,1000)]:
		p.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT)
		p.size=area
		p.open()
		p.scale_px=minf(area.x/1600, area.y/900)
		await process_frame
		var bounds: Rect2 = p._canvas*Rect2(0,0,1600,900)
		check(Rect2(Vector2.ZERO,area).grow(0.1).encloses(bounds) and bounds.get_center().is_equal_approx(area*0.5), "fit "+str(area))
	check(p.lines > 3000 and p.min_px>=18, "minimum text size")
	check(p.errors.is_empty(),"layout " + str(p.errors))
	print("TYPE lines=",p.lines," max_width_ratio=",p.max_width_ratio," faults=",p.errors.size())
	p.queue_free()
	holder.free()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	if DisplayServer.get_name()!="headless" or args.size()!=1 or not args[0].is_absolute_path() or not DirAccess.dir_exists_absolute(args[0]) or args[0].begins_with("user://"):
		printerr("Provide a dedicated scratch directory after --")
		quit(2)
		return
	scratch = args[0].path_join("options-"+str(Time.get_ticks_usec()))
	if DirAccess.make_dir_absolute(scratch)!=OK:
		quit(2)
		return
	print("ISOLATED ",scratch)
	var mode := root.mode
	var fps := Engine.max_fps
	var vsync: int = ProjectSettings.get_setting("display/window/vsync/vsync_mode")
	exercise_disk()
	await exercise_scene()
	await exercise_layout()
	check(mode==root.mode,"no headless display change")
	check(fps==60 and Engine.max_fps==fps and vsync==1 and ProjectSettings.get_setting("display/window/vsync/vsync_mode")==vsync,"frame limit and vsync")
	print("OPTIONS cases=",checks," failures=",failures)
	quit(1 if failures else 0)
