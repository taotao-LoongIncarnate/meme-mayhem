extends SceneTree
const D=preload("res://combat/duel.gd")
const Keys=preload("res://input/local_controls.gd")
const DT=1.0/60
const R=D.RIGHT
const L=D.LEFT
const U=D.UP
const C=D.DOWN
const H=D.HEAVY
const J=D.LIGHT
const S=D.SKILL
const G=D.GUARD
# Input windows are inclusive. Only initial placement and the seven warm-up steps are staged.
const CASES=[
 ["escape",1.10,0.,[[0,0,R|H,U]]],
 ["mirror",1.10,0.,[[0,0,U,L|H]]],
 ["idle",1.10,0.,[]],
 ["crouch",1.10,0.,[[0,36,C,C]]],
 ["jump_oath",1.1,0.,[[0,0,U,0]]],
 ["jump_echo",1.1,0.,[[0,0,0,U]]],
 ["sync",0.86,0.,[[0,0,U,U]]],
 ["stagger",1.32,0.,[[0,0,U,0],[17,17,0,U]]],
 ["high_low",1.25,0.,[[0,28,C,0],[0,0,0,U],[17,17,0,J]]],
 ["air_duel",1.45,0.,[[0,0,U,U],[11,11,J,H]]],
 ["air_hit",1.20,0.,[[0,0,U,0],[30,30,J,0]]],
 ["upper",1.20,0.,[[0,0,0,H]]],
 ["throw",1.10,0.,[[0,0,R|H,0]]],
 ["palm",1.90,0.,[[0,0,G|S,0]]],
 ["left",1.1,-4.95,[[0,0,U|L,0],[17,17,J,0]]],
 ["right",1.1,4.95,[[0,0,0,U|R],[17,17,0,H]]],
 ["wallrun",2.5,0.,[[0,69,R,R],[20,20,U,0]]],
 ["far",11.,0.,[[0,0,U,U],[15,15,H,H]]],
 ["diverge",1.4,0.,[[0,65,L,R],[5,5,U,U]]],
 ["converge",11.,0.,[[0,62,R,L],[51,51,U,U]]],
 ["ground",2.,0.,[[0,5,R,L],[8,8,J,0],[26,26,H,0],[46,46,0,H]]],
 ["repeat",1.,0.,[[0,0,U,0],[44,44,U,0],[88,88,U,0]],176],
 ["walk",4.1,0.,[[0,14,R,L],[34,65,L,R]]],
 ["weave",2.25,0.,[[0,0,R|U,0],[9,9,0,L|U],[14,14,J,0],[22,22,0,J]]],
 ["corner",.86,5.07,[[0,0,U,U],[8,8,H,J]]],
 ["cross",2.1,-1.,[[0,0,R|U,0],[26,26,J,0]]],
 ["rise",1.2,0.,[[0,0,0,C|S]]],
 ["air_guard",1.25,0.,[[0,0,U,0],[14,50,0,G],[27,27,H,0]]],
 ["pass",2.1,0.,[[0,0,U,U],[0,40,R,L]]],
 ["drop_left",1.35,-3.15,[[0,0,U,U],[0,42,L,L],[16,16,H,J]]],
 ["drop_right",1.35,3.15,[[0,0,U,U],[0,42,R,R],[16,16,J,H]]],
 ["split",.86,0.,[[0,0,U,U],[0,55,L,R]]],
 ["return",9.8,0.,[[0,70,R,L],[15,15,U,U],[36,36,H,J]]],
 ["cross_r",1.3,0.,[[0,0,U,0],[0,36,R,0]]],
 ["cross_l",1.3,0.,[[0,0,0,U],[0,36,0,L]]],
 ["over_wall",1.3,3.95,[[0,0,U,0],[0,37,R,0],[0,32,0,L]]],
 ["stair",1.3,-2.,[[0,0,U,0],[19,19,0,U],[0,38,R,L]]],
 ["zig",1.3,0.,[[0,0,U,0],[0,37,R,0],[43,43,U,0],[43,82,L,0]],118]
]
const Probe=preload("res://tests/skin_probe.gd")
const SHOW=[
 ["opening",4.10,0.,[],60],["pledge",1.24,0.,[[0,0,S|H,0]],60],
 ["both",4.10,0.,[[0,0,S|H,S|H]],106],["victory",1.30,0.,[[0,0,J,0]],94],
 ["ninth",1.4,0.,[[0,0,0,S|H],[110,110,0,S]],160],
 ["echo_win",1.12,0.,[[0,0,0,J]],94],["counter_hit",1.12,0.,[[0,0,C|S|G,0],[0,0,0,J]],90],
 ["super",3.9,0.,[[0,0,H|S,0],[24,24,H|S,0]],106]]
var extended:=false
var g
var hulls={}
var file:FileAccess
var stream:=HashingContext.new()
var prev=[0,0]
var nframes=0
var min_top := INF
var min_meter := INF
var min_side := INF
var min_bottom := INF
var crossings := 0
var failed=false
func _initialize():
	call_deferred("run")
func check(ok:bool,label:String):
	if not ok and not failed:
		printerr("FAIL ",label)
		failed=true
func keys(side:int,mask:int):
	for bit in 8:
		if not ((mask^prev[side])&(1<<bit)): continue
		var e:=InputEventKey.new()
		e.physical_keycode=Keys.MAP[side][bit]
		e.keycode=e.physical_keycode
		e.pressed=bool(mask&(1<<bit))
		g._input(e)
	prev[side]=mask
func setup(spec):
	g._reset(true)
	g.mode="fight"
	g.banner=""
	prev=[0,0]
	for i in 2:
		var f=g.duel.fighters[i]
		f.x=spec[2]+(i-.5)*spec[1]
		var body=g.bodies[i]
		body.show_pose(f,0)
		if not hulls.has(body):
			var probe:=Probe.new()
			probe.bind(body)
			check(probe.problems.is_empty(),str(probe.problems))
			hulls[body]=probe
	if extended and spec in SHOW:
		if spec[0] in ["pledge","both","ninth","counter_hit","super"]:
			for f in g.duel.fighters: f.meter=3.
		if spec[0]=="victory": g.duel.fighters[1].hp=2
		if spec[0]=="echo_win": g.duel.fighters[0].hp=2
	g._camera(1,true)
func sample(label:String,t:int):
	var cam:Camera3D=g.camera
	var view:=cam.get_camera_transform().affine_inverse()
	var lens:float=cam.get_camera_projection().y.y*360
	var a=g.duel.fighters[0]
	var b=g.duel.fighters[1]
	var lo=INF
	var hi=-INF
	var side=INF
	var roof=INF
	var head=INF
	var meter_clear=INF
	var floor_y:=cam.unproject_position(Vector3((a.x+b.x)*.5,0,0)).y*.8
	var full:bool=a.meter>=3.0 or b.meter>=3.0
	for body in g.bodies:
		head=minf(head,cam.unproject_position(body.socket("head")).y*.8)
		var points:PackedVector3Array=hulls[body].sample()
		if points.is_empty():
			check(false,"empty mesh")
			return
		var block:PackedVector3Array=view*points
		if label in ["idle","opening"] and t<2:
			var top:=INF
			var bottom:=-INF
			for point in block:
				var yp:=360.+lens*point.y/point.z
				top=minf(top,yp)
				bottom=maxf(bottom,yp)
			print("FRAMING ",label," ",body.role," t=",t," height=",bottom-top," ratio=",(bottom-top)/7.2," top=",top," bottom=",bottom)
			check(bottom-top>454.,"small fighter "+body.role)
		if g.mode=="fight":
			check(body.shadow.links.size()==12 and body.shadow.soles.size()==2,"cast and contact shadows")
		for p:Vector3 in block:
			var scale:float=-lens/p.z
			var x:=absf(scale*p.x)
			var y:=360.-scale*p.y
			lo=minf(lo,y)
			hi=maxf(hi,y)
			side=minf(side,640.-x)
			roof=minf(roof,y-(126. if x<=94. else 105.))
			if x>=250.:
				var meter_y:=637.6 if x>=518. or (full and x<=384.) else 652.8
				meter_clear=minf(meter_clear,meter_y-y)
		var ref:=cam.unproject_position(points[0])*.8
		var q:=block[0]
		check(ref.distance_to(Vector2(640.-lens*q.x/q.z,360.+lens*q.y/q.z))<.01,"projection")
	min_top=minf(min_top,roof)
	min_meter=minf(min_meter,meter_clear)
	min_bottom=minf(min_bottom,720.-hi)
	min_side=minf(min_side,side)
	check(lo>=0 and hi<=720 and roof>=0 and meter_clear>=0 and side>=0, "clipping "+label+" t="+str(t))
	file.store_csv_line(PackedStringArray([label,str(t),a.state,b.state,str(a.y),str(b.y),str(g.duel.freeze),str(cam.position.x),str(cam.position.y),str(cam.position.z),str(floor_y),str(lo),str(hi),str(side),str(roof),str(head),str(cam.h_offset),str(cam.v_offset),str(meter_clear)]))
	nframes+=1
func run():
	var half := "half" in OS.get_cmdline_user_args()
	var variant := "half" if half else "full"
	extended="expanded" in OS.get_cmdline_user_args()
	var name := "camera-"+variant+("-expanded" if extended else "")
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy":
		quit(2)
		return
	g=load("res://main.tscn").instantiate()
	g.captures="isolated"
	root.add_child(g)
	if not g.asset_error.is_empty():
		quit(2)
		return
	g.captures=""
	g.cpu=false
	paused=true
	check(Engine.max_fps==60 and ProjectSettings.get_setting("display/window/vsync/vsync_mode")==1,"limits")
	check(root.get_visible_rect().size==Vector2(1600,900),"view")
	var folder:=ProjectSettings.globalize_path("res://").path_join("../.runs/verification").simplify_path()
	DirAccess.make_dir_recursive_absolute(folder)
	file=FileAccess.open(folder.path_join(name+".csv"),FileAccess.WRITE)
	file.store_line("case,t,p1,p2,y1,y2,freeze,cx,cy,z,floor,top,bottom,side,hud,head,h_offset,v_offset,meter")
	stream.start(HashingContext.HASH_SHA256)
	var skip:=2 if variant=="half" else 1
	var cases:=CASES+SHOW if extended else CASES
	for spec in cases:
		setup(spec)
		var seen_cross := false
		for t in range(-7,spec[4] if spec.size()>4 else 100):
			var masks=[0,0]
			for key in spec[3]:
				if t>=key[0] and t<=key[1]:
					masks[0]|=key[2]
					masks[1]|=key[3]
			for i in 2: keys(i,masks[i])
			g._physics_process(DT)
			var a=g.duel.fighters[0]
			var b=g.duel.fighters[1]
			if a.x>b.x: seen_cross=true
			check(a.last==masks[0] and b.last==masks[1],"sample "+spec[0]+" "+str(t))
			if spec[0]=="escape" and t==12: check(a.state=="throw" and b.state=="jump","throw escape")
			stream.update(var_to_bytes([a.last,b.last,a.state,b.state,a.x,b.x,a.y,b.y,a.hp,b.hp,a.frame,b.frame,g.duel.freeze]))
			if t>=0 and t%skip!=skip-1: continue
			var dt:=DT*(skip if t>=0 else 1)
			g._process(dt)
			g.fx._process(dt)
			if t>=0: sample(spec[0],t)
		if spec[0] in ["cross_r","cross_l","over_wall","stair","zig"]:
			check(seen_cross,"cross "+spec[0])
			crossings+=int(seen_cross)
		# Keep all scenarios in the diagnostic CSV even on clipping.
	file.close()
	print("SAMPLES ",nframes," TRACE ",stream.finish().hex_encode()," HULL ",hulls[g.bodies[0]].sample().size(),"/",hulls[g.bodies[1]].sample().size()," ok=",not failed)
	print("CAMERA cases=",cases.size()," frames=",nframes," top=",min_top," bottom=",min_bottom," meter=",min_meter," side=",min_side," crosses=",crossings," ok=",not failed)
	quit(int(failed))
