extends Control
## main owns visibility, mode, input and timing. See training/README.md.
const Coach = preload("res://training/coach.gd")
const INK := Color("101027f5")
const PAPER := Color("fff6de")
const GOLD := Color("ffca47")
const ICE := Color("49ecff")
const CORAL := Color("ff8d77")
const LEFT := Rect2(24, 693, 390, 97)
const RIGHT := Rect2(1186, 693, 390, 97)
const FOOTER := Rect2(18, 866, 1430, 28)
var coach := Coach.new()
var host
var font := SystemFont.new()
var _pad := false
var _has_controls := false
var _has_settings := false
var _has_dummy := false
var _duel_id := 0
var _has_camera := false
var _compact_ticks := 0

func setup(owner_node):
	host = owner_node
	mouse_filter = MOUSE_FILTER_IGNORE
	focus_mode = FOCUS_NONE
	_has_controls = "controls" in host
	_has_settings = "settings_open" in host
	_has_dummy = "dummy" in host
	_has_camera = "camera" in host
	font.font_names = PackedStringArray(["Microsoft YaHei","Noto Sans SC","DengXian"])
	font.font_weight = 800
	if not visibility_changed.is_connected(_on_visibility):
		visibility_changed.connect(_on_visibility)

func _on_visibility():
	if _active() and host.duel != null and host.duel.get_instance_id() == _duel_id:
		coach.sync_buttons(host.duel.fighters[0])
		queue_redraw()

func _active() -> bool:
	return host != null and host.training and not host.showing and host.mode == "fight" and (not _has_settings or not host.settings_open)

func begin_session():
	coach = Coach.new()
	_duel_id = 0
	_compact_ticks = 0

func reset():
	if host == null or host.duel == null: return
	_duel_id = host.duel.get_instance_id()
	coach.reset(host.duel)
	_compact_ticks = 0
	_pad = _has_controls and host.controls.seats[0] >= 0
	queue_redraw()

func toggle():
	if not _active(): return
	if host.duel.get_instance_id() != _duel_id: reset()
	coach.toggle()
	queue_redraw()

func step():
	if not _active(): return
	if host.duel.get_instance_id() != _duel_id: reset()
	_pad = _has_controls and host.controls.seats[0] >= 0
	coach.step(host.duel)
	if coach.goal == Coach.Goal.OFF: return
	_compact_ticks = maxi(0,_compact_ticks-1)
	if _has_camera and host.camera != null and host.camera.is_inside_tree():
		# The active camera includes tracking lag. Reserve the lower leg's swept area.
		for f in host.duel.fighters:
			var foot: Vector2 = host.camera.unproject_position(Vector3(f.x,f.y,0.18))
			if near_panel(foot):
				_compact_ticks = 20
				break
	queue_redraw()

static func near_panel(foot: Vector2) -> bool:
	return foot.y >= LEFT.position.y - 24 and (foot.x <= LEFT.end.x+165 or foot.x >= RIGHT.position.x-165)

func lesson_action() -> String:
	if coach.goal == Coach.Goal.OFF: return "显示"
	if coach.goal == (Coach.Goal.NINTH if coach.role=="echo" else Coach.Goal.COUNTER): return "隐藏"
	return "换课"

func lesson_hint() -> String:
	var pad: bool = _has_controls and host.controls.seats[0] >= 0
	return ("LS " if pad else "F5 ") + lesson_action()

func lesson_tip() -> String:
	if coach.goal == Coach.Goal.COUNTER and _has_dummy and coach.feedback.is_empty():
		if host.dummy == 3: return "等重击打在防御上，再按轻击"
		return ("RB" if _pad else "T") + " 切到连续重击靶，再站防"
	return coach.tip()

func rows() -> Array:
	if not _active() or coach.goal == Coach.Goal.OFF: return []
	var accent := ICE if coach.role == "echo" else GOLD
	var color := ICE if coach.done else (CORAL if coach.failed else PAPER)
	var index := "%d/%d" % [coach.goal+1, 6 if coach.role=="echo" else 5]
	var hint := lesson_hint()
	var label := "同帧" if coach.grouped else ("削血" if coach.chip else "上击")
	var damage := "—" if coach.last_damage < 0 else str(coach.last_damage)
	var status := "完成" if coach.done else index
	var stats := "%s %s   %d连击   本段伤害 %d" % [label,damage,coach.hits,coach.total]
	if _compact_ticks:
		return [
			[FOOTER,0,status+" "+coach.title()+"  "+hint,accent,20,0,220],
			[FOOTER,0,coach.command(_pad),PAPER,20,235,216],
			[FOOTER,0,lesson_tip(),color,20,466,356],
			[FOOTER,0,"输入 "+coach.inputs(_pad),PAPER,20,837,231],
			[FOOTER,0,stats,GOLD,20,1083,315],
		]
	return [
		[LEFT,0,status+"   "+coach.title(),accent,22,0,213],
		[LEFT,0,hint,PAPER,20,233,123],
		[LEFT,1,coach.command(_pad),PAPER,24,0,356],
		[LEFT,2,lesson_tip(),color,21,0,356],
		[RIGHT,0,"1P  输入记录    "+("手柄" if _pad else "键盘"),accent,21,0,356],
		[RIGHT,1,coach.inputs(_pad),PAPER,23,0,356],
		[RIGHT,2,stats,GOLD,21,0,356],
	]

func _strip(r: Rect2, tint: Color):
	var a := r.position
	var b := r.end
	draw_colored_polygon(PackedVector2Array([a+Vector2(9,0),Vector2(b.x,a.y),b-Vector2(9,0),Vector2(a.x,b.y)]),INK)
	draw_line(a+Vector2(10,2),Vector2(b.x-1,a.y+2),tint,3)

func _draw():
	var lines := rows()
	if lines.is_empty(): return
	if _compact_ticks:
		draw_rect(FOOTER,INK)
	else:
		_strip(LEFT,lines[0][3])
		_strip(RIGHT,lines[0][3])
	for entry in lines:
		var r: Rect2 = entry[0]
		var text: String = entry[2]
		var px: int = entry[4]
		var w := font.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,px).x
		var factor := minf(1.0,entry[6]/maxf(1.0,w))
		var pos := r.position + Vector2(17+entry[5],21 if _compact_ticks else 29+entry[1]*30)
		draw_set_transform(pos,0,Vector2(factor,1))
		draw_string(font,Vector2.ZERO,text,HORIZONTAL_ALIGNMENT_LEFT,-1,px,entry[3])
	draw_set_transform(Vector2.ZERO)
