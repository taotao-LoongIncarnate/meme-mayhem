extends RefCounted
const Body := preload("res://visual/body.gd")
const D := preload("res://combat/duel.gd")

func capture(root: Node) -> bool:
	var result := {}
	for guard in [false,true]:
		var pair := [D.Fighter.new("oath",0), D.Fighter.new("echo",1)]
		if guard:
			pair[0].x = -0.58
			pair[0].state = "break"
			pair[0].move = "break"
			pair[0].power = 5
			pair[0].frame = 12
			pair[0].connected = true
			pair[1].x = 1.23
			pair[1].state = "block"
			pair[1].hp = 98
			pair[1].flash = 4
		var mark := "guard" if guard else "opening"
		result[mark] = {}
		for f in pair:
			var actor := Body.new()
			root.add_child(actor)
			if not actor.setup(f.id):
				actor.free()
				return false
			actor.reset_pose(pair)
			actor.show_pose(f,1.0/60.0)
			var sk := actor.skeleton
			var skin := actor.meshes[0].skin
			var map := {}
			for k in skin.get_bind_count():
				var j := skin.get_bind_bone(k)
				var bone := skin.get_bind_name(k)
				if bone != &"": j=sk.find_bone(bone)
				if j<0: return false
				var m := sk.global_transform * sk.get_bone_global_pose(j) * skin.get_bind_pose(k)
				if not m.is_finite(): return false
				var cols := []
				for pt in [m.basis.x,m.basis.y,m.basis.z,m.origin]:
					cols.append([pt.x,pt.y,pt.z])
				map[String(sk.get_bone_name(j))] = cols
			print("POSE ",mark," ",f.id," binds=",map.size()," head=",actor.socket("head"))
			result[mark][f.id]=map
			actor.free()
	var file := FileAccess.open("user://pose.json",FileAccess.WRITE)
	if not file: return false
	file.store_string(JSON.stringify(result,"",true,true))
	file.close()
	return true
