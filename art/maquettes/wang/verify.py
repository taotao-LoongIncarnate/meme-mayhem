"""Blender 4.5 LTS background check. Re-open both static deliveries from disk."""
import bpy as b, math, json, struct, hashlib
from mathutils import Vector
from pathlib import Path
D=Path(__file__).resolve().parent
def check():
    objs=b.context.scene.objects
    assert not b.data.actions and not b.data.armatures
    assert not any(o.animation_data or o.type=='ARMATURE' for o in objs)
    b.context.view_layer.update()
    info={}
    for o in objs:
        if o.type!='MESH' or o.name=='Seamless': continue
        assert len(o.data.vertices) and len(o.data.polygons) and not o.data.shape_keys
        assert not o.modifiers
        corners=[o.matrix_world@Vector(pt) for pt in o.bound_box]
        bb=[f(p[i] for p in corners) for f in (min,max) for i in range(3)]
        assert all(math.isfinite(co) for v in o.data.vertices for co in v.co)
        mats=sorted(m.name for m in o.data.materials)
        assert mats
        info[o.name]=(bb,sum(len(p.vertices)-2 for p in o.data.polygons),mats)
    assert len(info)==22,len(info)
    return info
b.ops.wm.open_mainfile(filepath=str(D/'Zhenxiang.blend'))
source=check()
assert b.context.scene.camera and len(b.data.lights)==4
data=(D/'Zhenxiang.glb').read_bytes()
assert struct.unpack_from('<4sII',data)==(b'glTF',2,len(data))
g=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
assert all(not g.get(k) for k in ('skins','animations','cameras','images'))
assert all('uri' not in v for v in g['buffers'])
assert len(g['meshes'])==len(g['nodes'])==22
assert all('material' in p for m in g['meshes'] for p in m['primitives'])
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=str(D/'Zhenxiang.glb'))
result=check()
assert set(source)==set(result)
for n,(bounds,tris,mats) in source.items():
    bb,t,m=result[n]
    assert max(abs(x-y) for x,y in zip(bounds,bb))<.00001,(n,bounds,bb)
    assert tris==t and mats==m,(n,tris,t,mats,m)
low=[min(v[0][k] for v in result.values()) for k in range(3)]
high=[max(v[0][k+3] for v in result.values()) for k in range(3)]
assert abs(low[2])<.001 and 1.68<high[2]<1.86
stats=dict(checked_with=b.app.version_string,static_only=True,meshes=len(result),triangles=sum(v[1] for v in result.values()),materials=len(g['materials']),size_xyz_m=[round(c-a,6) for a,c in zip(low,high)],floor_z_m=round(low[2],6),sha256={f:hashlib.sha256((D/f).read_bytes()).hexdigest() for f in ('Zhenxiang.blend','Zhenxiang.glb')},roundtrip='PASS')
print(stats)
(D/'verification.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
