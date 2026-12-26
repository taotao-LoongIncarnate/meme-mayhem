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

import bpy as b, math, json, struct, hashlib, sys, re, array
assert b.app.background and b.app.version == (4,5,18)
from mathutils import Vector as V
from pathlib import Path
D=Path(__file__).resolve().parent
names=["Khaby.blend","Khaby.glb","Studio.png","Portrait.png","Front.png","Profile.png","Back.png"]
ref=next((p/'concepts'/'卡比·拉梅_有这么复杂吗_三维卡通人物设定手板_主姿势与三视图.png' for p in D.parents if (p/'concepts'/'卡比·拉梅_有这么复杂吗_三维卡通人物设定手板_主姿势与三视图.png').exists()),None)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def ishand(n):return n.startswith(('Left • ','Right • '))
def geometry():
    out={}
    for ob in b.context.scene.objects:
        if ob.type!='MESH':continue
        me=ob.data
        key=hashlib.sha256()
        key.update(str(tuple(tuple(r) for r in ob.matrix_world)).encode())
        for data,prop,fmt,n in ((me.vertices,'co','f',3),(me.loops,'vertex_index','i',1),(me.polygons,'loop_start','i',1)):
            arr=array.array(fmt,[0])*(len(data)*n)
            data.foreach_get(prop,arr)
            key.update(arr.tobytes())
        out[ob.name]=key.hexdigest()
    return out
def lighting():
    return [(o.name,tuple(tuple(r) for r in o.matrix_world),o.data.energy,o.data.size,tuple(o.data.color)) for o in b.context.scene.objects if o.type=='LIGHT']+[(tuple(tuple(r) for r in b.context.scene.camera.matrix_world),b.context.scene.camera.data.ortho_scale)]
def colors():
    points={}
    for o in b.context.scene.objects:
        if not ishand(o.name):continue
        me=o.data
        layer=me.color_attributes[0]
        assert layer.domain in {'POINT','CORNER'}
        pointmap={}
        for p in me.polygons:
            if me.materials[p.material_index].name!='Palm':continue
            for l in p.loop_indices:
                i=me.loops[l].vertex_index
                pos=tuple(round(c,6) for c in (o.matrix_world@me.vertices[i].co))
                c=tuple(layer.data[i if layer.domain=='POINT' else l].color[:3])
                if pos in pointmap:assert max(abs(a-bb) for a,bb in zip(c,pointmap[pos]))<.0002
                pointmap[pos]=c
        assert layer.data_type in {'FLOAT_COLOR','BYTE_COLOR'}
        levels=len(set(round(c[0],4) for c in pointmap.values()))
        # Blender 4.5's glTF reader stores COLOR_0 in a byte sRGB layer.
        assert levels>(40 if layer.data_type=='BYTE_COLOR' else 80),(o.name,levels,layer.data_type)
        points[o.name]=pointmap
    assert len(points)==12
    return points
def check_static():
    for collection in (b.data.objects,b.data.meshes,b.data.materials,b.data.worlds,b.data.scenes,b.data.lights,b.data.cameras,b.data.node_groups,b.data.collections):
        for block in collection:
            for a in (block,getattr(block,'node_tree',None)):
                anim=getattr(a,'animation_data',None)
                assert not anim or (not anim.action and not anim.nla_tracks and not anim.drivers)
    assert not b.data.sounds and not b.data.libraries and not b.data.shape_keys
    assert not any(o.type=='SPEAKER' or o.constraints for o in b.context.scene.objects)
def check():
    check_static()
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
old=D.parent/'source'/'Khaby.blend'
if old.exists():
    assert sha(old)=='2d47f0eb25487111839814c419d54b726b65809fd99f2888755b5a7cf931a593'
    b.ops.wm.open_mainfile(filepath=str(old),load_ui=False)
    b.context.view_layer.update()
    original=geometry()
    original_rig=lighting()
    original_mats=check()[0]
b.ops.wm.open_mainfile(filepath=str(D/'Khaby.blend'),load_ui=False)
src,space,dye=check()
initial=colors()
mesh_hash=geometry()
assert b.context.scene.cycles.device=='CPU' and not b.context.scene.cycles.denoising_use_gpu
assert not b.context.scene.render.use_stamp and b.context.scene.render.filepath=='//Studio.png'
if old.exists():
    assert mesh_hash==original
    assert lighting()==original_rig
    assert all(src[n]==original_mats[n] for n in src if not ishand(n))
assert b.context.scene.camera and len(b.data.lights)==4
assert b.context.scene.render.threads==2
data=(D/'Khaby.glb').read_bytes()
assert struct.unpack_from('<4sII',data)==(b'glTF',2,len(data))
g=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
assert all(not g.get(k) for k in ('skins','animations','cameras','images'))
assert all('uri' not in v for v in g['buffers'])
assert len(g['meshes'])==len(g['nodes'])==36
assert all('material' in p for m in g['meshes'] for p in m['primitives'])
assert len(g['materials'])==33 and not any(p.get('targets') for m in g['meshes'] for p in m['primitives'])
assert len(g['buffers'])==1
bin_base=28+struct.unpack_from('<I',data,12)[0]
def glb_signature(js,blob):
    base=28+struct.unpack_from('<I',blob,12)[0]
    def digest(i):
        a=js['accessors'][i]
        v=js['bufferViews'][a['bufferView']]
        assert 'byteStride' not in v and not a.get('byteOffset')
        x=base+v.get('byteOffset',0)
        return (a['count'],a['componentType'],a['type'],hashlib.sha256(blob[x:x+v['byteLength']]).hexdigest())
    return {m['name']:[(js['materials'][p['material']]['name'],digest(p['indices']),{k:digest(i) for k,i in p['attributes'].items()}) for p in m['primitives']] for m in js['meshes'] if not ishand(m['name'])}
previous=old.with_suffix('.glb')
if previous.exists():
    assert sha(previous)=='c0ddf7737275615f53e30818ce0505ee6316a5d1fd9e6f3179abc90615c606c6'
    blob=previous.read_bytes()
    js=json.loads(blob[20:20+struct.unpack_from('<I',blob,12)[0]])
    assert js['nodes']==g['nodes']
    original_defs={m['name']:m for m in js['materials']}
    assert [m['name'] for m in g['materials'] if m!=original_defs[m['name']]]==['Palm']
    assert glb_signature(js,blob)==glb_signature(g,data)
    del blob
def rgb_accessor(i):
    a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
    assert a['componentType']==5126 and a['type']=='VEC3'
    start=bin_base+v.get('byteOffset',0)+a.get('byteOffset',0)
    return [struct.unpack_from('<3f',data,start+j*v.get('byteStride',12)) for j in range(a['count'])]
hand_stats={}
raw_err=0.
neutral=0
for mesh in g['meshes']:
    if not ishand(mesh['name']):continue
    for p in mesh['primitives']:
        mat=g['materials'][p['material']]
        a=p['attributes']
        assert 'COLOR_0' in a
        rgb=rgb_accessor(a['COLOR_0'])
        assert all(0<=x<=1 for row in rgb for x in row)
        if mat['name']!='Palm':
            assert mat['name'] in ('Palm crease','Nails')
            assert all(c==(1.,1.,1.) for c in rgb)
            neutral+=1
            continue
        assert mat['pbrMetallicRoughness'].get('baseColorFactor',[1,1,1,1])==[1,1,1,1]
        srcmap=initial[mesh['name']]
        xyz=rgb_accessor(a['POSITION'])
        keys=[tuple(round(v,6) for v in (x,-z,y)) for x,y,z in xyz]
        assert len(keys)==len(rgb) and set(keys)==srcmap.keys(),mesh['name']
        raw_err=max(raw_err,max(abs(c-t) for key,row in zip(keys,rgb) for c,t in zip(row,srcmap[key])))
        shades={round(c[0],4) for c in rgb}
        assert len(shades)>80
        hand_stats[mesh['name']]=[len(shades),min(shades),max(shades)]
assert len(hand_stats)==12 and neutral==22
assert raw_err<1e-6,raw_err
assert sum('COLOR_0' in p['attributes'] for m in g['meshes'] if not ishand(m['name']) for p in m['primitives'])==5
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=str(D/'Khaby.glb'))
ret,again,ret_dyes=check()
actual=colors()
maxerr=0.
max_byte_err=0.
def encoded(x):
    return 255*(12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055)
for n,pt in initial.items():
    assert pt.keys()==actual[n].keys(),(n,len(pt),len(actual[n]))
    maxerr=max(maxerr,max(abs(x-y) for k in pt for x,y in zip(pt[k],actual[n][k])))
    max_byte_err=max(max_byte_err,max(abs(encoded(x)-encoded(y)) for k in pt for x,y in zip(pt[k],actual[n][k])))
# Blender uses a lookup table to encode BYTE_COLOR. Its transitions can
# differ slightly from the exact analytic sRGB midpoint. Compare each
# imported value to Blender's own conversion on a temporary in-memory mesh.
scratch=b.data.meshes.new('Byte check')
scratch.vertices.add(sum(len(pt) for pt in initial.values()))
buf=scratch.color_attributes.new(name='Reference',type='BYTE_COLOR',domain='POINT')
buf.data.foreach_set('color',array.array('f',(x for pt in initial.values() for row in pt.values() for x in (*row,1.))))
values=(actual[n][k] for n,pt in initial.items() for k in pt)
byte_mismatches=sum(tuple(d.color[:3])!=v for d,v in zip(buf.data,values,strict=True))
b.data.meshes.remove(scratch)
assert byte_mismatches==0 and max_byte_err<1,(byte_mismatches,max_byte_err)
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
assert stats['triangles']==611766 and stats['floor_z_m']==0.
stats.update(geometry_sha256=hashlib.sha256(json.dumps(mesh_hash,sort_keys=True).encode()).hexdigest(),hand_tone_levels_red_min_max=hand_stats,unchanged_nails_and_crease_primitives=neutral,hand_tone_max_absolute_error=maxerr,hand_positions_compared=sum(map(len,initial.values())),no_actions_tracks_drivers=True,original_comparison='PASS' if old.exists() else 'baseline absent',cpu_threads=2)
print(stats)
stats.update(raw_glb_max_absolute_error=raw_err,blender_import_max_srgb_byte_error=max_byte_err,import_note='Blender glTF importer converts float to BYTE_COLOR. Native versus raw GLB compared before quantization.')
stats['blender_byte_color_mismatches']=byte_mismatches
if previous.exists():
    stats.update(original_glb_sha256=sha(previous),unchanged_non_hand_glb_meshes=24,changed_glb_material_definitions=['Palm'])
if old.exists():stats['original_blend_sha256']=sha(old)
if '--models-only' not in sys.argv:
    stats['png_px']={}
    for name,wh in zip(names[2:],[(1000,1500),(1152,1056),(840,1260),(840,1260),(840,1260)]):
        img=b.data.images.load(str(D/name))
        assert tuple(img.size)==wh and img.has_data
        stats['png_px'][name]=list(wh)
    files=names+['sculpt.py','verify.py','compare.py','README.md']
    for name in names[2:]:
        assert sha(D/'preview'/name)==sha(D/name)
        files.append('preview/'+name)
    for f in [D/'studies'/(kind+angle+'.png') for kind in ('Before','After','GLB') for angle in ('Side','Oblique')]:
        im=b.data.images.load(str(f))
        # Access dimensions first to force Blender to load the pixel buffer.
        assert tuple(im.size)==((700,434) if 'Side' in f.name else (780,450)) and im.has_data,(f.name,tuple(im.size))
        rel=f.relative_to(D).as_posix()
        files.append(rel)
        stats['png_px'][rel]=list(im.size)
    for name in files:
        raw=(D/name).read_bytes()
        assert not re.search(rb'(?i)[a-z]:[\\/]users[\\/]',raw),name
        if name.endswith('.png'):
            assert b'File\x00' not in raw and b'Scene\x00' not in raw,name
    stats['local_user_paths_found']=False
    stats['sha256']={f:sha(D/f) for f in files}
    if ref:
        stats['concept_sha256']=sha(ref)
        assert stats['concept_sha256']=='339ce616619a3bdb2335f3b46303bed5e5e6f020492f4cf9c8a3181864250022'
    (D/'verification.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False),encoding='utf8')
