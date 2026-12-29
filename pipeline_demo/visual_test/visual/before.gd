extends Node3D

# Render-only rig. Never samples collisions or updates the simulation.
var root := Node3D.new()
var imported: Node3D
var player: AnimationPlayer
var clips := {}
var parts := {}
var materials := {}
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
	ink.albedo_color = Color(0.01,0.015,0.046,0.59)
	ink.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	disc.material = ink
	shadow.mesh = disc
	shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shadow.position.y = 0.018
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
	for pair in [["plate","f34627" if oath else "d6eff9"],["under","141b32"],["joint","344465"],["trim","ffac36" if oath else "12bcbc"],["light",accent.to_html()],["visor","090f1e"]]:
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(pair[1])
		m.roughness = 0.32
		m.metallic = 0.32
		if pair[0] == "light": m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		materials[pair[0]] = m
	for entry in [["chest","plate"],["spine","under"],["belt","trim"],["head","plate"],["glass","visor"],["eye","light"],["neck","joint"],["badge","light"],["mask","under"]]:
		_make(entry[0],entry[1])
	for i in ["a","b"]:
		for entry in [["thigh","under"],["shin","plate"],["boot","under"],["sole","trim"],["knee","joint"],["shoulder","plate"],["arm","under"],["elbow","joint"],["fore","plate"],["ring","light"],["fist","trim"],["knuckle","under"],["ear","trim"]]:
			_make(i+entry[0],entry[1])

func _make(key: String, mat: String):
	var p := MeshInstance3D.new()
	var m := SphereMesh.new()
	m.height = 1.0
	m.radius = 0.5
	m.radial_segments = 14
	m.rings = 8
	p.mesh = m
	p.material_override = materials[mat]
	root.add_child(p)
	parts[key] = p

func blob(key: String, at: Vector3, size: Vector3, angle := 0.0):
	var node = parts[key]
	node.transform = Transform3D(Basis(Vector3.BACK,angle).scaled_local(size),at)

func link(key: String, a: Vector3, b: Vector3, width: float, depth := 1.0):
	var diff := b-a
	parts[key].transform = Transform3D(Basis(Quaternion(Vector3.UP,diff.normalized())).scaled_local(Vector3(width,diff.length()+width*0.56,width*depth)),(a+b)*0.5)

func show_pose(f, dt: float):
	phase += dt
	position.x = f.x
	shadow.scale = Vector3(1.18,1,0.64) / (1.0 + 0.28*f.y)
	root.position = Vector3(0,f.y,0)
	root.scale = Vector3(f.face,1,1)
	var st: String = f.state
	var wind := 1.0
	var total: int = f.duration()
	if f.move != "": wind = float(preload("res://combat/duel.gd").MOVES[f.move][0])
	var frame := float(f.frame)
	var loadup := sin(PI*minf(1,frame/maxf(1.0,wind)))
	var strike := smoothstep(wind-3,wind,frame)*(1.0-smoothstep(wind+3,total-1,frame)) if f.move != "" else 0.0
	var down := smoothstep(0.0,29.0,frame) if st == "ko" else 0.0
	var duck := 1.0 if st in ["crouch","lowguard","sweep"] else 0.0
	var hurt := minf(1,f.stun/9.0) if st == "hit" else 0.0
	root.rotation.z = f.face * (down*1.48 + hurt*0.17)
	root.position.y += 0.23*down
	if imported:
		_model(f,st,strike,duck,down)
		return
	for key in ["plate","trim","under"]:
		var mat = materials[key]
		mat.emission_enabled = f.flash > 0 or f.enhanced and f.move != ""
		mat.emission = Color.WHITE*0.32 if f.flash > 0 else accent * 0.17
	var air := minf(1,f.y*4.0)
	var walking := st == "walk"
	var step := sin(float(f.walk_phase)) if walking else 0.0
	var bounce := 0.025*sin(phase*4.6) + 0.045*absf(step)
	var guard := st in ["block","guard","lowguard","parry"]
	var raised := st == "win"
	var heavy := st in ["heavy","rush","super","break","ninth"]
	var lunge := strike*(0.31 if heavy else 0.15) - 0.12*loadup
	var hip := Vector3(lunge*0.52,0.88+bounce-0.37*duck-0.08*loadup,0)
	var chest := hip+Vector3(0.06+lunge*0.55-0.17*hurt,0.48-0.05*duck,0)
	var head := chest+Vector3(0.065+0.07*duck-0.11*hurt,0.365-0.05*duck,0)
	link("spine",hip,chest,0.303,1.25)
	blob("belt",hip,Vector3(0.33,0.18,0.414))
	blob("chest",chest,Vector3(0.438,0.52,0.575),-0.24-lunge)
	link("neck",chest,head,0.196)
	blob("head",head,Vector3(0.366,0.415,0.359),-0.14)
	blob("mask",head+Vector3(0.092,-0.091,0),Vector3(0.224,0.175,0.298))
	blob("glass",head+Vector3(0.087,0.018,0),Vector3(0.29,0.194,0.367),-0.19)
	blob("eye",head+Vector3(0.138,0.017,0),Vector3(0.232,0.048,0.341),-0.18)
	blob("badge",chest+Vector3(0.204,0.032,0),Vector3(0.05,0.172,0.214),-0.25)
	for side in [-1,1]:
		var front: bool = side == 1
		var k := "a" if front else "b"
		var z: float = -side * 0.15 * f.face
		var stride: float = 0.32 + step*0.17 + 0.057*duck
		var lift := maxf(0,side*cos(float(f.walk_phase)))*0.143 if walking else 0.0
		var ankle := Vector3(side*stride,0.128+lift,z)
		ankle += Vector3(0.22*air,(0.36 if front else 0.15)*air,0)
		if st == "sweep" and front: ankle.x += strike*0.92
		var leg := hip+Vector3(0,-0.028,z)
		var knee := leg.lerp(ankle,0.49)+Vector3(0.13+0.16*duck+0.1*air,0.035,0)
		link(k+"thigh",leg,knee,0.258)
		blob(k+"knee",knee,Vector3.ONE*0.214)
		link(k+"shin",knee,ankle,0.199)
		blob(k+"boot",ankle+Vector3(0.055,-0.02,0),Vector3(0.37,0.217,0.203),-0.13)
		blob(k+"sole",ankle+Vector3(0.062,-0.089,0),Vector3(0.35,0.077,0.197))
		blob(k+"ear",head+Vector3(-0.03,0.0,z*1.13),Vector3(0.123,0.141,0.057))
		var active: bool = front != heavy or st in ["super","throw","release","ninth","vow"]
		var reach := strike if active and st != "sweep" else 0.0
		var shoulder := chest+Vector3(side*0.12+reach*0.11,0.057,z*1.67)
		var fist := chest+Vector3(0.59 if front else 0.265,0.146 if front else 0.19,z*1.56)
		fist.y += 0.04*sin(phase*5+side)
		if guard: fist = head+Vector3(0.29,0.035 if front else -0.086,z)
		if raised: fist = shoulder+Vector3(0.11 if front else -0.32,0.66,0)
		if active: fist.x -= loadup*0.26
		if hurt: fist += Vector3(-0.32,-0.45,0)*hurt
		var target := shoulder+Vector3(0.825 if heavy else 0.747,-0.09,z*-0.57)
		if st in ["rise","vow","upper","pledge"]: target += Vector3(-0.27,0.56,0)
		if st in ["slide","recall"]: target += Vector3(0.01,-0.48,0)
		if st == "light" and oath: target += Vector3(0.0,0.18*strike,z*1.4)
		if st in ["air","seal"]: target += Vector3(-0.14,-0.47,0)
		fist = fist.lerp(target,reach)
		var elbow := shoulder.lerp(fist,0.5)+Vector3(-0.093,-0.355,z*0.39)*(1.0-0.89*reach)
		blob(k+"shoulder",shoulder,Vector3.ONE*0.281)
		link(k+"arm",shoulder,elbow,0.177)
		blob(k+"elbow",elbow,Vector3.ONE*0.183)
		link(k+"fore",elbow,fist,0.221)
		blob(k+"ring",elbow.lerp(fist,0.71),Vector3.ONE*0.212)
		blob(k+"fist",fist,Vector3(0.246,0.244,0.231))
		blob(k+"knuckle",fist+Vector3(0.074,0.021,0),Vector3(0.141,0.18,0.216))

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
