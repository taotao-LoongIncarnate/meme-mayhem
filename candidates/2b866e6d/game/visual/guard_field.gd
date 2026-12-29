extends RefCounted
## A projected lamina with an opaque sunward edge and a transparent palm side.
## Coordinates are in the same 1600 by 900 space as the actors' projected sockets.
static func layout(palm:Vector2, eyes:Vector2, toward:int, unit:float, fist:Vector2, blocking:bool, low:bool)->Dictionary:
	var d:=float(toward)
	var span:float=(palm.x-eyes.x)*d
	var room:=smoothstep(28.*unit,114.*unit,span)
	var ry:float=lerpf(90.,146.,room)*unit*(.81 if low else 1.)
	var rx:float=lerpf(17.,48.,room)*unit
	var tilt:float=lerpf(9.,35.,room)*unit
	var front:=Vector2(d,0.)
	var separation:float=(fist.x-palm.x)*d
	var setback:=rx*.51
	# Fit the leading edge to the punch. The back edge always stays close to the hand.
	if blocking:
		rx=minf(rx,maxf(13.*unit,separation*.80))
		setback=clampf(separation-rx,0.,rx+10.*unit)
	var half:=sqrt(rx*rx+tilt*tilt)
	var safety:=minf(rx+32.*unit,maxf(0.,half+51.*unit-span))
	var center:=palm+front*maxf(setback,safety)
	if blocking: center.y+=clampf((fist.y-palm.y)*.42,-ry*.33,ry*.33)
	# A slightly rising short axis gives a sliver of depth, mirrored with the stance.
	var horizontal:=Vector2(d*rx,-ry*.052)
	var vertical:=Vector2(d*tilt,ry)
	var plane:=Transform2D(horizontal,vertical,center)
	var contact:=center+horizontal
	if blocking:
		var y:=clampf((fist.y-contact.y)/ry,-.72,.72)
		contact=plane*Vector2(sqrt(1.-y*y),y)
	return {"plane":plane,"palm":palm,"center":center,"eyes":eyes,"edge":contact,"rx":rx,"ry":ry,"tilt":tilt,"half":half,"direction":d,"unit":unit}

static func rim(plane:Transform2D,radius:float,a:float,b:float)->PackedVector2Array:
	var line:=PackedVector2Array()
	for i in 61:line.append(plane*(Vector2.from_angle(lerpf(a,b,i/60.))*radius))
	return line

static func paint(canvas:CanvasItem,s:Dictionary,lit:float):
	var plane:Transform2D=s.plane
	var u:float=s.unit
	var front:Vector2=Vector2(s.direction,0)
	var rim_color:=Color(.43,1.,1.,.73+.23*lit)
	var edge:=rim(plane,1.,0.,TAU)
	# A small pool of refracted light joins the wrist to the near side.
	var socket:Vector2=s.palm
	var foot:Vector2=plane*Vector2(-.83,0.)
	if foot.distance_to(socket)>4.:
		canvas.draw_line(socket,foot,Color(.05,.77,1.,.15),16.*u,true)
		canvas.draw_line(socket,foot,Color(.5,1.,1.,.36),3.*u,true)
	canvas.draw_circle(socket,8.*u,Color(.36,1.,1.,.25),true,-1,true)
	# Draw a slim thickness only on the far rim.
	var inset:=plane
	inset.origin-=front*3.4*u
	canvas.draw_polyline(rim(inset,1.,PI*.51,PI*1.49),Color(.035,.32,.52,.66),3.*u,true)
	var colors:=PackedColorArray()
	for i in 60:
		var phase:=cos(TAU*i/60.)
		colors.append(Color(.015,.57+.22*phase,.76+.2*phase,.155+.07*phase+.085*lit))
	canvas.draw_polygon(edge.slice(0,60),colors)
	# Fine latitude lines compress away from the camera. Cut the ends inside the rim.
	for axis in 2:
		var n:=5 if axis==0 else 9
		for j in range(1-n,n):
			var level:float=j/float(n)
			level+=.046*(1.-level*level)
			var v:=sqrt(.989-level*level)
			var a:=Vector2(level,-v) if axis==0 else Vector2(-v,level)
			var b:=Vector2(level,v) if axis==0 else Vector2(v,level)
			canvas.draw_line(plane*a,plane*b,Color(.49,1.,1.,.15+.076*lit),.88*u,true)
	canvas.draw_polyline(edge,Color(.08,.76,1.,.11+.06*lit),10.*u,true)
	canvas.draw_polyline(edge,rim_color,2.2*u,true)
	canvas.draw_polyline(rim(plane,.961,-1.47,.72),Color(.93,1.,1.,.82),1.18*u,true)
	canvas.draw_polyline(rim(plane,.947,1.49,3.08),Color(.51,1.,1.,.48),1.2*u,true)
	# Two opposed, tapered return arrows. The palm remains visible in the negative space.
	for side in [1.,-1.]:
		var path:=PackedVector2Array()
		var a0:float=.31
		var a1:float=1.98
		for j in 21:
			var f:float=j*.05
			path.append(plane*(side*Vector2.from_angle(PI-lerpf(a0,a1,f))*(.627+.126*f)))
		var normal:=Vector2.from_angle(PI-a1)
		var tangent:=Vector2(normal.y,-normal.x)
		for p in [normal*.889,normal*.598+tangent*.39,normal*.306]:
			path.append(plane*(side*p))
		for j in range(20,-1,-1):
			var f:float=j*.05
			path.append(plane*(side*Vector2.from_angle(PI-lerpf(a0,a1,f))*(.555-.117*f)))
		canvas.draw_colored_polygon(path,Color(.49,1.,1.,.74+.21*lit))
		canvas.draw_polyline(path.slice(0,21),Color(.88,1.,1.,.83),1.25*u,true)
