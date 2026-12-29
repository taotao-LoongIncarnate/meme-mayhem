extends Control
## Rooftop duel overlay. All geometry uses the game's 1600 × 900 design space.
## The host owns the round, timers and message lifetime. No input is consumed.

const DESIGN := Vector2(1600, 900)
const INK := Color("#100f29")
const BLUE_BLACK := Color("#201e42")
const CREAM := Color("#fff6d9")
const GOLD := Color("#ffbd40")
const SUN := Color("#fff795")
const Faces := preload("res://ui/portraits.gd")
const TEAMS := Faces.PALETTES
const HOLD := 0.24
const BURST_TIME := 0.36
# In design pixels. Even at 720p the last visible tip is at least 1.6 px out.
const MIN_STAR_RADIUS := 2.0
const POP_TIME := 0.21

class Fighter:
	var title := ""
	var role := ""
	var tag := ""
	var hint := ""
	var wins := 0
	var hp := 100.0
	var trail := 100.0
	var hold := 0.0
	var meter := 0.0
	var burst := 0.0

var _players: Array[Fighter] = [Fighter.new(), Fighter.new()]
var _seconds := 99
var _round := 1
var _banner := ""
var _pop := 0.0
var _initialized := false
var _bold: SystemFont
var _display: SystemFont
var _stage_host: Node
var _base: Transform2D
var _mirrored := false


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	# A direct Node2D parent has no Control rect for anchors to follow.
	get_viewport().size_changed.connect(queue_redraw)
	var host := get_parent()
	if host is CanvasLayer:
		host = host.get_parent()
	if host and "bodies" in host and material is ShaderMaterial:
		_stage_host = host
	_bold = SystemFont.new()
	_bold.font_names = PackedStringArray(["Microsoft YaHei", "Noto Sans SC", "DengXian", "SimHei"])
	_bold.font_weight = 900
	_display = SystemFont.new()
	_display.font_names = PackedStringArray(["Impact", "Arial Black", "Segoe UI Black"])
	if not _initialized:
		_players[0].title = "玩家一"
		_players[1].title = "玩家二"
		_players[0].tag = "1P"
		_players[1].tag = "2P"
	set_process(_stage_host != null or _animating())


func _number(value: Variant, fallback: float) -> float:
	if value is float or value is int:
		return float(value) if is_finite(float(value)) else fallback
	if value is String and value.is_valid_float():
		return _number(value.to_float(), fallback)
	return fallback


func _text(value: Variant, fallback := "") -> String:
	if value is String or value is StringName:
		var s := str(value).replace("\n", " ").replace("\r", " ").strip_edges()
		return s if not s.is_empty() else fallback
	return fallback


func refresh(data: Dictionary) -> void:
	var next_round := maxi(1, int(_number(data.get("round"), 1)))
	var seconds := clampi(ceili(_number(data.get("time"), 99)), 0, 999)
	var banner := _text(data.get("message"))
	var reset := not _initialized or next_round != _round
	var dirty := reset or seconds != _seconds or banner != _banner
	_round = next_round
	_seconds = seconds
	if banner != _banner:
		_banner = banner
		_pop = POP_TIME if not banner.is_empty() else 0.0
	for side in 2:
		var raw: Variant = data.get("p1" if side == 0 else "p2")
		var p: Dictionary = raw if raw is Dictionary else {}
		var state := _players[side]
		var title := _text(p.get("name"), "玩家一" if side == 0 else "玩家二")
		# The host may include the seat in "name". Draw it once in the badge.
		var tag := "1P" if side == 0 else "2P"
		if title.begins_with("CPU "):
			tag = "CPU"
		if title.begins_with(tag + " "):
			title = title.trim_prefix(tag).strip_edges()
		var role := _text(p.get("id"))
		if role.is_empty():
			role = "oath" if title == "誓约" else ("echo" if title == "回响" else "")
		var hint := _text(p.get("mechanic"))
		var wins := maxi(0, int(_number(p.get("wins"), 0)))
		var hp := clampf(_number(p.get("hp"), 100.0), 0, 100)
		var meter := clampf(_number(p.get("meter"), 0), 0, 3)
		var replace := reset or title != state.title or tag != state.tag or role != state.role
		if replace or hp > state.hp:
			state.trail = hp
			state.hold = 0.0
		elif hp < state.hp:
			state.hold = HOLD
		if replace or meter < state.meter:
			state.burst = 0.0
		elif floori(meter) > floori(state.meter):
			state.burst = BURST_TIME
		dirty = dirty or replace or hint != state.hint or wins != state.wins \
				or hp != state.hp or meter != state.meter
		state.tag = tag
		state.title = title
		state.role = role
		state.hint = hint
		state.wins = wins
		state.hp = hp
		state.meter = meter
	_initialized = true
	if dirty:
		# During a burst, trail or callout, _process queues the final state this frame.
		# An earlier redraw here would rebuild the entire HUD before animation advances.
		var animating := _animating()
		if not animating: queue_redraw()
		set_process(_stage_host != null or animating)


func _animating() -> bool:
	for state in _players:
		if state.trail > state.hp or state.burst > 0.0:
			return true
	return _pop > 0.0


# Optional visual anchors from the local duel scene. No extra data required in refresh.
# Projecting after the host updates its camera keeps the clear areas on moving fighters.
func _clearance() -> void:
	var camera := get_viewport().get_camera_3d()
	var bodies: Variant = _stage_host.get("bodies")
	var extent := get_viewport_rect().size
	var shader := material as ShaderMaterial
	for i in 2:
		var head := Vector4(-10, -10, 1, 1)
		var feet := head
		if camera and bodies is Array and bodies.size() > i \
				and bodies[i] is Node3D and is_instance_valid(bodies[i]):
			var anchor: Variant = bodies[i].get("root")
			if anchor is Node3D and anchor.is_inside_tree():
				var eye := 1.70 if _players[i].role == "echo" else 1.91
				var top: Vector3 = anchor.to_global(Vector3(0.10, eye, 0))
				if bodies[i].has_method("socket"):
					top = bodies[i].socket("head") + Vector3.UP * 0.16
				var bottom: Vector3 = anchor.to_global(Vector3(0, 0.08, 0))
				head = _project(camera, extent, top, Vector2(0.32, 0.29))
				feet = _project(camera, extent, bottom, Vector2(0.56, 0.14))
		shader.set_shader_parameter(&"head_a" if i == 0 else &"head_b", head)
		shader.set_shader_parameter(&"feet_a" if i == 0 else &"feet_b", feet)


func _project(camera: Camera3D, extent: Vector2, world: Vector3, radius: Vector2) -> Vector4:
	var center := camera.unproject_position(world)
	var pixels := center.distance_to(camera.unproject_position(world + camera.global_basis.x))
	var uv := center / extent
	var inv_radius := extent / (radius * maxf(pixels, 1.0))
	return Vector4(uv.x, uv.y, inv_radius.x, inv_radius.y)


func _process(delta: float) -> void:
	if _stage_host and is_visible_in_tree():
		_clearance()
	if not _animating():
		return
	for state in _players:
		state.burst = maxf(0.0, state.burst - delta)
		state.hold = maxf(0.0, state.hold - delta)
		if state.hold <= 0:
			state.trail = move_toward(state.trail, state.hp, delta * maxf(36, (state.trail - state.hp) * 6))
	_pop = maxf(0.0, _pop - delta)
	queue_redraw()
	set_process(_stage_host != null or _animating())


func _draw() -> void:
	var area := size if size.x > 0 and size.y > 0 else get_viewport_rect().size
	var k := minf(area.x / DESIGN.x, area.y / DESIGN.y)
	if k <= 0 or not _bold:
		return
	_base = Transform2D(0.0, Vector2(k, k), 0, (area - DESIGN * k) * 0.5)
	for side in 2:
		_mirrored = side == 1
		_transform()
		var palette := Faces.palette(_players[side].role, _players[1-side].role, side)
		_status(_players[side], TEAMS[palette])
		_energy(_players[side], TEAMS[palette])
	_mirrored = false
	_transform()
	_clock()
	if not _banner.is_empty():
		_callout()


func _transform() -> void:
	var t := _base
	if _mirrored:
		t = t.translated_local(Vector2(DESIGN.x, 0)).scaled_local(Vector2(-1, 1))
	draw_set_transform_matrix(t)


# Coordinates are mirrored as a unit, but lettering always reads left to right.
func _label(font: Font, s: String, center: Vector2, px: int, color: Color,
		width: float, stroke := 0, slant := 0.0, shadow := 0.0) -> void:
	var w := _width(font, s, px)
	var scale_x := minf(1.0, width / maxf(1, w))
	if _mirrored:
		center.x = DESIGN.x - center.x
	var tr := Transform2D(Vector2(scale_x, 0), Vector2(-slant, 1), center)
	draw_set_transform_matrix(_base * tr)
	var pos := Vector2(-w * 0.5, (font.get_ascent(px) - font.get_descent(px)) * 0.5).round()
	if shadow > 0:
		draw_string_outline(font, pos + Vector2(0, shadow), s, HORIZONTAL_ALIGNMENT_LEFT, -1, px, stroke + 1, INK)
	if stroke > 0:
		draw_string_outline(font, pos, s, HORIZONTAL_ALIGNMENT_LEFT, -1, px, stroke, INK)
	draw_string(font, pos, s, HORIZONTAL_ALIGNMENT_LEFT, -1, px, color)
	_transform()


func _width(font: Font, s: String, px: int) -> float:
	return font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x


func _fit(s: String, px: int, width: float) -> String:
	if _width(_bold, s, px) <= width:
		return s
	var n := 0
	while n < s.length() and _width(_bold, s.left(n + 1) + "…", px) <= width:
		n += 1
	return s.left(n) + "…"


func _poly(points: PackedVector2Array, color: Color, edge := 0.0, rim := INK) -> void:
	draw_colored_polygon(points, color)
	if edge > 0:
		points.append(points[0])
		draw_polyline(points, rim, edge, true)


# Sloped, two-tone lacquer panels. The right side of the screen reuses the left geometry.
func _strip(x: float, y: float, w: float, h: float, tilt: float, top: Color, bottom: Color) -> void:
	if w < 0.05:
		return
	draw_polygon(PackedVector2Array([Vector2(x, y), Vector2(x + w, y),
			Vector2(x + w + tilt, y + h), Vector2(x + tilt, y + h)]),
			PackedColorArray([top, top, bottom, bottom]))
	if w > 6 and h > 3 and top.a > 0.8:
		var edge := top.lerp(bottom, 0.5)
		draw_line(Vector2(x, y), Vector2(x + tilt, y + h), edge, 0.85, true)
		draw_line(Vector2(x + w, y), Vector2(x + w + tilt, y + h), edge, 0.85, true)


func _star(at: Vector2, r: float, points: int, inset: float, color: Color, edge := 0.0, rim := INK) -> void:
	# A tiny positive radius can round every Vector2 back to the same center.
	if not is_finite(r) or r <= MIN_STAR_RADIUS or not at.is_finite():
		return
	if points < 3 or not is_finite(inset) or inset <= 0.0 or inset >= 1.0:
		return
	var shape := PackedVector2Array()
	for i in (points * 2):
		shape.append(at + Vector2.UP.rotated(i * PI / points) * r * (1.0 if i % 2 == 0 else inset))
	_poly(shape, color, edge, rim)


func _status(state: Fighter, colors: Array) -> void:
	var accent: Color = colors[0]
	var glow: Color = colors[1]
	var deep: Color = colors[2]
	# Faces sit outside the readable rail. The clock starts at x=724.
	_strip(122, 21, 601, 84, -15, Color("#110e27ed"), Color("#211d3af5"))
	_strip(140, 21, 580, 2, -1, glow, accent)
	var name := _fit(state.title, 32, 145)
	var name_w := minf(_width(_bold, name, 32), 113)
	_label(_bold, name, Vector2(178+name_w/2, 44), 32, CREAM, name_w, 2, 0.09)
	var x := 178+name_w+12
	if not state.hint.is_empty():
		_strip(x, 32, 3, 24, -7, glow, deep)
		var available := 570-x-10
		var hint := _fit(state.hint, 22, available*1.24)
		var w := minf(_width(_bold, hint, 22), available)
		_label(_bold, hint, Vector2(x+10+w/2, 44), 22, colors[3], w)
	for i in 2:
		var at := Vector2(626-33*i, 44)
		var won := state.wins > i
		_star(at, 14, 5, 0.52, GOLD if won else BLUE_BLACK, 2, SUN if won else Color("#88849f"))
		if won: _star(at-Vector2(1,1), 7, 5, 0.5, SUN)
	_label(_display, str(ceili(state.hp)), Vector2(674, 43), 31,
			Color("#ff9a71") if state.hp <= 25 else CREAM, 51, 0, 0.07)
	_strip(144, 63, 568, 40, -12, INK, INK)
	_strip(148, 65, 560, 35, -11, CREAM, deep)
	_strip(150, 67, 555, 30, -10, INK, INK)
	_strip(154, 70, 547, 24, -8, Color("#2c2441"), Color("#482944"))
	var life := state.hp*5.47
	if state.trail > state.hp:
		var flash := clampf(state.hold/HOLD,0,1)
		_strip(154,70,state.trail*5.47,24,-8,GOLD.lerp(Color.WHITE,flash),Color("#ff633d"))
	_strip(154,70,life,24,-8,deep,glow)
	_strip(154,70,life,2,-0.67,colors[3],accent)
	_strip(153,73,life,12,-4,accent,glow)
	_strip(147,91,life,3,-1,glow,colors[3])
	if life >= 5:
		_strip(150+life,70,4,24,-8,CREAM,Color.WHITE)
	for i in range(1,10):
		var h := 9 if i==5 else 5
		_strip(146+54.7*i+h/3.0,94-h,2,h,-h/3.0,Color(INK,0.16),Color(INK,0.72))
	_strip(132,104,126,3,-3,glow,deep)
	Faces.paint(self,Rect2(26,12,137,105),state.role,accent)
	if _mirrored and state.role != "" and state.role == _players[0].role:
		for j in 2:
			_strip(94+j*13,104,8,13,-5,CREAM,glow)
	_strip(26,85,64,35,-9,INK,INK)
	_strip(28,88,56,29,-7,glow,accent)
	_label(_display,state.tag,Vector2(52,102),24,INK,46,0,0.09)


func _energy(state: Fighter, colors: Array) -> void:
	var level := floori(state.meter)
	var pulse := clampf(state.burst/BURST_TIME,0,1)
	var glow: Color = SUN if level==3 else colors[1]
	var deep: Color = Color("#ff7727") if level==3 else colors[2]
	_strip(43,815,370,44,-20,INK,INK)
	_strip(47,819,359,36,-17,glow,deep)
	_strip(48,822,353,30,-14,INK,INK)
	for i in 3:
		var x := 115.0+94*i
		var w := clampf(state.meter-i,0,1)*87.0
		_strip(x,825,87,24,-11,BLUE_BLACK,Color("#484265"))
		_strip(x,825,w,24,-11,deep,glow)
		_strip(x,825,w,3,-1.375,CREAM,glow)
		if i==level-1 and pulse>0:
			_strip(x,825,w,24,-11,Color(CREAM,pulse),Color(SUN,pulse*0.5))
			_star(Vector2(x+82,827),19*pulse,4,0.27,Color(CREAM,pulse))
	_strip(46,804,76,55,-25,INK,INK)
	_strip(50,808,65,47,-21,glow,deep)
	_label(_display,str(level),Vector2(72,831),42,INK,39,0,0.11)
	if level==3:
		_star(Vector2(390,819),10,4,0.28,SUN,1.5)


func _clock() -> void:
	var urgent := _seconds <= 10
	var rim := Color("#ff6849") if urgent else GOLD
	var at := Vector2(800,58)
	var shape := PackedVector2Array([Vector2(-74,0),Vector2(-52,-42),Vector2(52,-42),
			Vector2(74,0),Vector2(52,42),Vector2(-52,42)])
	_poly(Transform2D(0,at)*shape,INK,6)
	_poly(Transform2D(0,Vector2(0.96,0.95),0,at)*shape,BLUE_BLACK if not urgent else Color("#5b1833"),3,rim)
	_label(_display,"%02d" % _seconds,at-Vector2(0,3),68,
			CREAM if not urgent else Color("#ff946f"),98,3,0.09,2)
	_poly([Vector2(732,92),Vector2(868,92),Vector2(856,122),Vector2(744,122)],rim,3)
	_label(_bold,"第 %d 回合" % _round,Vector2(800,107),20,INK,101)


func _callout() -> void:
	var previous := _base
	var phase := _pop / POP_TIME
	var zoom := 1.0 + phase * (0.44 * phase - 0.16)
	var ending := _seconds == 0 or _players[0].hp == 0 or _players[1].hp == 0 \
			or _banner.replace(" ", "").to_upper() in ["K.O.", "KO", "时间到", "平局"]
	var y := 471 if ending else 212
	_base = _base * Transform2D(-0.045, Vector2(zoom, zoom), 0, Vector2(800, y))
	_transform()
	var msg := _fit(_banner, 78, 900)
	var w := clampf(_width(_bold, msg, 78) * 0.5 + 18, 90, 418)
	for d in [-1, 1]:
		var v := Vector2(d, 1)
		var p := Vector2(w * d, 0)
		var tint: Color = TEAMS[0 if d < 0 else 1][1]
		_poly([p + v * Vector2(-65, 34), p + v * Vector2(108, 11), p + v * Vector2(48, 0),
				p + v * Vector2(147, -37), p + v * Vector2(10, -17),
				p + v * Vector2(41, -57), p + v * Vector2(-64, -20)], tint, 5)
		_star(p + v * Vector2(85, 39), 18, 4, 0.29, SUN, 3)
		_star(p + v * Vector2(166, -17), 9, 4, 0.3, CREAM, 2)
	_strip(-w, -36, w * 2 + 23, 81, -27, INK, INK)
	_strip(-w - 13, 40, w * 2 + 1, 6, -6, SUN, GOLD)
	var optical_offset := 15 if msg.right(1) in ["！", "？", "。"] else 0
	if msg.to_upper() in ["K.O.", "KO"]:
		_label(_display, msg, Vector2(0, -2), 112, SUN, w * 2 - 8, 11, 0.12, 6)
	else:
		_label(_bold, msg, Vector2(optical_offset, -6), 78, SUN, w * 2 - 18, 10, 0.14, 5)
	_base = previous
	_transform()

