extends SceneTree
const Art = preload("res://ui/portraits.gd")
const Duel = preload("res://combat/duel.gd")
const HUD = preload("res://ui/hud.tscn")
var checks := 0
var bad := 0

func check(ok: bool, what: String):
	checks += 1
	if not ok:
		printerr("FAIL ",what)
		bad += 1

class Cards extends "res://visual/overlay.gd":
	var count := 0
	var issues := []
	var widths := []
	func txt(s,x,y,sz,c=PAPER,align=0,font=bold,outline=0):
		var w := float(font.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,sz).x)
		if y==828:
			widths.append(w)
			if w>218: issues.append([s,w])
		if y==780 and align==1 and w>70: issues.append([s,w])
		if y==780 and align==0.5 and w>54: issues.append([s,w])
		if y==784 and w>78: issues.append([s,w])
		super.txt(s,x,y,sz,c,align,font,outline)
	func _draw():
		count+=1
		super._draw()

class SocketBody extends Node3D:
	var root := Node3D.new()
	var calls := 0
	func _ready():
		add_child(root)
	func socket(bone: String):
		if bone=="head": calls+=1
		return Vector3(1,1.7,0)

class Fixture extends Node3D:
	var mode := "menu"
	var cursor := 0
	var level := 0
	var pose_tick := 0
	var duel = Duel.new()
	var controls = preload("res://input/local_controls.gd").new()
	var cpu := false
	var training := false
	var feedback = null
	var settings_panel = null
	var input_timer := 0
	var showing := false
	var fast := true
	var muted := true
	var bodies := []
	func _seat_text(i):
		return str(i+1)

func _initialize():
	call_deferred("run")

func run():
	check(DisplayServer.get_name()=="headless","headless only")
	check(Engine.max_fps==60,"frame cap")
	check(Art.ATLAS.get_size()==Vector2(672,258),"atlas size")
	var rect := Rect2(26,12,137,105)
	for id in ["oath","echo"]:
		for right in [false,true]:
			var pts := Art.frame(rect,right)
			check(Geometry2D.triangulate_polygon(pts).size()==12,"convex portrait")
			var uv := Art.uv_for(pts,rect,id,right)
			for t in uv:
				check(t.y>0 and t.y<1 and (t.x>0 and t.x<0.5 if id=="oath" else t.x>0.5 and t.x<1),"source cell")
			check((uv[1].x>uv[0].x)==(id=="oath"),"faces inward")
		check(Art.palette(id,id,0)!=Art.palette(id,id,1),"mirror alternate")
		check(Art.palette(id,id,0)==int(id=="echo"),"first retains own color")
	check(Art.palette("echo","oath",0)==1 and Art.palette("oath","echo",1)==0,"swapped colors")
	var f := Fixture.new()
	root.add_child(f)
	var camera := Camera3D.new()
	f.add_child(camera)
	camera.position.z=6
	camera.current=true
	for i in 2:
		var body := SocketBody.new()
		f.bodies.append(body)
		f.add_child(body)
	var hud=HUD.instantiate()
	f.add_child(hud)
	hud.set_anchors_preset(Control.PRESET_TOP_LEFT)
	hud.refresh({})
	check(hud._players[0].hp==100 and hud._players[0].role=="","fallback")
	hud.refresh({"p1":{"name":"1P  回响","hp":NAN,"meter":INF},"p2":7})
	check(hud._players[0].role=="echo" and hud._players[0].hp==100 and hud._players[0].meter==0,"fallback label")
	for res in [Vector2(1280,720),Vector2(1366,768),Vector2(1600,900),Vector2(1920,1080),Vector2(1440,900)]:
		hud.size=res
		for pair in [["oath","echo"],["echo","oath"],["oath","oath"],["echo","echo"]]:
			var input := {"round":2,"time":9,"message":"开 战"}
			for i in 2:
				var p = Duel.Fighter.new(pair[i],i)
				input["p%d"%(i+1)]={"name":("1P  " if i==0 else "CPU  ")+p.label(),"id":p.id,"mechanic":p.info(),"hp":100,"wins":1,"meter":0}
				check(hud._fit(p.info(),22,380)==p.info(),"hint fits "+p.info())
			hud.refresh(input)
			input.p1.hp=15
			input.p1.meter=3
			input.p2.hp=0
			input.p2.meter=1.87
			hud.refresh(input)
			check(hud._players[0].trail==100 and hud._players[0].hp==15 and hud._players[0].burst>0,"trail and full")
			check(hud._players[1].tag=="CPU" and hud._players[1].wins==1 and hud._players[1].role==pair[1],"CPU and wins")
			check(hud._players[0].role==pair[0] and hud._round==2 and hud._seconds==9,"role clock")
			hud.queue_redraw()
			await process_frame
			await process_frame
			var start: Vector2=hud._base*Vector2(16,6)
			var end: Vector2=hud._base*Vector2(1584,864)
			check(start.x>=0 and start.y>=0 and end.x<res.x and end.y<res.y,"layout "+str(res))
			check(absf(hud._base.x.x-minf(res.x/1600,res.y/900))<0.001,"fit "+str(res))
			for j in 80: hud._process(1.0/60)
			check(not hud._animating() and hud._players[0].trail==15,"fade completes")
			input.message="K.O."
			hud.refresh(input)
			await process_frame
	check(f.bodies[0].calls>0 and f.bodies[1].calls>0,"head socket")
	hud.hide()
	var cards := Cards.new()
	cards.host=f
	f.add_child(cards)
	for pair in [["oath","echo"],["echo","oath"],["oath","oath"],["echo","echo"]]:
		for i in 2: f.duel.fighters[i].id=pair[i]
		for mode in 3:
			f.cpu=mode==1
			if mode==2:
				f.controls.attach(4)
				f.controls.attach(5)
			cards.queue_redraw()
			await process_frame
			await process_frame
			if mode==2:
				f.controls.detach(4)
				f.controls.detach(5)
	check(cards.count>=12 and cards.widths.size()>=24,"cards drawn")
	check(cards.issues.is_empty(),"menu text "+str(cards.issues))
	print("UI card max width=",cards.widths.max()," / 218, font=",cards.normal.get_font_name()," calls=",cards.count)
	print("UI headless checks=",checks," failures=",bad)
	quit(int(bad>0))
