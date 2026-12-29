extends Node3D
## The game owns world motion. The motion module owns poses in skeleton space.
const D = preload("res://combat/duel.gd")
const ROLES := ["oath", "echo"]
const MOTION := "res://visual/fighter_motion.gd"
const CORE := ["root","pelvis","spine","chest","neck","head","jaw","pack_socket","belt_socket"]
const SIDED := ["clavicle","upper_arm","forearm","hand","palm_socket","prop_socket","glove","fist_socket","thigh","shin","foot","toe","eye","lid","brow","hair","thumb","fingers"]
const TURN := PI * 0.445
const MODEL := "res://fighters/%s.glb"

var root: Node3D
var imported: Node3D
var skeleton: Skeleton3D
var meshes: Array[MeshInstance3D] = []
var bones: Dictionary = {}
var motion
var role := ""
var error := ""
var pair := []
var shadow
var _finish
var _face := 1
var finish := preload("res://visual/fighter_material.gd").new()
var reduce_flash := false

static func missing() -> PackedStringArray:
	var absent := PackedStringArray()
	for name in [MODEL % "oath",MODEL % "echo",MOTION]:
		if not ResourceLoader.exists(name): absent.append(name)
	return absent

func _reject(reason: String) -> bool:
	error = role + " · " + reason
	return false

func setup(id: String) -> bool:
	role = id
	if not id in ROLES: return _reject("未知角色")
	var path := MODEL % role
	if not ResourceLoader.exists(path): return _reject("未找到 " + path)
	if not ResourceLoader.exists(MOTION): return _reject("未找到 " + MOTION)
	var packed := load(path) as PackedScene
	if not packed: return _reject("无法打开 " + path)
	var node := packed.instantiate()
	if not node is Node3D:
		if node: node.free()
		return _reject("无 3D 根节点")
	root = Node3D.new()
	root.name = "Facing"
	add_child(root)
	imported = node
	root.add_child(imported)
	imported.rotation.y = TURN
	# Compensate for the smaller silhouette and tucked stance in the
	# in-game composition. Keep the pivot on the soles, never on the hips.
	if role=="echo": imported.scale *= 1.10
	var rigs := imported.find_children("*","Skeleton3D",true,false)
	if rigs.size()!=1: return _reject("需要一套 Skeleton3D")
	skeleton = rigs[0]
	for anim in imported.find_children("*","AnimationPlayer",true,false):
		anim.stop()
		anim.active = false
	var required := CORE.duplicate()
	for stem in SIDED:
		for side in [".L",".R"]: required.append(stem+side)
	for bone in required:
		var i := skeleton.find_bone(bone)
		if i < 0: i = skeleton.find_bone(bone.replace(".","_"))
		if i < 0: return _reject("缺少骨骼 " + bone)
		bones[bone] = i
	var bindings := 0
	for child in imported.find_children("*","MeshInstance3D",true,false):
		var mi := child as MeshInstance3D
		if not mi.mesh or not mi.visible: continue
		meshes.append(mi)
		if mi.skin and mi.skin.get_bind_count()>0 and mi.get_node_or_null(mi.skeleton)==skeleton:
			for s in mi.mesh.get_surface_count():
				if mi.mesh.surface_get_format(s) & Mesh.ARRAY_FORMAT_WEIGHTS: bindings += 1
	if not bindings: return _reject("没有绑定到骨架的蒙皮网格")
	finish.setup(meshes,role)
	var script := load(MOTION) as Script
	if not script or not script.can_instantiate(): return _reject("无法载入动作模块")
	motion = script.new()
	if not motion or not motion.has_method("setup") or not motion.has_method("apply_pose"):
		return _reject("动作模块接口不完整")
	shadow=preload("res://visual/cast_shadow.gd").new()
	add_child(shadow)
	reset_pose([])
	return true

func reset_pose(fighters: Array):
	pair = fighters
	visible = true
	_finish = null
	skeleton.reset_bone_poses()
	motion.setup(skeleton,role)

func _tint(f):
	var alt:bool=f.index==1 and pair.size()==2 and pair[0].id==pair[1].id
	# Chip damage belongs to the guard surface. Never bleach the defender.
	var protected_pose:bool=f.state in ["block","guard","lowguard","parry"]
	finish.update(alt,0. if reduce_flash or protected_pose else clampf(f.flash*.25,0.,1.))

func socket(bone: String) -> Vector3:
	return skeleton.global_transform * skeleton.get_bone_global_pose(bones[bone]).origin

func weapon(move: String) -> Vector3:
	if move=="sweep":
		var l := socket("toe.L")
		var r := socket("toe.R")
		return l if (l.x-r.x)*_face > 0 else r
	if role=="echo" and move in ["slide","recall","bank","ninth"]: return socket("prop_socket.L")
	return socket("fist_socket.L" if role=="oath" else "palm_socket.R")

# Duel clears move on KO. Keep the confirmed attack pose without writing to Duel.
func hold_contact(f, attack: String):
	if not D.MOVES.has(attack) or attack in ["slide","recall"]: return
	_finish = D.Fighter.new(role,f.index)
	for prop in f.get_property_list():
		if prop.usage & PROPERTY_USAGE_SCRIPT_VARIABLE: _finish.set(prop.name,f.get(prop.name))
	_finish.state = attack
	_finish.move = attack
	_finish.frame = D.MOVES[attack][0]

func show_pose(f, dt: float):
	if not motion: return
	position.x = f.x
	root.position = Vector3(0,f.y,0)
	root.scale = Vector3(f.face,1,1)
	_face = f.face
	var gap := INF
	if pair.size()==2: gap = absf(pair[1-f.index].x-f.x)
	if f.state!="win" or f.frame>4: _finish = null
	motion.apply_pose(_finish if _finish != null else f,dt,gap)
	_tint(f)
	shadow.update(self,f)
