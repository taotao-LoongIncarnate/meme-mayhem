extends SceneTree
const Motion = preload("res://fighter_motion.gd")
const Duel = preload("res://combat/duel.gd")
func _initialize():
 call_deferred("check_echo")

func xyz(p):
 return [p.x,p.y,p.z]

func check_echo():
 var doc=GLTFDocument.new()
 var state=GLTFState.new()
 if doc.append_from_file(ProjectSettings.globalize_path("res://../../echo_v12/bearing/echo.glb"),state)!=OK:
  quit(2)
  return
 var scene=doc.generate_scene(state)
 root.add_child(scene)
 var sk=scene.find_children("*","Skeleton3D",true,false)[0]
 if sk.get_bone_count()!=45:
  quit(3)
  return
 print("Skeleton ", sk.get_bone_count())
 for obj in scene.find_children("*","MeshInstance3D",true,false):
  print("Surfaces ",obj.mesh.get_surface_count())
  for i in obj.mesh.get_surface_count():
   var mat=obj.mesh.surface_get_material(i)
   if not mat.vertex_color_use_as_albedo or (mat.resource_name=="echo.Canvas" and mat.albedo_texture==null):
    quit(4)
    return
   print(mat.resource_name," paint ",mat.vertex_color_use_as_albedo," tex ",mat.albedo_texture!=null," transparency ",mat.transparency)
 var driver=Motion.new()
 driver.setup(sk,"echo")
 var data={}
 var keys=["idle","guard","seal","light","release","ninth","upper","rise","bank","slide","sweep","super","throw","recall","air","blink","hit","block","lowguard","ko","crouch","turn","turnHit","close","wide","half"]
 for key in keys:
  var flip=key in ["turn","turnHit"]
  var f=Duel.Fighter.new("echo",0 if flip else 1)
  f.state={"blink":"idle","half":"idle","turn":"guard","turnHit":"hit","close":"idle","wide":"idle"}.get(key,key)
  f.move=key if Duel.MOVES.has(key) else ""
  f.frame=Duel.MOVES[key][0] if Duel.MOVES.has(key) else {"blink":89,"half":88,"hit":1,"turnHit":1,"ko":22,"guard":8,"turn":8}.get(key,0)
  if f.state in ["hit","block"]:
   f.stun=14
   f.push=.24
  driver.apply_pose(f,0,4.10 if key=="idle" else 1.75)
  if key in ["close","wide"]:
   var p=Motion.Pose.new()
   p.brow=-1.0 if key=="close" else 1.0
   p.jaw=-.42 if key=="close" else 1.0
   p.blink=1.0 if key=="close" else 0.0
   p.look=Vector3(-.6,.6,0) if key=="close" else Vector3(.6,-.6,0)
   driver._face(p)
  var output={}
  for i in sk.get_bone_count():
   var t=sk.get_bone_global_pose(i)*sk.get_bone_global_rest(i).affine_inverse()
   var name=String(sk.get_bone_name(i)).replace("_L",".L").replace("_R",".R")
   output[name]=[xyz(t.basis.x),xyz(t.basis.y),xyz(t.basis.z),xyz(t.origin)]
  data[key]=output
 var dest=FileAccess.open("res://../live_motion.json",FileAccess.WRITE)
 dest.store_string(JSON.stringify(data))
 dest.close()
 print("Sampled ",len(data)," poses")
 quit()

