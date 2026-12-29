"""OATH 1.2. Fit right wrist 09 and replace 17 and 18 in an in-memory copy of the frozen 1.1.
The other 24 mesh datablocks, packed images and rig are kept unchanged.
"""
import bpy,bmesh,os,sys,hashlib,json,math,random
from pathlib import Path
from math import sin,cos,pi,tau,sqrt,atan2,exp,copysign
from mathutils import Vector as V, Matrix, Quaternion, Euler
import numpy as np
root=ROOT=Path(__file__).resolve().parent
os.chdir(ROOT);sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'inputs'))
import fighter_rig as rig
assert bpy.app.background and not bpy.context.preferences.filepaths.use_scripts_auto_execute
assert os.environ['NEXT_FIGHTERS_SERIAL_ACTIVE']=='1'
frozen=ROOT.parent.parent/'oath_v11'/'oath.blend'
assert hashlib.sha256(frozen.read_bytes()).hexdigest()=='16dfb045892299a13c2abd52565ae58cf56a59fafac4040b9128125e35842ca4'
bpy.ops.wm.open_mainfile(filepath=str(frozen),load_ui=False,use_scripts=False)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.render.threads_mode='FIXED';scene.render.threads=3
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.denoising_use_gpu=False
arm=bpy.data.objects['FighterRig']
assert len(arm.data.bones)==45
P=rig.anchors('oath');B=rig.bones('oath');A={k:V(v)*1000 for k,v in P.items()}
materials=sorted({m for o in scene.objects if o.type=='MESH' for m in o.data.materials},key=lambda m:m.name)
assert len(materials)==7
scales=[.23,.34,.35,.195,.17,.28,.18]
def code(file):return Path(file).read_text(encoding='utf-8-sig')
def run(s,file):exec(compile(s,file,'exec'),globals())
source=code('make.py')
run(source[source.index('X,Y,Z='):source.index("execute('portrait.py')")],'make.py')
run(code('gear.py').split('# One-sided sling')[0],'gear.py')
target=['17 | Eight ounce impact','18 | Courier mitt']
for name in target:
    v,f,colors,weights,mats=parts[name]
    ob=bpy.data.objects[name]
    old=ob.data
    assert old.users==1 and ob.parent==arm
    me=bpy.data.meshes.new(name+' / rebuilt')
    me.from_pydata(v,[],f);ob.data=me
    used=sorted(set(mats))
    for i in used:me.materials.append(materials[i])
    for poly,idx in zip(me.polygons,mats):
        poly.material_index=used.index(idx);poly.use_smooth=True
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me);bm.free();me.update()
    color=me.color_attributes.new(name='Paint',type='BYTE_COLOR',domain='POINT')
    color.data.foreach_set('color',np.array([(*c,1)for c in colors],np.float32).ravel())
    uv=me.uv_layers.new(name='Weave')
    for poly in me.polygons:
        axis=max(range(3),key=lambda i:abs(poly.normal[i]))
        scale=scales[used[poly.material_index]]
        for j in poly.loop_indices:
            p=v[me.loops[j].vertex_index]
            uv.data[j].uv=(p[(axis+1)%3]/scale,p[(axis+2)%3]/scale)
    rig.bind(ob,arm,weights)
    print(name,len(me.vertices),len(me.loops)-2*len(me.polygons),flush=True)
from wrist_fit import fit
origin,axes=wristframe(-1)
fore=bpy.data.objects['09 | Deltoid - brachialis .R']
assert not fore.data.has_custom_normals
def apply_fit(ob):
    groups=ob.vertex_groups
    hand=groups['hand.R'];forearm=groups['forearm.R']
    updates=[]
    for vert_ in ob.data.vertices:
        local=axes.transposed()@(vert_.co*1000-origin)
        if local.z<=-212:continue
        weights={g.group:g.weight for g in vert_.groups}
        h=weights.get(hand.index,0.)
        assert abs(1.-h-weights.get(forearm.index,0.))<1.e-5,(local,weights)
        new,h=fit(*local,h)
        vert_.co=(origin+axes@V(new))*.001
        updates.append((vert_.index,h))
    print('Right wrist rows fitted',len(updates),flush=True)
    assert 150<len(updates)<450
    for i,h in updates:
        hand.add([i],h,'REPLACE')
        forearm.add([i],1-h,'REPLACE')
    ob.data.update()
apply_fit(fore)
obs=[o for o in scene.objects if o.type=='MESH']
assert len(obs)==27 and obs[0].name.startswith('01 |')
run(code('finish.py').replace('    me=ob.data\n    colors=', '    if ob.name not in target:continue\n    me=ob.data\n    colors='),'finish.py')
ARGS=['export']
run("if 'export' in ARGS:"+code('game.py').split("if 'export' in ARGS:")[1].split('def update():')[0],'game.py')

