"""Runs only inside isolated offline Blender. Keep clothing, skip control meshes. No animation sampling."""
import bpy,sys,os,json,re,hashlib
from pathlib import Path
import numpy as np
assert __debug__ and bpy.app.background and not bpy.app.online_access
assert bpy.app.version==(5,3,1) and bpy.app.build_hash==b'6dba84d904e6'
assert all(k in sys.argv for k in ['--factory-startup','--disable-autoexec','--offline-mode','--background'])
assert os.environ.get('NEXT_FIGHTERS_SERIAL_ACTIVE')=='1'
assert not bpy.context.preferences.filepaths.use_scripts_auto_execute
root=Path.cwd()
role,filename=sys.argv[sys.argv.index('--')+1:]
assert role in ['rain','snow','ellie'] and Path(filename).name==filename
src=root/filename
assert hashlib.file_digest(src.open('rb'),'sha256').hexdigest()==os.environ['INPUT_SHA']
bpy.context.preferences.filepaths.file_preview_type='NONE'
assert bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)=={'FINISHED'}
assert not bpy.context.preferences.filepaths.use_scripts_auto_execute and not bpy.data.libraries
bpy.context.preferences.filepaths.file_preview_type='NONE'
for scene in bpy.data.scenes:
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.cycles.device='CPU';scene.cycles.denoising_use_gpu=False
    scene.render.use_simplify=True
    scene.render.simplify_subdivision=1
    scene.render.simplify_child_particles=0
s=bpy.context.scene
def eligible(o):
    return o.type=='MESH' and o.name.startswith('GEO-'+role) and not o.hide_render and not any(k in o.name.lower() for k in ('helper','_deformer','scalp','cornea','eye_dots','eye_highlights'))
objects=[o for o in s.objects if eligible(o)]
required={'rain':['-top','-jeans','-shoes'],'snow':['-shirt','-pants','-shoes_base'],'ellie':['_jacket','_trousers','_boots']}[role]
def dressed(names):return all(any(n.endswith(t) for n in names) for t in required)
assert dressed([o.name for o in objects])
dg=bpy.context.evaluated_depsgraph_get()
def read(seq,field,count,dt):
    data=np.empty(len(seq)*count,dt);seq.foreach_get(field,data)
    return data.reshape(-1,count)
def world(m,v):return np.asarray(m[:3,:3]@v.T).T+m[:3,3]
info={'source':filename,'sha256':os.environ['INPUT_SHA'],'version':list(bpy.data.version),'blender':bpy.app.version_string,'offline':True,
      'autoexec':False,'disabled_driver_warning':bool(bpy.app.autoexec_fail),'objects':[],'landmarks':{}}
for arm in s.objects:
    if arm.type!='ARMATURE':continue
    ar=arm.evaluated_get(dg)
    for b in ar.pose.bones:
        if b.name.startswith('DEF-') and (re.search('Hand|Finger_|Index|Pinky|Thumb|Middle|Forearm|Palm',b.name,re.I) and b.name.endswith('.R') or re.search('^DEF-(Head|Neck|Spine|Eye[.]|Thigh|Shin|Foot|Shoulder)',b.name)):
            info['landmarks'][b.name]=[list(ar.matrix_world@b.head),list(ar.matrix_world@b.tail)]
arrays={}
for obj in sorted(objects,key=lambda o:o.name):
    ob=obj.evaluated_get(dg)
    m=ob.data
    if not len(m.polygons):continue
    m.calc_loop_triangles()
    mat=np.array(ob.matrix_world,dtype=np.float32)
    v=world(mat,read(m.vertices,'co',3,np.float32))
    f=read(m.loop_triangles,'vertices',3,np.int32)
    n=read(m.vertices,'normal',3,np.float32)@np.linalg.inv(mat[:3,:3])
    assert np.isfinite(v).all() and np.isfinite(n).all() and 0<=f.min() and f.max()<len(v)
    n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
    id=str(len(info['objects']))
    arrays['v'+id]=v;arrays['f'+id]=f;arrays['n'+id]=n
    rec={'name':obj.name,'vertices':len(v),'triangles':len(f),'min':v.min(0).tolist(),'max':v.max(0).tolist(),
         'modifiers':[[k.type,k.show_viewport] for k in obj.modifiers]}
    if obj.name.endswith('body'):
        # Record actual evaluated mesh edges for the hand only. Exclude triangulation diagonals.
        ed=read(m.edges,'vertices',2,np.int32)
        arrays['edge'+id]=ed
        rec['evaluated_edges']=len(ed)
        rec['evaluated_quads']=int((read(m.polygons,'loop_total',1,np.int32)==4).sum())
    info['objects'].append(rec)
assert dressed([o['name'] for o in info['objects']]) and any(o['name'].endswith('body') for o in info['objects'])
np.savez(root/'assembly.npz',**arrays)
(root/'meta.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
print('STATIC_DRESSED_OK',role,len(info['objects']),len(info['landmarks']),flush=True)
