extends RefCounted
## Original fighters, rig v1. Local metres, +Y up, +Z forward. No root motion.
## Strikes sample by frame. Gait keeps a stance anchor only while feet bear weight.
const Duel = preload("res://combat/duel.gd")
const MOVES = Duel.MOVES
const X := Vector3.RIGHT
const Y := Vector3.UP
const Z := Vector3.BACK
const SIDES := [".L", ".R"]
const TURN := PI * .445

class Pose:
	var hip := Vector3.ZERO
	var pelvis := Vector3.ZERO # pitch, yaw, bank
	var chest := Vector3.ZERO
	var look := Vector3.ZERO
	var ankles: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var boots: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var wrists: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO] # shoulder-relative
	var palms: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO] # elevation, azimuth, roll
	var shrug := 0.0
	var spring := 0.0
	var grip := .4
	var jaw := .1
	var blink := 0.0
	var brow := -.22
	var skew := 0.0
	var hair := 0.0
	var aim := 0.0
	var arm_guide := -190.0
	var floor_weight := 0.0
	var leg_free := -1
	var tablet := 0.0
	var flare := 0.0
	var lift_arc := 0.0
	var guard_lane := 0.0
	var cover := 0.0
	var lane_target := 0.0
	var lane_frame := -1
	var lane_state := ""
	var barrel_roll := 0.0
	var hand_target := Vector3.ZERO
	var from_hand := Vector3.ZERO
	var from_angles := Vector3.ZERO
	var link_id := 0
	var blend := 0.0
	var link_index := 0
	var link_drive := 0.0
	var recoil := 0.0
	var inside := 0.0
	var striking := 0.0
	var contact_depth := .089
	var catch_pose := 0.0
	var stop := INF
	var max_tip := 0.0
	var shoulder_drive := 0.0

var _sk: Skeleton3D
var _body: Node
var _oath: bool
var _lead: int
var _back: int
var _s: float
var _id := {}
var _local: Array[Transform3D] = []
var _bind: Array[Transform3D] = []
var _world: Array[Transform3D] = []
var _parent := PackedInt32Array()
var _reach := PackedFloat32Array()
var _stride_face := 0
var _stride_phase := INF
var _stride_x := 0.0
var _foot_pins := [INF, INF]
var _correction := [0.0,0.0]
# Stance pins are world metres along the ring. Store only the current
# gait and the take-off pose, never a clock advanced by render calls.
var _model_scale := 1.0
var _phase_bias := 0.0
var _start_frame := -1
var _release_frame := -1
var _release_state := ""
var _stride_pose: Array[Vector3] = [Vector3.ZERO,Vector3.ZERO]
var _last_side := 0
var _last_x := 0.0

func setup(skeleton: Skeleton3D, role: String) -> void:
	_last_pose = null
	_last_face = 0
	_last_hit = false
	_impact_from = null
	_sk = skeleton
	_stride_face = 0
	# Body supplies a read-only pair when running in the real scene. Isolated
	# tools can still use the public three-argument interface and gap alone.
	_body = _sk.get_parent()
	while _body != null:
		if "pair" in _body and "skeleton" in _body and _body.get("skeleton")==_sk: break
		_body = _body.get_parent()
	_oath = role == "oath"
	_model_scale = 1.0
	if not _oath and is_instance_valid(_body) and "imported" in _body:
		_model_scale = absf(_body.imported.scale.x)
	_phase_bias = 0.0
	_start_frame = -1
	_release_frame = -1
	_release_state = ""
	_last_side = 0
	_stride_pose.fill(Vector3.ZERO)
	_lead = 0 if _oath else 1
	_back = 1 - _lead
	_s = 1.0 if _oath else -1.0
	_id.clear()
	var count := _sk.get_bone_count()
	_parent.resize(count)
	_local.resize(count)
	_bind.resize(count)
	_world.resize(count)
	_reach.resize(count)
	for i in count:
		var name := String(_sk.get_bone_name(i))
		if name.ends_with("_L") or name.ends_with("_R"):
			name = name.left(-2) + "." + name.right(1)
		_id[name] = i
		_parent[i] = _sk.get_bone_parent(i)
		_local[i] = _sk.get_bone_rest(i)
		_bind[i] = _sk.get_bone_global_rest(i)
		_world[i] = _bind[i]
		_reach[i] = _local[i].origin.length()

# Keep the pre-impact pose fixed through hitstop. Sampling a given hit
# frame twice must produce the same answer even if the renderer stalls.
var _last_pose: Pose
var _last_hit := false
var _last_hit_frame := -1
var _impact_from: Pose
var _last_face := 0

var _owner_id := 0

func _reaction(p: Pose, f, dt: float) -> void:
	if f.get_instance_id()!=_owner_id:
		_owner_id = f.get_instance_id()
		_last_pose = null
		_last_hit = false
		_impact_from = null
	# During a cancel the torso can turn on the first frame. Keep
	# the right hand moving from its actual last goal. The captured
	# model-local reference stays fixed on repeat samples and hitstop.
	if f.chain>0 and f.face==_last_face and is_instance_valid(_last_pose):
		var link: bool = f.move in ["light","heavy","break","vow","rush"] if _oath else f.move in ["bank","heavy","upper","rise","super"]
		if link and f.frame<3 and (f.frame==0 or _last_pose.link_id==f.chain):
			p.link_id = f.chain
			var first: bool = _last_pose.link_id!=f.chain
			p.from_hand = _last_pose.hand_target if first else _last_pose.from_hand
			p.from_angles = _last_pose.palms[1] if first else _last_pose.from_angles
			p.blend = (.79 if _oath else .61)*(1.0-smoothstep(-.4,2.65,float(f.frame)))
			p.palms[1] = p.palms[1].lerp(p.from_angles,p.blend)
			if _oath and f.move in ["vow","rush","break"]:
				p.inside = maxf(p.inside,.88*p.blend)
	var hit: bool = f.state=="hit" and f.move==""
	# A linked palm can restart stun while the previous hit is still active.
	# Capture the actual recoil once, never again during the same hitstop.
	var renewed := false
	if hit and _oath and _last_hit and _last_hit_frame>0 and f.frame==0 and is_instance_valid(_body):
		var pair: Array = _body.get("pair")
		renewed = pair.size()==2 and pair[1-f.index].move=="light"
	if hit and (not _last_hit or renewed):
		_impact_from = _last_pose if f.frame==0 and f.face==_last_face and absf(f.push)>.0001 else null
	if not hit:
		_impact_from = null
	if is_instance_valid(_impact_from) and f.frame<7:
		var r := _impact_from
		# Make room for the attacker immediately; let the arms catch up
		# after the strongest whole-body knockback has passed.
		var t := .29+.71*smoothstep(.65,6.7,float(f.frame))
		var body_mix := .38+.62*smoothstep(.65,6.7,float(f.frame))
		# When interrupted from an uppercut, preserve its raised elbow
		# through the first jolt. Absorb the punch with the core as before.
		if not _oath and is_instance_valid(_body):
			var actors: Array = _body.get("pair")
			if actors.size()==2 and actors[1-f.index].move=="counter":
				t -= .061*(1.0-smoothstep(.0,3.0,float(f.frame)))
		p.hip = r.hip.lerp(p.hip,body_mix)
		p.pelvis = r.pelvis.lerp(p.pelvis,body_mix)
		p.chest = r.chest.lerp(p.chest,body_mix)
		p.shrug = lerpf(r.shrug,p.shrug,t)
		p.shoulder_drive = lerpf(r.shoulder_drive,p.shoulder_drive,t)
		p.flare = lerpf(r.flare,p.flare,t)
		p.lift_arc = lerpf(r.lift_arc,p.lift_arc,t)
		p.guard_lane = lerpf(r.guard_lane,p.guard_lane,t)
		p.tablet = lerpf(r.tablet,p.tablet,t)
		p.grip = lerpf(r.grip,p.grip,t)
		for i in 2:
			p.wrists[i] = r.wrists[i].lerp(p.wrists[i],t)
			p.palms[i] = r.palms[i].lerp(p.palms[i],t)
	if dt>0.0 or hit:
		_last_pose = p
		_last_hit = hit
		_last_hit_frame = f.frame if hit else -1
		_last_face = f.face



func apply_pose(f, dt: float, gap: float) -> void:
	if dt < 0: return
	if f.state != "walk":
		if not _oath and _stride_face==f.face and f.state in ["idle","jump","slide","recall"]:
			_release_frame = f.frame
			_release_state = f.state
		_stride_face = 0
	var p := Pose.new()
	_ready_pose(p,f)
	if MOVES.has(f.move):
		_attack(p,f,gap)
	else:
		_state(p,f)
		if not _oath and f.state in ["guard","lowguard","block"]:
			# Fold the elbow as the gap closes. Keep the heel of the
			# palm on this side of the glove, including at minimum gap.
			p.wrists[1].z -= .145*(1.0-smoothstep(.86,1.41,gap))
		if _oath and f.state in ["idle","walk","jump","crouch"]:
			var close := 1.0-smoothstep(.86,1.34,gap)
			p.wrists[0] += Vector3(-.04,-.072,-.15)*close
			p.palms[0].x += .585*close
			p.spring -= .046*close
	if not _oath:
		if f.state in ["walk","jump"]:
			p.wrists[1].x -= .122
			p.flare += .90
		if f.state!=_release_state or _last_side!=f.face:
			_release_frame = -1
		if _release_frame>=0: _settle(p,f)
		_last_side = f.face
		_last_x = float(f.x)*f.face
	if _oath and is_finite(gap) and f.state not in ["ko","win"]:
		var limit := .47
		var margin := .112 if f.connected else (.34 if f.touched else .176)
		if is_instance_valid(_body):
			var pair: Array = _body.get("pair")
			if pair.size()==2:
				var other = pair[1-f.index]
				match other.state:
					"guard","lowguard","block","parry": margin=.374 if other.id=="oath" else .321
					"hit": margin=.101+.086*smoothstep(0.0,9.0,float(other.frame))
					"crouch","sweep": margin=.218
					"jump","air": margin=.121
				# A short throw can end with the opponent still against the
				# wall. Join the compact resting guard on the outside of
				# the open palm. Keep the lift and attack socket untouched.
				if other.id=="echo" and other.move=="" and other.state in ["idle","guard","lowguard","walk","crouch","hit"]:
					var near := 1.0-smoothstep(1.11,1.46,gap)
					# The standing palm reaches past the walking glove as
					# both stances relax. Clear the hand before opening up.
					if other.state=="guard" and f.state in ["idle","walk"] and f.move=="":
						near = 1.0-smoothstep(1.54,1.84,gap)
					if f.move=="throw" and f.connected:
						var spec: Array = MOVES["throw"]
						var release := (float(f.frame)-float(spec[0]+spec[1]-1))/float(spec[2])
						p.guard_lane = near*smoothstep(.59,.86,release)
					elif other.state!="hit" and f.state in ["idle","walk","guard","lowguard","crouch"] and f.move=="":
						p.guard_lane = near
						# In the absence of a raised palm, keep the resting
						# mitt clear of the far shoulder and jacket as well.
						margin = maxf(margin,.321)
						if f.state in ["crouch","lowguard"]:
							p.wrists[0].y += .126*near
						if f.state in ["guard","lowguard"]:
							p.wrists[1] += Vector3(-.08,-.158,-.04)*near
				# Ease into and out of a resting guard.
				# Throw recovery already follows its authored arc. Never
				# delay an incoming hit, active attack, or the guard contact.
				if other.id=="echo" and f.move=="" and gap<1.34:
					var crowded := 1.0-smoothstep(1.05,1.34,gap)
					if f.state=="idle" and other.move=="light":
						var raise := float(MOVES["light"][0])
						var tail := 1.0-smoothstep(.24*raise,.86*raise,float(other.frame))
						p.guard_lane = crowded*tail
						margin = lerpf(margin,maxf(margin,.321),p.guard_lane)
					elif f.state=="hit" and (other.move=="light" or (other.state in ["idle","guard"] and is_instance_valid(_last_pose) and _last_pose.lane_state=="hit" and _last_pose.guard_lane>0.0)):
						var recover := smoothstep(5.0,10.0,float(f.frame))
						p.guard_lane = crowded*recover
						margin = lerpf(margin,maxf(margin,.321),p.guard_lane)
				# On a blocked jab the palm stays up as the other hand opens.
				# Clear it during recovery, after the last active frame.
				if f.move=="light" and f.touched and not f.connected and other.id=="echo" and other.state in ["guard","lowguard","block"]:
					var jab: Array = MOVES["light"]
					var recovery := float(f.frame)-float(jab[0]+jab[1]-1)
					var pull := smoothstep(0.,3.0,recovery)
					p.guard_lane = pull*(1.0-smoothstep(1.54,1.84,gap))
				p.lane_frame = f.frame
				p.lane_state = f.state
				p.lane_target = p.guard_lane
				if _owner_id==f.get_instance_id() and _last_face==f.face and is_instance_valid(_last_pose):
					var resting: bool = f.move=="" and f.state in ["idle","walk","guard","lowguard","crouch"]
					var windup: bool = f.move=="super" and f.frame<2
					if (resting and p.lane_target>0.0 and other.move=="") or windup:
						if _last_pose.lane_frame==f.frame and _last_pose.lane_state==f.state and _last_pose.lane_target==p.lane_target:
							p.guard_lane = _last_pose.guard_lane
						else:
							p.guard_lane = move_toward(_last_pose.guard_lane,p.lane_target,.39 if resting and _last_pose.lane_state not in ["light","sweep"] else .61)
				p.inside = maxf(p.inside,.86*p.guard_lane)
				if f.state=="idle" and other.id=="echo" and other.move=="light":
					# Dip the bracer clear of the incoming glasses.
					var beat := float(other.frame)
					var wind := float(MOVES["light"][0])
					var recoil := smoothstep(.0,wind,beat)*(1.0-smoothstep(wind+2.0,wind+9.0,beat))
					var ready := recoil*(1.0-smoothstep(1.62,1.98,gap))
					p.inside = maxf(p.inside,.76*ready)
					p.wrists[0] += Vector3(.025,-.13,-.177)*ready
					p.palms[0].x -= .095*ready
				if f.move in ["parry","counter"] and other.id=="echo":
					# Keep the bracer high and pull the loaded shoulder behind
					# the guarding fist before the spring starts to unwind.
					var close := 1.0-smoothstep(1.62,2.10,gap)
					if f.move=="parry":
						var settle := smoothstep(-1.0,1.75,float(f.frame))
						var tail := 1.0-smoothstep(float(MOVES["parry"][1]),float(MOVES["parry"][2])-4.,float(f.frame))
						p.catch_pose = close*(lerpf(.32,1.0,settle))*tail
						p.inside = .87*(p.catch_pose*(2.0-p.catch_pose))
					else:
						p.catch_pose = close*(1.0-smoothstep(0.0,1.0,float(f.frame)))
						p.inside += .26*p.catch_pose
						# Keep the free hand guarding as the stance changes.
						p.wrists[1].y += .145*p.catch_pose
				if f.move=="counter" and other.id=="echo" and other.state not in ["guard","lowguard","block","parry"]:
					# Fold the spring on approach to a close torso. Start braking
					# during the wind-up, then follow the retreating chest.
					var near_body := 1.0-smoothstep(1.60,2.06,gap)
					var front := .263+.534*(1.0-smoothstep(1.0,float(MOVES["counter"][0]),float(f.frame)))
					var follow := smoothstep(0.0,3.0,float(other.frame)) if other.state=="hit" else 0.0
					margin = lerpf(margin,front,near_body)
					p.contact_depth -= .148*near_body*(1.0-.55*follow)
				if f.move=="break" and other.id=="echo" and other.state in ["guard","lowguard","block"]:
					# Only this matchup needs an earlier stop against the
					# outstretched palm. Ease with the visible guard recoil.
					var brace := 1.0-smoothstep(1.0,11.0,float(other.frame)) if other.state=="block" else 0.0
					margin = .621-.056*brace+.062*smoothstep(1.08,1.32,gap)*(1.0-smoothstep(1.52,1.807,gap))
					limit = .31+.018*brace
		p.stop = minf(p.stop,maxf(limit,gap-margin))
	_reaction(p,f,dt)
	# Take the mitt off the cheek on a close cancel. Let the elbow
	# follow the returning glove over two beats. Hold the lane during
	# the non-striking vow; unwind before a rushing punch goes live.
	if _oath and f.chain>0 and f.move in ["vow","rush"] and gap<1.62 and is_finite(p.stop):
		var wind := float(MOVES[f.move][0])
		var fold := 1.0-smoothstep(1.03,1.62,gap)
		if f.move=="rush":
			fold *= 1.0-smoothstep(.25,.95,float(f.frame)/wind)
		var tuck := lerpf(0.56,1.0,smoothstep(0.0,2.65,float(f.frame)))*fold
		p.stop = lerpf(p.stop,minf(p.stop,maxf(0.535,gap-.398)),fold)
		p.inside = maxf(p.inside,0.86*tuck)
		p.guard_lane = maxf(p.guard_lane,tuck)
	# The front foot scores a sweep. Tuck only the non-striking
	# gauntlet into the open lane beyond the guarding hand. Leave
	# pelvis, kick, and support leg on their authored curves.
	if _oath and f.move=="sweep" and gap<1.53:
		p.cover = 1.0-smoothstep(1.04,1.53,gap)
		p.stop = lerpf(p.stop,minf(p.stop,maxf(0.595,gap-.355)),p.cover)
	_solve(p)
	_face(p)

func _ready_pose(p: Pose, f) -> void:
	var phase: float = f.frame * (.071 if _oath else .105)
	var breath := sin(phase)
	var slow := cos(phase)
	p.hip = Vector3(-.016*_s, (.802 if _oath else .757)+.014*breath, -.022+.016*slow)
	p.pelvis = Vector3(.05,-.48*_s,.04*_s)
	p.chest = Vector3(.175+.019*slow,-.56 if _oath else -.39,.045*_s+.018*breath)
	p.look = Vector3(.036+.016*breath,-.434,-.042*_s)
	p.ankles[_lead] = Vector3(_s*(.231 if _oath else .17),_bind[_id["foot"+SIDES[_lead]]].origin.y,.345)
	p.ankles[_back] = Vector3(-_s*(.271 if _oath else .23),_bind[_id["foot"+SIDES[_back]]].origin.y,-.322)
	p.boots[_lead].y = .08*_s
	p.boots[_back].y = -.58*_s
	p.wrists[_lead] = Vector3(-.067*_s,-.13+.023*slow,.40 if _oath else .36)
	p.wrists[_back] = Vector3(-.032*_s,-.39,.295) if _oath else Vector3(.028,-.058+.016*breath,-.498)
	p.palms[_lead] = Vector3(.55+.05*breath,-.15,-.24) if _oath else Vector3(1.12+.06*breath,.06,-.34)
	p.palms[_back] = Vector3(.68,.18,.42) if _oath else Vector3(1.41,-.87,-.50)
	p.grip = .94 if _oath else .27
	p.skew = .23 if _oath else -.25
	p.blink = 1.0 - smoothstep(0.0,3.0,absf(fposmod(float(f.frame),173.0 if _oath else 137.0)-89.0))
	p.hair = .045*slow
	# Echo's tablet is carried by the far arm. Keep the grip clear of
	# the jacket even at the wide opening camera. The stance mirrors
	# through Facing, not by swapping hands. Leave the boot pins intact.
	if not _oath and f.state=="idle" and f.move=="":
		p.pelvis.y = .29
		p.chest = Vector3(.081+.019*slow,.055,-.10+.018*breath)
		p.look.y = -.50
		p.shrug = .43
		p.shoulder_drive = -.34
		p.wrists[0] = Vector3(-.018,-.046+.016*breath,-.544)
		p.palms[0] = Vector3(2.115,-.53,-.685)
		p.wrists[1] = Vector3(.014,-.122+.023*slow,.502)
		p.palms[1] = Vector3(1.126+.06*breath,-.129,-.321)
		p.grip = .105
	if f.move == "" and f.state in ["idle","walk"]:
		if _oath and (f.vow >= 0 or f.timer > 0):
			var charge := 1.0 if f.timer > 0 else float(f.vow)/180.0
			p.spring = .014 + charge*(.033+.022*sin(phase*3))
			p.palms[0].x += .26
			p.wrists[0].z -= .058
			p.brow -= .25
		elif not _oath and f.stock:
			p.tablet = .22 if f.stock == 1 else -.21
			p.wrists[0].y += .105 if f.stock == 9 else .053
			p.palms[1].x += .19 if f.stock == 2 else -.13
			p.skew = .55

func _sole(p: Pose, i: int, offset: Vector3) -> void:
	# Only the horizontal travel was authored in world metres. The lift
	# and shoe pitch still come from the local model-space animation.
	p.ankles[i] += Basis(Y,-TURN)*X*(offset.x/_model_scale)
	p.ankles[i].y += offset.y
	p.boots[i].x += offset.z

func _settle(p: Pose, f) -> void:
	var tick := int(f.frame)-_release_frame+1
	if tick<1 or tick>8: return
	var free := 0 if _stride_pose[0].y>_stride_pose[1].y else 1
	for i in 2:
		var off := _stride_pose[i]
		var jump: bool = f.state=="jump"
		var span := 4.0 if f.state=="idle" or jump else 2.0
		var t := clampf(float(tick)/span-(0.0 if i==free or jump else 1.0),0.0,1.0)
		var blend := 1.0-smoothstep(0.0,1.0,t)
		off *= blend
		if not jump:
			off.y += minf(.047,absf(_stride_pose[i].x)*.36)*sin(t*PI)
		_sole(p,i,off)

func _walk(p: Pose, f) -> void:
	# Duel steps .24 radians per tick. Two short fencing shuffles per cycle.
	var direction := signf(float(int(bool(f.held & Duel.RIGHT))-int(bool(f.held & Duel.LEFT)))*f.face)
	var speed := .082 if direction > 0 else .059
	var phase := float(f.walk_phase)*2
	var x: float = float(f.x)*float(f.face)
	if not _oath and _stride_face!=f.face:
		# Start halfway through a support interval. The planted sole
		# cancels the first movement as well as all following ticks.
		_phase_bias = PI*.5+direction*.48-phase
		_start_frame = f.frame
	phase += _phase_bias
	if _stride_face!=f.face or absf(phase-_stride_phase)>.98 or absf(x-_stride_x)>.18:
		_foot_pins.fill(INF)
		_correction.fill(0.0)
	_stride_face=f.face
	_stride_phase=phase
	_stride_x=x
	for j in 2:
		var i := _lead if j == 0 else _back
		var u := fposmod(phase + j*PI,TAU)/TAU
		var arc := 0.0
		var fade := 1.0
		var stride := .5-u*2
		if u > .5:
			var a := u*2-1
			stride = 2.0*smoothstep(0.0,1.0,a)-.5-a
			fade = 1.0-smoothstep(0.0,.77,a)
			arc = sin(PI*a)
		var step := stride*speed*PI/.48
		if u<=.5:
			if not is_finite(_foot_pins[i]):
				_foot_pins[i] = x+step
				if not _oath and f.frame==_start_frame and _last_side==f.face and absf(x-_last_x)<.10:
					_foot_pins[i] = _last_x
			# Duel may separate the bodies or clamp x at the wall. Keep the
			# loaded sole where it landed until the next toe-off.
			_correction[i] = clampf(_foot_pins[i]-x-step,-.44,.44) if _oath else _foot_pins[i]-x-step
		else:
			_foot_pins[i] = INF
		if _oath:
			p.ankles[i] += Basis(Y,-TURN)*X*(step+float(_correction[i])*fade)
			p.ankles[i].y += arc*.116
			p.boots[i].x = .16 * arc * direction
			continue
		var off := Vector3(step+float(_correction[i])*fade,arc*.148,.16*arc*direction)
		if u>.5 and f.frame-_start_frame<3:
			off *= smoothstep(0.0,3.0,float(f.frame-_start_frame+1))
		_stride_pose[i] = off
		_sole(p,i,off)
	p.hip.y -= .04+.023*cos(phase*2)
	p.hip.x += .047*_s*sin(phase)
	p.chest.y += .125*cos(phase)
	p.chest.x += .093*direction
	p.wrists[_lead].z -= .065*cos(phase)
	p.wrists[_back].y += .038*sin(phase)
	p.hair = -.16*sin(phase*2)

func _jump(p: Pose, f) -> void:
	var fold := smoothstep(0.0,.74,float(f.y))
	var rise := smoothstep(-.104,.112,float(f.vy))
	p.hip.y -= .106*(1-fold)
	p.chest.x += fold*(.22-.32*rise)
	p.chest.z += _s*.14*fold
	p.look.x += .27*fold
	p.ankles[_lead] += Vector3(.035*_s,.19+.26*rise,-.08)*fold
	p.ankles[_back] += Vector3(-.03*_s,.37-.16*rise,-.07)*fold
	p.boots[_lead].x += .32*fold
	p.boots[_back].x += .57*fold
	p.wrists[_lead].y += .21*fold*rise
	p.wrists[_back].x -= _s*.14*fold
	p.hair = -.28*rise+.17

func _state(p: Pose, f) -> void:
	var t := float(f.frame)
	match f.state:
		"walk": _walk(p,f)
		"jump": _jump(p,f)
		"crouch","lowguard","guard","block":
			var low: bool = f.state in ["crouch","lowguard"]
			if low:
				p.hip += Vector3(-.031*_s,-.264 if _oath else -.241,-.064)
				p.ankles[_back].y += .0409 if _oath else .034
				p.boots[_back].x += .135
				p.chest.x += .334
				p.look.x -= .13
				p.wrists[_lead].y -= .178
				p.palms[_lead].x -= .29
			if f.state != "crouch":
				var impact := (1.0-smoothstep(1.0,11.0,t)) if f.state == "block" else 0.0
				p.hip.y -= (.009 if low else .045)+.106*impact
				p.hip.z -= .068*impact
				p.chest = Vector3(p.chest.x+.10-.29*impact,-.35 if _oath else -.458,-.064*_s)
				p.look.x += .15+.147*impact
				p.wrists[_lead] = Vector3(-.196*_s,.016,.287-.048*impact)
				p.wrists[_back] = Vector3(.166*_s,.04,.32-.055*impact)
				p.palms[_lead] = Vector3(1.15,-.23*_s,-.31*_s)
				p.palms[_back] = Vector3(1.26,.15,.55) if _oath else Vector3(1.37,-.53,-.64)
				if not _oath: p.wrists[0] += Vector3(.045,.046,.045)
				p.blink = impact
				p.brow = -.76
				p.grip = .88
				if not _oath:
					# Keep the far hand behind the ribs. Brace with the near
					# palm and settle into the rear hip without hiding the eyes.
					p.pelvis.y = .30
					p.chest = Vector3((.215 if low else .085)-.19*impact,-0.05,-.071)
					p.look = Vector3(.064+.068*impact,-.495,.054)
					p.shrug = .42
					p.shoulder_drive = -0.17
					p.wrists[0] = Vector3(-.016,-.104+.058*impact,-.532)
					p.palms[0] = Vector3(2.106,-.53,-.685)
					p.wrists[1] = Vector3(0.158,-.101-(.112 if low else 0.0),.426-.121*(1.0-impact))
					p.palms[1] = Vector3(1.32,-.12,.088)
					p.grip = .11
					p.blink = .29*impact
					p.jaw = -.38
		"hit":
			var shock := 1.0-smoothstep(1.0,maxf(8.0,(t+f.stun)*.86),t)
			var kick := clampf(absf(f.push)*3.6,0,1)
			if f.y > 0: _jump(p,f)
			p.hip += Vector3(-.04*_s,-.104,.04)*shock
			p.chest += Vector3(-.55-.17*kick,.40*_s,-.24*_s)*shock
			p.look += Vector3(-.46,.46*_s,-.18*_s)*shock
			p.wrists[_lead] += Vector3(.31*_s,-.132,-.217)*shock
			p.wrists[_back] += Vector3(-.144*_s,-.124,-.223)*shock
			p.palms[_lead].x -= .77*shock
			p.blink = shock
			p.jaw = -.39*shock
			p.look.y -= .31*shock
			p.look.z -= .16*shock
			p.brow = -.93*shock
			p.skew = .41*shock
			p.hair = .33*shock
		"ko","win": _finish(p,t,f.state == "win")

func _finish(p: Pose,t: float,won: bool) -> void:
	if won:
		var a := smoothstep(5.0,24.0,t)
		var beat := sin(PI*smoothstep(16.0,31.0,t))
		p.hip.y += .043*a-.051*beat
		p.chest.x -= .284*a
		p.look = p.look.lerp(Vector3(-.17,-.64,-.12*_s),a)
		p.brow = .62*a
		p.jaw = (.63 if _oath else .25)*a
		if _oath:
			p.wrists[0] = p.wrists[0].lerp(Vector3(.13,.66,.25),a)
			p.palms[0].x += .81*a
			p.spring = .19*beat+.04*a
			p.wrists[1].z -= .19*a
		else:
			p.wrists[1] = p.wrists[1].lerp(Vector3(-.019,.276,.24),a)
			p.palms[1] = p.palms[1].lerp(Vector3(.69,.88,-.73),a)
			p.wrists[0].y += (.18+.11*beat)*a
			p.tablet = -.44*a
			p.blink = 1.0-smoothstep(0.0,4.0,absf(t-29))
		return
	var drop := smoothstep(2.0,22.0 if _oath else 18.0,t)
	var bounce := sin(PI*smoothstep(22.0 if _oath else 18.0,29.0,t))
	p.arm_guide = -210.0 + 355.0*smoothstep(3.0,14.0,t)
	p.floor_weight = drop
	p.hip = p.hip.lerp(Vector3(0,.241 if _oath else .212,-.146),drop)
	p.hip.y += .054*bounce
	p.pelvis = p.pelvis.lerp(Vector3(-.89 if _oath else -1.51,.0,.05*_s),drop)
	p.chest = p.chest.lerp(Vector3(-.725 if _oath else -1.58,.03,.061 if _oath else -.12),drop)
	p.chest.x += -.43*(1-drop)+.14*bounce
	p.look = Vector3(-.47-.98*drop+.23*bounce,-.35,-.16*_s)
	if _oath:
		# Cargo stays strapped on. Seat him against the rack, then let the chin fall.
		p.look.x = -.47-.17*drop+.93*smoothstep(16.0,32.0,t)
		p.spring = -.046*drop+.099*bounce
	for i in 2:
		var side := 1.0 if i == 0 else -1.0
		p.ankles[i] = p.ankles[i].lerp(Vector3(.276*side,.1829 if _oath else .130,.612 if i==_lead else .393),drop)
		p.ankles[i].y += .22*sin(drop*PI)
		p.boots[i] = p.boots[i].lerp(Vector3(-1.09,.25*side,-.15*side),drop)
		p.wrists[i] = p.wrists[i].lerp(Vector3(.31*side,-.445,.25) if _oath else Vector3(.437*side,-.095,.31),drop)
		if not _oath and i==0: p.wrists[0].x += .181*sin(PI*drop)
		p.palms[i] = p.palms[i].lerp(Vector3(.08,.76*side,-.25),drop)
	p.jaw = -.29-.097*drop
	p.blink = 1
	p.grip = .14
	p.brow = .51
	p.hair = -.27*bounce

func _step_in(p: Pose, f, amount: float, wind: float) -> void:
	# During short steps move the free boot first. The supporting boot cancels
	# the exact authored advance until the other boot is bearing weight.
	if amount == 0.0: return
	var t := float(f.frame)
	var a := minf(1,(t+1.0)/wind)
	var axis := Basis(Y,-TURN)*X
	var front := _lead if amount > 0 else _back
	var rear := 1-front
	if absf(amount) > 1.0:
		var flight := sin(a*PI)
		p.hip.y += .045*flight
		p.ankles[front].y += .181*flight
		p.ankles[front].z -= .29*flight
		p.ankles[rear].z -= .15*flight
		p.ankles[rear].y += .217*flight
		p.boots[rear].x += .52*flight
		return
	# Echo's 88 cm finisher uses two weight transfers. Only the courier's
	# full-length rush and super have explicit flight between steps.
	var progress := (t+1.0)/wind
	if not _oath and f.move=="super":
		amount *= .5
		progress = minf(2.0,progress*2.0)
		if progress>1.0: progress-=1.0
		a=progress
	var plant := smoothstep(0.0,.49,a)
	var gather := smoothstep(.52,1.0 if not _oath and f.move=="super" else 1.13,progress)
	if f.move=="sweep":
		# The trailing sole carries the kick until the lead leg is down.
		gather = smoothstep(float(f.duration()-5),float(f.duration()-1),t)
	p.ankles[front] += axis*amount*(plant-a)
	p.ankles[rear] += axis*amount*(gather-a)
	p.ankles[front].y += (.038+.11*absf(amount))*sin(PI*plant)
	p.ankles[rear].y += (.062+.19*absf(amount))*sin(PI*gather)
	p.boots[rear].x += .24*sin(PI*gather)

func _attack(p: Pose, f, gap: float) -> void:
	var move: String = f.move
	var data: Array = MOVES[move]
	var t := float(f.frame)
	var wind := float(data[0])
	var end := wind+float(data[1])-1
	var ex := float(f.enhanced)
	var power := clampf(float(f.power)/(15.0 if move=="super" else 9.0),0,1)
	var recovery := clampf((t-end)/float(data[2]),0,1)
	var launch := maxf(0,wind-minf(7.0,wind*.81))
	if move in ["counter","pledge","vow","bank"]: launch = 0.0
	var uncoil := smoothstep(launch,wind,t)
	if move=="light" and not _oath:
		# Share the short palm drive across the wind-up. The first active
		# pose, active window and recoil retain their exact timing and reach.
		uncoil = lerpf(uncoil,clampf((t-launch)/(wind-launch),0.0,1.0),.72)
		if f.lights>1 and _owner_id==f.get_instance_id() and is_instance_valid(_last_pose):
			# Carry the actual extension through a cancel. A late cancel
			# starts relaxed. Repeated samples reuse the same entry value.
			p.link_index = f.lights
			p.link_drive = _last_pose.link_drive if _last_pose.link_index==f.lights else _last_pose.striking
			uncoil = lerpf(.64*p.link_drive,uncoil,smoothstep(0.0,wind*.50,t))
	var load_up := smoothstep(-1.0,wind*.325,t)*(1.0-uncoil)
	if move in ["vow","pledge","bank","counter"]: load_up *= .45
	var impact := uncoil*(1.0-smoothstep(0.0,.71,recovery))
	if move=="parry":
		# Only one tick to contact. Enter already braced and catch with a
		# small hand beat; avoid reversing the elbow pole in one frame.
		load_up = 0.0
		impact = (.76+.24*uncoil)*(1.0-smoothstep(0.0,.55,recovery))
	var follow := sin(PI*smoothstep(0.0,.43,recovery))
	var rebound := sin(PI*smoothstep(.23,1.0,recovery))
	var live := clampf((t-wind)/maxf(1.0,end-wind),0,1)
	var blocked: bool = f.touched and not f.connected
	var travel := float(data[8])
	if move == "rush": travel += f.power*.11
	if move == "super" and _oath: travel += 1.52
	_step_in(p,f,travel,wind)
	p.blink = 0
	p.brow -= .54*load_up+.57*impact
	p.jaw += .51*impact
	p.skew += .17*load_up
	p.hair += .22*load_up-.32*impact+.21*follow
	p.recoil = follow*(-.18 if blocked else (.041 if f.connected else .11))
	p.grip += .29*load_up-.25*impact
	var hard := .45 if move=="light" else 1.0+.16*ex+.14*power
	var weight := hard*(.086*load_up-.146*impact-.064*rebound)
	p.hip.z -= weight
	p.hip.y -= hard*(.113*load_up+.068*impact+.056*follow)
	p.pelvis.y += _s*(.28*load_up-.19*impact)*hard
	p.chest.y += _s*(.48*load_up-.405*impact)*hard
	p.chest.x += -.092*load_up+(.19*impact+p.recoil)*hard-.08*rebound
	p.chest.z += _s*(.18*load_up-.10*impact)*hard
	p.look.x += .097*load_up-.082*impact
	p.shrug = .06*load_up+.14*impact
	p.wrists[_back] += (Vector3(-.105,-.119,-.272) if _oath else Vector3(.04,.046,-.066))*impact
	p.wrists[_lead] += Vector3(.061*_s,-.112,-.188)*load_up
	p.palms[_lead].x += .13*load_up
	p.flare = .47*load_up+.41*impact
	if _oath: p.spring = -.039*load_up+.04*rebound
	if f.enhanced:
		# Read EX from silhouette, even with sparks disabled. Wind the free
		# shoulder up, flare the supporting arm, then snap the wrist down.
		var flare := .68*load_up+impact-.33*rebound
		p.chest.z -= _s*(.18*load_up+.079*impact)
		p.look.z += .124*_s*flare
		p.hip.y -= .046*load_up
		p.wrists[_back] += Vector3(-.091*_s,.179,.04)*flare
		p.palms[_back].z += .47*_s*flare
		p.flare += .31*load_up
		p.brow -= .15*flare
		p.hair -= .119*flare
	if move in ["pledge","vow","bank","parry"]:
		_signal(p,f,load_up,impact,ex)
		return
	if move == "sweep":
		p.hip.y -= .21*load_up+(.294 if _oath else .242)*impact
		if not _oath:
			p.ankles[_back].y += .0316*impact
			p.boots[_back].x += .161*impact
		p.hip.z += (.081-.125*(1.0-smoothstep(.86,1.54,gap)))*impact
		p.chest.x -= .65*impact
		p.chest.y -= .24*_s*impact
		p.wrists[_lead].y += .165*impact
		p.ankles[_lead] += Vector3(-.048*_s,.109,-.315)*load_up
		p.ankles[_lead] = p.ankles[_lead].lerp(Vector3(.086*_s,.351-.071*live,1.103),impact)
		p.boots[_lead] += Vector3(-.26,.17*_s,0)*impact
		p.leg_free = _lead
		p.aim = -.19*impact
		return
	if move == "throw":
		var catch := smoothstep(1.0,wind,t)
		var lift := smoothstep(end,end+5,t) if f.connected else 0.0
		var toss := lift*(1.0-smoothstep(.28,.93,recovery))
		var open := catch*(1.0-smoothstep(.09,.72,recovery))-toss
		var miss := 0.0 if f.connected else follow
		p.chest.x += .17*open+.28*miss-.38*toss
		p.chest.y += _s*(.21*open-.59*toss)
		p.hip.y += .10*toss-.075*open-.119*miss
		p.wrists[_lead] = p.wrists[_lead].lerp(Vector3(-.1*_s,-.299,.188 if _oath else .385),open)
		if _oath:
			p.hip.z -= .069*open
			p.spring -= .057*open
			# Bow the elbow out during the lift, then return to the same
			# finishing line. Keep the spring aimed along the lift.
			p.lift_arc = 4.0*lift*(1.0-lift)
			# Let the rear leg support the sprung arm in a short clinch.
			var brace := smoothstep(-1.0,wind*.83,t)*(1.0-smoothstep(.83,1.02,recovery))
			p.inside = 1.08*brace*(1.0-smoothstep(1.05,1.81,gap))
			var clearance := lerpf(.30,.385,toss)+.22*smoothstep(.25,.52,recovery)*(1.0-smoothstep(.71,.91,recovery))
			p.stop = maxf(.30,gap-clearance)
		p.wrists[_back] = p.wrists[_back].lerp(Vector3(.16,-.147,.54) if _oath else Vector3(.125,.178,-.402),open)
		p.wrists[_lead].y += .436*toss
		p.wrists[_back] += (Vector3(-.095,.483,.15) if _oath else Vector3(.01,.33,.105))*toss
		p.palms[_lead].x -= .53*open
		p.grip = .95 if f.connected else .19
		p.aim = -.17*open+.23*toss
		return
	# A single launch curve drives the hand, clavicle, gaze and spring. The
	# active interval is inclusive; no overextended pose before Duel's wind.
	var y := float(data[7])
	var pitch := .0 if _oath else 1.31
	var azimuth := -.12*_s
	var roll := -.21*_s
	var reach := .756 if _oath else .612
	var extension := .21+.07*ex
	var cut := 0.0
	var swing := 0.0
	match move:
		"light":
			var repeat := maxi(0,f.lights-1)
			p.chest.y -= _s*(.111+.09*repeat)*impact
			y += -.136 if repeat == 1 else (.112 if repeat==2 else 0.0)
			extension = .042+.059*repeat
			roll += .58*repeat
			swing = .144 if repeat == 1 else -.046
			p.wrists[_back].y += .175*impact
		"heavy":
			p.hip.y -= .066*load_up
			p.chest.y -= .17*impact
			p.chest.z -= .132*impact
			extension = .274
			pitch = -.078
		"air":
			_jump(p,f)
			p.chest.x += .433*impact
			p.chest.y += .238*_s*impact
			pitch -= .71
			p.aim = -.42*impact
			p.ankles[_back].y += .143*impact
			y = .57+.24*float(f.vy)
			extension = .138
		"break","counter","rush","evade":
			extension = (.48 if move=="break" else .32)+.155*power+.076*ex
			if move=="counter":
				p.wrists[0].y += .38*load_up
				p.wrists[1] += Vector3(.127,.42,.12)*load_up
				p.wrists[1].z += .18*impact
				p.chest.z += .26*impact
				extension += .27
			elif move=="rush":
				p.chest.x += .47*load_up+.21*impact
				p.wrists[1].z -= .47*load_up
				pitch = -.18
				extension *= .46
			elif move=="evade":
				p.hip.z -= .117*load_up
				p.chest.x -= .54*load_up
				p.look.x -= .18*load_up
				p.wrists[0].y += .32*load_up
				extension += .24
			else:
				p.wrists[1] += Vector3(.261,.201,.462)*impact
				p.palms[1].x = lerpf(p.palms[1].x,.04,impact)
				p.chest.y += .238*impact
		"upper","rise":
			var steam := move=="rise"
			p.hip.y += (.116 if steam else .06)*impact-.142*load_up
			p.chest.x -= (.58 if steam else .29)*impact
			p.wrists[1].y -= .119*load_up
			p.wrists[1].z += .105*load_up
			y += (.208 if steam else .0)+live*(.348 if steam else .385)
			pitch = 1.22+.54*live
			roll = .94
			p.aim = (.38 if steam else .19)*impact
			if steam:
				p.wrists[0].y += .54*impact
				p.tablet = .57*impact
		"slide","recall":
			var back := move=="recall"
			p.hip.y -= .217*impact
			p.chest.x += .307*impact
			p.chest.z += .19*impact
			p.aim = -.21*impact
			pitch = .06 if back else -.25
			roll = -1.01 if back else 1.39
			p.tablet = .34*impact
			p.wrists[0].y += .231*impact
			if back:
				p.wrists[1].z += .315*load_up
				reach = .243
				y += .155
				p.grip += .71*impact
		"seal":
			p.hip.y -= .102*impact
			p.chest.y += .243*impact
			swing = -.205+.31*live
			roll = -.84
			p.tablet = -.26*impact
		"release","ninth":
			var last := move=="ninth"
			var raised: bool = f.power==2
			p.wrists[0] += Vector3(.073,.275,.102)*load_up
			p.wrists[1] += Vector3(.335,.292,.111)*load_up
			p.look.x += .237*load_up
			p.tablet = .45*load_up-.24*impact
			p.chest.x -= (.36 if last else .15)*load_up
			if raised:
				y += .39+.34*live
				pitch = 1.71
				p.wrists[1].y -= .264*load_up
				p.aim = .16*impact
			if last:
				p.arm_guide = -220.0 + 215.0*impact
				p.chest.y -= .51*impact
				p.wrists[0] += Vector3(-.085,.224,.869)*impact
				p.wrists[0].y += .21*sin(PI*impact)
				p.palms[0].z += .386*impact
				p.hip.y += .069*impact
				roll = 1.01
				y += .215
		"super":
			var beat := maxi(0,f.combo-1) if f.connected else 0
			var alt := float(beat%2)
			p.hip.y -= .091*load_up
			p.chest.y += .28*_s*alt*impact
			if _oath:
				y += -.26*alt+.071*minf(beat,2)
				extension = .409-.211*alt+.125*minf(beat,2)+.08*power
				pitch = -.32*alt+.113*minf(beat,2)
				# The free hand checks the ribs between alternating blows.
				p.wrists[1] += Vector3(.145,.26,.284)*alt*impact
			else:
				swing = .17*cos(beat*2.3)
				y += .232*sin(beat*2.3)
				roll += (alt-.5)*1.57
				p.wrists[0] += Vector3(.12,.198,.14)*alt*impact
				if f.stock==9:
					# Duel skips to duration-10 on the eighth beat.
					var save := 1.0-smoothstep(float(f.duration()-10),float(f.duration()),t)
					p.wrists[0] += Vector3(.12,.23,.156)*save
					p.wrists[1] += Vector3(.29,.22,.053)*save
					p.tablet = .46*save
					p.look.x += .154*save
					p.grip = .86*save+.21
	# Depth limit at point blank. Do not lengthen a human arm to a projectile's range.
	cut = 1.0-smoothstep(.86,1.56,gap)
	if move in ["slide","recall","ninth","release"]: cut = 0
	if blocked: extension *= .72
	var retract := (.455 if _oath else .032)*cut
	if not _oath and move in ["light","upper","seal","super","air"]:
		var press := (1.0-cut)*impact
		p.hip.z += (.236 if move!="air" else .101)*press
		p.chest.x += .16*press
		p.chest.y += .144*press
		p.shrug += .127*press
		# Roll off the rear toe, without pulling the supporting leg beyond reach.
		var toe_roll := press
		if move=="super": toe_roll*=smoothstep(.75,1.0,(t+1.0)/wind)
		p.boots[0].x += .42*toe_roll
		p.ankles[0] += Vector3(0,.084,.035)*toe_roll
	p.hip.z -= ((.17 if move=="light" else .204) if _oath else .04)*cut*impact
	p.chest.x -= (.21 if _oath else .044)*cut*impact
	p.chest.y += (.225 if _oath else .075)*_s*cut*impact
	p.spring += (extension*(1.0-cut)-(.058 if move!="light" else 0.0)*cut)*impact
	if _oath:
		p.max_tip = (float(data[3])+.25*ex-.108)*impact
		p.ankles[1].y += .0544*impact
		p.boots[1].x += .182*impact
	else:
		# The right arm leads without turning the jacket away from the camera.
		p.chest.y = lerpf(p.chest.y,-.416 if move!="ninth" else -.49,impact)
		p.look.y -= .09*impact
		p.shoulder_drive = .415*impact
		azimuth = -.38
		roll -= .57
	if move=="heavy" or move=="counter":
		# Keep the loaded rear hip while block pushback separates the pair.
		# Using the live gap alone would close the elbow on the bracer again.
		var clearance := gap
		if blocked and move=="heavy":
			clearance -= .45*(1.0-pow(.83,maxf(0.0,t-wind)))
		var charge_weight := (1.0-smoothstep(.91,1.54,clearance))*smoothstep(-3.9,3.4,t)
		if move=="counter":
			charge_weight = .85*(1.0-smoothstep(1.16,1.72,clearance))*smoothstep(-.8,wind,t)
			# Lean onto the rear hip while the bracer is cocked.
			charge_weight += .58*(1.0-smoothstep(1.47,1.90,clearance))*(1.0-smoothstep(.0,wind,t))
		p.inside = charge_weight*(1.0-smoothstep(.58,1.0,recovery))
	p.striking = impact
	if _oath and move=="break" and f.enhanced and f.power>0:
		# Roll around the moving piston. Grip, coil and socket rotate
		# together, after the elbow and fixed housing have been solved.
		p.barrel_roll = -PI*.5*impact*smoothstep(1.91,2.39,gap)
	p.palms[_lead] = p.palms[_lead].lerp(Vector3(pitch,azimuth,roll),impact)
	if move=="upper":
		# Cover the last step with the drive from the rear boot. Stay
		# compact at throw range and open into the upward arc after contact.
		var lunge := (1.0-cut)*impact
		# Bend the elbow under the palm, then roll upward through
		# the active window. One arc on both sides of the hit boundary.
		if not _oath:
			p.palms[1].x += (.152-.11*live)*lunge
			p.hip.z -= (.008+.076*live)*lunge
			reach -= (.12+.03*live)*lunge
			y -= 0.057*lunge*(1.0-live)
		p.hip.z += .083*lunge
		p.chest.x += (.431-.23*live)*lunge
		p.chest.y += .193*lunge
		p.shoulder_drive += .168*lunge
		p.ankles[0].z += .074*lunge
		y += .066*lunge
		pitch -= .34*lunge*(1-live)
	var offset := (.36+p.spring if _oath else .094)*sin(pitch)
	var height := y-(p.hip.y+(.581 if _oath else .466))-offset
	var target := Vector3(-.144*_s+swing,height,reach-retract)
	p.wrists[_lead] = p.wrists[_lead].lerp(target,impact)
	p.wrists[_lead].z += p.recoil-.091*rebound
	if not _oath and move in ["slide","recall"]:
		# Sweep outside the knee before dropping. Slide sends the palm
		# forward, recall cups it back alongside the outer seam.
		var back := move=="recall"
		var ready := Vector3(-.078,-.087,.438)
		var coil := Vector3(-.16,-.134,.525 if back else .313)
		var low := Vector3(-.219,-.314,.245) if back else Vector3(-.246,-.366,.438)
		p.wrists[1] = ready.lerp(coil,load_up).lerp(low,impact)
		p.wrists[1].x -= .074*sin(PI*impact)
		p.wrists[1].z += .065*follow-.043*rebound
		p.palms[1].y += .25*impact
		p.flare += .98

func _signal(p: Pose,f,load_up: float,impact: float,ex: float) -> void:
	var k := impact
	p.hip.z -= .145*k
	p.chest.x -= .24*k
	p.chest.y += .42*_s*k
	p.jaw = .11+.21*k
	if f.move=="bank":
		var high := float(f.power==2)
		p.wrists[0] += Vector3(.06,.238,.107)*k
		p.wrists[1] += Vector3(.31,.12+.137*high,-.038)*k
		p.look.x += .335*k
		p.tablet = (-.19-.35*high)*k
		p.grip += .59*k
		return
	if f.move=="parry":
		p.wrists[0] += Vector3(-.178,.162,-.052)*k
		p.wrists[1] += Vector3(.16,.395,.215)*k
		p.palms[0].x += .61*k
		p.hip.y -= (.04+.048*ex)*k
		p.spring = -.044*k
		return
	# Four promises: cock the spring, point forward, hook back, cross guard.
	var vow := int(f.oath)
	if f.move=="pledge":
		p.wrists[0] += Vector3(-.155,.471,-.08)*k
		p.wrists[1] += Vector3(.124,.587,.101)*k
		p.palms[0].x += .84*k
		p.look.x -= .32*k
		p.spring = .104*k
		p.skew = .67
	else:
		p.wrists[0] += [Vector3(-.165,.23,-.117),Vector3(-.13,.05,.155),Vector3(.092,.27,-.28),Vector3(-.241,.121,-.05)][vow]*k
		# The common wind-up already pulls the trailing arm back .272 m.
		# Keep the hook outside the shoulder and forward of the IK pole.
		p.wrists[1] += [Vector3(.338,.246,.229),Vector3(-.113,-.061,.167),Vector3(-.075,.44,.238),Vector3(.26,.456,.095)][vow]*k
		p.palms[0].x += [.69,-.49,.98,.44][vow]*k
		p.spring = -.041*load_up+.046*k
		p.brow += .7*k

func _rot(v: Vector3) -> Basis:
	return Basis(Y,v.y)*Basis(X,v.x)*Basis(Z,v.z)

func _joint(i: int) -> Vector3:
	return _world[_parent[i]] * _local[i].origin

# Author in model space, write parent-relative quaternions. The scratch
# transforms avoid a forced Skeleton3D hierarchy rebuild per joint.
func _drive(i: int, rot: Basis, origin: Vector3) -> void:
	var basis := rot * _bind[i].basis
	_world[i] = Transform3D(basis,origin)
	var local := _world[_parent[i]].basis.transposed()*basis
	_sk.set_bone_pose_rotation(i,local.get_rotation_quaternion().normalized())

func _fk(key: String, rot: Basis) -> void:
	var i: int = _id[key]
	_drive(i,rot,_joint(i))

func _delta(key: String, angles: Vector3, shift := Vector3.ZERO) -> void:
	var i: int = _id[key]
	var rest := _local[i]
	_sk.set_bone_pose_rotation(i,(rest.basis*_rot(angles)).get_rotation_quaternion().normalized())
	_sk.set_bone_pose_position(i,rest.origin+rest.basis*shift)

func _two(a: int,b: int,c: int,goal: Vector3,pole: Vector3,extra := 0.0) -> void:
	var start := _joint(a)
	var length_a := _reach[b]
	var length_b := _reach[c]+extra
	var dir := (goal-start).normalized()
	var distance := clampf(start.distance_to(goal),absf(length_a-length_b)+.022,length_a+length_b-.003)
	var along := .5*(distance+(length_a*length_a-length_b*length_b)/distance)
	var side := (pole-dir*dir.dot(pole)).normalized()
	var elbow := start + dir*along + side*sqrt(maxf(0,length_a*length_a-along*along))
	var upper := (elbow-start).normalized()
	var lower := (start+dir*distance-elbow).normalized()
	_drive(a,Basis(Quaternion(_bind[a].basis.y,upper)),start)
	# Route the forearm swing through forward. A direct shortest arc flips
	# near the antipode when a bent wrist travels past the cheek.
	var mid := Z if absf(_bind[b].basis.y.x) > .42 else -Y
	var swing := Quaternion(mid,lower)*Quaternion(_bind[b].basis.y,mid)
	_drive(b,Basis(swing.normalized()),elbow)

# Skin rotations (pose * inverse rest), not absolute bone frames.
# Transport roll from both ends. This also avoids the 180-degree
# ambiguity of extracting the shortest local wrist quaternion.
func _carry(r: Basis, local_axis: Vector3, target: Vector3) -> Basis:
	var source := (r*local_axis).normalized()
	var axis := source.cross(target)
	var length := axis.length()
	if length<0.000001:
		if source.dot(target)>0.0: return r
		return Basis((r*local_axis.cross(Z)).normalized(),PI)*r
	return Basis(axis/length,atan2(length,source.dot(target)))*r

func _roll(a: Basis,b: Basis,rest: Vector3,axis: Vector3) -> float:
	var ref := rest.cross(Z).normalized()
	var u := a*ref
	var v := b*ref
	return atan2(axis.dot(u.cross(v)),u.dot(v))

func _room(a: Basis,b: Basis) -> float:
	var r := a.transposed()*b
	return maxf(.25,pow(clampf(.25*(1.0+r.x.x+r.y.y+r.z.z),0.0,1.0),.625))

func _share(upper: int,fore: int,hand: int,wrist: Basis,left: bool,guide: float) -> void:
	var shoulder := _world[upper].origin
	var elbow := _world[fore].origin
	var u := _world[upper].basis.y.normalized()
	var f := _world[fore].basis.y.normalized()
	var rest_u := _bind[upper].basis.y.normalized()
	var rest_f := _bind[fore].basis.y.normalized()
	var clav := _parent[upper]
	var base := _world[clav].basis*_bind[clav].basis.transposed()
	var near := _carry(base,rest_u,u)
	var mid := _carry(near,rest_f,f)
	var far := _carry(wrist*_bind[hand].basis.transposed(),rest_f,f)
	var turn := _roll(mid,far,rest_f,f)
	# Choose the anatomical branch in model space. Reset, frame seeking,
	# repeated contact probes and both mirrored seats get identical rolls.
	var center := deg_to_rad((-105.0 if left else 50.0) if _oath else (guide if left else -208.0))
	turn = center + wrapf(turn-center,-PI,PI)
	var a := 1.2*_room(base,near)
	var b := _room(near,mid)
	var c := .42*_room(far,wrist*_bind[hand].basis.transposed())
	if not _oath and not left:
		# Allow a straighter wrist to carry more of a deep elbow curl.
		var curl := smoothstep(1.65,4.35,absf(turn))
		c *= 1.0+.87*curl
		b *= 1.0-.095*curl
	if _oath and left:
		a=1.65
		b=.8
		c=.13
	var arm := Basis(u,turn*a/(a+b+c))*near
	var lower := Basis(f,-turn*c/(a+b+c))*far
	_drive(upper,arm,shoulder)
	_drive(fore,lower,elbow)

func _solve(p: Pose) -> void:
	var pelvis: int = _id["pelvis"]
	var hips := _rot(p.pelvis)
	# Lower the hips before IK rather than dragging either planted foot.
	for i in 2:
		if i == p.leg_free: continue
		var side: String = SIDES[i]
		var hip := hips*(_bind[_id["thigh"+side]].origin-_bind[pelvis].origin)
		var d := p.ankles[i] - p.hip - hip
		var limit := _reach[_id["shin"+side]]+_reach[_id["foot"+side]]-.006
		var vertical := sqrt(maxf(.035,limit*limit-d.x*d.x-d.z*d.z))
		p.hip.y = minf(p.hip.y,p.ankles[i].y-hip.y+vertical)
	# Load the rear leg, open the chest and float the shoulder back. Keep the
	# original pre-IK wrist goal, then let both legs solve to the same pins.
	var saved := Vector3.ZERO
	if p.inside>0.0:
		_drive(pelvis,hips,p.hip)
		_fk("spine",_rot(p.pelvis.lerp(p.chest,.54)))
		var before := _rot(p.chest)
		_fk("chest",before)
		var wind := p.shrug+p.shoulder_drive
		_fk("clavicle.L",before*Basis(Y,-wind)*Basis(Z,absf(wind)*.43))
		saved = _joint(_id["upper_arm.L"])
		p.hip -= (Basis(Y,-TURN)*X)*(.163*p.inside)
		p.pelvis.x -= .125*p.inside
		p.chest.x -= .46*p.inside
		p.chest.y += .30*p.inside
		hips = _rot(p.pelvis)
		for i in 2:
			var hip := hips*(_bind[_id["thigh"+SIDES[i]]].origin-_bind[pelvis].origin)
			var d := p.ankles[i]-p.hip-hip
			var limit := _reach[_id["shin"+SIDES[i]]]+_reach[_id["foot"+SIDES[i]] ]-.006
			p.hip.y = minf(p.hip.y,p.ankles[i].y-hip.y+sqrt(maxf(.035,limit*limit-d.x*d.x-d.z*d.z)))

	_sk.set_bone_pose_position(pelvis,_world[_parent[pelvis]].affine_inverse()*p.hip)
	_drive(pelvis,hips,p.hip)
	_fk("spine",_rot(p.pelvis.lerp(p.chest,.54)))
	var torso := _rot(p.chest)
	_fk("chest",torso)
	_fk("neck",_rot(p.chest.lerp(p.look,.55)))
	_fk("head",_rot(p.look))
	for i in 2:
		var suffix: String = SIDES[i]
		var sign_side := 1.0 if i == 0 else -1.0
		var knee := Vector3((.33 if i==_lead else .81)*sign_side,.07,1.0).lerp(Vector3(.24*sign_side,1.0,.14),p.floor_weight)
		_two(_id["thigh"+suffix],_id["shin"+suffix],_id["foot"+suffix],p.ankles[i],knee)
		_fk("foot"+suffix,_rot(p.boots[i]))
		var drive := p.shrug+p.shoulder_drive if i==_lead else -.38*p.shrug
		_fk("clavicle"+suffix,torso*Basis(Y,-sign_side*drive)*Basis(Z,sign_side*absf(drive)*.43))
		var upper: int = _id["upper_arm"+suffix]
		var shoulder := _joint(upper)
		var pole := Vector3(sign_side*(.61+p.flare*.36),-.95,-.43)
		if not _oath and i==0: pole = Vector3(.36,-1.0,-.065)
		pole = pole.lerp(Vector3(sign_side,.17,-.27),p.floor_weight)
		var hand: int = _id["hand"+suffix]
		var angles := p.palms[i]
		var axis := Basis(Y,angles.y)*Basis(X,PI*.5-angles.x)
		if _oath: axis = axis*Basis(Y,PI)
		var wrist := axis*Basis(Y,angles.z)
		var fore: int = _id["forearm"+suffix]
		var goal := shoulder+p.wrists[i]
		if i==1:
			goal = goal.lerp(p.from_hand,p.blend)
			p.hand_target = goal
		if _oath and i==0:
			# The barrel, coil and mitt are a telescoping rigid line. Solve the
			# full chain to its impact socket so the coil cannot hinge sideways.
			var barrel := _bind[_id["fist_socket.L"]].origin.distance_to(_bind[hand].origin)+p.spring
			if p.inside>0.0:
				goal = saved+p.wrists[i]
				pole += Vector3(.52,.22,0.0)*p.inside
			# The rising barrel otherwise passes close to the negative
			# elbow pole and swings the arm across its axis.
			pole += Vector3(.45,0,.19)*p.lift_arc
			var tip := goal+wrist.y*barrel
			# Cancel the authored camera cheat at the end of a straight.
			# The socket should travel through the opponent's depth plane.
			var forward := Basis(Y,-TURN)*Z
			tip += forward*(p.contact_depth-tip.dot(forward))*p.striking
			var line := Basis(Y,-TURN)*X
			if p.catch_pose>0.0:
				# Fold around a high guard proportional to the arm span.
				# Keep the small beat from the original wrist in the vertical arc.
				var span := _reach[fore]+_reach[hand]
				var guard := (line*lerpf(.60,.49,p.catch_pose)+forward*lerpf(.35,.18,p.catch_pose))*span
				guard.y = tip.y+span*(.085+.32*(1.0-p.catch_pose))
				tip = tip.lerp(guard,p.catch_pose)
			# Move the mitt in depth, with no translation of either root.
			# Give the clasped shoulder enough room to rotate the bracer.
			if p.guard_lane>0.0:
				tip += forward*(-.20-tip.dot(forward))*p.guard_lane
			if p.cover>0.0:
				tip += forward*(-0.66-tip.dot(forward))*p.cover
			var natural := tip.dot(line)
			var end := minf(p.stop,maxf(natural,p.max_tip))
			tip += line*(end-natural)
			# Compress the spring before drawing back the elbow. An extended
			# tube must never run through the other fighter at point blank.
			var arm_length := _reach[fore]+_reach[hand]
			var min_barrel := tip.distance_to(shoulder)-arm_length+.006
			barrel = clampf(maxf(min_barrel,barrel+minf(0,end-natural)),.30,1.36)
			# A compact spring can put the target too close to the shoulder.
			# Float the clavicle back around its root; the impact target and
			# the barrel centreline stay in the same IK solve.
			var root := _parent[upper]
			var link := _world[root]
			var lever := shoulder-link.origin
			var aim := tip-link.origin
			var distal := _reach[hand]+barrel
			var proximal := _reach[fore]
			var guard_sq := distal*distal+proximal*proximal-2.0*distal*proximal*cos(.86+.96*p.inside)
			var deficit := guard_sq-shoulder.distance_squared_to(tip)
			if deficit>-.025:
				var radial := Vector2(lever.x,lever.z)
				var all := Vector2(aim.x,aim.z)
				var scale := maxf(.0001,2.0*radial.length()*all.length())
				var turn := atan2(radial.cross(all),radial.dot(all))
				var need := acos(clampf((lever.length_squared()+aim.length_squared()-guard_sq-2.0*lever.y*aim.y)/scale,-1,1))
				var yield_back := clampf(need-turn,0.0,1.09+.24*p.inside)*smoothstep(-.025,.035,deficit)
				var swing := Basis(Y,yield_back)*link.basis*_bind[root].basis.transposed()
				_drive(root,swing,link.origin)
				shoulder = _joint(upper)
			p.spring = barrel-.36
			_two(upper,fore,hand,tip,pole,barrel)
			var along := _world[fore].basis.y
			wrist = Basis(Quaternion(wrist.y,along))*wrist
		else:
			_two(upper,fore,hand,goal,pole)
		var anchor := _joint(hand)
		if not _oath:
			# The broad palm and the forearm have one shared inset pivot.
			# Solve to the proximal side of the flexed carpal arc. Counter
			# translate the hand in the resulting parent frame below.
			var palm_frame := wrist*_bind[hand].basis.transposed()
			var f := _world[fore].basis.y.normalized()
			# The palm and prop centres lie on the same bind-space normal.
			# Pivot the whole grip in that plane. Release the elbow first,
			# then solve the small residual arc around the new wrist.
			var normal_axis := (palm_frame*Z).normalized()
			var arm_axis := palm_frame*_bind[fore].basis.y
			var skew := arm_axis.cross(f).dot(normal_axis)
			var flex := 1.0-clampf(f.dot(arm_axis),-1,1)
			var pivot := anchor+palm_frame*(_bind[_id["palm_socket"+suffix]].origin-_bind[hand].origin)
			var arc := .76*skew*smoothstep(.29,1.17,flex)
			var hinge := Basis(normal_axis,arc)
			anchor = pivot+hinge*(anchor-pivot)
			wrist = hinge*wrist
			palm_frame = hinge*palm_frame
			_two(upper,fore,hand,anchor,pole)
			f = _world[fore].basis.y.normalized()
			var bend := 1.0-clampf(f.dot(palm_frame*_bind[fore].basis.y),-1,1)
			var advance := (f+wrist.y).normalized()*.031*maxf(0,bend-.14)
			if i==0:
				var normal := palm_frame*Z
				advance += normal*maxf(0.0,.012*bend-.071*p.tablet+.006)
			# Constrain the projected length after the elbow turns.
			for pass_index in 3:
				var direction := _world[fore].basis.y.normalized()
				var offset := direction*_reach[hand]+advance
				var slack := .009
				var diff := offset.length()-_reach[hand]-slack
				if diff>0.0:
					advance -= direction*diff
				_two(upper,fore,hand,anchor-advance,pole)
		_share(upper,fore,hand,wrist,i==0,p.arm_guide)
		if not _oath:
			_sk.set_bone_pose_position(hand,_world[fore].affine_inverse()*anchor)
		if _oath and i==0 and p.barrel_roll!=0.0:
			wrist = wrist*Basis(Y,p.barrel_roll)
		_drive(hand,wrist*_bind[hand].basis.transposed(),anchor)
		var curl := clampf(p.grip,0,1)
		_delta("fingers"+suffix,X*(.13*curl if _oath else .6*curl))
		_delta("thumb"+suffix,Vector3(.08*curl,.05*sign_side,.19*curl*sign_side))
	if _oath:
		_delta("glove.L",Vector3.ZERO,Y*p.spring)
	else:
		_delta("prop_socket.L",Vector3(0,p.tablet,.02*p.tablet))

func _face(p: Pose) -> void:
	_delta("jaw",-X*.24*clampf(p.jaw,-.42,1))
	for i in 2:
		var suffix: String = SIDES[i]
		var s := 1.0 if i==0 else -1.0
		_delta("lid"+suffix,Vector3.ZERO,-Y*(.032*p.blink))
		_delta("brow"+suffix,Vector3(0,0,.09*s*p.brow),Y*(.015*clampf(p.brow+s*p.skew,-1,1)))
		# Eyes point along bone +Y (model +Z), bone +Z points up.
		_delta("eye"+suffix,Vector3(clampf(.54*p.look.x+p.aim,-.24,.24),0,clampf(.66*p.look.y+.021*s,-.25,.25)))
		_delta("hair"+suffix,Vector3(p.hair,0,-s*p.hair*.39))

