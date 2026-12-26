extends Control
## Rooftop duel overlay. All geometry uses the game's 1600 × 900 design space.
## The host owns the round, timers and message lifetime. No input is consumed.

const DESIGN := Vector2(1600, 900)
const INK := Color("#100f29")
const BLUE_BLACK := Color("#201e42")
const CREAM := Color("#fff6d9")
const GOLD := Color("#ffbd40")
const SUN := Color("#fff795")
const TEAMS := [
	[Color("#ff503e"), Color("#ff9663"), Color("#bf1746"), Color("#ffd8a1")],
	[Color("#0cc3ee"), Color("#58efff"), Color("#2853b9"), Color("#bbfff7")]
]
const HOLD := 0.24
const BURST_TIME := 0.36
# In design pixels. Even at 720p the last visible tip is at least 1.6 px out.
const MIN_STAR_RADIUS := 2.0
const POP_TIME := 0.21

class Fighter:
	var title := ""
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
		var hint := _text(p.get("mechanic"))
		var wins := maxi(0, int(_number(p.get("wins"), 0)))
		var hp := clampf(_number(p.get("hp"), 100.0), 0, 100)
		var meter := clampf(_number(p.get("meter"), 0), 0, 3)
		var replace := reset or title != state.title or tag != state.tag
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
				var top: Vector3 = anchor.to_global(Vector3(0.13, 1.73, 0))
				var bottom: Vector3 = anchor.to_global(Vector3(0, 0.08, 0))
				head = _project(camera, extent, top, Vector2(0.26, 0.22))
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
		_status(_players[side], TEAMS[side])
		_energy(_players[side], TEAMS[side])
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
	# Layered nameplate with a cut-away tail.
	_strip(66, 32, 629, 51, -23, Color("#17142df5"), Color("#29264bf5"))
	_strip(69, 32, 622, 1.6, -0.7, glow, Color(glow, 0.07))
	# Printed halftone behind the victory marks.
	for col in 10:
		for row in 4:
			var center := Vector2(500 + col * 10 - row * 4, 39 + row * 10)
			draw_circle(center, 0.8 + 0.23 * col, Color(glow, 0.16), true, -1, true)
	_strip(59, 27, 78, 54, -24, INK, INK)
	_strip(62, 31, 68, 47, -21, glow, accent)
	_strip(62, 31, 68, 3, -1.3, colors[3], glow)
	_strip(135, 32, 5, 46, -21, accent, deep)
	_label(_display, state.tag, Vector2(86, 54), 30 if state.tag == "CPU" else 35, INK, 54, 0, 0.12)
	var name := _fit(state.title, 35, 340)
	var name_width := minf(_width(_bold, name, 35), 285)
	_label(_bold, name, Vector2(148 + name_width / 2, 53), 35, CREAM, name_width, 4, 0.11, 2)
	if not state.hint.is_empty():
		var x := 146 + name_width + 23
		_strip(x, 41, 3, 26, -12, glow, accent)
		var available := 585 - x - 10
		var hint := _fit(state.hint, 23, available * 1.28)
		var hint_width := minf(_width(_bold, hint, 23), available)
		_label(_bold, hint, Vector2(x + 10 + hint_width / 2, 54), 23, colors[3], hint_width, 2)
	for i in 2:
		var at := Vector2(659 - 46 * i, 53)
		var filled := state.wins > i
		draw_circle(at, 20, INK, true, -1, true)
		draw_circle(at, 17, Color("#433153") if filled else BLUE_BLACK, true, -1, true)
		_star(at, 15, 5, 0.52, GOLD if filled else Color("#2b2c50"), 2.0, SUN if filled else Color("#797292"))
		if filled:
			_star(at - Vector2(2, 2), 8.5, 5, 0.51, SUN)
			_star(at + Vector2(12, -10), 6, 4, 0.26, CREAM)
	# Health frame, keyline, inset rail and the exposed hatch under damage.
	_strip(50, 82, 683, 49, -22, Color("#120e2599"), Color("#120e251a"))
	_strip(53, 75, 681, 49, -22, INK, INK)
	_strip(56, 79, 674, 40, -18, CREAM, Color("#c38b64"))
	_strip(59, 82, 667, 34, -15, INK, INK)
	_strip(62, 85, 631, 28, -12, Color("#17142e"), Color("#373051"))
	for i in 44:
		_strip(67 + i * 14, 85, 5, 28, -12, Color("#53456847"), Color("#8974a734"))
	var life := 6.31 * state.hp
	var trail := 6.31 * state.trail
	if trail > life:
		var flash := clampf(state.hold / HOLD, 0, 1)
		_strip(62, 85, trail, 28, -12, GOLD.lerp(Color.WHITE, flash), Color("#ff7934").lerp(SUN, flash))
	_strip(62, 85, life, 28, -12, glow, deep)
	_strip(61, 87, life, 11, -4.7, colors[3], glow)
	_strip(56.3, 98, life, 10, -4.3, accent, accent.lerp(deep, 0.35))
	_strip(62, 85, life, 2.2, -1, Color.WHITE, colors[3])
	_strip(51, 110.5, life, 2.5, -1, deep, glow)
	if life > 5:
		_strip(58 + life, 85, 4, 28, -12, Color.WHITE, colors[3])
	if state.hp <= 25 and state.hp > 0:
		_strip(63, 85, life - 1, 5, -2.1, SUN, GOLD)
	for i in range(1, 10):
		var x := 62 + 63.1 * i
		var h := 10 if i == 5 else 5
		_strip(x - 12 + h * 0.43, 113 - h, 2.5, h, -h * 0.43, Color(INK, 0.18), Color(INK, 0.73))
	for i in 2:
		_strip(697 + 11 * i, 85, 6, 28, -12, glow, deep)
	# Under-bar speed lines.
	_strip(40, 122, 158, 5, -6, accent, deep)
	_strip(202, 122, 12, 5, -6, glow, accent)
	_strip(218, 122, 6, 5, -6, glow, accent)


func _energy(state: Fighter, colors: Array) -> void:
	var full := state.meter >= 3.0
	var level := floori(state.meter)
	var pulse := clampf(state.burst / BURST_TIME, 0.0, 1.0)
	var accent: Color = GOLD if full else colors[0]
	var glow: Color = SUN if full else colors[1]
	var deep: Color = Color("#ee6518") if full else colors[2]
	_strip(64, 822, 419, 41, -20, Color("#100c2e96"), Color("#100c2e48"))
	_strip(62, 816, 423, 43, -21, INK, INK)
	_strip(68, 820, 410, 35, -17, glow, deep)
	_strip(69, 823, 404, 29, -14, INK, INK)
	for i in 3:
		var x := 132.0 + 113.0 * i
		var w := clampf(state.meter - i, 0, 1) * 108.0
		_strip(x, 826, 108, 23, -11, Color("#242240"), Color("#53496c"))
		_strip(x, 826, w, 23, -11, glow, deep)
		_strip(x, 826, w, 9, -4.3, CREAM if i < level else glow, glow)
		_strip(x - 4.3, 835, w, 10, -4.8, accent, deep.lerp(accent, 0.55))
		if w >= 5.0:
			_strip(x + w - 4, 826, 4, 23, -11, Color.WHITE, glow)
		if pulse > 0 and i == level - 1:
			_strip(x, 826, w, 23, -11, Color(CREAM, pulse), Color(SUN, pulse * 0.8))
	_strip(60, 798, 89, 66, -32, INK, INK)
	_strip(63, 803, 78, 56, -27, glow, deep)
	_strip(66, 807, 68, 48, -23, BLUE_BLACK, INK)
	_poly([Vector2(51, 814), Vector2(82, 808), Vector2(64, 829), Vector2(78, 826),
			Vector2(39, 864), Vector2(51, 838), Vector2(37, 841)], GOLD, 4)
	_poly([Vector2(52, 816), Vector2(76, 811), Vector2(56, 831), Vector2(41, 838)], SUN)
	_label(_display, str(level), Vector2(93, 832), 47, SUN if full else CREAM, 40, 3, 0.13)
	if full:
		_strip(337, 797, 135, 24, -12, INK, INK)
		_strip(347, 799, 116, 21, -10, SUN, GOLD)
		_label(_display, "M A X", Vector2(400, 809), 20, INK, 94, 0, 0.14)
		_star(Vector2(315, 823), 14, 4, 0.24, CREAM)
		_star(Vector2(456, 850), 8, 4, 0.25, SUN)
	if pulse > 0:
		var radius := 24.0 * pulse
		var opacity := smoothstep(MIN_STAR_RADIUS, 2.0 * MIN_STAR_RADIUS, radius)
		_star(Vector2(128 + level * 113, 826), radius, 4, 0.27, Color(CREAM, opacity))

func _clock() -> void:
	var at := Vector2(800, 81)
	var urgent := _seconds <= 10
	var rim := Color("#ff6849") if urgent else GOLD
	for d in [-1, 1]:
		var v := Vector2(d, 1)
		_poly([at + v * Vector2(46, 44), at + v * Vector2(88, 29),
				at + v * Vector2(116, -28), at + v * Vector2(50, -14)], INK, 4)
		for i in 3:
			var p := at + v * Vector2(55, i * 16 - 12)
			var w := 53 - i * 8
			_poly([p, p + v * Vector2(w, -10), p + v * Vector2(w - 6, 2),
					p + v * Vector2(0, 12)], SUN.lerp(rim, i * 0.5))
	draw_circle(at + Vector2(0, 4), 72, Color("#0a082577"), true, -1, true)
	draw_circle(at, 71, INK, true, -1, true)
	draw_circle(at, 66, rim, true, -1, true)
	draw_arc(at, 63, PI, TAU, 80, SUN, 5, true)
	draw_arc(at, 63, 0.15, PI - 0.15, 64, Color("#ea732c"), 5, true)
	draw_circle(at, 59, INK, true, -1, true)
	draw_circle(at, 54, BLUE_BLACK if not urgent else Color("#5b1833"), true, -1, true)
	draw_arc(at, 51, PI * 1.17, PI * 1.83, 50, Color("#534563"), 2, true)
	for i in 12:
		var axis := Vector2.UP.rotated(i * PI / 6)
		draw_line(at + axis * 60, at + axis * 65, INK, 2.5, true)
	_label(_display, "%02d" % _seconds, at - Vector2(0, 6), 79,
			CREAM if not urgent else Color("#ff7856"), 95, 5, 0.05, 3)
	_poly([Vector2(722, 115), Vector2(878, 115), Vector2(860, 148), Vector2(740, 148)], INK, 3)
	_poly([Vector2(727, 118), Vector2(873, 118), Vector2(858, 144), Vector2(742, 144)], GOLD)
	_label(_bold, "第 %d 回合" % _round, Vector2(800, 130), 21, INK, 106)


func _callout() -> void:
	var previous := _base
	var phase := _pop / POP_TIME
	var zoom := 1.0 + phase * (0.44 * phase - 0.16)
	var ending := _seconds == 0 or _players[0].hp == 0 or _players[1].hp == 0 \
			or _banner.replace(" ", "").to_upper() in ["K.O.", "KO", "时间到", "平局"]
	var y := 471 if ending else 241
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

