extends Control
var bursts: Array = []
var font: Font
var camera: Camera3D
var sim
var actors := []
var paused := false
var shake := 0.0
var settings_panel

const Field=preload("res://visual/guard_field.gd")
const HIT_RAYS := 19
var trails:=[[],[]]
var trail_sim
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

# Duel stores the defender in i. A guard and a continuing super do not
# carry an explicit move name. Resolve it before the next simulation tick.
func _attack(event: Dictionary) -> String:
	var other=sim.fighters[1-event.i]
	if event.has("attack"): return event.attack
	if event.kind=="hit" and other.state=="win": return "super"
	if event.kind=="guard" and other.plate_hit and absf(other.plate_x-sim.fighters[event.i].x)<.39 and other.move=="":
		return "slide" if other.plate>=0 else "recall"
	return other.move

func _anchor(event: Dictionary, fallback: Vector3) -> Vector3:
	if actors.size()!=2: return fallback
	var i: int=event.i
	if event.kind in ["hit","guard"]:
		var target=actors[i]
		var source=actors[1-i]
		var move: String=_attack(event)
		if move in ["slide","recall"]: return Vector3(sim.fighters[i].x,0.28,0.14)
		if move=="sweep":
			var toe:Vector3=source.weapon("sweep")
			var left:Vector3=target.socket("shin.L").lerp(target.socket("foot.L"),.68)
			var right:Vector3=target.socket("shin.R").lerp(target.socket("foot.R"),.68)
			return left if toe.distance_squared_to(left)<=toe.distance_squared_to(right) else right
		if event.kind=="guard": return target.weapon("guard")
		var contact: Vector3=target.socket("chest").lerp(target.socket("neck"),.35)
		if move=="throw": return target.socket("pelvis")
		if move in ["ninth","release","rise"]: return contact
		var hand: Vector3=source.weapon(move)
		# Effects follow a contacting hand but never drift beyond the target on a cross-up.
		return contact.lerp(hand,.68) if contact.distance_to(hand)<.72 else contact
	if event.kind in ["swing","charge","vow"]: return actors[i].weapon(event.get("move",sim.fighters[i].move))
	return fallback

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
	bursts.append({"p":_anchor(event,Vector3(x,y,0.28)),"kind":kind,"age":0.0,"life":life,"i":event.i,"face":face,"power":event.power,"move":event.get("attack",event.get("move",f.move))})
	if kind in ["hit","guard"] and actors.size()==2:
		var move:=_attack(event)
		var source=actors[1-event.i]
		var burst:Dictionary=bursts.back()
		burst.move=move
		if kind=="guard" and move not in ["","ninth","slide","recall","sweep","rise","release"]:
			burst.fist=source.weapon(move)
		if move not in ["","slide","recall","ninth","throw"]:
			var tip:Vector3=source.weapon(move)
			if (burst.p.x-tip.x)*sim.fighters[1-event.i].face>.11 or (move=="upper" and tip.distance_to(burst.p)>.075):
				burst.tip=tip
				burst.team=sim.fighters[1-event.i].id
				if move=="upper":
					burst.plume=true
					burst.linger=(sim.freeze+2.)/60.
	if not event.text.is_empty():
		var who: int = 1-event.i if kind=="hit" else event.i
		for prev in bursts:
			if prev.kind == "label" and prev.i == who: prev.age = prev.life
		bursts.append({"p":Vector3(sim.fighters[who].x,2.35,0),"age":0.0,"life":0.71,"kind":"label","i":who,"text":event.text})

func _process(dt):
	if not paused:
		_track_strikes()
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

static func indicator(f) -> int:
	if f.state in ["ko","win"]: return 0
	if f.id=="echo": return f.stock
	if f.timer>0: return 1+clampi(int((300-f.timer)/100.0),0,3)
	return 1+int(f.vow/60.0) if f.vow>=0 else 0

func _wrist(f, tone: Color, unit: float):
	if actors.size()!=2: return
	var body=actors[f.index]
	var points := indicator(f)
	if points>0 and f.state not in ["block","guard","lowguard","parry"]:
		var palm: Vector3=body.weapon("bank" if f.id=="echo" else "break")
		var center := camera.unproject_position(palm)
		var count := 9 if f.id=="echo" else 4
		var radius := (43 if f.id=="echo" else 53)*unit
		for i in count:
			var start := TAU*i/count-PI*.5
			draw_arc(center,radius,start,start+TAU/count*.75,7,Color(tone,1.0 if i<points else .24),3.0,true)

func _track_strikes():
	if sim!=trail_sim:
		for trail in trails: trail.clear()
		trail_sim=sim
	if actors.size()!=2 or not sim:return
	for f in sim.fighters:
		var trail:Array=trails[f.index]
		if f.move not in ["light","heavy","break","rush","evade","counter","super","seal","upper","air","sweep"] or f.frame<1:
			trail.clear()
			continue
		var point:Vector3=actors[f.index].weapon(f.move)
		if not trail.is_empty():
			var prev:Dictionary=trail.back()
			if prev.move!=f.move or prev.frame>f.frame or prev.face!=f.face or point.distance_to(prev.point)>.63:
				trail.clear()
			elif prev.frame==f.frame:continue
		trail.append({"point":point,"frame":f.frame,"face":f.face,"move":f.move})
		if trail.size()>4:trail.pop_front()

func _stroke(f,team:Color,unit:float):
	if f.state!=f.move or f.touched or f.connected or sim.freeze:return
	var trail:Array=trails[f.index]
	if trail.size()<2 or trail.back().move!=f.move:return
	var tip:Vector2=camera.unproject_position(trail.back().point)
	var path:=PackedVector2Array([tip])
	for i in range(trail.size()-2,-1,-1):
		var q:=camera.unproject_position(trail[i].point)
		if q.distance_squared_to(path[-1])<4.:break
		path.append(q)
	if path.size()<2 or tip.distance_to(path[-1])<19.*unit:return
	var energy:=clampf(tip.distance_to(path[-1])/(100.*unit),.15,1.)
	var normal:=(tip-path[-1]).normalized().orthogonal()*unit
	for n in [-1.,1.]:
		for i in range(1,path.size()):
			var alpha:float=energy*(1.-i/float(path.size()+1))
			var start:Vector2=path[i-1]+normal*n*(11.+(i-1)*2.5)
			var end:Vector2=path[i]+normal*n*(11.+i*2.5)
			draw_line(start,end,Color(team,.40*alpha),7.*unit,true)
			draw_line(start,end,Color(1.,.96,.8,.74*alpha),1.8*unit,true)

func shield(f,b:Dictionary={})->Dictionary:
	if f.id!="echo" or actors.size()!=2 or f.state not in ["guard","lowguard","block","parry"]:return {}
	var body=actors[f.index]
	var palm:=camera.unproject_position(body.weapon("guard"))
	var eyes:=camera.unproject_position(body.socket("eye.L").lerp(body.socket("eye.R"),.5))
	var unit:=clampf(5.4/camera.position.z,.52,1.18)
	var fist:=camera.unproject_position(b.fist) if b.has("fist") else palm
	return Field.layout(palm,eyes,f.face,unit,fist,b.has("fist"),f.state=="lowguard")

func _barrier(f):
	if f.id!="echo" or actors.size()!=2 or f.state not in ["guard","lowguard","block","parry"]:return
	var contact:Dictionary={}
	for i in range(bursts.size()-1,-1,-1):
		var b:Dictionary=bursts[i]
		if b.kind=="guard" and b.i==f.index and b.age<.22:
			contact=b
			break
	var layout:=shield(f,contact)
	var light:=0. if contact.is_empty() else 1.-smoothstep(.06,.22,contact.age)
	if settings_panel and settings_panel.reduce_flash:light*=.22
	Field.paint(self,layout,light)

func signature(f, opponent):
	var team := Color("ff6c40" if f.id=="oath" else "47edff")
	var unit := 5.65/camera.position.z
	var dir: int = f.face
	_stroke(f,team,unit)
	_wrist(f,team,unit)
	_barrier(f)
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

# A charged stream rises from the right palm and reaches the exact spark.
# The arc is present on the first frame and persists through all hitstop ticks.
static func plume_curve(start:Vector2, goal:Vector2, width:float, lane:float) -> PackedVector2Array:
	var points:=PackedVector2Array()
	var distance:=start.distance_to(goal)
	var normal:=(goal-start).orthogonal().normalized()
	var center:=(start+goal)*.5+Vector2.DOWN*minf(52.*width,distance*.37)
	for j in 15:
		var t:=j/14.
		var p:=start.bezier_interpolate(start.lerp(center,.84),goal.lerp(center,.8),goal,t)
		points.append(p+normal*sin(PI*t)*lane*minf(18.*width,distance*.11))
	return points

func _steam(b:Dictionary,start:Vector2,goal:Vector2,unit:float):
	if start.distance_squared_to(goal)<4.: return
	var fade:=1.0-smoothstep(float(b.linger),b.life,b.age)
	var core:=plume_curve(start,goal,unit,0.)
	draw_polyline(core,Color(.07,.6,.84,.23*fade),32*unit,true)
	draw_polyline(core,Color(.16,.91,1,.76*fade),13*unit,true)
	draw_polyline(core,Color(.86,1,.98,.95*fade),4*unit,true)
	for lane in [-1.,1.]:
		var arc:=plume_curve(start,goal,unit,lane)
		draw_polyline(arc,Color(.34,1,.91,.78*fade),3*unit,true)
		for j in [3,7,10]:
			var at:Vector2=arc[j]+Vector2.UP*unit*(j+18*b.age)*lane
			draw_circle(at,(3.+j*.5)*unit,Color(.56,1,1,.3*fade))
	draw_arc(start,14*unit,0,TAU,18,Color(.8,1,.91,.97*fade),4*unit,true)

func guard_contact(b:Dictionary)->Vector2:
	var hit:=camera.unproject_position(b.p)
	var target=sim.fighters[b.i]
	if not b.has("fist"):return hit
	var field:=shield(target,b)
	if field.is_empty():return hit
	var source:=camera.unproject_position(b.fist)
	var edge:Vector2=field.edge
	# Keep the brightest point in the actual strip between the two sockets.
	var contact:=edge.lerp(source,.25) if source.distance_to(edge)<56. else edge
	if absf(source.x-field.palm.x)>5.:
		contact.x=clampf(contact.x,minf(field.palm.x,source.x)+2.,maxf(field.palm.x,source.x)-2.)
	return contact

func _guard_glint(b:Dictionary,t:float,unit:float,flash:float):
	var hit:=guard_contact(b)
	var d:float=sim.fighters[b.i].face
	var fade:float=(1.-smoothstep(.08,.84,t))*lerpf(.46,1.,flash)
	if fade<.015:return
	var size:=unit*lerpf(.72,1.,flash)
	var sun:=Color(1.,.71,.26,fade)
	var white:=Color(1.,.98,.79,fade)
	if b.has("fist"):
		var fist:=camera.unproject_position(b.fist)
		var gap:=hit.distance_to(fist)
		if gap>6 and gap<165 and (fist.x-hit.x)*d>0:
			draw_line(fist,hit,Color(sun,.32*fade),9.*size,true)
			draw_line(fist,hit,white,2.3*size,true)
	for i in range(5,0,-1):
		draw_circle(hit,size*i*4.4,Color(sun,.096*fade))
	draw_circle(hit,size*5.1,white,true,-1,true)
	# Impulse splinters fly back towards the punch, not the defender's eyes.
	for i in 11:
		var side:=1. if i%2 else -1.
		var angle:=.33+fmod(i*1.83,1.17)
		var axis:=Vector2(d*cos(angle),side*sin(angle))
		var extent:=size*(24.+fmod(i*25.43,53.))
		var distance:=extent*(.35+t*1.43)
		var start:=extent*t*t*1.54
		_ray(hit,axis,start,distance,fade*size*(1.8 if i%3 else 3.1),sun if i%3 else white)
		var chip:=hit+axis*(distance+7.*size)+Vector2.DOWN*24.*t*t
		_ray(chip,axis,0,size*(4.+(i%3)*3.),1.45*fade*size,white if i%2 else sun)

func label_box(b:Dictionary)->Rect2:
	if not b.has("width"):
		b.width=font.get_string_size(b.text,HORIZONTAL_ALIGNMENT_LEFT,-1,31).x
	var w:float=b.width+36.
	var pos:=camera.unproject_position(b.p)
	var d:float=sim.fighters[b.i].face
	if actors.size()==2:
		var body=actors[b.i]
		var head:=camera.unproject_position(body.socket("head"))
		var outer:=camera.unproject_position(body.socket("head")+Vector3.UP*.43)
		var avoidance:=w*.5+111.*clampf(5.4/camera.position.z,.52,1.12)
		pos.x=head.x-d*avoidance
		if pos.x<w*.5+14. or pos.x>1586.-w*.5:pos.x=head.x+d*avoidance
		pos.y=clampf(outer.y-39.,158.,237.)
		if absf(pos.x-800.)<w*.5+122.:
			pos.x=800.+(-1. if head.x<800. else 1.)*(w*.5+124.)
	return Rect2(clampf(pos.x-w*.5,13.,1587.-w),maxf(135.,pos.y-20.-12.*b.age),w,44.)

func _caption(b:Dictionary,t:float):
	var box:=label_box(b)
	var strength:=1.-smoothstep(.67,1.,t)
	var is_guard:bool=b.text=="格挡"
	var ink:=Color("93fff5" if is_guard else "ffe89d",strength)
	var p:=box.position
	var offset:=Vector2(8,0)
	var edge:=Vector2(box.size.x,0)
	var down:=Vector2(0,box.size.y)
	draw_colored_polygon(PackedVector2Array([p+offset,p+edge,p+edge+down-offset,p+down]),Color(.035,.045,.103,.78*strength))
	draw_line(p+down,p+Vector2(8,0),ink,3.,true)
	draw_line(p+down,p+down+edge-offset,Color(ink,.46*strength),1.3,true)
	var text_pos:=p+Vector2(1.,box.size.y*.5+(font.get_ascent(31)-font.get_descent(31))*.5)
	draw_string_outline(font,text_pos,b.text,HORIZONTAL_ALIGNMENT_CENTER,box.size.x,31,4,Color(.04,.05,.09,strength))
	draw_string(font,text_pos,b.text,HORIZONTAL_ALIGNMENT_CENTER,box.size.x,31,ink)

# Echo rise only. A narrow hot centre and two sharp side splinters.
# The same projected palm and contact as before, four primitives in total.
func _rise_hit(start:Vector2, p:Vector2, axis:Vector2, scale_fx:float, stroke:Color, hot:Color):
	var v := axis * minf(16.0*scale_fx,0.17*start.distance_to(p))
	var mid := start.lerp(p,.62)
	var faint := Color(stroke,stroke.a*.17)
	var cool := Color(.05,.65,1.0,stroke.a*.64)
	var white := Color(.85,1.,1.,hot.a)
	var uv := PackedVector2Array()
	draw_primitive(PackedVector2Array([start,mid+v,p,mid-v]),PackedColorArray([faint,stroke,stroke,cool]),uv)
	draw_primitive(PackedVector2Array([start+v*.94,mid+v*.62,mid+v*1.30]),PackedColorArray([faint,stroke,cool]),uv)
	draw_primitive(PackedVector2Array([start.lerp(p,.19)-v*1.59,p,mid-v*1.17]),PackedColorArray([faint,stroke,white]),uv)
	draw_primitive(PackedVector2Array([start,mid+v*.28,p,mid-v*.33]),PackedColorArray([stroke,white,hot,white]),uv)

# Split the original rising path into a fading curl and a thinner trailing wisp.
# Four strokes instead of nine overlapping opaque-edged discs. Same swing clock.
func _rise_mist(p:Vector2, dir:int, t:float, alpha:float):
	var curl := PackedVector2Array()
	var wake := PackedVector2Array()
	var fog := PackedColorArray()
	var light := PackedColorArray()
	var ink := PackedColorArray()
	var tail := PackedColorArray()
	for i in 9:
		var drift := sin(7.2*i+t*6)
		var tip := p+Vector2(dir*69.,25-165*t-i*13)
		var weight := alpha*minf(1.,minf(i*.55,(8-i)*.44))
		curl.append(tip+Vector2(dir*(12.+i*.52)*drift,0))
		wake.append(tip+Vector2(dir*(17.-11.*drift),-5.-i*.8))
		fog.append(Color(.24,.85,1.,weight*.16))
		light.append(Color(.65,1.,1.,weight*.45))
		ink.append(Color(.98,1.,1.,weight*.78))
		tail.append(Color(.65,.97,1.,weight*(.26+.17*drift)))
	draw_polyline_colors(curl,fog,29.+24.*t)
	draw_polyline_colors(curl,light,12.+8.*t)
	draw_polyline_colors(curl,ink,3.5)
	draw_polyline_colors(wake,tail,5.+4.*t)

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
			_caption(b,t)
			continue
		var scale_fx: float = b.power*clampf(6.0/camera.position.z,0.63,1.28)
		var alpha := 1.0-t
		var hot := Color(1,1,0.94,alpha*sqrt(flash_scale))
		match b.kind:
			"hit","guard":
				if b.kind=="guard":
					_guard_glint(b,t,clampf(5.32/camera.position.z,.5,1.16),flash_scale)
					if b.get("plume",false):_steam(b,camera.unproject_position(b.tip),p,scale_fx)
					continue
				c=Color("ffb329",alpha)
				var size_fx:=87*scale_fx
				# The palm cannot cover the whole attack range. Carry the energy
				# from the recorded socket into the confirmed hit, never a whiff.
				if b.get("plume",false):
					_steam(b,camera.unproject_position(b.tip),p,scale_fx)
				elif b.has("tip") and t<.54:
					var from:=camera.unproject_position(b.tip)
					var tip_t:=t/.54
					var stroke:=Color("ff7432" if b.team=="oath" else "33f7ef",.68*(1.-tip_t))
					var start:=from.lerp(p,tip_t)
					if start.distance_squared_to(p)>4.:
						var axis:=(p-start).orthogonal().normalized()
						if b.move=="rise":
							_rise_hit(start,p,axis,scale_fx,stroke,hot)
						else:
							for n in [-1,0,1]:
								draw_line(start+axis*14*n,p+axis*4*n,stroke,13*scale_fx)
							draw_line(start,p,hot,4*scale_fx)
				if t < 0.19 and flash_scale == 1.0: draw_rect(Rect2(0,0,1600,900),Color(1,0.78,0.44,0.041*(1-5*t)))
				for i in range(6,0,-1): draw_circle(p,i*size_fx*0.15,Color(c,0.076*alpha))
				var progress := sqrt(t)
				var spread := 0.15+1.73*progress
				var offset: int = HIT_RAYS*b.i
				for i in HIT_RAYS:
					var dist := size_fx*_hit_factors[i]*spread
					_ray(p,_hit_axes[offset+i],dist*0.68,dist+size_fx*alpha*0.5,alpha*(8 if i%3==0 else 3.5),hot if i%2 else c)
				if t<0.49:
					for i in 8: _ray(p,_flash_axes[i],0,size_fx*(1.0-t*2)*(1.5 if i%2 else 0.77),9*alpha,hot)
			"swing":
				var dir: int = b.face
				if b.move == "rise":
					_rise_mist(p,dir,t,alpha)
				if b.move in ["ninth","release"]:
					for i in 6:
						var d := Vector2(dir*900*scale_fx,0)
						var src := p+Vector2(0,(i-3)*12)
						if b.move == "ninth":
							src.x = 1620 if dir>0 else -20
							d.x = -dir*1640
						draw_line(src,src+d,hot if i%2 else c,9*alpha)
			"charge","cue","vow":
				if b.kind=="cue" or actors.size()!=2:continue
				if b.kind=="charge":
					draw_rect(Rect2(0,0,1600,900),Color(.02,.027,.11,alpha*.19*flash_scale))
				var source=actors[b.i]
				var at:=camera.unproject_position(source.weapon("break" if source.role=="oath" else "bank"))
				for i in 7:
					var start:=Vector2.from_angle(TAU*i/7.+t*.42)
					var r:=scale_fx*(22.+42.*alpha)
					_ray(at+start*r,-start,0.,11.*scale_fx,1.9*alpha,c)
			_:
				for i in 9: lineburst(p,PI+i*PI/8,22*t,48+t*44,3*alpha,Color(0.8,0.85,1,alpha*0.55))
