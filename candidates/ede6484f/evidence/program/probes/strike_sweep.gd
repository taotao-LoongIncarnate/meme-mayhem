extends SceneTree
# Hit the actual main scene with local keyboard events. Input ranges follow
# strike_5414d48c/sweep.gd and chain.gd. Measure both actors independently.
const DT=1.0/60.0
const KEYS=[[KEY_A,KEY_D,KEY_W,KEY_S,KEY_J,KEY_K,KEY_L,KEY_I],
	[KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN,KEY_1,KEY_2,KEY_3,KEY_5]]
var h
var masks=[0,0]
var errors=0
var label=""
var mirrored={}
var pairs=0
var held=0
var cancels=0
var runs=0
var drift=0.
var symmetry=0.
var peaks=[0.,0.,0.,0.]
var origins=["","","",""]
var counts=[0,0,0,0]
func check(ok,cause):
	if not ok:
		errors+=1
		if errors<20:printerr("FAIL ",label," ",cause)
func key(k,on):
	var e=InputEventKey.new()
	e.keycode=k
	e.physical_keycode=k
	e.pressed=on
	h._input(e)
func tap(k):
	key(k,true)
	key(k,false)
func send(next):
	for on in [false,true]:
		for i in 2:
			for j in 8:
				if ((masks[i]^next[i])&(1<<j)) and bool(next[i]&(1<<j))==on:
					key(KEYS[i][j],on)
	masks=next
func begin(swapped):
	send([0,0])
	if h.mode=="fight":
		tap(KEY_ESCAPE)
		h._physics_process(DT)
		tap(KEY_UP)
		tap(KEY_ENTER)
		h._physics_process(DT)
	check(h.mode=="menu","menu")
	if h.cpu:tap(KEY_RIGHT)
	if h.swap!=swapped:tap(KEY_TAB)
	tap(KEY_ENTER)
	for i in 64:h._physics_process(DT)
	check(h.mode=="fight" and not h.training and not h.showing and not h.cpu and h.swap==swapped and h.fast,"local match")
func lane(kind,seat,n,interval=0):
	label="%s_%d_%d_%d"%[kind,seat,n,interval]
	var wall=kind in ["wall","corner"]
	var light=kind in ["light","corner","link"]
	var forward=2 if seat==0 else 1
	var prep=(150+n if wall else n)
	begin(light!=bool(seat))
	var f=h.duel.fighters[seat]
	var other=h.duel.fighters[1-seat]
	check(f.id==("echo" if light else "oath"),"role")
	var prev=[]
	var last_move=""
	var last_frame=-1
	var used_throw=false
	var key_id="%s_%d_%d"%[kind,n,interval]
	if seat==0:mirrored[key_id]=[]
	var seq=mirrored[key_id]
	var peak=0.
	for j in range(-prep,24 if light else 47):
		var locked=h.duel.freeze>0
		var x=0
		var y=0
		if j<0:
			x=forward if not wall or j < -n else 3-forward
			if wall and j < -n:y=forward
		else:
			if j==0 or j==interval or (interval==6 and j==16):x=16 if light else 32|forward
			if wall and not light:y=128
		send([x,y] if seat==0 else [y,x])
		h._physics_process(DT)
		if j>=-1:
			h._process(DT)
			var now=[]
			for i in [seat,1-seat]:
				var actor=h.duel.fighters[i]
				for joint in ["forearm.L","forearm.R"]:
					now.append(h.bodies[i].socket(joint)-Vector3(actor.x,actor.y,0.))
			# No sample at j=-1 when the light starts without a walk.
			if seat==0:seq.append(now)
			else:
				pairs+=1
				for k in 4:
					symmetry=maxf(symmetry,(now[k]*Vector3(-1,1,1)).distance_to(seq[j+mini(prep,1)][k])*1000.)
			if not prev.is_empty():
				if locked:held+=1
				if last_move=="light" and f.move=="light" and last_frame>f.frame:cancels+=1
				for k in 4:
					var d=prev[k].distance_to(now[k])*1000.
					check(d<=400.,"elbow %d frame %d mm %.5f"%[k,f.frame,d])
					peak=maxf(peak,d)
					if d>peaks[k]:
						peaks[k]=d
						origins[k]=label+" "+str(last_frame)+"->"+str(f.frame)
					if locked:drift=maxf(drift,d)
			prev=now
			last_move=f.move
			last_frame=f.frame
			if f.move=="throw":used_throw=true
		h.fx._process(DT)
	if kind=="light":counts[0 if other.hp<100 else 1]+=1
	if not light:
		counts[2 if used_throw else 3]+=1
		if used_throw:check(other.hp<100,"throw failed")
	print("LANE ",label," peak_mm=",peak," hp=",other.hp," throw=",used_throw)
	runs+=1
func _initialize():call_deferred("go")
func go():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60 or Engine.physics_ticks_per_second!=60 or ProjectSettings.get_setting("display/window/vsync/vsync_mode")!=1:
		quit(2)
		return
	h=load("res://main.tscn").instantiate()
	root.add_child(h)
	h.set_physics_process(false)
	for node in [h,h.stage,h.fx,h.overlay,h.hud]:node.set_process(false)
	for device_id in h.controls.devices.keys():h._joy_changed(device_id,false)
	h._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	tap(KEY_M)
	for seat in 2:
		for n in range(10):lane("wall",seat,n)
		for n in range(36,46):lane("throw",seat,n)
		for n in range(46):lane("light",seat,n)
		for interval in [6,11,12,13,14,15,16,17,18,19,20]:
			for n in range(31,41):lane("link",seat,n,interval)
			await process_frame
		for n in range(5):lane("corner",seat,n,6)
	check(runs==362 and pairs==4984,"coverage")
	check(counts==[30,62,28,12],"move mix")
	check(held==1934 and drift==0.,"hitstop")
	check(cancels==260 and symmetry<.1,"symmetry/cancel")
	print("PEAKS ",peaks," origins=",origins," outcomes=",counts)
	print("STRIKE runs=",runs," pairs=",pairs," mirrored_mm=",symmetry," held=",held," drift_mm=",drift," cancels=",cancels," errors=",errors)
	h.free()
	quit(int(errors>0))
