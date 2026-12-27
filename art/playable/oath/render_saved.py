"""Render the frozen editable file without running any mesh generator or exporter."""
from pathlib import Path
import bpy, json, os, math, sys
from math import sqrt,sin,cos
from mathutils import Vector as V, Matrix, Euler, Quaternion
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0,os.environ.get("FIGHTER_RIG",str(Path(__file__).resolve().parent/"inputs")))
import fighter_rig as rig
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'oath.blend'))
scene=bpy.context.scene
arm=bpy.data.objects['FighterRig'];camera=scene.camera;cam=camera.data
scene.render.engine='CYCLES';scene.render.threads_mode='FIXED';scene.render.threads=3
scene.cycles.device='CPU';scene.cycles.denoising_use_gpu=False;scene.cycles.samples=7
assert len(arm.pose.bones)==45
meshes=[o for o in scene.objects if o.type=='MESH']
assert sum(len(o.data.loops)-len(o.data.polygons)*2 for o in meshes)==105330
assert all(o.parent==arm for o in meshes)
assert len([im for im in bpy.data.images if im.packed_file])==6
print("Saved source checked",len(meshes),"mesh objects",flush=True)
A={k:V(v)*1000 for k,v in rig.anchors("oath").items()}
X=V((1,0,0))
ARGS=['pose','detail','body','face','hands']
def side(s):return '.L' if s>0 else '.R'
def rot(x=0,y=0,z=0):return Euler((x,y,z)).to_matrix()
def execute(filename):exec(compile((ROOT/filename).read_text(encoding='utf-8-sig'),filename,'exec'),globals())
studio=(ROOT/'studio.py').read_text(encoding='utf8')
exec(compile(studio[studio.index('def shot('):],'studio.py','exec'),globals())

