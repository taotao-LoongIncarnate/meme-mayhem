extends SceneTree

var report := {
    "version": Engine.get_version_info().string, "meshes": 0, "surfaces": 0,
    "triangles": 0, "materials": [], "skeletons": [], "bound_meshes": 0,
    "animations": [], "errors": []
}
var bounds: AABB
var materials_seen := {}


func inspect_mesh(node: MeshInstance3D) -> void:
    var mesh := node.mesh
    if mesh == null or mesh.get_surface_count() == 0:
        report.errors.append("Empty mesh: " + str(node.name))
        return
    var box := node.global_transform * mesh.get_aabb()
    bounds = box if report.meshes == 0 else bounds.merge(box)
    report.meshes += 1
    var weighted := false
    for i in mesh.get_surface_count():
        report.surfaces += 1
        var mat := node.get_active_material(i)
        if mat and not materials_seen.has(mat):
            materials_seen[mat] = true
            report.materials.append(mat.resource_name)
        var arrays := mesh.surface_get_arrays(i)
        if arrays[Mesh.ARRAY_BONES] != null and arrays[Mesh.ARRAY_WEIGHTS] != null:
            weighted = true
        if mesh.surface_get_primitive_type(i) == Mesh.PRIMITIVE_TRIANGLES:
            var indices = arrays[Mesh.ARRAY_INDEX]
            var count: int = indices.size() if indices != null else arrays[Mesh.ARRAY_VERTEX].size()
            report.triangles += int(count / 3.0)
    if weighted:
        var skel := node.get_node_or_null(node.skeleton) as Skeleton3D
        if skel and skel.get_bone_count() > 0 and node.skin and node.skin.get_bind_count() > 0:
            report.bound_meshes += 1
        else:
            report.errors.append("Weighted mesh missing skeleton or skin binds: " + str(node.name))


func inspect_node(node: Node) -> void:
    if node is MeshInstance3D:
        inspect_mesh(node)
    if node is Skeleton3D:
        var bones := []
        for i in node.get_bone_count():
            bones.append(node.get_bone_name(i))
        report.skeletons.append({"name": node.name, "bones": bones, "count": bones.size()})
    if node is AnimationPlayer:
        for clip in node.get_animation_list():
            var anim: Animation = node.get_animation(clip)
            report.animations.append({"name": clip, "seconds": anim.length, "tracks": anim.get_track_count()})
    for child in node.get_children():
        inspect_node(child)


func _initialize() -> void:
    run.call_deferred()


func sample_clip(scene: Node, clip: String, names: PackedStringArray) -> void:
    var skeletons := scene.find_children("*", "Skeleton3D", true, false)
    if skeletons.size() != 1:
        report.errors.append("Sampling requires exactly one skeleton")
        return
    var skeleton := skeletons[0] as Skeleton3D
    for name in names:
        if skeleton.find_bone(name) < 0:
            report.errors.append("Unknown bone: " + name)
            return
    for node in scene.find_children("*", "AnimationPlayer", true, false):
        var player := node as AnimationPlayer
        if not player.has_animation(clip):
            continue
        var duration := player.get_animation(clip).length
        var poses := []
        player.play(clip)
        for i in range(roundi(duration * 60.0) + 1):
            player.seek(minf(i / 60.0, duration), true)
            var pose := {}
            for name in names:
                var world := skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone(name))
                var p := world.origin
                var q := world.basis.get_rotation_quaternion()
                pose[name] = [p.x, p.y, p.z, q.x, q.y, q.z, q.w]
            poses.append(pose)
        report["poses_60hz"] = poses
        return
    report.errors.append("Missing clip for bone sampling: " + clip)


func run() -> void:
    var path := "res://input.glb"
    var packed := ResourceLoader.load(path) as PackedScene
    var scene := packed.instantiate() if packed else null
    if scene is Node3D:
        root.add_child(scene)
        inspect_node(scene)
        var args := OS.get_cmdline_user_args()
        if args.size() > 2 and args[0] == "sample_bones":
            sample_clip(scene, args[1], args.slice(2))
        report["size"] = [bounds.size.x, bounds.size.y, bounds.size.z]
        if "sample_lift" in OS.get_cmdline_user_args():
            var players := scene.find_children("*", "AnimationPlayer", true, false)
            var prism := scene.find_child("Prism", true, false) as MeshInstance3D
            if not players.is_empty() and prism and players[0].has_animation("Lift"):
                var player := players[0] as AnimationPlayer
                player.play("Lift")
                var heights := []
                for time in [0.0, 0.25, 0.5]:
                    player.seek(time, true)
                    heights.append(prism.global_position.y)
                report["lift_y"] = heights
            else:
                report.errors.append("Lift sample nodes missing")
        if report.triangles <= 0 or not bounds.is_finite() or bounds.size.is_zero_approx():
            report.errors.append("No usable triangle geometry")
    else:
        report.errors.append("Failed to instantiate a 3D scene")
    if scene:
        scene.free()
    var output := FileAccess.open("res://report.json", FileAccess.WRITE)
    if not output:
        push_error("Cannot save probe result")
        quit(1)
        return
    output.store_string(JSON.stringify(report))
    output.close()
    # The Python wrapper reports validation errors with the parsed asset details.
    quit(0)
