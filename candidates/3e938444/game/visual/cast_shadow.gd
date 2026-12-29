extends MeshInstance3D
# One quad and one material for the whole character. Project the current
# skeleton towards +X,+Z (sun at camera left, behind the stage).
const SHADE = preload("res://visual/cast_shadow.gdshader")
const SLOPE := Vector2(.43,.67)
var links:=PackedVector4Array()
var soles:=PackedVector4Array()
var pressure:=Vector2.ZERO
var paint:=ShaderMaterial.new()
var fast:=true

func _init():
	var plane:=PlaneMesh.new()
	plane.size=Vector2(5.6,4.45)
	plane.center_offset=Vector3(.38,0,.72)
	mesh=plane
	cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	paint.shader=SHADE
	paint.render_priority=-4
	material_override=paint
	position.y=.008
	links.resize(12)
	soles.resize(2)

func cast_point(p:Vector3) -> Vector2:
	return Vector2(p.x,p.z)+SLOPE*maxf(0.,p.y)

func segment(a:Vector3,b:Vector3) -> Vector4:
	var u:=cast_point(a)
	var v:=cast_point(b)
	return Vector4(u.x,u.y,v.x,v.y)

func update(actor,f):
	var origin:Vector3=actor.global_position
	var lift:float=clampf(f.y/1.5,0.,1.)
	# Keep the fading silhouette within the quad when the boots leave the floor.
	var ground:=origin+Vector3.UP*maxf(0.,f.y-.56)
	var hip:Vector3=actor.socket("pelvis")-ground
	var chest:Vector3=actor.socket("chest")-ground
	var head:Vector3=actor.socket("head")-ground+Vector3.UP*.17
	links[0]=segment(hip,chest)
	links[1]=segment(chest,head)
	for i in 2:
		var side:=".L" if i==0 else ".R"
		var elbow:Vector3=actor.socket("forearm"+side)-ground
		var hand:Vector3=actor.socket("hand"+side)-ground
		var knee:Vector3=actor.socket("shin"+side)-ground
		var foot:Vector3=actor.socket("foot"+side)-ground
		var toe:Vector3=actor.socket("toe"+side)-ground
		var tip:Vector3=actor.socket(("fist_socket" if actor.role=="oath" else "prop_socket" if i==0 else "palm_socket")+side)-ground
		links[2+i]=segment(chest,elbow)
		links[4+i]=segment(elbow,hand)
		links[6+i]=segment(hip,knee)
		links[8+i]=segment(knee,foot)
		links[10+i]=segment(hand,tip)
		var reach:=Vector2(toe.x-foot.x,toe.z-foot.z)
		var heel:=Vector2(foot.x,foot.z)-reach*.37
		var front:=Vector2(toe.x,toe.z)+reach*.41
		soles[i]=Vector4(heel.x,heel.y,front.x,front.y)
		pressure[i]=1.-smoothstep(.015,.22,minf(foot.y-.11,toe.y-.055)+maxf(0.,f.y-.56))
	paint.set_shader_parameter("links",links)
	paint.set_shader_parameter("soles",soles)
	paint.set_shader_parameter("pressure",pressure)
	paint.set_shader_parameter("lift",lift)
	paint.set_shader_parameter("density",.54 if fast else .22)
