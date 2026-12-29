extends SceneTree
# Standalone, actual contact frame, every vertex of both visible skinned models.
const DT=1.0/60
var host
var report
var errors=0
func input_key(k,on):
	var e=InputEventKey.new()
	e.pressed=on
	e.keycode=k
	e.physical_keycode=k
	host._input(e)
func tap(k):
	input_key(k,true)
	input_key(k,false)
func tick(n):
	for i in n:
		host._physics_process(DT)
		host._process(DT)
		host.fx._process(DT)
func expect(ok,why):
	if ok:return
	errors+=1
	print("FAIL ",why)

func collect(body,ix,face):
	var sk=body.skeleton
	var world=sk.global_transform
	var vtx=0
	var best=[-INF,-INF]
	var proj=[-INF,-INF]
	var bones=["",""]
	var names=["",""]
	var band=[{},{}]
	var factor=face if ix==0 else -face
	for node in body.meshes:
		if not node.is_visible_in_tree():continue
		if not node.skin or node.get_node_or_null(node.skeleton)!=sk:
			expect(false,"no skin "+str(node.name))
			continue
		var transforms=[]
		var tags=[]
		for i in node.skin.get_bind_count():
			var n=String(node.skin.get_bind_name(i))
			var j=sk.find_bone(n) if n else node.skin.get_bind_bone(i)
			if j<0:push_error("unknown bind");return {}
			transforms.append(world*sk.get_bone_global_pose(j)*node.skin.get_bind_pose(i))
			tags.append(String(sk.get_bone_name(j)).replace("_R",".R").replace("_L",".L"))
		for s in node.mesh.get_surface_count():
			var a=node.mesh.surface_get_arrays(s)
			var vertices=a[Mesh.ARRAY_VERTEX]
			var idx=a[Mesh.ARRAY_BONES]
			var ws=a[Mesh.ARRAY_WEIGHTS]
			var slots=int(ws.size()/vertices.size())
			for i in vertices.size():
				var pos=Vector3.ZERO
				var lead=-1
				var top=0.0
				for j in range(i*slots,(i+1)*slots):
					if ws[j]<=0:continue
					pos+=transforms[idx[j]]*vertices[i]*ws[j]
					if ws[j]>top:
						top=ws[j]
						lead=idx[j]
				if lead<0 or not pos.is_finite():push_error("bad skin");return {}
				vtx+=1
				var tag=tags[lead]
				var pp=host.camera.unproject_position(pos)
				var x=pos.x*factor
				var u=pp.x*factor
				var row=floori(pp.y/4.0)
				var selected=tag in (["palm_socket.R","thumb.R","fingers.R","hand.R"] if ix==0 else ["chest","neck","head","jaw","spine","pelvis"])
				for g in (2 if selected else 1):
					if best[g]<x:
						best[g]=x
						bones[g]=tag
					if proj[g]<u:
						proj[g]=u
						names[g]=tag
					band[g][row]=maxf(band[g].get(row,-INF),u)
	expect(vtx>0 and is_finite(best[1]),"missing skin samples")
	return {"count":vtx,"x":best,"joint":bones,"u":proj,"projected_joint":names,"band":band}

func inspect(seat,walk):
	var face=1 if seat==0 else -1
	var toward=KEY_D if seat==0 else KEY_LEFT
	var attack=KEY_K if seat==0 else KEY_2
	if host.mode=="fight":
		tap(KEY_ESCAPE)
		tick(1)
		tap(KEY_UP)
		tap(KEY_ENTER)
		tick(1)
	if host.cpu:tap(KEY_RIGHT)
	if host.swap!=(seat==0):tap(KEY_TAB)
	tap(KEY_ENTER)
	tick(64)
	expect(host.mode=="fight" and host.fast and not host.training and not host.cpu,"local duel")
	input_key(toward,true)
	tick(walk)
	input_key(toward,false)
	tap(attack)
	tick(11)
	var f=host.duel.fighters[seat]
	var t=host.duel.fighters[1-seat]
	expect(f.id=="echo" and f.move=="upper" and f.frame==10 and f.face==face,"upper")
	var hit=t.hp<100
	expect(hit==(walk>=27),"boundary")
	var l=collect(host.bodies[seat],0,face)
	var r=collect(host.bodies[1-seat],1,face)
	var palm=host.bodies[seat].socket("palm_socket.R")
	var fx=null
	for b in host.fx.bursts:
		if b.kind=="hit" and b.i==1-seat:fx=b.p
	expect(hit==(fx!=null),"impact")
	for g in 2:
		var gap=INF
		var row=-1
		for j in l.band[g]:
			if not r.band[g].has(j):continue
			var v=-r.band[g][j]-l.band[g][j]
			if v<gap:
				gap=v
				row=j
		expect(is_finite(gap),"missing common band")
		var dx=absf(host.camera.unproject_position(fx).x-host.camera.unproject_position(palm).x) if hit else -1
		report.store_csv_line(PackedStringArray([seat+1,face,walk,walk+11,f.frame,hit,absf(f.x-t.x),l.count,r.count,
			"hand_trunk" if g else "all", -r.x[g]-l.x[g],-r.u[g]-l.u[g],gap,4*row,dx,l.projected_joint[g],r.projected_joint[g]]),"\t")

func _initialize():call_deferred("go")
func go():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	report=FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
	report.store_line("seat\tface\tsteps\ttick\tframe\thit\tdistance\techo_vertices\toath_vertices\tscope\tworld_x_gap_m\tscreen_x_gap_px\tmin_same_band_gap_px\tband_y\tpalm_fx_dx_px\techo_bound\toath_bound")
	host=load("res://main.tscn").instantiate()
	root.add_child(host)
	host.set_physics_process(false)
	for node in [host,host.stage,host.fx,host.overlay,host.hud]:node.set_process(false)
	host._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	tap(KEY_M)
	print("VIEW ",root.get_visible_rect().size)
	for seat in 2:
		for n in [26,27,28,35]:
			inspect(seat,n)
			await process_frame
	report.close()
	host.free()
	if not errors:print("UPPER COMPLETE 8")
	quit(int(errors>0))
