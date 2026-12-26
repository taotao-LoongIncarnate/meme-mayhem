"""Re-open both deliveries, check dyed surfaces, ten digits, spacing and studio plates."""
import os
if os.name=='nt':
    import ctypes as ct
    k32=ct.windll.kernel32
    this=ct.c_void_p(-1)
    current,system=ct.c_size_t(),ct.c_size_t()
    if k32.GetProcessAffinityMask(this,ct.byref(current),ct.byref(system)):
        allowed=[1<<i for i in range(64) if current.value & (1<<i)]
        mask=sum(allowed[-2:])
        if not k32.SetProcessAffinityMask(this,ct.c_size_t(mask)): raise RuntimeError('CPU limit failed')
        if not k32.SetPriorityClass(this,64): raise RuntimeError('Priority limit failed')
        print('Blender idle priority, affinity',hex(mask),flush=True)

import bpy as b, math, json, struct, hashlib, sys
from mathutils import Vector as V
from pathlib import Path
D=Path(__file__).resolve().parent
names=["Khaby.blend","Khaby.glb","Studio.png","Portrait.png","Front.png","Profile.png","Back.png"]
ref=D.parents[1]/'concepts'/'卡比·拉梅_有这么复杂吗_三维卡通人物设定手板_主姿势与三视图.png'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def check():
    assert not b.data.actions and not b.data.armatures
    objs=b.context.scene.objects
    assert not any(o.animation_data or o.type=='ARMATURE' for o in objs)
    b.context.view_layer.update()
    info={}
    spans={'Left':[],'Right':[]}
    dyes={}
    for o in objs:
        if o.type!='MESH' or o.name=='Seamless':continue
        assert len(o.data.vertices) and len(o.data.polygons) and not o.data.shape_keys
        assert not o.modifiers
        corners=[o.matrix_world@V(pt) for pt in o.bound_box]
        bounds=[f(p[i] for p in corners) for f in (min,max) for i in range(3)]
        assert all(math.isfinite(co) for v in o.data.vertices for co in v.co)
        mats={m.name:0 for m in o.data.materials}
        for p in o.data.polygons:
            mats[o.data.materials[p.material_index].name]+=len(p.vertices)-2
        assert len(mats) and all(mats.values())
        info[o.name]=(bounds,sum(mats.values()),mats)
        if 'Cloud dye • violet' in mats:
            layer=o.data.color_attributes[0]
            red=[v.color[0] for v in layer.data]
            assert max(red)-min(red)>.025
            dyes[o.name]=[round(min(red),5),round(max(red),5)]
        for side in spans:
            if o.name.startswith(side+' • '):
                a=math.radians(10)
                axis=V((math.cos(a),math.sin(a),0))
                spans[side].extend(axis.dot(o.matrix_world@v.co) for v in o.data.vertices)
    for side in spans:
        for digit in ['opposable thumb, pad and nail','Index','Middle','Ring','Little']:
            assert side+' • '+digit in info
    gap=min(spans['Left'])-max(spans['Right'])
    assert gap>.025,gap
    assert len(info)==36 and len(dyes)==5
    return info,gap,dyes
b.ops.wm.open_mainfile(filepath=str(D/'Khaby.blend'))
src,space,dye=check()
assert b.context.scene.camera and len(b.data.lights)==4
assert b.context.scene.render.threads==2
data=(D/'Khaby.glb').read_bytes()
assert struct.unpack_from('<4sII',data)==(b'glTF',2,len(data))
g=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
assert all(not g.get(k) for k in ('skins','animations','cameras','images'))
assert all('uri' not in v for v in g['buffers'])
assert len(g['meshes'])==len(g['nodes'])==36
assert all('material' in p for m in g['meshes'] for p in m['primitives'])
assert sum('COLOR_0' in p['attributes'] for m in g['meshes'] for p in m['primitives'])==5
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=str(D/'Khaby.glb'))
ret,again,ret_dyes=check()
assert set(src)==set(ret)
assert abs(again-space)<1e-5
for n,(bounds,tris,mats) in src.items():
    bb,t,m=ret[n]
    assert max(abs(x-y) for x,y in zip(bounds,bb))<.00001,(n,bounds,bb)
    assert tris==t and mats==m,(n,tris,t,mats,m)
for n in dye:
    assert max(abs(x-y) for x,y in zip(dye[n],ret_dyes[n]))<.002,(n,dye[n],ret_dyes[n])
low=[min(v[0][k] for v in ret.values()) for k in range(3)]
high=[max(v[0][k+3] for v in ret.values()) for k in range(3)]
assert abs(low[2])<.001 and 1.7<high[2]<1.92
stats=dict(checked_with=b.app.version_string,static_only=True,meshes=len(ret),triangles=sum(v[1] for v in ret.values()),materials=len(g['materials']),size_xyz_m=[round(c-a,6) for a,c in zip(low,high)],floor_z_m=round(low[2],6),projected_hand_gap_m_at_10_degrees=round(space,6),digits_per_hand=5,meshes_with_vertex_dye=sorted(dye),roundtrip='PASS')
print(stats)
if '--models-only' not in sys.argv:
    stats['png_px']={}
    for name,wh in zip(names[2:],[(1000,1500),(1152,1056),(840,1260),(840,1260),(840,1260)]):
        img=b.data.images.load(str(D/name))
        assert tuple(img.size)==wh and img.has_data
        stats['png_px'][name]=list(wh)
    stats['sha256']={f:sha(D/f) for f in names+['sculpt.py','verify.py']}
    if ref.exists():
        stats['concept_sha256']=sha(ref)
        assert stats['concept_sha256']=='339ce616619a3bdb2335f3b46303bed5e5e6f020492f4cf9c8a3181864250022'
    (D/'verification.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False),encoding='utf8')
