"""Read both deliveries in independent clean scenes and compare the joint frames and geometry."""
import bpy as b, json, hashlib, struct, math
from mathutils import Vector as V
from pathlib import Path
D=Path(__file__).resolve().parent
spec=json.loads((D/'joints.json').read_text())['joints']
assert len(spec)==17
def check():
    b.context.view_layer.update()
    objects=b.context.scene.objects
    assert set(objects.keys())==set(spec),list(objects.keys())
    mats=set()
    result={}
    for name,j in spec.items():
        o=objects[name]
        assert o.type=='MESH' and not o.parent and not o.modifiers
        assert (V(j['head'])-o.matrix_world.translation).length<1e-5,name
        assert (o.scale-V((1,1,1))).length<1e-5 and abs(o.matrix_world.to_quaternion().angle)<1e-5
        assert o.get('rig_parent')==(j['parent'] or ''),name
        assert len(o.data.polygons)>0
        mats.update(m.name for m in o.data.materials)
        points=[o.matrix_world@v.co for v in o.data.vertices]
        assert all(math.isfinite(c) for p in points for c in p)
        result[name]=[sum(len(p.vertices)-2 for p in o.data.polygons)]+[round(f(p[k] for p in points),6) for f in (min,max) for k in range(3)]
    assert len(mats)==7,mats
    return result,sorted(mats)
b.ops.wm.open_mainfile(filepath=str(D/'Relay.blend'))
src,mats=check()
b.ops.wm.read_factory_settings(use_empty=True)
data=(D/'Relay.glb').read_bytes()
assert struct.unpack_from('<4sII',data)==(b'glTF',2,len(data))
g=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
assert len(g['meshes'])==len(g['nodes'])==17 and not g.get('skins')
assert len(g['materials'])==7 and all('uri' not in v for v in g['buffers'])
b.ops.import_scene.gltf(filepath=str(D/'Relay.glb'))
ret,again=check()
assert mats==again
for n in src:
    assert max(abs(a-c) for a,c in zip(src[n],ret[n]))<.00001,(n,src[n],ret[n])
lo=[min(v[i+1] for v in ret.values()) for i in range(3)]
hi=[max(v[i+4] for v in ret.values()) for i in range(3)]
assert abs(lo[2])<.00001
assert abs(hi[2]-1.825)<.001
report=dict(blender=b.app.version_string,parts=len(ret),materials=mats,triangles=sum(v[0] for v in ret.values()),min_xyz_m=lo,max_xyz_m=hi,size_xyz_m=[round(y-x,6) for x,y in zip(lo,hi)],sha256={f:hashlib.sha256((D/f).read_bytes()).hexdigest() for f in ['Relay.glb','Relay.blend','joints.json']},roundtrip='PASS')
print(report)
(D/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf8')
