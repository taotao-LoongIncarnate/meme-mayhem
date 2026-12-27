extends SceneTree
var fails := 0
func _initialize():
	call_deferred("test")

func checked(ok:bool,msg:String):
	if not ok:
		fails+=1
		if fails<9: print("FAIL ",msg)

func v(a):
	return Vector3(a[0],a[2],-a[1])

func test():
	if DisplayServer.get_name()!="headless" or AudioServer.get_driver_name()!="Dummy" or Engine.max_fps!=60:
		quit(2)
		return
	for role in ["oath","echo"]:
		var data=JSON.parse_string(FileAccess.get_file_as_string(ProjectSettings.globalize_path("res://").path_join("../"+role+".json")))
		var gltf=GLTFDocument.new()
		var state=GLTFState.new()
		if gltf.append_from_file("res://"+role+".glb",state)!=OK:
			quit(3)
			return
		var scene=gltf.generate_scene(state)
		root.add_child(scene)
		var sk:Skeleton3D=scene.find_children("*","Skeleton3D",true,false)[0]
		print(role," ",sk.get_bone_count()," ",sk.get_bone_name(8)," ",sk.get_bone_name(19))
		var max_pos:=0.0
		var max_axis:=0.0
		var ids={}
		for key in data.bones:
			var index=sk.find_bone(key)
			if index<0:index=sk.find_bone(key.replace(".","_"))
			checked(index>=0,key)
			if index<0:continue
			ids[key]=index
			var b=data.bones[key]
			var m=sk.global_transform*sk.get_bone_global_rest(index)
			max_pos=maxf(max_pos,m.origin.distance_to(v(b.head)))
			for j in 3:max_axis=maxf(max_axis,m.basis[j].distance_to(v(b.axes[j])))
		print("REST ",role," pos=",max_pos," axes=",max_axis)
		checked(max_pos<.00002 and max_axis<.00002 and ids.size()==45,"rest and orientation")
		for key in ids:
			var parent=data.bones[key].parent
			checked(sk.get_bone_parent(ids[key])==(-1 if parent==null else ids[parent]),key+" parent")
		if ids.size()==45:
			var driver=load(ProjectSettings.globalize_path("res://").path_join("../rig_pose.gd")).new()
			checked(driver.setup(sk),"driver setup")
			driver.expression(1.0,1.0,1.0,Quaternion(Vector3.RIGHT,.1))
			checked(driver.socket_world("lid.L").origin.y<.001+v(data.bones["lid.L"].head).y-.032,"blink")
			checked(driver.socket_world("brow.L").origin.y>v(data.bones["brow.L"].head).y+.014,"brow")
			driver.reset()
			var report={}
			var actor=Node3D.new()
			root.add_child(actor)
			scene.reparent(actor,false)
			for face in [-1,1]:
				actor.scale=Vector3(face,1,1)
				scene.rotation.y=PI*.445
				sk.reset_bone_poses()
				var a=ids["glove.L"] if role=="oath" else ids["forearm.R"]
				var tip=ids["fist_socket.L"] if role=="oath" else ids["palm_socket.R"]
				var before=sk.global_transform*sk.get_bone_global_pose(tip).origin
				var rest=sk.get_bone_rest(a)
				if role=="oath":
					driver.spring(.24)
				else:
					driver.local_delta("forearm.R",Quaternion(Vector3.RIGHT,1.15))
				var after=driver.socket_world("fist_socket.L" if role=="oath" else "palm_socket.R").origin
				sk.reset_bone_poses()
				var back=sk.global_transform*sk.get_bone_global_pose(tip).origin
				checked(back.distance_to(before)<.00001 and before.distance_to(after)>.19,"tip motion/return")
				report[face]=after
				print("TIP ",role," face=",face," before=",before," after=",after," return=",back.distance_to(before))
			checked(report[1].distance_to(report[-1]*Vector3(-1,1,1))<.00001,"mirrored motion")
			actor.free()
		else:scene.free()
	print("GODOT failures=",fails)
	quit(1 if fails else 0)
