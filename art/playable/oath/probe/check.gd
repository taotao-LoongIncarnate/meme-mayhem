extends SceneTree

var failures := 0
func check(ok: bool, what: String):
    if not ok:
        print("FAIL ", what)
        failures += 1

func _initialize():
    call_deferred("test")

func test():
    if DisplayServer.get_name() != "headless" or AudioServer.get_driver_name() != "Dummy" or Engine.max_fps != 60:
        quit(2)
        return
    var args = OS.get_cmdline_user_args()
    var file = ProjectSettings.globalize_path("res://").path_join("../oath.glb")
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    if doc.append_from_file(file,state) != OK:
        quit(3)
        return
    var instance = doc.generate_scene(state)
    var actor := Node3D.new()
    root.add_child(actor)
    actor.add_child(instance)
    var skeleton: Skeleton3D = instance.find_children("*","Skeleton3D",true,false)[0]
    var geo: MeshInstance3D = instance.find_children("*","MeshInstance3D",true,false)[0]
    check(skeleton.get_bone_count()==45 and geo.skin != null,"skin")
    var surfaces = geo.mesh.get_surface_count()
    check(surfaces == 7,"surfaces")
    var tex_count:=0
    var triangles:=0
    for i in surfaces:
        var mat = geo.mesh.surface_get_material(i)
        var data = geo.mesh.surface_get_arrays(i)
        triangles+=data[Mesh.ARRAY_INDEX].size()/3
        check(mat.vertex_color_use_as_albedo and data[Mesh.ARRAY_COLOR]!=null,"COLOR_0")
        check(data[Mesh.ARRAY_BONES]!=null and data[Mesh.ARRAY_WEIGHTS]!=null,"skinning")
        if mat.albedo_texture != null: tex_count+=1
        print(mat.resource_name, " color=",mat.vertex_color_use_as_albedo," texture=",mat.albedo_texture!=null," roughness=",mat.roughness," metal=",mat.metallic)
    check(tex_count==6,"embedded PBR maps")
    var driver=load(args[0]).new()
    check(driver.setup(skeleton),"joint names")
    var points={}
    for facing in [-1,1]:
        actor.scale=Vector3(facing,1,1)
        instance.rotation.y=PI*.445
        driver.reset()
        var tip=driver.socket_world("fist_socket.L").origin
        var cuff=driver.socket_world("forearm.L").origin
        for extension in [.04,.12,.18,.24,.0]:
            driver.spring(extension)
            var p=driver.socket_world("fist_socket.L").origin
            check(abs(tip.distance_to(p)-extension)<.00001,"spring displacement")
            check(cuff.distance_to(driver.socket_world("forearm.L").origin)<.00001,"stationary casing")
            if extension==.24:points[facing]=p
            print("face=",facing," extension=",extension," socket=",p)
        var lid=driver.socket_world("lid.R").origin
        driver.expression(.55,.65,.35,Quaternion(Vector3.RIGHT,.03))
        check(driver.socket_world("lid.R").origin.y<lid.y-.015,"eyelid travel")
        driver.reset()
    check(points[1].distance_to(points[-1]*Vector3(-1,1,1))<.00001,"mirror")
    print("bones=",skeleton.get_bone_count()," triangles=",triangles," surfaces=",surfaces," textures=",tex_count," failures=",failures)
    actor.free()
    quit(1 if failures else 0)
