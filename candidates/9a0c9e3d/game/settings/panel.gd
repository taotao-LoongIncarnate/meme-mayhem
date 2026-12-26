extends Control
## The host owns visibility, F4 routing and pause. Changes are staged until
## "保存并返回". Only explicit confirmation persists preferences.
signal closed

const Preferences = preload("res://settings/preferences.gd")
const KEYS := ["volume", "muted", "fast", "fullscreen", "shake", "reduce_flash"]

# Read by the camera and visual effects layers. Defaults preserve the shipped game.
var shake_scale := 1.0
var reduce_flash := false
var volume := 100
var storage_path := Preferences.PATH

var draft := Preferences.defaults()
var cursor := 0
var _host: Node
var _before := Preferences.defaults()
var _active := false
var _fullscreen := false
var _error := false


func setup(host: Node) -> void:
	_host = host
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	if not _storage_allowed():
		return
	var stored := Preferences.read_saved(storage_path)
	if not stored.is_empty():
		if "--high" in OS.get_cmdline_user_args():
			stored.fast = false
		_apply(stored)


func _storage_allowed() -> bool:
	# Automated games never load a local player's preferences. Tests opt into
	# persistence by assigning an absolute scratch path before setup().
	return DisplayServer.get_name() != "headless" or (storage_path.is_absolute_path() \
			and not storage_path.begins_with("user://") and not storage_path.begins_with("res://"))


func _is_fullscreen() -> bool:
	if DisplayServer.get_name() == "headless":
		return _fullscreen
	return get_window().mode in [Window.MODE_FULLSCREEN, Window.MODE_EXCLUSIVE_FULLSCREEN]


func _apply(values: Dictionary) -> void:
	volume = values.volume
	shake_scale = float(values.shake) / 100.0
	reduce_flash = values.reduce_flash
	if "fx" in _host and _host.fx != null and "reduce_flash" in _host.fx:
		_host.fx.reduce_flash = reduce_flash
	_host.muted = values.muted
	# Game bus only. Leave the device, individual voice levels and M key alone.
	AudioServer.set_bus_volume_db(0, linear_to_db(float(volume)/100.0) if volume > 0 else -80.0)
	AudioServer.set_bus_mute(0, _host.muted)
	if _host.fast != values.fast:
		_host.set_fast(values.fast)
	if _is_fullscreen() != values.fullscreen and DisplayServer.get_name() != "headless":
		# The main viewport size_changed hook updates 3D scaling after a resize.
		get_window().mode = Window.MODE_FULLSCREEN if values.fullscreen else Window.MODE_WINDOWED
	_fullscreen = values.fullscreen


func open() -> void:
	# Snapshot runtime F2/M and the actual window mode on every entry.
	_before = {"fast":_host.fast, "muted":_host.muted, "volume":volume,
			"fullscreen":_is_fullscreen(), "shake":roundi(shake_scale*100.0),
			"reduce_flash":reduce_flash}
	draft = _before.duplicate()
	cursor = 0
	_active = true
	_error = false
	queue_redraw()


func _finish() -> void:
	_active = false
	closed.emit()


func _value(i: int) -> String:
	match i:
		1: return "开启" if draft.muted else "关闭"
		2: return "流畅优先" if draft.fast else "高画质"
		3: return "全屏" if draft.fullscreen else "窗口"
		5: return "开启" if draft.reduce_flash else "关闭"
	return ""


func _adjust(i: int, amount: int) -> void:
	if i >= KEYS.size():
		cursor = 7 if i == 6 else 6
		return
	var key: String = KEYS[i]
	if key in ["volume", "shake"]:
		var step := 10 if i == 0 else 25
		draft[key] = clampi(draft[key]+step*amount, 0, 100)
	else:
		draft[key] = not draft[key]


func command(action: String) -> bool:
	if not _active:
		return false
	_error = false
	match action:
		"up": cursor = posmod(cursor-1, 8)
		"down": cursor = posmod(cursor+1, 8)
		"left", "right":
			_adjust(cursor, -1 if action=="left" else 1)
		"mute": _adjust(1, 1)
		"quality": _adjust(2, 1)
		"back":
			draft = _before.duplicate()
			_finish()
		"accept":
			if cursor == 7:
				_error = not _storage_allowed() or Preferences.save_settings(draft, storage_path) != OK
				if not _error:
					_apply(draft)
					_finish()
			elif cursor == 6:
				draft = Preferences.defaults()
				cursor = 7
			else:
				_adjust(cursor, 1)
		_: return false
	queue_redraw()
	return true


func handle_key(key: int) -> bool:
	match key:
		KEY_W, KEY_UP: return command("up")
		KEY_S, KEY_DOWN: return command("down")
		KEY_A, KEY_LEFT: return command("left")
		KEY_D, KEY_RIGHT: return command("right")
		KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_J: return command("accept")
		KEY_ESCAPE, KEY_F4: return command("back")
		KEY_F2: return command("quality")
		KEY_M: return command("mute")
	return false


# Fixed 1600 × 900 canvas, like the existing overlay. No per-frame repaint.
const INK := Color("#101027")
const PLATE := Color("#292842")
const PAPER := Color("#fff6de")
const GOLD := Color("#ffca47")
const RED := Color("#ff604b")
const CYAN := Color("#49ecff")
const MUTED := Color("#b6c3dd")
const DESIGN := Vector2(1600, 900)
const LABELS := ["音效音量", "静音", "画质", "显示模式", "震屏强度", "减弱闪光", "恢复默认", "保存并返回"]
const NOTES := [
	["调整对战和菜单的音效。", "每次调节 10%。"],
	["关闭全部游戏声音。", "解除静音后保留原音量。"],
	["流畅优先适合核显。", "高画质开启阴影和抗锯齿。"],
	["选择窗口或全屏显示。", "保存后切换显示模式。"],
	["调整受击时的镜头晃动。", "设为 0% 可关闭震屏。"],
	["降低击中时的闪光强度。", "招式和伤害判定不变。"],
	["恢复六项初始设置。", "选中保存后才会生效。"],
	["将设置保存在这台电脑。", "下次启动时自动读取。"],
]
var _font := SystemFont.new()
var _digits := SystemFont.new()
var _canvas: Transform2D


func _ready() -> void:
	_font.font_names = PackedStringArray(["Microsoft YaHei", "Noto Sans SC", "DengXian", "SimHei"])
	_font.font_weight = 900
	_digits.font_names = PackedStringArray(["Impact", "Arial Black", "Microsoft YaHei"])
	_digits.font_weight = 900


func _bar(x: float, y: float, w: float, h: float, fill: Color, tilt := 0.0) -> void:
	if w < 0.5 or h < 0.5:
		return
	if tilt == 0:
		draw_rect(Rect2(x, y, w, h), fill)
		return
	draw_colored_polygon([Vector2(x+tilt, y), Vector2(x+w+tilt, y),
			Vector2(x+w, y+h), Vector2(x, y+h)], fill)


func _line(s: String, box: Rect2, px: int, color: Color, align := 0.0, latin := false) -> void:
	var face := _digits if latin else _font
	var advance := face.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
	var baseline := (box.size.y + face.get_ascent(px) - face.get_descent(px))*0.5
	var at := box.position + Vector2((box.size.x-advance)*align, baseline)
	draw_string(face, at.round(), s, HORIZONTAL_ALIGNMENT_LEFT, -1, px, color)


func _arrow(center: Vector2, sign_x: float, color: Color) -> void:
	draw_polyline([center+Vector2(-5*sign_x,-10), center+Vector2(5*sign_x,0),
			center+Vector2(-5*sign_x,10)], color, 4, true)


func _row(i: int) -> void:
	var y := 199.0 + 79*i
	var on := i == cursor
	var x := 105.0 if on else 93.0
	var fg := INK if on else PAPER
	var value_color := INK if on else CYAN
	_bar(x, y, 870, 68, GOLD if on else PLATE, 14)
	if on:
		_bar(x-17, y, 9, 68, PAPER, 14)
		_bar(x, y+64, 870, 4, RED, 1)
	_line("0%d" % (i+1), Rect2(x+25, y+6, 52, 54), 26, Color("#83451c") if on else MUTED, 0.5, true)
	_line(LABELS[i], Rect2(x+96, y+4, 180, 58), 31, fg)
	if i in [1, 2]:
		_bar(x+287, y+15, 58, 37, INK, 7)
		_line("M" if i == 1 else "F2", Rect2(x+290, y+13, 58, 41), 23, GOLD if on else PAPER, 0.5, true)
	if i in [0, 4]:
		var amount: int = draft[KEYS[i]]
		var segments := 10 if i == 0 else 4
		var step := 238.0 / segments
		for n in segments:
			var bx := x + 430 + n*step
			var f := clampf(float(amount)*segments/100.0 - n, 0, 1)
			_bar(bx, y+23, step-5, 22, Color("#ca8737") if on else Color("#484664"), 5)
			_bar(bx, y+23, (step-5)*f, 22, value_color, 5)
		_line("%d%%" % amount, Rect2(x+685, y+3, 106, 60), 35, value_color, 1, true)
	else:
		_line(_value(i), Rect2(x+443, y+4, 343, 58), 29, value_color, 0.5)
	if on:
		_arrow(Vector2(x+398, y+33), -1, INK)
		_arrow(Vector2(x+826, y+33), 1, INK)


func _actions() -> void:
	for i in range(6,8):
		var x := 93 + 453*(i-6)
		var on := cursor == i
		var fill := GOLD if on else (PLATE if i == 6 else CYAN)
		_bar(x, 698, 417, 68, fill, 14)
		if on:
			_bar(x-15, 698, 8, 68, PAPER, 14)
			_bar(x, 762, 417, 4, RED, 1)
		_line(LABELS[i], Rect2(x+22, 701, 370, 60), 30, PAPER if not on and i==6 else INK, 0.5)
		if on:
			_arrow(Vector2(x+57,731), 1, INK)


# The stamp changes with focus. Shapes are static and safe for reduced motion.
func _stamp(o: Vector2, c: Color) -> void:
	draw_circle(o, 109, Color("#171731"), true, -1, true)
	draw_arc(o, 102, -2.75, 0.25, 56, c, 5, true)
	draw_arc(o, 102, 0.39, 3.38, 56, RED, 5, true)
	for j in 12:
		var a := Vector2.UP.rotated(TAU*j/12)
		draw_line(o + a*84, o + a*91, Color("#575475"), 3, true)
	match cursor:
		0, 1:
			draw_colored_polygon([o+Vector2(-57,-19),o+Vector2(-35,-19),o+Vector2(-5,-48),
					o+Vector2(-5,48),o+Vector2(-35,19),o+Vector2(-57,19)], PAPER)
			if draft.muted or draft.volume == 0:
				for d in [-1,1]:
					draw_line(o+Vector2(12,19*d), o+Vector2(51,-19*d), RED, 9, true)
			else:
				for n in ceili(draft.volume*0.03):
					draw_arc(o, 24+n*17, -0.78, 0.78, 18, c, 7, true)
		2, 3:
			draw_rect(Rect2(o-Vector2(57,43), Vector2(114,75)), PAPER, false, 7, true)
			draw_line(o+Vector2(0,33), o+Vector2(0,49), PAPER, 6, true)
			draw_line(o+Vector2(-31,50), o+Vector2(31,50), PAPER, 7, true)
			if cursor == 2:
				for i in 4:
					var h := 10+i*10
					draw_rect(Rect2(o+Vector2(-38+i*21,15-h),Vector2(13,h)), c if i<2 or not draft.fast else PLATE)
			else:
				var s := 1.0 if draft.fullscreen else 0.64
				for v in [Vector2(-1,-1),Vector2(1,-1),Vector2(1,1),Vector2(-1,1)]:
					var p: Vector2 = o + Vector2(0,-5) + Vector2(38,22)*v*s
					draw_polyline([p-Vector2(0,12*v.y),p,p-Vector2(16*v.x,0)], c, 5, true)
		4:
			var amp: float = draft.shake*0.45
			draw_polyline([o+Vector2(-62,0),o+Vector2(-43,0),o+Vector2(-27,-amp*0.52),
					o+Vector2(-8,amp),o+Vector2(12,-amp),o+Vector2(30,amp*0.5),
					o+Vector2(44,0),o+Vector2(62,0)], c, 8, true)
		5:
			draw_circle(o,28,GOLD,true,-1,true)
			for j in 8:
				var dir := Vector2.UP.rotated(TAU*j/8)
				draw_line(o+dir*40, o+dir*(48 if draft.reduce_flash else 64), c, 7, true)
			if draft.reduce_flash:
				draw_line(o+Vector2(-44,48), o+Vector2(44,-48), INK, 17, true)
				draw_line(o+Vector2(-44,48), o+Vector2(44,-48), RED, 8, true)
		6:
			draw_arc(o, 47, -2.85, 2.52, 56, c, 9, true)
			draw_polyline([o+Vector2(-56,-42),o+Vector2(-46,-10),o+Vector2(-16,-24)],c,8,true)
		7:
			draw_polyline([o+Vector2(-50,0),o+Vector2(-14,35),o+Vector2(52,-36)], c, 14, true)


func _draw() -> void:
	if size.x <= 0 or size.y <= 0:
		return
	var k := minf(size.x / DESIGN.x, size.y / DESIGN.y)
	_canvas = Transform2D(0.0, Vector2(k,k), 0, (size - DESIGN*k)*0.5)
	draw_rect(Rect2(Vector2.ZERO, size), INK)
	draw_set_transform_matrix(_canvas)
	for i in 8:
		_bar(1062+i*43, 0, 24, 900, Color("#181836"), 180)
	_bar(98, 48, 90, 10, RED, 3)
	_line("NIGHT MARKET    /    OPTIONS", Rect2(206,30,440,45), 23, GOLD, 0, true)
	draw_set_transform_matrix(_canvas * Transform2D(Vector2.RIGHT, Vector2(-0.14, 1), Vector2(102, 70)))
	_line("游戏设置", Rect2(6,6,420,96), 70, Color("#9f3840"))
	_line("游戏设置", Rect2(0,0,420,96), 70, PAPER)
	draw_set_transform_matrix(_canvas)
	_bar(413,103,95,46,GOLD,9)
	_line("F4", Rect2(418,101,95,49), 30, INK, 0.5, true)
	var status := "尚未保存" if draft != _before else "当前设置"
	if _error:
		status = "保存失败，请重试"
	_bar(1115,90,369,61,PLATE,14)
	_bar(1115,90,10,61,RED if _error else CYAN,14)
	_line(status,Rect2(1144,94,335,52),27,RED if _error else PAPER,0.5)
	_bar(94,174,1400,3,Color("#454261"),2)
	for i in KEYS.size():
		_row(i)
	_actions()
	# Selected option and a short, stable explanation.
	_bar(1009,199,465,567,Color("#242341"),37)
	_bar(1046,199,465,7,CYAN,1)
	for col in 7:
		for row in 5:
			draw_circle(Vector2(1378+col*16-row*2,226+row*16), 1.0+0.44*col, Color(CYAN,0.14),true,-1,true)
	_stamp(Vector2(1260,353), CYAN)
	_line(LABELS[cursor], Rect2(1050,482,420,68), 39, GOLD, 0.5)
	var note: Array = NOTES[cursor]
	if cursor == 0 and draft.muted:
		note = ["当前已静音。", "按 M 解除静音。"]
	elif cursor == 1 and draft.volume == 0:
		note = ["当前音量为 0%。", "提高音量后才有声音。"]
	elif _error:
		note = ["无法写入设置文件。", "请检查目录权限或磁盘空间。"]
	for i in 2:
		_line(note[i], Rect2(1044,568+i*44,422,44), 25, PAPER, 0.5)
	_bar(1080,687,342,2,Color("#565476"))
	_line("60 帧上限    /    垂直同步开启", Rect2(1045,697,415,46), 23, MUTED, 0.5)
	_bar(94,798,1400,3,Color("#454261"),2)
	var hints := [["↑ ↓","选择"],["← →","调整"],["Enter","确认"],["Esc","取消并返回"]]
	if _host and "controls" in _host and not _host.controls.devices.is_empty():
		hints[2][0] = "A"
		hints[3][0] = "B"
	for i in hints.size():
		var x: float = [103,408,720,1046][i]
		_bar(x,822,102,45,PLATE,8)
		_line(hints[i][0],Rect2(x+4,820,102,48),25,CYAN,0.5)
		_line(hints[i][1],Rect2(x+135,820,236,48),25,PAPER)
	draw_set_transform_matrix(Transform2D.IDENTITY)
