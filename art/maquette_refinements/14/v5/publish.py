"""14 | Portrait in red. Original static sculpture. Blender 4.5.18 LTS -b -t 2."""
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
import bpy as b, math, random, sys, os, json
assert os.getenv('NEXT_FIGHTERS_SERIAL_ACTIVE') and b.app.background and b.app.version == (4,5,18)
from math import sin,cos,pi,sqrt,exp,atan2
from mathutils import Vector as V, Matrix, Quaternion as Q
from pathlib import Path
D=Path(__file__).resolve().parent
MODE=sys.argv[-1]
U=.00231
import numpy as np
exec(compile((D/'sculpt.py').read_text(encoding='utf8'),'sculpt.py','exec'))
def portable_ui():
    # Stock startup screens may retain a local Documents directory in an
    # inactive file selector. Clear only that directory string in the
    # 4.5.18 uncompressed FileSelectParams block; keep offsets and size.
    import struct, re
    path=D/'Ronaldo.blend'
    blob=bytearray(path.read_bytes())
    assert blob[:9]==b'BLENDER-v'
    offset=12
    while offset+24<=len(blob):
        tag,size=struct.unpack_from('<4sI',blob,offset)
        start=offset+24
        if tag==b'DATA' and size==2088 and blob[start:start+20]==b'Save As Blender File':
            at=start+96
            if re.match(rb'[A-Za-z]:[\\/]',blob[at:at+3]):
                stop=blob.index(0,at,at+1024)
                blob[at:stop]=b'//'.ljust(stop-at,b'\0')
        offset=start+size
    assert offset==len(blob)
    assert not re.search(rb'(?i)[a-z]:[\\/]users[\\/]',blob)
    path.write_bytes(blob)



def write_glb(objects):
    # Retain the 35 unrelated meshes and every material/texture from the accepted file.
    # Only replace the position, normal, colour and index streams of the two arms and nails.
    src=(A/'Ronaldo.glb').read_bytes()
    l=struct.unpack_from('<I',src,12)[0]
    doc=json.loads(src[20:20+l]);data=memoryview(src)[28+l:]
    sourceViews=doc['bufferViews'];access=doc['accessors']
    blocks=[data[w['byteOffset']:w['byteOffset']+w['byteLength']] for w in sourceViews]
    def stream(pool,key,count):
        v=np.empty((len(pool),count),np.int32 if key=='vertices' else np.float32)
        pool.foreach_get(key,v.ravel())
        return v
    def gltf(v):return np.stack((v[:,0],v[:,2],-v[:,1]),1)
    written=set()
    for m in doc['meshes']:
        if m['name'] not in objects:continue
        me=objects[m['name']].data
        p=m['primitives'][0];attrs=p['attributes']
        me.calc_loop_triangles()
        tri=stream(me.loop_triangles,'vertices',3).ravel()
        if p['indices'] in written: # The baseline used shared indices for its two nails.
            rec=dict(access[p['indices']]);w=dict(sourceViews[rec['bufferView']])
            rec['bufferView']=len(sourceViews);sourceViews.append(w);blocks.append(None)
            p['indices']=len(access);access.append(rec)
        fields={p['indices']:tri,attrs['POSITION']:gltf(stream(me.vertices,'co',3)),attrs['NORMAL']:gltf(stream(me.vertices,'normal',3))}
        if 'COLOR_0' in attrs: fields[attrs['COLOR_0']]=stream(me.color_attributes[0].data,'color',4)[:,:3]
        for k,v in fields.items():
            assert k not in written
            written.add(k)
            a=access[k];a['count']=len(v)
            if k==attrs['POSITION']:
                a['min']=v.min(axis=0).tolist();a['max']=v.max(axis=0).tolist()
            if k==p['indices']:
                assert v.min()>=0 and v.max()<len(me.vertices)
                a['componentType']=5123 if v.max()<65535 else 5125
                v=v.astype('<u2' if a['componentType']==5123 else '<u4')
            blocks[a['bufferView']]=v.tobytes()
    assert len(written)==14
    body=bytearray()
    for w,chunk in zip(sourceViews,blocks):
        w['byteOffset']=len(body);w['byteLength']=len(chunk)
        body.extend(chunk);body.extend(bytes(-len(body)%4))
    doc['buffers'][0]['byteLength']=len(body)
    meta=json.dumps(doc,separators=(',',':')).encode()
    meta+=b' '*(-len(meta)%4)
    with (D/'Ronaldo.glb').open('wb') as file:
        file.write(struct.pack('<4sIIII',b'glTF',2,len(meta)+len(body)+28,len(meta),0x4E4F534A))
        file.write(meta);file.write(struct.pack('<II',len(body),0x004E4942));file.write(body)
def model():
    b.ops.wm.open_mainfile(filepath=str(A/'Ronaldo.blend'),load_ui=False)
    b.context.preferences.filepaths.save_version=0
    pending={}
    for s in [-1,1]:
        arm,nails=arms(b.context.scene.objects,s)
        rebuild(arm,nails,s)
        pending.update({arm.name:arm,nails.name:nails})
    b.context.view_layer.update()
    b.ops.wm.save_as_mainfile(filepath=str(D/'Ronaldo.blend'),compress=False,relative_remap=False)
    portable_ui()
    print('CHECK saved blend',digest(D/'Ronaldo.blend'),flush=True)
def export():
    b.ops.wm.read_factory_settings(use_empty=True)
    objs=append_limbs(D/'Ronaldo.blend')
    assert len(objs)==4
    b.context.view_layer.update()
    write_glb({o.name:o for o in objs})
    print('CHECK saved glb',digest(D/'Ronaldo.glb'),flush=True)
if MODE=='model':model()
elif MODE=='export':export()
elif MODE=='compare':
    b.ops.wm.read_factory_settings(use_empty=True)
    old=append_limbs(A/'Ronaldo.blend')
    new=append_limbs(D/'Ronaldo.blend')
    compare(old,new,[-1,1],False)
else:raise ValueError(MODE)

