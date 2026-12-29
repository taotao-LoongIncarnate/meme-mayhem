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
import numpy as np,hashlib,gc
assert MODE=='merge'
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while block:=f.read(65536):h.update(block)
    return h.hexdigest()
source=D.parent/'v4/Ronaldo.blend';work=D/'proof';dest=work/'assembled.blend'
base='3942e76f92b109af5011b22aa64e60834925cab4b52557c9b3e6857fa0d3d91d'
assert not dest.exists() and digest(source)==base
for side in ('Right','Left'):
    receipt=json.loads((work/(side+'.json')).read_bytes())
    assert receipt['side']==side and receipt['input']==base and receipt['script']==digest(D/'single.py')
    assert receipt['output']==digest(work/(side+'.npz'))
    assert (work/(side+'.npz')).stat().st_size<12100000
b.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
b.context.preferences.filepaths.save_version=0
def load_part(side,label,code,src):
    obj=next(o for o in b.context.scene.objects if o.name.startswith(code+'  '+side))
    former=obj.data
    new=b.data.meshes.new('Hand')
    new.materials.append(former.materials[0])
    co,loops,faces=[src[label+key] for key in ('_co','_loops','_faces')]
    assert 0<len(co)<80000 and len(faces)<160000 and len(loops)<480000
    assert loops.min()>=0 and loops.max()<len(co)
    new.vertices.add(len(co));new.vertices.foreach_set('co',co.ravel())
    new.loops.add(len(loops));new.loops.foreach_set('vertex_index',loops.ravel())
    new.polygons.add(len(faces));new.polygons.foreach_set('loop_start',faces.ravel())
    new.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    new.update(calc_edges=True)
    assert not new.validate(verbose=True)
    if label=='arm':
        attr=new.color_attributes.new(name='Sunset',type='FLOAT_COLOR',domain='POINT')
        attr.data.foreach_set('color',src['sunset'].ravel())
    obj.data=new;b.data.meshes.remove(former);new.name=obj.name
    new.update()
    new.calc_loop_triangles()
    tri=np.empty((len(new.loop_triangles),3),np.int32)
    new.loop_triangles.foreach_get('vertices',tri.ravel())
    assert np.array_equal(tri,src[label+'_ix'])
    print('CHECK merged',obj.name,len(co),len(faces),flush=True)
for side in ('Right','Left'):
    with np.load(work/(side+'.npz'),allow_pickle=False) as src:
        load_part(side,'arm','04.2',src);load_part(side,'nails','04.3',src)
    gc.collect()
b.context.view_layer.update()
assert len([o for o in b.context.scene.objects if o.type=='MESH' and o.name!='Seamless'])==39
b.ops.wm.save_as_mainfile(filepath=str(dest),compress=False,relative_remap=False)
print('PASS assembled',digest(dest),flush=True)

