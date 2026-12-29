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
b.ops.wm.open_mainfile(filepath=str(D/'Ronaldo.blend'),load_ui=False)
sc=b.context.scene
cam=sc.camera
studio=cam.users_collection[0]
sc.render.threads=2
sc.cycles.denoising_use_gpu=False
sc.cycles.device='CPU'
assert sc.render.engine=='CYCLES'
def aim(o,target):
    o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
def pose(loc,*angles):
    m=Matrix.Translation(loc)
    for axis,theta in angles:m=m@Matrix.Rotation(theta,4,axis)
    return m
def render(name):
    path=D/(name+'.png')
    sc.render.filepath=str(path)
    b.ops.render.render(write_still=True)
    raw=path.read_bytes()
    out=bytearray(raw[:8]);i=8
    while i<len(raw):
        j=i+12+int.from_bytes(raw[i:i+4],'big')
        if raw[i+4:i+8] not in (b'tEXt',b'iTXt',b'zTXt',b'eXIf'):out.extend(raw[i:j])
        i=j
    assert i==len(raw)
    path.write_bytes(out)
def shot(name,angle,z,target,span,w,h,samples,save=False):
    target=V(target)*U
    ang=math.radians(angle)
    cam.location=target+V((8*sin(ang),-8*cos(ang),z))
    aim(cam,target)
    cam.data.ortho_scale=span*U
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.cycles.samples=samples
    render(name)
def views(draft=False):
    # Three transforms of the identical mesh, sharing data, in a temporary
    # photo setup only. Native file and GLB are saved before these copies.
    for ob in list(sc.objects):
        if ob.type!='MESH' or ob.name=='Seamless':continue
        for x,degrees in [(-417,0),(417,180)]:
            extra=ob.copy()
            studio.objects.link(extra)
            extra.matrix_world=pose((x*U,0,0),('Z',math.radians(degrees)))
        ob.matrix_world=pose((15*U,0,0),('Z',-pi/2))
    shot('studies/tri' if draft else 'Ronaldo_Views',0,.26,(0,0,402),1430,920 if draft else 1480,570 if draft else 918,3 if draft else 4)

if MODE=='studio':
    render('Ronaldo_Studio')
elif MODE=='review':
    shot('Ronaldo_Hand',-9,.28,(-204,34,369),151,608,604,7)
    grey=b.data.materials.new('Plaster')
    grey.use_nodes=True
    grey.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.71
    grey.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.54,.53,.51,1)
    for obj in sc.objects:
        if obj.type=='MESH' and obj.name!='Seamless':
            for i in range(len(obj.data.materials)):obj.data.materials[i]=grey
    shot('Ronaldo_Clay',-9,.65,(0,0,402),893,620,800,4)
elif MODE=='views':
    views()
else:raise ValueError(MODE)


