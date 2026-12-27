extends RefCounted
## Standalone optional driver. No writes to battle state. Deltas use Blender bone axes.
var sk: Skeleton3D
var ids := {}
var rests := {}

func setup(skeleton: Skeleton3D) -> bool:
	sk=skeleton
	ids.clear()
	rests.clear()
	for i in sk.get_bone_count():
		var n=String(sk.get_bone_name(i))
		ids[n]=i
		rests[n]=sk.get_bone_rest(i)
	for n in ["root","pelvis","chest","head","glove.L","palm_socket.R","prop_socket.L","fist_socket.L"]:
		if not ids.has(n): return false
	return true

# Call before FK on a fresh pose. Do not reset after evaluating a baked animation.
func reset():
	sk.reset_bone_poses()

func local_delta(name:String,rotation:=Quaternion.IDENTITY,shift:=Vector3.ZERO):
	var rest:Transform3D=rests[name]
	var idx:int=ids[name]
	sk.set_bone_pose_position(idx,rest.origin+rest.basis*shift)
	sk.set_bone_pose_rotation(idx,(rest.basis.orthonormalized().get_rotation_quaternion()*rotation).normalized())

func socket_world(name:String) -> Transform3D:
	return sk.global_transform*sk.get_bone_global_pose(ids[name])

func spring(extension_m:float):
	local_delta("glove.L",Quaternion.IDENTITY,Vector3.UP*extension_m)

func expression(blink:float,brow_lift:float,jaw_open:float,gaze:Quaternion):
	local_delta("jaw",Quaternion(Vector3.RIGHT,-.24*clampf(jaw_open,0,1)))
	for s in [".L",".R"]:
		local_delta("lid"+s,Quaternion.IDENTITY,Vector3.DOWN*(.032*clampf(blink,0,1)))
		local_delta("brow"+s,Quaternion.IDENTITY,Vector3.UP*(.015*clampf(brow_lift,-1,1)))
		local_delta("eye"+s,gaze)
