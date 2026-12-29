extends "res://tests/guard_impact.gd"
# Independent geometry witness in addition to the eye-centre check.
# Project every vertex with head/face weight. Find a separating line between
# the projected convex hull and the actual affine shield including its halo.
var samples=0
func step(masks:Array):
	super.step(masks)
	if g.elapsed!=157:return
	for b in g.fx.bursts:
		if b.kind=="guard" and b.move=="break" and b.age<b.life:measure(b)

func measure(b):
	var body=g.bodies[b.i]
	var target=g.duel.fighters[b.i]
	var field=g.fx.shield(target,b)
	var m:Transform2D=field.plane
	var vertices=PackedVector2Array()
	var labels=[]
	var sk=body.skeleton
	for node in body.meshes:
		var world=[]
		var included=[]
		for i in node.skin.get_bind_count():
			var n=String(node.skin.get_bind_name(i))
			var j=sk.find_bone(n) if n else node.skin.get_bind_bone(i)
			world.append(sk.global_transform*sk.get_bone_global_pose(j)*node.skin.get_bind_pose(i))
			var tag=String(sk.get_bone_name(j)).replace("_L",".L").replace("_R",".R")
			included.append(tag.split(".")[0] in ["head","jaw","eye","brow","lid"])
		for s in node.mesh.get_surface_count():
			var a=node.mesh.surface_get_arrays(s)
			var v=a[Mesh.ARRAY_VERTEX]
			var w=a[Mesh.ARRAY_WEIGHTS]
			var idx=a[Mesh.ARRAY_BONES]
			var k=int(w.size()/v.size())
			for i in v.size():
				var p=Vector3.ZERO
				var match_face=false
				for j in range(i*k,(i+1)*k):
					if w[j]>0:
						p+=world[idx[j]]*v[i]*w[j]
						if included[idx[j]]:match_face=true
				if match_face:
					vertices.append(g.camera.unproject_position(p))
					labels.append([s,i])
	var best=-INF
	var witness=[]
	var halo=5.*field.unit
	for deg in range(-75,76,3):
		var angle=deg_to_rad(deg)
		var axis=Vector2(-target.face*cos(angle),sin(angle))
		var support=m.origin.dot(axis)+Vector2(m.x.dot(axis),m.y.dot(axis)).length()+halo
		var near=INF
		var which=-1
		for v in vertices.size():
			var margin=vertices[v].dot(axis)-support
			if margin<near:
				near=margin
				which=v
		if near>best and which>=0:
			best=near
			witness=[axis,vertices[which],labels[which]]
	print("FACE157 attacker=",2-b.i," dim=",g.settings_panel.reduce_flash," gap=",absf(g.duel.fighters[0].x-g.duel.fighters[1].x)," vertices=",vertices.size()," shield=",m.origin," halo=",halo," separation=",best," witness=",witness)
	expect(vertices.size()>0 and is_finite(best) and best>0.,"no separating plane for face and rim")
	samples+=1
