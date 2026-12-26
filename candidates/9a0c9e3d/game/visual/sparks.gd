extends Control
var bursts: Array = []
var font: Font
var camera: Camera3D
var sim
var paused := false
var shake := 0.0
var settings_panel

const HIT_RAYS := 19
var _hit_axes := PackedVector2Array()
var _hit_factors := PackedFloat64Array()
var _flash_axes := PackedVector2Array()
var _ring_phase := -1
var _ring_offsets := PackedVector2Array()

func _init():
	for side in 2:
		for i in HIT_RAYS:
			_hit_axes.append(Vector2.from_angle(2.4*i+0.48*side))
	for i in HIT_RAYS:
		_hit_factors.append(0.5+0.48*absf(sin(i*45.13)))
	for i in 8:
		_flash_axes.append(Vector2.from_angle(PI*i*0.25+0.23))
	_ring_offsets.resize(8)

func _update_ring(phase: int):
	# Only the relative offsets stay fixed across hitstop. Reproject the center every draw.
	if phase == _ring_phase: return
	_ring_phase = phase
	for i in 8:
		var a := 0.72*phase+i*PI/4
		_ring_offsets[i] = Vector2(139*cos(a),41*sin(a))

func add_event(event: Dictionary):
	var f = sim.fighters[event.i]
	var kind: String = event.kind
	if kind == "end": return
	var x: float = f.x
	var y: float = f.y + 1.22
	var face: int = f.face
	if kind in ["hit","guard"]:
		var other = sim.fighters[1-event.i]
		x += face*0.25
		if other.move == "sweep": y = 0.42
		if other.move == "rise": y += 0.36
		if sim.barrage: y += 0.23*sin(sim.barrage*6.8)
		shake = maxf(shake,0.022*event.power if kind == "guard" else 0.061*event.power)
	elif kind == "swing":
		x += face*0.42
		if f.move == "sweep": y = 0.39
	elif kind in ["land","jump"]: y = 0.05
	else: y = 1.25+f.y
	var life: float = {"hit":0.31,"guard":0.29,"swing":0.16,"charge":0.42,"vow":0.48,"cue":0.37}.get(kind,0.19)
	bursts.append({"p":Vector3(x,y,0.28),"kind":kind,"age":0.0,"life":life,"i":event.i,"face":face,"power":event.power,"move":f.move})
	if not event.text.is_empty():
		var who: int = 1-event.i if kind=="hit" else event.i
		for prev in bursts:
			if prev.kind == "label" and prev.i == who: prev.age = prev.life
		bursts.append({"p":Vector3(sim.fighters[who].x,2.35,0),"age":0.0,"life":0.71,"kind":"label","i":who,"text":event.text})

func _process(dt):
	if not paused:
		shake = move_toward(shake,0.0,dt*0.55)
		for b in bursts: b.age += dt
		while not bursts.is_empty() and bursts[0].age >= bursts[0].life: bursts.pop_front()
	queue_redraw()

func lineburst(p: Vector2, heading: float, start: float, end: float, width: float, c: Color):
	_ray(p,Vector2.from_angle(heading),start,end,width,c)

static func _ray_points(p: Vector2, axis: Vector2, start: float, end: float, width: float) -> PackedVector2Array:
	# Fade tails may round both base vertices to the same Vector2, even with width > 0.
	if width < 0.05 or end-start < 0.05: return PackedVector2Array()
	var v := axis.orthogonal()*width
	var a := p+axis*start
	var left := a-v
	var right := a+v
	var tip := p+axis*end
	var twice_area := (right-left).cross(tip-left)
	if not is_finite(twice_area) or absf(twice_area) < 0.005: return PackedVector2Array()
	return PackedVector2Array([left,right,tip])

func _ray(p: Vector2, axis: Vector2, start: float, end: float, width: float, c: Color):
	var points := _ray_points(p,axis,start,end,width)
	if points.is_empty(): return
	# Each ray is already a triangle. No polygon triangulation is needed.
	draw_primitive(points,PackedColorArray([c,c,c]),PackedVector2Array())

func plate(p: Vector2, r: float, shade: Color):
	draw_set_transform(p,0,Vector2(1,0.30))
	draw_circle(Vector2(0,15),r,Color("174678"))
	draw_circle(Vector2.ZERO,r,Color("f2fff9"))
	draw_arc(Vector2.ZERO,r,0,TAU,36,shade,6,true)
	draw_arc(Vector2.ZERO,r*0.75,0,TAU,36,Color("219bbc"),3,true)
	draw_set_transform_matrix(Transform2D.IDENTITY)

func signature(f, opponent):
	var team := Color("ff6c40" if f.id=="oath" else "47edff")
	var unit := 5.65/camera.position.z
	var dir: int = f.face
	if f.vow>=0 or f.move=="pledge" or f.id=="oath" and f.timer>0:
		var progress := clampf(f.vow/180.0 if f.timer==0 else 1-f.timer/300.0,0.0,1.0)
		var base := camera.unproject_position(Vector3(f.x,0.033,0))
		draw_set_transform(base,0,Vector2(unit,unit*0.24))
		draw_arc(Vector2.ZERO,150,0,TAU,48,Color("521739",0.78),13,true)
		for i in 12:
			var start := i*TAU/12
			draw_arc(Vector2.ZERO,150,start,start+0.43,5,Color("ffdd74") if progress*12>i else team,9,true)
			if progress*12>i: lineburst(Vector2.ZERO,start+0.215,165,190,6,team)
		draw_set_transform_matrix(Transform2D.IDENTITY)
		if progress>0.2:
			for i in 11:
				var u := fposmod(float(sim.remaining)*-0.018+i*0.61,1.0)
				var x := cos(i*3.81)*113*unit
				var origin := base+Vector2(x,-u*154*unit)
				lineburst(origin,-1.32,0,(12+16*progress)*unit,2.8,Color(1,0.55+u*0.38,0.21,1-u))
	if f.move in ["rush","super","counter","break","evade"] and f.frame>1 and f.frame<18:
		var center := camera.unproject_position(Vector3(f.x,1.15+f.y,0.17))
		var trail := clampf((18.0-f.frame)/9.0,0.0,1.0)
		var hot := Color("ffea98") if f.id=="oath" else Color("b5fdff")
		for i in 11:
			var off := Vector2(-dir*(65+sin(i)*44),-131+26*i)*unit
			var dist := (100+135*absf(sin(7.3*i)))*unit*trail
			lineburst(center+off,PI if dir>0 else 0.0,0,dist,trail*(7 if i%3 else 3),Color(hot if i%3==0 else team,0.52*trail))
	if f.move=="ninth" and f.frame<21:
		var u := clampf(f.frame/20.0,0,1)
		var target := camera.unproject_position(Vector3(opponent.x,1.04,0.3))
		var start := 1690 if dir>0 else -90
		var disc := Vector2(lerpf(start,target.x,u*u),target.y-64*sin(u*PI))
		for i in 7:
			var a := i*TAU/7+u*3
			draw_arc(target,(99-26*u)*unit,a,a+0.54,12,Color(team,0.4+0.6*u),5,true)
		for i in 6:
			lineburst(disc+Vector2(0,9*i-22),0.0 if dir>0 else PI,0,182+95*sin(i*4),4,team)
		plate(disc,78,Color("ffcf56"))
		draw_string_outline(font,disc+Vector2(-30,-9),"9",HORIZONTAL_ALIGNMENT_CENTER,60,48,8,Color("13142b"))
		draw_string(font,disc+Vector2(-30,-9),"9",HORIZONTAL_ALIGNMENT_CENTER,60,48,Color("ffdf70"))

func _draw():
	if sim == null: return
	var flash_scale := 0.25 if settings_panel and settings_panel.reduce_flash else 1.0
	for f in sim.fighters:
		signature(f,sim.fighters[1-f.index])
		if f.plate:
			var loc := camera.unproject_position(Vector3(f.plate_x,0.28,0.31))
			var dir: float = f.plate_dir if f.plate>0 else signf(f.x-f.plate_x)
			for i in 5:
				draw_line(loc+Vector2(-dir*17,4*i),loc+Vector2(-dir*(68+18*i),i*6),Color(0.35,0.94,1,0.52-i*0.08),4)
			plate(loc,54*6/camera.position.z,Color("ffdc6a" if f.plate_ex else "46f8ff"))
		if f.stock:
			var pos := camera.unproject_position(Vector3(f.x,2.21+f.y,0))
			pos.y = maxf(208,pos.y)
			plate(pos,38,Color("ffcc45"))
			var name_tag := "8/9" if f.stock==9 else ("挑" if f.stock==2 else "敲")
			draw_string_outline(font,pos+Vector2(-27,-7),name_tag,HORIZONTAL_ALIGNMENT_CENTER,54,26,8,Color("101128"))
			draw_string(font,pos+Vector2(-27,-7),name_tag,HORIZONTAL_ALIGNMENT_CENTER,54,26,Color("ffec81"))
		if f.move == "super" and f.id=="echo" and sim.barrage>0:
			var other = sim.fighters[1-f.index]
			var mid := camera.unproject_position(Vector3((f.x+other.x)*0.5,0.59,0.14))
			plate(mid,183,Color("ffbc36"))
			_update_ring(sim.barrage)
			for i in 8:
				var center := mid+_ring_offsets[i]
				draw_circle(center,11,Color("ffa53d" if i<sim.barrage else "14bed7"))
	for b in bursts:
		var t: float = b.age/b.life
		if t >= 1: continue
		var p := camera.unproject_position(b.p)
		var c := Color("ff693d" if sim.fighters[b.i].id == "oath" else "4ceffc")
		c.a = minf(1.0,(1-t)*2.4)
		if b.kind == "label":
			if not b.has("width"):
				b.width = font.get_string_size(b.text,HORIZONTAL_ALIGNMENT_LEFT,-1,34).x
			var w: float = b.width
			var pos := Vector2(clampf(p.x-w*0.5,24,1576-w),maxf(192,p.y-42*t))
			if sim.fighters[b.i].stock:
				pos.x = clampf(pos.x+sim.fighters[b.i].face*(86+w*0.5),24,1576-w)
			draw_string_outline(font,pos,b.text,HORIZONTAL_ALIGNMENT_LEFT,-1,34,10,Color("101025",c.a))
			draw_string(font,pos,b.text,HORIZONTAL_ALIGNMENT_LEFT,-1,34,Color("ffe981",c.a))
			continue
		var scale_fx: float = b.power*clampf(6.0/camera.position.z,0.63,1.28)
		var alpha := 1.0-t
		var hot := Color(1,1,0.94,alpha*sqrt(flash_scale))
		match b.kind:
			"hit","guard":
				var guard: bool = b.kind == "guard"
				c = Color("6adaff" if guard else "ffb329",alpha)
				var size_fx := 121*scale_fx
				if not guard and t < 0.19 and flash_scale == 1.0: draw_rect(Rect2(0,0,1600,900),Color(1,0.78,0.44,0.068*(1-5*t)))
				for i in range(6,0,-1): draw_circle(p,i*size_fx*0.15,Color(c,0.076*alpha))
				var progress := sqrt(t)
				var spread := 0.15+1.73*progress
				var offset: int = HIT_RAYS*b.i
				for i in HIT_RAYS:
					var dist := size_fx*_hit_factors[i]*spread
					_ray(p,_hit_axes[offset+i],dist*0.68,dist+size_fx*alpha*0.5,alpha*(8 if i%3==0 else 3.5),hot if i%2 else c)
				draw_arc(p,size_fx*(0.12+progress),0,TAU,56,hot,alpha*5,true)
				if guard:
					draw_arc(p,size_fx*0.78,-PI*0.5,TAU,8,c,alpha*10,true)
				elif t<0.49:
					for i in 8: _ray(p,_flash_axes[i],0,size_fx*(1.0-t*2)*(1.5 if i%2 else 0.77),15*alpha,hot)
			"swing":
				var dir: int = b.face
				var angle := 0.0 if dir > 0 else PI
				var length := 162*scale_fx
				if b.move == "rise":
					for i in 9:
						var cloud := p+Vector2(dir*(78+31*sin(7.2*i+t*6)),25-165*t-i*13)
						draw_circle(cloud,18+t*24,Color(0.81,1,1,alpha*0.71))
				if b.move in ["ninth","release"]:
					for i in 6:
						var d := Vector2(dir*900*scale_fx,0)
						var src := p+Vector2(0,(i-3)*12)
						if b.move == "ninth":
							src.x = 1620 if dir>0 else -20
							d.x = -dir*1640
						draw_line(src,src+d,hot if i%2 else c,9*alpha)
				for i in 4:
					draw_arc(p,length*(0.76+i*0.064),angle-0.93+t,angle+0.54+t,23,hot if i==2 else c,alpha*(9 if i==1 else 3),true)
			"charge","cue","vow":
				if b.kind=="charge": draw_rect(Rect2(0,0,1600,900),Color(0.02,0.027,0.11,alpha*0.35*flash_scale))
				for i in 17: lineburst(p,i*TAU/17+t*0.45,62+t*72,104+t*103,alpha*4,c)
				draw_arc(p,54+104*t,0,TAU,48,Color(c,alpha),3*alpha)
			_:
				for i in 9: lineburst(p,PI+i*PI/8,22*t,48+t*44,3*alpha,Color(0.8,0.85,1,alpha*0.55))
