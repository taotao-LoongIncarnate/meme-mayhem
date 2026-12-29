extends Node3D

# Render-only rig. Never samples collisions or updates the simulation.
const DuelRules = preload("res://combat/duel.gd")
const MOVES = DuelRules.MOVES
var root := Node3D.new()
var imported: Node3D
var player: AnimationPlayer
var clips := {}
var shadow := MeshInstance3D.new()
var accent: Color
var oath: bool
var last_clip := ""
var phase := 0.0

func setup(id: String):
	oath = id == "oath"
	accent = Color("ff8953" if oath else "34f6ed")
	add_child(root)
	var disc := CylinderMesh.new()
	disc.top_radius = 0.56
	disc.bottom_radius = 0.56
	disc.height = 0.002
	var ink := StandardMaterial3D.new()
	ink.albedo_color = Color(0.01,0.015,0.046,0.4)
	ink.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	disc.material = ink
	shadow.mesh = disc
	shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shadow.position.y = 0.013
	add_child(shadow)
	for ext in ["tscn","glb"]:
		var path: String = "res://fighters/"+id+"."+ext
		if not ResourceLoader.exists(path): continue
		imported = load(path).instantiate()
		root.add_child(imported)
		# Imported scenes may nest the player under a rig.
		var players = imported.find_children("*","AnimationPlayer",true,false)
		if players.size(): player = players[0]
		if player:
			for key in player.get_animation_list():
				clips[key.get_file().to_lower().get_slice("|",key.count("|"))] = key
		return
	_build_shell()
	# Optional scene context. Only read positions and the visible action.
	var host := get_parent()
	if host != null and "duel" in host:
		var match_data = host.get("duel")
		if match_data is DuelRules:
			_pair = match_data.fighters

# Four instanced batches for the whole test rig. Each batch keeps its slots and
# palette across frames except for the state lamps on the shoulder.
const SLAB = 0
const HUB = 1
const STRIP = 2
const LENS = 3
const BLACK = Color("111829")
const RUBBER = Color("222b40")
const STEEL = Color("536079")
const SILVER = Color("adc0d4")
var armor: Color
var shade: Color
var trim: Color
var lamp: Color
var batches: Array[MultiMesh] = []
var finish: StandardMaterial3D
var slots := PackedInt32Array([0,0,0,0])
var first := true
var prev_state := ""
var crouch := 0.0
var brace := 0.0
var landing := 0.0
var was_air := false
var gait := 0.0
var tracks := {}
var joints := {}

func _tri(mesh: SurfaceTool, a: Vector3, b: Vector3, c: Vector3):
	var normal := (c-a).cross(b-a).normalized()
	mesh.set_normal(normal)
	mesh.add_vertex(a)
	mesh.add_vertex(b)
	mesh.add_vertex(c)

func _hull(round_part: bool) -> ArrayMesh:
	var mesh := SurfaceTool.new()
	mesh.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ring := PackedVector2Array([Vector2(1,.65),Vector2(.65,1),Vector2(-.65,1),Vector2(-1,.65),Vector2(-1,-.65),Vector2(-.65,-1),Vector2(.65,-1),Vector2(1,-.65)])
	if round_part:
		ring.clear()
		for i in 16: ring.append(Vector2.from_angle(i*TAU/16.0))
	var levels := [Vector2(-.5,.76),Vector2(-.36,1),Vector2(.36,1),Vector2(.5,.76)]
	if round_part: levels = [Vector2(-.5,.84),Vector2(-.39,1),Vector2(.39,1),Vector2(.5,.84)]
	var lower := PackedVector3Array()
	for level in levels:
		var upper := PackedVector3Array()
		for v in ring: upper.append(Vector3(v.x*.5*level.y,level.x,v.y*.5*level.y))
		for i in ring.size():
			var j := (i+1)%ring.size()
			if lower.is_empty():
				_tri(mesh,Vector3.DOWN*.5,upper[j],upper[i])
			else:
				_tri(mesh,lower[i],lower[j],upper[j])
				_tri(mesh,lower[i],upper[j],upper[i])
			if level.y < 1.0 and level.x > 0: _tri(mesh,Vector3.UP*.5,upper[i],upper[j])
		lower = upper
	return mesh.commit()

# The near shoulder is the only readable free surface between the HUD and
# the waist at normal combat zoom. Hardware stays in the same slots at all
# times. Its lamps change colour only on a real change of combat state.
var signal_code := -1
var signal_dirty := true
var engaged := false
var charge_marks := 0
var stored := 0
var latch := 0.0
var release_angle := 0.0
var hub_finish: StandardMaterial3D
var flash_code := -1

func _read_cue(f, st: String, frame: float, wind: float, swing: float):
	var live := st != "ko" and st != "win"
	if oath:
		var pledged: bool = live and f.timer > 0
		engaged = live and (f.vow >= 0 or pledged)
		var fraction: float = (300.0-f.timer)/300.0 if pledged else float(f.vow)/180.0
		charge_marks = clampi(floori(fraction*3),0,3) if engaged else 0
		# Show the winding stroke on a new vow, but do not close it early.
		latch = 0.0 if engaged else 1.0
		if st == "vow" and not engaged:
			latch -= .48*smoothstep(0,wind,frame)
		elif not engaged and (st in ["break","rush","evade","parry"] and f.power >= 3 or st == "super"):
			latch = smoothstep(-.5,minf(4,wind),frame)
	else:
		stored = int(f.stock) if live else 0
		# Do not present an already consumed strike as still available.
		release_angle = 0.0
		if st == "bank": release_angle = -1.14*(1-smoothstep(0,wind,frame))
		if st in ["release","ninth"]:
			release_angle = -1.18*smoothstep(0,wind*.63,frame)+1.18*smoothstep(wind*.63,wind,frame)
		if st == "super": release_angle = float(f.combo%8)*TAU/8.0*swing
	var code := (int(engaged)*4+charge_marks) if oath else stored
	signal_dirty = code != signal_code
	signal_code = code

func _led(p: Vector3, size: Vector3, angle: float, on: bool):
	var color := lamp if on else Color("53342a" if oath else "235165")
	var index := slots[STRIP]
	_piece(p,size,color,angle,STRIP)
	if not first and signal_dirty: batches[STRIP].set_instance_color(index,color)

func _badge(at: Vector3):
	# Use the camera-facing side regardless of the fighter's X reflection.
	_pin(at,.15 if oath else .145,.043,shade)
	at.z += .028
	_pin(at,.134,.027,BLACK)
	at.z += .023
	if oath:
		# The pivot stays attached to the left hinge as the shackle opens.
		var hinge := at+Vector3(-.045,.008,0)
		var angle := .96*latch
		var bend := Basis(Vector3.BACK,angle)
		_piece(hinge+bend*Vector3(.045,.064,0),Vector3(.118,.029,.031),trim,angle)
		for x in [0.0,.09]:
			_piece(hinge+bend*Vector3(x,.031,0),Vector3(.029,.076,.031),trim,angle)
		_piece(at+Vector3(0,-.016,.018),Vector3(.163,.089,.039),trim,0)
		_led(at+Vector3(0,-.013,.042),Vector3(.036,.052,.014),0,engaged)
		for i in 3:
			var x := float(i-1)
			_led(at+Vector3(x*.049,-.098+.012*absf(x),0),Vector3(.038,.021,.02),x*.31,charge_marks>i)
	else:
		# Eight windows with a ninth opening at three o'clock. The arm on
		# the hub points level for a jab and upwards for an uppercut.
		var needle := release_angle + (1.18 if stored == 2 else 0.0)
		var arm := Basis(Vector3.BACK,needle)
		for i in 8:
			var a := (i+1)*TAU/9.0+release_angle
			_led(at+Vector3(cos(a),sin(a),0)*.105,Vector3(.046,.027,.018),a+PI*.5,stored==9)
		_pin(at,.063,.035,shade)
		_led(at+arm*Vector3(.048,0,.028),Vector3(.145,.032,.018),needle,stored!=0)
		_pin(at+Vector3(0,0,.047),.027,.016,lamp,true)

func _build_shell():
	armor = Color("e94123" if oath else "e6f2ff")
	shade = Color("942026" if oath else "137a92")
	trim = Color("ffa32d" if oath else "19c6c6")
	lamp = Color("ffea92" if oath else "68fff6")
	finish = StandardMaterial3D.new()
	finish.vertex_color_use_as_albedo = true
	finish.roughness = .68 if oath else .56
	finish.metallic = .12 if oath else .09
	finish.emission_enabled = true
	finish.emission_energy_multiplier = 0
	hub_finish = finish.duplicate()
	hub_finish.roughness = .38
	hub_finish.metallic = .46
	var neon := StandardMaterial3D.new()
	neon.vertex_color_use_as_albedo = true
	neon.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var forms := [_hull(false),_hull(true)]
	for i in 4:
		var obj := MultiMeshInstance3D.new()
		var batch := MultiMesh.new()
		batch.transform_format = MultiMesh.TRANSFORM_3D
		batch.use_colors = true
		batch.mesh = forms[i%2]
		batch.instance_count = [115,80,32,18][i]
		batch.visible_instance_count = 0
		obj.multimesh = batch
		obj.material_override = [finish,hub_finish,neon,neon][i]
		if i >= 2: obj.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		batches.append(batch)
		root.add_child(obj)

func _piece(p: Vector3, size: Vector3, tint: Color, angle := 0.0, kind := SLAB):
	_put(p,Basis(Vector3.BACK,angle),size,tint,kind)

func _put(p: Vector3, basis: Basis, size: Vector3, tint: Color, kind: int):
	var index := slots[kind]
	batches[kind].set_instance_transform(index,Transform3D(basis.scaled_local(size),p))
	if first: batches[kind].set_instance_color(index,tint)
	slots[kind] += 1

func _pin(p: Vector3, radius: float, depth: float, tint: Color, glow := false):
	_put(p,Basis(Vector3.RIGHT,PI*.5),Vector3(radius*2,depth,radius*2),tint,LENS if glow else HUB)

func _rod(a: Vector3, b: Vector3, w: float, d: float, tint: Color, kind := SLAB, pad := .01):
	var line := b-a
	var y := line.normalized()
	var x := Vector3(y.y,-y.x,0).normalized()
	if x.is_zero_approx(): x = Vector3.RIGHT
	_put((a+b)*.5,Basis(x,y,x.cross(y)),Vector3(w,maxf(.01,line.length()+pad),d),tint,kind)

func _torso(hip: Vector3, chest: Vector3, head: Vector3, lean: float, tilt: float):
	var axis := Basis(Vector3.BACK,lean)
	var bulk := 1.0 if oath else .89
	_rod(hip,chest,.296*bulk,.35,BLACK,HUB,.1)
	for i in 3:
		var at := hip.lerp(chest,.24+i*.14)
		_piece(at,Vector3((.36-i*.012)*bulk,.093,.392),RUBBER if i!=1 else STEEL,lean)
	_piece(hip,Vector3(.394*bulk,.228,.451),RUBBER,lean*.4)
	_piece(hip+Vector3.UP*.06,Vector3(.395*bulk,.074,.473),shade,lean*.4)
	_piece(hip+Vector3(.155,.061,0),Vector3(.093,.091,.29),trim,lean*.4)
	_pin(hip+Vector3(.04,.052,.237),.055,.032,STEEL)
	_pin(hip+Vector3(.04,.052,.26),.026,.017,lamp,true)
	_rod(chest,head,.195,.213,BLACK,HUB,.02)
	_piece(chest+axis*Vector3(0,.191,0),Vector3(.279,.05,.277),shade,lean,HUB)
	_piece(chest,Vector3(.436*bulk,.411,.544*bulk),shade,lean)
	_piece(chest+axis*Vector3(.015,.045,0),Vector3(.47*bulk,.315,.567*bulk),armor,lean-.08)
	_piece(chest+axis*Vector3(.22*bulk,.045,0),Vector3(.105,.217,.377),BLACK,lean-.16)
	_piece(chest+axis*Vector3(.264*bulk,.061,0),Vector3(.053,.088,.326),trim,lean-.16)
	_piece(chest+axis*Vector3(.29*bulk,.062,0),Vector3(.014,.03,.23),lamp,lean-.16,STRIP)
	_piece(chest+axis*Vector3(-.21*bulk,.056,0),Vector3(.121,.379,.36),RUBBER,lean+.11)
	_piece(chest+axis*Vector3(-.264*bulk,.04,0),Vector3(.039,.178,.28),STEEL,lean+.11)
	var face := Basis(Vector3.BACK,tilt)
	var crown := Vector3(.38,.364,.399) if oath else Vector3(.412,.329,.375)
	_piece(head,crown,armor,tilt)
	_piece(head+face*Vector3(.061,-.113,0),Vector3(.274,.129,.317),RUBBER,tilt-.14)
	_piece(head+face*Vector3(.136,.009,0),Vector3(.208,.206,.39),BLACK,tilt-.12)
	_piece(head+face*Vector3(.164,.022,0),Vector3(.186,.043 if oath else .055,.403),lamp,tilt-.205 if oath else tilt-.085,STRIP)
	_piece(head+face*Vector3(.087,.111,0),Vector3(.312,.086,.407),armor,tilt-.12)
	_piece(head+face*Vector3(.17,-.119,0),Vector3(.112,.073,.321),shade,tilt+.15)
	if oath:
		_piece(head+face*Vector3(-.048,.17,0),Vector3(.246,.092,.124),trim,tilt)
		_piece(head+face*Vector3(-.185,.015,0),Vector3(.107,.224,.33),shade,tilt+.12)
	else:
		_piece(head+face*Vector3(-.155,.132,0),Vector3(.335,.086,.133),shade,tilt-.38)
		_piece(head+face*Vector3(-.196,.169,0),Vector3(.328,.037,.072),trim,tilt-.38)
		_piece(head+face*Vector3(-.177,-.013,0),Vector3(.213,.083,.272),shade,tilt-.23)
	for s in [-1.0,1.0]:
		var ear := head+face*Vector3(-.075,.003,s*.196)
		_pin(ear,.099 if oath else .115,.062,BLACK)
		if s < 0: continue
		_pin(ear+Vector3.BACK*s*.035,.078 if oath else .091,.032,trim)
		_pin(ear+Vector3.BACK*s*.055,.055,.02,shade)
		_pin(ear+Vector3.BACK*s*.069,.022,.012,lamp,true)

func _leg(hip: Vector3, knee: Vector3, ankle: Vector3, turn: float, near: float):
	var w := 1.0 if oath else .91
	var out := Vector3.BACK*near
	_rod(hip,knee,.189,.187,BLACK,HUB,.045)
	_rod(hip.lerp(knee,.14),hip.lerp(knee,.76),.248*w,.219,RUBBER)
	if near > 0:
		_rod(hip.lerp(knee,.23)+out*.09,hip.lerp(knee,.63)+out*.09,.17*w,.074,shade)
		_rod(hip.lerp(knee,.27)+out*.124,hip.lerp(knee,.46)+out*.124,.114,.024,armor)
	_rod(knee,ankle,.151,.157,BLACK,HUB,.068)
	_rod(knee.lerp(ankle,.2),knee.lerp(ankle,.84),.224*w,.209*w,armor)
	_rod(knee.lerp(ankle,.22),knee.lerp(ankle,.39),.237*w,.221*w,shade)
	_rod(knee.lerp(ankle,.39)+out*.098*w,knee.lerp(ankle,.69)+out*.098*w,.066,.026,BLACK)
	_rod(knee.lerp(ankle,.438)+out*.115*w,knee.lerp(ankle,.64)+out*.115*w,.024,.014,lamp,STRIP)
	_pin(knee,.12,.211,BLACK)
	if near < 0:
		_pin(knee+Vector3.BACK*.109,.075,.023,STEEL)
		_pin(knee+Vector3.BACK*.124,.048,.016,RUBBER)
	if not oath:
		_rod(knee.lerp(ankle,.18)+Vector3.LEFT*.09,knee.lerp(ankle,.53)+Vector3.LEFT*.107,.065,.126,trim)
	if near > 0:
		_pin(knee+out*.10,.091,.044,STEEL)
		_pin(knee+out*.13,.055,.028,shade)
		_pin(knee+out*.149,.021,.013,trim)
	_piece(knee+Vector3(.078,.015,0),Vector3(.111,.169,.181),armor,-.25)
	_pin(ankle,.091,.202,BLACK)
	var foot := Basis(Vector3.BACK,turn)
	_piece(ankle+foot*Vector3(.066,-.031,0),Vector3(.367*w,.133,.238*w),RUBBER,turn)
	_piece(ankle+foot*Vector3(.064,-.098,0),Vector3(.398*w,.058,.246*w),BLACK,turn)
	_piece(ankle+foot*Vector3(.071,-.067,0),Vector3(.395*w,.034,.251*w),trim,turn)
	_piece(ankle+foot*Vector3(.148,-.008,0),Vector3(.191,.108,.243*w),armor,turn-.09)
	_piece(ankle+foot*Vector3(-.062,.019,0),Vector3(.135,.145,.216*w),shade,turn+.13)

func _arm(shoulder: Vector3, elbow: Vector3, fist: Vector3, near: float, angle: float, palm: bool, stroke: float):
	var w := 1.0 if oath else .86
	var out := Vector3.BACK*near
	_rod(shoulder,elbow,.164,.181,BLACK,HUB,.06)
	_rod(shoulder.lerp(elbow,.28),shoulder.lerp(elbow,.81),.209*w,.19,RUBBER)
	_rod(shoulder.lerp(elbow,.46),shoulder.lerp(elbow,.6),.216*w,.197,trim)
	_pin(shoulder,.149*w,.209,BLACK)
	_piece(shoulder+Vector3(-.026,.033,0),Vector3(.339*w,.21*w,.263*w),armor,.085 if oath else -.22)
	if oath:
		_piece(shoulder+Vector3(-.067,.118,0),Vector3(.313,.055,.252),shade,.09)
		_piece(shoulder+Vector3(-.154,.051,0),Vector3(.119,.164,.271),armor,-.23)
	else:
		_piece(shoulder+Vector3(-.12,.073,0),Vector3(.276,.062,.16),trim,-.37)
	if near > 0: _badge(shoulder+Vector3(-.042,-.009,.148))
	_pin(elbow,.102,.189,BLACK)
	if near < 0: _pin(elbow+Vector3.BACK*.094,.059,.019,STEEL)
	if near > 0:
		_pin(elbow+out*.095,.073,.035,STEEL)
		_pin(elbow+out*.117,.045,.023,RUBBER)
		_pin(elbow+out*.14,.021,.012,trim)
	_rod(elbow,fist,.154,.154,RUBBER,HUB,.05)
	var start := elbow.lerp(fist,.15)
	var end := elbow.lerp(fist,.812)
	_rod(start,end,.236*w,.236*w,armor)
	_rod(elbow.lerp(fist,.585),end,.246*w,.242*w,shade)
	_rod(elbow.lerp(fist,.64),elbow.lerp(fist,.71),.251*w,.251*w,lamp,STRIP)
	# Oath's long push deploys the existing two wrist rails and knuckle
	# plate. Mesh count, colors and both anatomical arm links stay fixed.
	var open := smoothstep(0,.135,stroke)
	if near > 0:
		var sleeve := fist+out*.065
		var mount := (start+out*.108*w).lerp(sleeve,open)
		var joint := (elbow.lerp(fist,.49)+out*.108*w).lerp(sleeve+Vector3.RIGHT*(.56*stroke+.02),open)
		var rod := (elbow.lerp(fist,.214)+out*.129*w).lerp(sleeve+Vector3.RIGHT*(.52*stroke),open)
		var tip := (elbow.lerp(fist,.422)+out*.129*w).lerp(sleeve+Vector3.RIGHT*stroke,open)
		_rod(mount,joint,lerpf(.101*w,.169,open),lerpf(.039,.157,open),shade)
		_rod(rod,tip,lerpf(.042,.096,open),lerpf(.018,.108,open),trim)
	var glove := Basis(Vector3.BACK,angle)
	_piece(fist,Vector3(.257*w,.248*w,.232*w),BLACK,angle)
	_piece(fist+glove*Vector3(-.018,.042,0),Vector3(.235*w,.197*w,.248*w),trim,angle)
	_piece(fist+glove*Vector3(-.006,-.061,.044*near),Vector3(.168*w,.128,.191*w),shade,angle-.18)
	for i in 3:
		_piece(fist+glove*Vector3(.111*w+(i-1)*.007,(i-1)*.068,0),Vector3(.098 if not palm else .072,.069,.205*w),RUBBER if oath else armor,angle)
	var plate := fist+out*.124*w+glove*Vector3(-.009,.047,0)
	plate = plate.lerp(fist+out*.065+Vector3.RIGHT*stroke,open)
	_piece(plate,Vector3(.099,.054,.021).lerp(Vector3(.11,.303,.218),open),armor if oath else BLACK,angle*(1-open))

# Bend in the camera plane. Capping reach prevents elbow inversion at extension.
func _bend(a: Vector3,b: Vector3,length: float, pole: float) -> Vector3:
	var line := b-a
	var normal := Vector3(-line.y,line.x,0).normalized()
	var height := sqrt(maxf(.0014,length*length-.25*line.length_squared()))
	return (a+b)*.5 + normal*height*pole

func _arc(t: float, start: float, peak: float, stop: float, end: float) -> float:
	return smoothstep(start,peak,t)*(1.0-smoothstep(stop,end,t))

func _walk_offset(front: bool, f) -> Vector2:
	var u := fposmod(float(f.walk_phase)/PI+(0.0 if front else .5),1.0)
	var extent := .268 if (f.held & (2 if f.face > 0 else 1)) else .193
	if u < .5: return Vector2(lerpf(extent,-extent,u*2),0)
	var t := (u-.5)*2.0
	return Vector2(lerpf(-extent,extent,smoothstep(0,1,t)),sin(t*PI)*.143)

func _place(key: String, at: Vector3, dt: float, follow: float) -> Vector3:
	if tracks.has(key) and dt > 0.0 and follow < 1.0:
		at = tracks[key].lerp(at,1-pow(1-follow,dt*60))
	tracks[key] = at
	return at

var previous_frame := -1
var step_start := 0.0
var previous_x := 0.0
var walk_offsets := [Vector2.ZERO,Vector2.ZERO]
var last_flash := -1
var last_combo := -1
var end_hold := false
var _pair: Array = []
var _finish := ""
var _held_contact := false
var _contact_gap := INF
var _was_touch := false
var _foe_blocks := false
var _foe_grabs := false

# A short-range actor folds the elbow instead of sending its glove through
# the other torso. Do not use the opponent's rendered pose (draw order).
func _visual_gap(f) -> float:
	_foe_blocks = false
	_foe_grabs = false
	if _pair.size() != 2 or _pair[f.index] != f: return INF
	var other = _pair[1-f.index]
	var distance: float = (other.x-f.x)*f.face
	if distance <= .0: return INF
	_foe_blocks = other.state in ["lowguard","block","guard","parry"]
	_foe_grabs = other.state == "throw"
	# Gradually release the reach limit when the opponent jumps overhead.
	return distance+1.1*smoothstep(.56,1.04,absf(other.y-f.y))

func _fold_hand(hand: Vector3, shoulder: Vector3, reach: float, limit: float) -> Vector3:
	# Apply before the elbow solve; the arm lengths and the joint core remain intact.
	var stop := maxf(shoulder.x+.102,limit)
	var over := maxf(0,hand.x-stop)
	hand.x -= over
	hand.y -= minf(.056,.13*over)*(1-reach)
	return hand

func show_pose(f, dt: float):
	phase += dt
	position.x = f.x
	shadow.scale = Vector3(1.18,1,0.64) / (1.0 + 0.28*f.y)
	root.position = Vector3(0,f.y,0)
	root.scale = Vector3(f.face,1,1)
	var st: String = f.state
	var wind := 1.0
	var total: int = f.duration()
	if f.move != "": wind = float(MOVES[f.move][0])
	var frame := float(f.frame)
	var strike := smoothstep(wind-3,wind,frame)*(1.0-smoothstep(wind+3,total-1,frame)) if f.move != "" else 0.0
	var down := smoothstep(0.0,29.0,frame) if st == "ko" else 0.0
	var duck := 1.0 if st in ["crouch","lowguard","sweep"] else 0.0
	var hurt := minf(1,f.stun/9.0) if st == "hit" else 0.0
	if imported:
		root.rotation.z = f.face * (down*1.48 + hurt*0.17)
		root.position.y += 0.23*down
		_model(f,st,strike,duck,down)
		return

	# A paused hit can arrive with a new state or combo. Apply it once and then
	# preserve the exact transforms, even when several display frames elapse.
	if dt == 0 and prev_state == st and previous_frame == f.frame and last_flash == f.flash and last_combo == f.combo: return
	last_flash = f.flash
	last_combo = f.combo
	# Duel clears "move" on the tick awarding a KO. Reconstruct just that
	# visible contact pose, only for a previously observed, newly landed blow.
	if st != "win":
		_finish = ""
		_held_contact = false
	elif _finish == "" and prev_state != "win":
		end_hold = prev_state in MOVES
		if end_hold and not _was_touch and f.touched and f.connected and prev_state in ["light","heavy","upper","throw","sweep","break","counter","evade","rush","seal","rise","air"]:
			var onset := int(MOVES[prev_state][0])
			if previous_frame >= onset-3 and previous_frame < onset+int(MOVES[prev_state][1]):
				_finish = prev_state
	_was_touch = f.touched
	var finishing := st == "win" and end_hold and frame <= 4.0
	if finishing:
		if _finish == "" or _held_contact: return
		_held_contact = true
		st = _finish
		wind = float(MOVES[st][0])
		frame = wind
		total = int(MOVES[st][0]+MOVES[st][1]+MOVES[st][2])
	var entering: bool = not finishing and (st != prev_state or f.frame < previous_frame)
	if entering or first: step_start = float(f.x) if first else previous_x
	previous_x = f.x
	previous_frame = f.frame
	prev_state = st
	var moving: bool = f.move != "" or finishing
	var active := float(MOVES[st if finishing else f.move][1]) if moving else 0.0
	var gap := _visual_gap(f)
	if entering: _contact_gap = INF
	if moving and f.touched and _contact_gap == INF: _contact_gap = gap
	var close_range := st in ["light","heavy","break","rush","upper","counter","evade","seal","throw","rise"]
	var proximity := 1.0-smoothstep(1.36,1.83,minf(gap,_contact_gap))
	var ticks := dt*60.0
	var swing := 0.0
	var loadup := 0.0
	var recoil := 0.0
	if moving:
		var fire := maxf(0.0,wind-minf(6,wind*.58))
		if st == "counter": fire = 0.0
		# The light lead starts earlier. The heavy rear hand waits for
		# the hip, then commits over the last part of the wind-up.
		if st == "light": fire = 1.35
		if st == "heavy": fire = wind-5.65
		loadup = _arc(frame,-.35,fire,fire,wind) if fire > 0 else 0.0
		swing = _arc(frame,fire,wind,wind+active-1,wind+active+minf(10.0,(total-wind-active)*.65))
		recoil = _arc(frame,wind+active-1,wind+active+3,wind+active+3,total-1)
	_read_cue(f,st,frame,wind,swing)
	# Contact branches only begin once a contact is confirmed, or once
	# the entire active window has elapsed. A whiff never lifts a target.
	var recovery := frame-wind-active+1.0
	var empty := 0.0
	var rebound := 0.0
	var toss := 0.0
	if moving and close_range:
		if not f.touched and recovery >= 1:
			empty = _arc(recovery,0,4,5,minf(total-wind-active,14))
		elif f.touched and not f.connected:
			rebound = _arc(frame,wind,wind+3,wind+4,wind+10)
		elif st == "throw" and f.connected:
			toss = _arc(frame,wind,wind+4,wind+6,wind+16)
	var guard := st in ["guard","lowguard","block","parry"]
	var low := st in ["sweep","slide","recall"]
	var heavy := st in ["heavy","counter","break","rush","super","release","ninth"]
	var lift := st in ["upper","rise"]
	var charge := st in ["vow","pledge","bank"]
	var airborne: bool = f.y > 0
	if was_air and not airborne: landing = 1.0
	was_air = airborne
	landing = maxf(0,landing-ticks*.115)
	var air := smoothstep(0,.43,float(f.y))
	var jump_up := clampf(float(f.vy)*8.0,-1,1)*air
	var walk := st == "walk"
	gait = move_toward(gait,1.0 if walk else 0.0,.24*ticks)
	var low_target := 1.0 if st in ["crouch","lowguard"] else 0.0
	if low: low_target = _arc(frame,-1,wind*.66,wind+active,total-1)
	if st == "block" and f.held & 8: low_target = 1.0
	var instant := first or st in ["block","parry"]
	crouch = low_target if instant else move_toward(crouch,low_target,.28*ticks)
	brace = float(guard) if instant else move_toward(brace,float(guard),.35*ticks)
	var impact := (1.0-smoothstep(1,10,frame)) if st == "block" else 0.0
	var flinch := hurt*(.27+.73*_arc(frame,0,3,3,12))
	if st == "ko": flinch = .69*(1.0-smoothstep(2,10,frame))
	var fall := smoothstep(2,27,frame) if st == "ko" else 0.0
	var collapse := _arc(frame,-1,9,12,25) if st == "ko" else 0.0
	var bounce_ko := _arc(frame,27,30,30,36) if st == "ko" else 0.0
	var win := smoothstep(2,23,frame) if st == "win" else 0.0
	var power := 1.0 if moving and (f.enhanced or st in ["super","ninth"]) else 0.0
	var flash := clampf(float(f.flash)/4.0,0,1)
	if st in ["win","ko"]: flash *= 1-smoothstep(0,6,frame)
	var pulse_code := roundi(flash*100)+int(power)*200
	if pulse_code != flash_code:
		flash_code = pulse_code
		finish.emission = Color.WHITE if flash > 0 else accent
		finish.emission_energy_multiplier = .235*flash if flash else .095*power
		hub_finish.emission = finish.emission
		hub_finish.emission_energy_multiplier = finish.emission_energy_multiplier*.67
	var breath := sin(phase*(4.8 if oath else 5.6))*(0.0 if moving or st in ["ko","hit","win"] else 1.0)
	var thrust := swing*(.21 if heavy else .12)-loadup*(.13 if heavy else .072)-.045*recoil
	if st == "light": thrust = .105*swing-.033*loadup-.016*recoil
	if st == "heavy": thrust = .227*swing-.151*loadup-.059*recoil
	if st == "evade": thrust = -.24*loadup+.25*swing
	if st == "throw": thrust = .147*swing-.11*loadup+.093*toss-.117*recoil*float(f.connected)
	if st == "parry" or charge: thrust = -.075*swing
	if low: thrust = .075*loadup + (.18 if st != "sweep" else -.14)*swing
	if st == "recall": thrust = .15*loadup-.147*swing
	if st == "ninth": thrust = .289*swing-.186*loadup-.074*recoil
	thrust += (.066 if heavy or st == "throw" else .022)*empty-.071*rebound
	var rest := 0.0 if moving or st in ["hit","ko","win","block","jump"] else 1.0
	var lean := -.095-thrust*.88+flinch*.52+impact*.19+.18*win-.13*crouch
	lean += (.029 if oath else -.044)*rest
	var upswing := smoothstep(wind,wind+maxf(1,active-1),frame)*swing
	if st == "release" and f.power == 2: lean += .183*upswing
	if lift:
		lean = -.16-.27*loadup-.17*swing+.44*upswing
		thrust += .14*swing
	if st == "air": lean -= .25*swing
	if st == "sweep": lean += .56*swing
	if st == "ko": lean = -.11-.46*collapse + 1.65*fall-.19*bounce_ko+.65*flinch
	var drop := .35*crouch+.093*landing+.055*brace+.052*flinch
	drop += (.029 if oath else -.008)*rest
	if st == "light": drop -= .038*loadup
	if st == "heavy": drop += .031*loadup
	drop += loadup*(.156 if lift or heavy else .066)+.045*recoil+.064*impact
	if st == "throw": drop += .077*loadup+.057*swing-.077*toss
	drop += (.073 if heavy or st == "throw" else .021)*empty
	var drive := _arc(frame,maxf(0,wind-6),wind-1,wind+active-1,total-2) if moving and not charge and not guard else 0.0
	var hip := Vector3(thrust*.59-.077*flinch-.067*impact,.872+.012*breath-drop+.02*gait*absf(sin(f.walk_phase*2))+.035*drive,0)
	if lift: hip.y += .039*swing
	if st == "ko": hip = Vector3(-.17*fall,.872-.27*collapse-.591*fall+.072*bounce_ko,0)
	var upright := Vector3(-sin(lean),cos(lean),0)
	var chest := hip+upright*(.469-.042*crouch+.008*breath)
	# Leave a dark collar below the jaw even at a full cross. Keep the
	# original floor contact and head placement during the KO roll.
	var head := chest+upright*(.369-.02*brace+(.064 if oath else .061)*(1-fall))
	head.y += .019*brace
	head.x += .035*(1.0-fall)-.046*flinch
	# Leave both visors readable just before point-blank contact.
	if st not in ["win","ko","jump","air"]: head.x -= .052*(1.0-smoothstep(.86,1.06,gap))
	var tilt := -.097 + lean*.49 + .38*flinch + .085*win
	if st == "ko":
		tilt = lean
		# The longer helmet fin needs room when the back of the head lands.
		if not oath: head.y += .045*fall
	var follow := 1.0 if moving or st in ["hit","ko","block"] else .44
	if st == "win" and _finish != "" and frame < 10: follow = .28
	hip = _place("hip",hip,dt,follow)
	chest = _place("chest",chest,dt,follow)
	head = _place("head",head,dt,follow)
	slots.fill(0)
	_torso(hip,chest,head,lean,tilt)
	joints["head"] = head
	joints["hip"] = hip
	joints["chest"] = chest
	var lead := st not in ["heavy","counter","upper","rise","seal","evade","super","rush","break"]
	if st == "light" and f.lights == 2: lead = false
	if st == "super" and not oath: lead = int(f.combo)%2 == 1
	var double := st in ["release","ninth","throw","pledge","bank"]
	for index in 2:
		var front := index == 0
		var side := 1.0 if front else -1.0
		var key := "lead" if front else "rear"
		var side_z := -side
		var active_hand := (front == lead or double) and not guard and st != "sweep"
		var punch := swing if active_hand else 0.0
		var cock := loadup if active_hand else 0.0
		var foot_x := side*(.342 if oath else .375)
		var foot_y := .128
		var turn := 0.0
		if walk: walk_offsets[index] = _walk_offset(front,f)
		var offset: Vector2 = walk_offsets[index]*gait
		foot_x += offset.x
		foot_y += offset.y
		# Plant the back toe during the wind-up. Transfer support to the
		# leading sole before the rear foot recovers to its new stance.
		var travel := float(f.x-step_start)*float(f.face)
		var traveling := st in ["rush","super","break","counter","evade"]
		if moving and not airborne and not guard and not charge and st not in ["slide","recall","release","ninth","throw"]:
			var land := clampf(frame/wind,0,1)
			if st in ["break","evade"] and absf(travel)>.0001:
				# Two grounded steps. Plant the advancing boot halfway
				# through travel, then let the trailing boot catch up.
				var half := wind*.5
				var foot_leads := front == (st=="break")
				var lift_phase := clampf(((frame+1) if foot_leads else (frame+1-half))/half,0,1)
				var nominal := float(MOVES[st][8])
				if foot_leads:
					var remaining := nominal*(1.0-clampf((frame+1)/wind,0,1))
					# At minimum separation the remaining advance is shared.
					if st=="break": remaining -= .5*maxf(0,remaining-maxf(0,gap-.86))
					var axis := float(f.x*f.face)
					remaining = clampf(remaining,-DuelRules.WALL-axis,DuelRules.WALL-axis)
					foot_x += clampf(remaining,-.305,.325)*smoothstep(0,1,lift_phase)
				else:
					foot_x -= clampf(travel,-.305,.325)*(1-smoothstep(0,1,lift_phase))
				foot_y += (.118 if foot_leads else .098)*sin(PI*lift_phase)
				turn = (-.16 if front else -.28)*sin(PI*lift_phase)
			elif traveling:
				var run := _arc(frame,-1,wind*.44,wind*.72,wind+active+3)
				if front:
					foot_y += .19*sin(land*PI)
					foot_x += (.124 if st != "evade" else -.14)*run
					turn -= .13*sin(land*PI)
				else:
					foot_y += .217*run
					foot_x -= .105*run
					turn -= .72*run
			elif front:
				if st != "sweep": foot_y += sin(PI*land)*.069
			else:
				var recover := smoothstep(wind+active-1,total-2,frame)
				var toe := .064+.199*(1.0 if oath else .91)
				turn = -.41*drive
				foot_x += (-clampf(travel,0,.28)+toe*(1-cos(turn))-.127*sin(turn))*(1-recover)
				foot_y += .051*sin(PI*recover)
		foot_x += (.26 if front else -.12)*air
		foot_y += (.37 if front else .19)*air + (.096 if front else .057)*jump_up
		turn += (-.22 if front else -.81)*air
		if st == "sweep" and front:
			foot_x += .529*swing
			foot_y += .125*swing+.12*loadup
			turn += .25*swing
		if st == "ko":
			foot_x = lerpf(foot_x,.653 if front else .414,fall)
			foot_y += (.24 if front else .085)*sin(fall*PI)+.077*fall
			turn = 1.22*fall
		# Preserve ground clearance at both edges of the rotated outsole.
		var pad := .199*(1.0 if oath else .91)
		var clearance := .127*cos(turn)+pad*absf(sin(turn))-.064*sin(turn)
		foot_y = maxf(foot_y,clearance+.001)
		var socket := hip+Vector3(side*.077,-.006,side_z*.135)
		var ankle := Vector3(foot_x,foot_y,side_z*.161)
		var knee := _bend(socket,ankle,.45,1.0)
		if st == "ko": knee = knee.lerp(Vector3(.273,.204 if front else .404,side_z*.145),fall)
		knee.y = maxf(knee.y,.131)
		_leg(socket,knee,ankle,turn,side_z)
		joints[key+"_sole_y"] = foot_y-clearance
		joints[key+"_ankle"] = ankle
		joints[key+"_knee"] = knee
		var close := punch if not charge else 0.0
		var shoulder := chest+Vector3(side*.137+.153*close-.08*cock,.025-.029*cock,side_z*.237)
		if st == "heavy" and active_hand: shoulder.x += .079*drive*(1-close)
		if not front: shoulder.x -= .027*rest
		shoulder.x += (.146 if not front else -.07)*close
		shoulder.y += .034*close
		if not active_hand: shoulder.x -= .13*swing
		var fist := chest+Vector3(.573 if front else .238,.147 if front else .114,side_z*.271)
		fist.y += breath*.019*side+gait*.054*sin(f.walk_phase*2)*side
		if oath:
			fist += Vector3(-.035 if front else .014,-.022 if front else .023,0)*rest
			if engaged and not front: fist += Vector3(-.049,-.068,0)*rest
		else:
			fist += Vector3(.046,.044 if front else -.039,0)
			fist += Vector3(.047 if front else -.024,-.049 if front else .038,0)*rest
			if stored and not front: fist += Vector3(-.067,-.066,0)*rest
		fist.x -= cock*(.255 if heavy else .143)
		fist.y -= cock*(.231 if lift or heavy else .065)
		if not active_hand:
			fist += Vector3(-.185,.017,0)*swing
			if st == "vow": fist += Vector3(.065,-.028,0)*swing
			if st == "rush": fist += Vector3(-.19,-.31,0)*swing
		if st == "light" and active_hand: fist.x += .079*cock
		if st == "heavy" and active_hand: fist += Vector3(-.024,-.013,0)*cock
		fist = fist.lerp(head+Vector3(.378 if front else .301,-.017 if front else -.198,side_z*.193),brace)
		if st == "parry": fist += Vector3(.15,-.05*side,0)*swing
		fist += Vector3(-.296,-.493 if front else -.65,side_z*.074)*flinch
		fist += Vector3(-.056,-.073,0)*impact
		if st == "sweep": fist += Vector3(-.23,-.065 if front else -.34,0)*swing
		var target := shoulder+Vector3(.785,-.126,-side_z*.076)
		var palm := st in ["throw","break","release","ninth","slide","recall","parry"]
		match st:
			"light": target = shoulder+Vector3(.797,-.121 if oath else -.048,-side_z*.082)
			"heavy": target = shoulder+Vector3(.8,-.085,-side_z*.117)
			"evade","counter": target += Vector3(-.048,-.133,0)
			"rush": target = shoulder+Vector3(.627,-.175,-side_z*.101)
			"throw": target = chest+Vector3(.637,-.192+side*.151,side_z*.166)
			"upper": target = shoulder+Vector3(.771-.29*upswing,.092+.492*upswing,0)
			"rise": target = shoulder+Vector3(.647-.359*upswing,.302+.439*upswing,0)
			"seal","air": target = shoulder+Vector3(.526,-.559,-side_z*.092)
			"slide": target = shoulder+Vector3(.547,-.486,-side_z*.072)
			"recall": target = shoulder+Vector3(.092,-.271,0)
			"release":
				target = shoulder+Vector3(.739,-.192+side*.119,-side_z*.134)
				if f.power == 2: target += Vector3(-.223,.546,0)*upswing
			"ninth": target = shoulder+Vector3(.77,-.168+side*.103,-side_z*.119)
			"pledge": target = head+Vector3(.113,.202,side_z*.215)
			"bank": target = chest+Vector3(.266+.046*side,side*.111,side_z*.172)
			"vow":
				# Four pledges: raised fist, point out, pull in, high guard.
				match f.oath:
					1: target = shoulder+Vector3(.648,.235,0)
					2: target = chest+Vector3(.038,.225,side_z*.293)
					3: target = head+Vector3(.294,.012,side_z*.182)
					_: target = head+Vector3(.256,.241,side_z*.182)
			"super":
				target = shoulder+Vector3(.802,-.11+.104*sin(float(f.combo)*2.4),-side_z*.075)
		if st == "recall": fist += Vector3(.322,-.321,0)*cock
		if st == "ninth": fist.x -= .087*cock
		if st == "seal" or st == "ninth": fist.y += .38*cock
		fist = fist.lerp(target,punch)
		if active_hand:
			fist.x -= .123*rebound
			fist.y += .066*rebound-(.166 if heavy else .077)*empty
		if st == "throw":
			# Catch at two heights. Throw in the same direction as the
			# simulation's push; an escaped grab falls down and inward.
			fist += Vector3(.166,.218 if front else .158,0)*toss
			fist += Vector3(-.09,-.179 if front else -.118,0)*empty
			if f.connected: fist += Vector3(-.118,.036,0)*recoil
		if st == "win": fist = fist.lerp(shoulder+Vector3(.125 if front else -.247,.745 if front else -.492,0),win)
		if st == "ko":
			shoulder = shoulder.lerp(chest+Vector3(-.057,.03,side_z*.236),fall)
			fist = fist.lerp(chest+Vector3(-.415 if front else .496,-.017,side_z*.332),fall)
		if proximity > 0.0 and (close_range or guard or st in ["idle","walk","crouch","hit","ko"]):
			# Give the driving fist a central lane between the two resting
			# gloves. The defending forearms still meet a blocked blow.
			var tuck := maxf(.24,.5*gap-.154)
			if close_range and active_hand:
				var lane := smoothstep(.0,.41,punch)*proximity
				fist.z = lerpf(fist.z+side_z*.108*proximity,side_z*.047,lane)
				var plane := minf(gap,_contact_gap)
				var pad_x := .423 if (not f.connected and (_foe_blocks or f.touched)) else .257
				if st == "throw": pad_x = .213-.194*toss if f.connected else .213
				var stop := maxf(.385,plane-pad_x)
				# Preserve the drive to contact even if the target is close.
				# Opening the elbow early would make the wind-up look like a hit.
				var cap := lerpf(tuck,stop,punch)+.135*toss
				# Simultaneous grabs meet palm to palm before the tech.
				if st == "throw" and _foe_grabs: cap = tuck+.021*punch
				shoulder.x -= minf(.13,maxf(0,shoulder.x+.244-cap))*punch
				fist = _fold_hand(fist,shoulder,punch,cap)
			else:
				if not guard:
					fist.z += side_z*.108*proximity*(1-fall)
				if st != "ko": fist = _fold_hand(fist,shoulder,0,tuck if front else tuck-.04)
		fist = _place(key+"hand",fist,dt,follow)
		fist = shoulder+(fist-shoulder).limit_length(.811)
		var elbow := _bend(shoulder,fist,.408,-1)
		# At a tucked wrist the 2D elbow plane becomes ill-conditioned.
		# Bias that fold down/out, then release it before full extension.
		var fold := 1.0-smoothstep(.105,.3,Vector2(fist.x-shoulder.x,fist.y-shoulder.y).length())
		elbow = elbow.lerp(shoulder+Vector3(-.167,-.296,side_z*.179),fold)
		elbow.z += side_z*.058*(1.0-close)
		if st == "ko": elbow = elbow.lerp(chest+Vector3(-.17 if front else .24,.073,side_z*.36),fall)
		if not entering and joints.has(key+"_elbow") and dt > 0:
			elbow = joints[key+"_elbow"].move_toward(elbow,.334*maxf(1,ticks))
		# Tight guards can arrive on the very first frozen frame, before smoothing.
		if fold > 0.0 or (not entering and dt > 0):
			elbow = shoulder+(elbow-shoulder).limit_length(.456)
			elbow = fist+(elbow-fist).limit_length(.456)
		var angle := clampf(atan2(fist.y-elbow.y,fist.x-elbow.x),-1.46,1.46)
		if st in ["light","heavy","counter","break","evade","super"]: angle = lerpf(angle,-.05,punch*.84)
		if palm: angle = lerpf(angle,1.29,punch)
		if st == "throw": angle = lerpf(angle,-.44*side,punch*(1.0-toss))
		_rod(chest,shoulder,.177,.18,BLACK,HUB,.09)
		var stroke := 0.0
		if oath and not front and st=="break" and gap < INF:
			var max_gap := float(MOVES[st][3])+(.25 if f.enhanced else 0.0)
			var distance := minf(max_gap,minf(gap,_contact_gap))
			var padding := .58 if _foe_blocks or (f.touched and not f.connected) else .27
			# At full extension the wrist is 1.20 m from the root.
			stroke = maxf(0,distance-1.20-padding)*_arc(frame,wind-4,wind,wind+active-1,wind+active+5)
		_arm(shoulder,elbow,fist,side_z,angle,palm,stroke)
		joints[key+"_shoulder"] = shoulder
		joints[key+"_elbow"] = elbow
		joints[key+"_fist"] = fist
	if first:
		for i in 4: batches[i].visible_instance_count = slots[i]
		first = false

func _model(f, st: String, strike: float, duck: float, down: float):
	var clip := st
	if st in ["lowguard","block"]: clip = "guard"
	elif st == "air": clip = "light"
	elif st == "sweep": clip = "heavy"
	elif f.move != "" and not clips.has(st): clip = "skill"
	var missing := not clips.has(clip)
	if missing: clip = "idle"
	imported.rotation = Vector3(0,PI*0.445,0)
	if missing:
		imported.scale = Vector3(1,1.0-0.3*duck,1)
		imported.rotation.x = 0.28*strike+0.028*sin(phase*4)
		imported.position.y = 0.019*sin(phase*5)
	else:
		imported.scale = Vector3.ONE
		imported.position.y = 0
		if clip == "ko":
			root.rotation.z = 0
			root.position.y -= 0.23*down
	if clips.has(clip):
		var anim = clips[clip]
		if last_clip != clip:
			player.play(anim)
			player.pause()
			last_clip = clip
		var length := maxf(0.01,player.get_animation(anim).length)
		var time := fmod(phase,length)
		if f.move != "": time = f.frame/float(f.duration())*length
		elif st in ["hit","ko"]: time = minf(length,f.frame/60.0)
		player.seek(time,true)


