"""Open the actual .blend, verify geometry, skin, eyelids and normal orientation."""
from pathlib import Path
import bpy,sys,os,json,hashlib,math
from mathutils import Vector as V, Matrix as M
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent
os.chdir(root)
sys.dont_write_bytecode=True
report={}
bpy.ops.wm.open_mainfile(filepath=str(root/'oath.blend'),load_ui=False)
s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.denoising_use_gpu=False
arm=bpy.data.objects['FighterRig']
assert len(arm.data.bones)==45
meshes=[o for o in s.objects if o.type=='MESH']
tris=sum(len(o.data.loops)-len(o.data.polygons)*2 for o in meshes)
assert tris==json.loads(Path('inspection.json').read_bytes())['triangles']
assert len([im for im in bpy.data.images if im.packed_file])==6
assert all(o.parent==arm for o in meshes)
assert all(len(o.modifiers)==1 and o.modifiers[0].type=='ARMATURE' and not o.modifiers[0].use_deform_preserve_volume for o in meshes)
report.update(meshes=len(meshes),bones=len(arm.data.bones),triangles=tris,packed=6,objects={},blink=[])
for o in meshes:
    me=o.data
    deform=[len([g for g in v.groups if g.weight>1e-7]) for v in me.vertices]
    assert min(deform)>0 and max(deform)<=4
    assert all(v.normal.length>.9 for v in me.vertices if v.normal.length>1.e-4)
    report['objects'][o.name]=dict(points=len(me.vertices),triangles=len(me.loops)-2*len(me.polygons),max_weights=max(deform),custom_normals=me.has_custom_normals,zero_normals=sum(v.normal.length<.5 for v in me.vertices))
# Cast parallel lines back toward the glabella. Count iris points not occluded
# by the upper or lower eyelid, using the evaluated lid geometry.
for blink,tilt,pan in [(0,0,0),(1,0,0),(1,.24,.25),(1,-.24,-.25),(1,.24,-.25),(1,-.24,.25)]:
    for suffix in ['.R','.L']:
        arm.pose.bones['lid'+suffix].location.y=-.032*blink
        arm.pose.bones['eye'+suffix].matrix_basis=M.Rotation(pan,4,'Z')@M.Rotation(tilt,4,'X')
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    for suffix in ['.R','.L']:
        ob=bpy.data.objects['02 | Focus '+suffix]
        idx=ob.vertex_groups['eye'+suffix].index
        eye=set(v.index for v in ob.data.vertices if any(g.group==idx and g.weight>.9 for g in v.groups))
        ev=ob.evaluated_get(dg)
        pts=[p.co.copy() for p in ev.data.vertices]
        face=[list(f.vertices) for f in ev.data.polygons if f.vertices[0] not in eye and ob.material_slots[f.material_index].name=='00 Warm']
        tree=BVHTree.FromPolygons(pts,face)
        block=0
        for k in eye:
            p=pts[k]
            if tree.ray_cast(p,V((0,-1,0)),.055)[0] is not None:block+=1
        report['blink'].append(dict(side=suffix,blink=blink,tilt=tilt,pan=pan,points=len(eye),uncovered=len(eye)-block))
for filename in ('oath.glb','oath.blend'):
    report[filename]=hashlib.sha256(Path(filename).read_bytes()).hexdigest()
print(report['blink'],flush=True)
Path('source-check.json').write_text(json.dumps(report,indent=2),encoding='utf8')

