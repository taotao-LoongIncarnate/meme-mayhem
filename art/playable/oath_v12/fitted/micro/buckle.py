"""OATH 1.2 C. Rotate the 120 vertices of the wrist clasp around the cuff.
Source is the per-part Blender 4.5.18 file. Never import third-party geometry.
"""
import bpy,sys,os,hashlib
from pathlib import Path
from math import radians
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
sys.dont_write_bytecode=True
assert os.environ['NEXT_FIGHTERS_SERIAL_ACTIVE']=='1'
assert bpy.app.background and not bpy.context.preferences.filepaths.use_scripts_auto_execute
assert all(not (ROOT/p).exists() for p in ('oath.blend','oath.glb'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
src=ROOT.parent/'oath.blend'
assert sha(src)=='19751e94022a35d8fa7bc0c0e3ab22a7db4e653561170ad763b35be635393b07'
export=ROOT.parent/'game.py'
assert sha(export)=='0ce24b73efc0f542f5e5ddb9c175bebba116fee2ba9950accb2c0d9abd063c90'
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.render.threads_mode='FIXED';scene.render.threads=3
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.denoising_use_gpu=False
arm=bpy.data.objects['FighterRig']
obs=[o for o in scene.objects if o.type=='MESH']
materials=sorted({m for o in obs for m in o.data.materials},key=lambda m:m.name)
assert len(arm.data.bones)==45 and len(obs)==27 and len(materials)==7 and obs[0].name.startswith('01 |')
ob=bpy.data.objects['18 | Courier mitt']
me=ob.data
assert not me.has_custom_normals and len(me.vertices)==2848
# Counted source islands: palm 2368 + strap 144 + two hems 2 x 48.
clasp=set(range(2608,2728))
assert all((e.vertices[0] in clasp)==(e.vertices[1] in clasp)for e in me.edges)
origin=arm.data.bones['hand.R'].head_local
axis=Vector((-.74924593,-.16649910,-.64102152)).normalized()
assert (origin-Vector((-.940,-.025,1.055))).length<1.e-5
X=(Vector((0,0,1))-axis*axis.z).normalized()
M=Matrix((X,axis.cross(X),axis))
turn=Matrix.Rotation(radians(-120),3,axis)
for start,end,expect in [(2608,2632,(0,-85,-28)),(2632,2680,(-31,-94,-27)),(2680,2728,(31,-94,-27))]:
    center=sum((me.vertices[i].co for i in range(start,end)),Vector((0,0,0)))/(end-start)
    local=M@(center-origin)*1000
    print('island',start,end,local,flush=True)
    assert (local-Vector(expect)).length<.01
for i in sorted(clasp):
    v=me.vertices[i]
    assert any(ob.vertex_groups[g.group].name=='hand.R' and g.weight>.99999 for g in v.groups)
    v.co=origin+turn@(v.co-origin)
me.update()
s=export.read_text('utf8')
ARGS=['export']
exec(compile("if 'export' in ARGS:"+s.split("if 'export' in ARGS:")[1].split('def update():')[0],'game.py','exec'),globals())
print('GLB',sha(ROOT/'oath.glb'),'Blend',sha(ROOT/'oath.blend'))
