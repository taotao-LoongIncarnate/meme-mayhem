extends RefCounted
## Left-oriented coordinates. The HUD mirrors its entire right lane.
## The menu draws both lanes in screen space and supplies right=true.
const ATLAS := preload("res://ui/portraits.png")
const INK := Color("#100f29")
const PAPER := Color("#fff6d9")
const PALETTES := [
	[Color("#ff8a23"), Color("#ffcb40"), Color("#da3924"), Color("#ffedb9")],
	[Color("#0bd2ce"), Color("#54f7e3"), Color("#1374ad"), Color("#c5fff8")]
]

static func palette(role: String, other: String, seat: int) -> int:
	if role not in ["oath","echo"]: return seat
	var primary := 0 if role == "oath" else 1
	return 1-primary if seat==1 and role==other else primary

static func job(role: String) -> String:
	return "快递员" if role == "oath" else "技师"

static func frame(rect: Rect2, right: bool) -> PackedVector2Array:
	var points := PackedVector2Array()
	for v in [Vector2(0.17,0),Vector2(0.96,0),Vector2(1,0.08),Vector2(0.83,1),Vector2(0.04,1),Vector2(0,0.92)]:
		if right: v.x = 1.0-v.x
		points.append(rect.position+v*rect.size)
	return points

static func uv_for(points: PackedVector2Array, rect: Rect2, role: String, right: bool) -> PackedVector2Array:
	var uv := PackedVector2Array()
	# Protect the internal seam when sampling the 720p mip level.
	var inset := Vector2(3,3)/ATLAS.get_size()
	for p in points:
		var v := (p-rect.position)/rect.size
		if (role=="echo") != right: v.x = 1.0-v.x
		var tex := Vector2(0.5*float(role=="echo"),0)
		uv.append(tex+inset+v*(Vector2(0.5,1)-inset*2))
	return uv

static func paint(canvas: Control, rect: Rect2, role: String, color: Color, right := false) -> void:
	if role not in ["oath","echo"]: return
	var points := frame(rect,right)
	var uv := uv_for(points,rect,role,right)
	canvas.draw_colored_polygon(frame(rect.grow(6),right),INK)
	canvas.draw_colored_polygon(frame(rect.grow(3.5),right),color)
	canvas.draw_polygon(points,PackedColorArray([Color.WHITE]),uv,ATLAS)
	canvas.draw_line(points[0],points[1],PAPER,2.0,true)
	canvas.draw_line(points[4],points[3],color,3.0,true)
