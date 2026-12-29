extends SceneTree
# CPU comparison for selected view-relative normals, not a render.
func _initialize():
	for role in ["warm","twill","hide","satin","alloy","canvas"]:
		var profile:Vector4=load("res://visual/fighter_material.gd").PROFILES[role]
		var colors:Dictionary={"warm":Vector3(.90,.60,.45),"twill":Vector3(.94,.44,.10),"hide":Vector3(.78,.15,.18),"satin":Vector3(.15,.58,.46),"alloy":Vector3(.93,.69,.19),"canvas":Vector3(.46,.14,.59)}
		for place in ["shadow","front","key","lip","glance","outside"]:
			var z:float={"shadow":.65,"front":1.0,"key":.65,"lip":.4,"glance":.22,"outside":.3}[place]
			var y:=sqrt(1.0-z*z)
			var n:=Vector3(-y,0,z) if place=="outside" else Vector3(0,-y if place=="shadow" else y,z)
			var a:=shade(false,n,colors[role],profile)
			var b:=shade(true,n,colors[role],profile)
			if not a.is_finite() or not b.is_finite() or a[a.min_axis_index()]<0 or a[a.max_axis_index()]>255 or b[b.max_axis_index()]>255 or b[b.min_axis_index()]<0:
				quit(1)
				return
			print(role," ",place," ",a.round()," -> ",b.round())
	for line in FileAccess.get_file_as_string("res://frames.jsonl").split("\n",false):
		var row:Dictionary=JSON.parse_string(line)
		var eye:=Vector3(row.camera[0],row.camera[1],row.camera[2])
		print(row.name," fist ",row.sockets_px.oath["fist_socket.L"]," V3 ",panel(eye,1.02,.636,1.94)," V4 ",panel(eye,.67,.325,1.276))
	quit(0)

func panel(eye: Vector3,x:float,y:float,w:float)->Rect2:
	var corners:=[]
	for k in [-1.0,1.0]:
		var p:Vector3=(Vector3(k*(x+w/2.0),y-k*w/8.0,-4.77)-eye).rotated(Vector3.RIGHT,atan(.137))
		corners.append(Vector2(640,360)+Vector2(p.x,-p.y)*360.0/(-p.z*tan(deg_to_rad(18.0))))
	return Rect2(corners[0],corners[1]-corners[0])

func shade(v4:bool,n:Vector3,c:Vector3,f:Vector4)->Vector3:
	var view:=Vector3.BACK
	var stability:=1.0/(1.0+1.62*(.65 if f.x==5.0 else .08))
	var key:=(view+(Vector3(.08,.95,-.19) if v4 else Vector3(.27,.88,-.17))).normalized()
	var direct:=clampf(.19+.81*n.dot(key),0.,1.)
	var lit:=direct*(1.10-.10*direct if v4 else 1.19-.19*direct)
	var under:=smoothstep(.08,.82,-n.y)
	var tone:=Vector3(.485,.48,.63).lerp(Vector3(1.13,1.10,1.07),lit) if v4 else Vector3(.51,.49,.63).lerp(Vector3(1.105,1.07,1.035),lit)
	tone*=1.0-.105*under
	if f.x==1.0:
		tone+=(Vector3(.088,.035,.025) if v4 else Vector3(.105,.024,.012))*(4.0*lit*(1.0-lit))
		tone+=(Vector3(.074,.047,.025) if v4 else Vector3(.075,.037,.019))*under
	var gloss:=pow(clampf(n.dot((key+view).normalized()),0.,1.),f.z)
	var glint:=Vector3(.96,.97,1.)
	if f.x==5.0:
		tone*=1.0-.11*stability
		gloss+=.76*(1.0-smoothstep(.035,.26,absf(n.y-.27)))
		glint=glint.lerp(c,.42)
	var rgb:=c*tone+glint*f.y*gloss*stability
	if v4 and f.z==23.0:
		var pad:=smoothstep(.20,.49,c.x-maxf(c.y,c.z))
		rgb+=pad*(Vector3(.206,.178,.185)*smoothstep(.76,1.,n.dot(key))*stability-c*(1.0-lit)*.18)
	if v4 and f.x==5.0 and f.y<.30:
		var brass:=smoothstep(.22,.51,c.x-c.z)*smoothstep(.28,.58,c.y)
		rgb=rgb.lerp(Vector3(1.,.835,.414),brass*.52)
	var edge:=1.-n.z
	if v4:
		var sun:=smoothstep(-.07,.74,.88*n.y+.18*absf(n.x))
		var lip:=smoothstep(.28,.88,edge)
		var amber:=sun*(.155+.74*edge+2.86*lip)
		var sky:=edge*(1.-sun)*(.50+.34*n.y+.48*lip)
		rgb+=minf(f.w,.235)*stability*(Vector3(1.,.745,.467)*amber+Vector3(.53,.64,1.)*sky)
	else:
		var sun:=smoothstep(.035,.86,.86*n.y+.09*absf(n.x))
		var amber:=sun*(.24+2.15*edge*edge)
		var sky:=edge*(1.-sun)*(.31+.21*n.y)
		rgb+=f.w*stability*(Vector3(1.,.686,.397)*amber+Vector3(.51,.55,.86)*sky)
	rgb+=Vector3(.022,.023,.034)*(1.-lit)*(Vector3.ONE-c)
	var bright:=(rgb-Vector3.ONE*.8).max(Vector3.ZERO)
	return (rgb.min(Vector3.ONE*.8)+bright/(Vector3.ONE+(5.0 if v4 else 3.6)*bright))*255.
