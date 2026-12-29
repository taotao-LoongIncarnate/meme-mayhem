"""Oath 1.2 D. Modify exactly the three existing rim rows of the two upper lids.
No remesh, re-bake, render or new rig. Units for sculpt deltas are mm."""
import bpy,sys,os,hashlib
from pathlib import Path
from math import sin,pi
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
sys.dont_write_bytecode=True
assert os.environ['NEXT_FIGHTERS_SERIAL_ACTIVE']=='1'
assert bpy.app.background and not bpy.context.preferences.filepaths.use_scripts_auto_execute
assert all(not (ROOT/p).exists() for p in ('oath.blend','oath.glb'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
src=ROOT.parent/'fitted/micro/oath.blend'
assert sha(src)=='fb0cce1388f5163cd47b08bedc5bd709ebf59f0489ec70828d943b849395adf3'
export=ROOT.parent/'fitted/game.py'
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
for suffix,sign in [('.R',-1),('.L',1)]:
    ob=bpy.data.objects['02 | Focus '+suffix]
    me=ob.data
    assert not me.has_custom_normals and len(me.vertices)==979
    lid=ob.vertex_groups['lid'+suffix];head=ob.vertex_groups['head']
    # 105 sclera points, 126 lower lid points, then upper lid loops.
    for row in range(3):
        for i in range(21):
            index=231+21*row+i
            v=me.vertices[index]
            w=max(.064,sin(pi*i/20.)**.80)
            assert abs(v.co.x*1000-sign*(29+4.8*i))<.002
            assert abs(lid.weight(index)-w*[1.,1.,.85][row])<.00002
            # Turn the lower rim inward. Keep the centre arc above the rotating iris.
            v.co.y+=w*[17.75,6.5,-.10][row]*.001
            v.co.z+=(.14+.86*w)*[1.70,-2.85,-2.75][row]*.001
    for i in range(21):
        index=273+i
        amount=.88*max(.064,sin(pi*i/20.)**.80)
        lid.add([index],amount,'REPLACE')
        head.add([index],1-amount,'REPLACE')
    me.update()
    print('RIM',suffix,'positions 231:294 weights 273:294',flush=True)
s=export.read_text('utf8')
ARGS=['export']
exec(compile("if 'export' in ARGS:"+s.split("if 'export' in ARGS:")[1].split('def update():')[0],'game.py','exec'),globals())
print('GLB',sha(ROOT/'oath.glb'),'Blend',sha(ROOT/'oath.blend'))
