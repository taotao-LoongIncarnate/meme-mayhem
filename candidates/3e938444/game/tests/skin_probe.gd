extends RefCounted
# CPU linear skinning in skeleton space. Keep per-joint extrema (plus all
# influences of each selected vertex) rather than scanning a full GLB per frame.
var count := 0
var blended := 0
var influences := {}
var problems := PackedStringArray()
var _directions := PackedVector3Array()
var _rig: Skeleton3D
var _bins := {}
var labels := PackedStringArray()
var _points := PackedVector3Array()
var _indices := PackedInt32Array()
var _weights := PackedFloat32Array()
var _ends := PackedInt32Array()
var _rest: Array[Transform3D] = []
var _joints := PackedInt32Array()
var _mats: Array[Transform3D] = []

func bind(actor):
	_rig = actor.skeleton
	for x in [-1,0,1]:
		for y in [-1,0,1]:
			for z in [-1,0,1]:
				if x or y or z: _directions.append(Vector3(x,y,z))
	for mi in actor.meshes:
		if not mi.skin or mi.get_node_or_null(mi.skeleton)!=_rig:
			problems.append("unbound "+str(mi.name))
			continue
		var skin: Skin=mi.skin
		var offset := _joints.size()
		for i in skin.get_bind_count():
			var j := skin.get_bind_bone(i)
			if skin.get_bind_name(i)!=&"": j = _rig.find_bone(skin.get_bind_name(i))
			if j<0 or j>=_rig.get_bone_count():
				problems.append("unresolved joint")
				return
			_joints.append(j)
			_rest.append(skin.get_bind_pose(i))
		for s in mi.mesh.get_surface_count():
			_scan(mi.mesh.surface_get_arrays(s),offset,skin.get_bind_count())
			if not problems.is_empty(): return
	var unique := {}
	for row in _bins.values():
		for ref in row: unique[ref[6]]=ref
	for entry in unique.values():
		labels.append(_rig.get_bone_name(entry[2]))
		_points.append(entry[3])
		_indices.append_array(entry[4])
		_weights.append_array(entry[5])
		_ends.append(_indices.size())
	_bins.clear()
	_mats.resize(_joints.size())
	if _points.is_empty(): problems.append("no skin samples")

func _scan(arr: Array, offset: int, n: int):
	if arr[Mesh.ARRAY_BONES]==null or arr[Mesh.ARRAY_WEIGHTS]==null:
		problems.append("no influences")
		return
	var bones: PackedInt32Array=arr[Mesh.ARRAY_BONES]
	var verts: PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
	var weights: PackedFloat32Array=arr[Mesh.ARRAY_WEIGHTS]
	if verts.is_empty() or bones.size()!=weights.size() or bones.size()!=verts.size()*4:
		problems.append("expected four skin slots")
		return
	for i in verts.size():
		var best := -1
		var peak := 0.
		var total := 0.
		for k in range(i*4,i*4+4):
			var w := weights[k]
			if w==0: continue
			if not is_finite(w) or w<0 or bones[k]<0 or bones[k]>=n:
				problems.append("invalid skin data")
				return
			total+=w
			if w>peak:
				best=offset+bones[k]
				peak=w
		var v:=verts[i]
		if not v.is_finite() or absf(total-1.)>.002 or best<0:
			problems.append("invalid vertex/weight sum")
			return
		count+=1
		if peak<.995: blended+=1
		var j:=_joints[best]
		influences[_rig.get_bone_name(j)]=true
		var p:=_rest[best]*v
		if not _bins.has(j): _bins[j]=[]
		var row: Array=_bins[j]
		for d in _directions.size():
			var val: float=p.dot(_directions[d])
			if row.size()>d and val<=row[d][0]: continue
			var idx:=PackedInt32Array()
			var ws:=PackedFloat32Array()
			for k in range(i*4,i*4+4):
				if weights[k]>0:
					idx.append(offset+bones[k])
					ws.append(weights[k])
			var ref:=[val,i,j,v,idx,ws,count]
			if row.size()==d: row.append(ref)
			else: row[d]=ref

func sample() -> PackedVector3Array:
	var xf:=_rig.global_transform
	for i in _joints.size():
		_mats[i]=xf*_rig.get_bone_global_pose(_joints[i])*_rest[i]
	var result:=PackedVector3Array()
	result.resize(_points.size())
	var k:=0
	for i in _points.size():
		var value:=Vector3.ZERO
		while k<_ends[i]:
			value+=(_mats[_indices[k]]*_points[i])*_weights[k]
			k+=1
		result[i]=value
	return result
