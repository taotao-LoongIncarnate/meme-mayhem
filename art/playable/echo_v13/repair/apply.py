"""Apply a static Echo edit to the approved source. Blender 4.5 CPU, no game export.
Place this file in art/playable/echo_v13/repair, beside the verified delta.
"""
from pathlib import Path
import bpy,json,sys
D=Path(__file__).resolve().parent
assert bpy.app.background
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
assert not args
base=D.parents[1]/'echo_v12'/'bearing'/'echo.blend'
dst=D/'echo_repaired.blend'
assert base!=dst and base.is_file() and not dst.exists()
doc=json.loads((D/'delta.json').read_bytes())
assert doc['glb']=='30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d'
assert doc['blend']=='05d7ba724dd41881712a97309bbd2c02ed3ee314c8e38a9ef175e1493e4034ed'
# The local queue checks the source fingerprint before Blender starts.
bpy.ops.wm.open_mainfile(filepath=str(base),load_ui=False,use_scripts=False)
bpy.context.preferences.filepaths.save_version=0
obj=bpy.data.objects['Echo']
me=obj.data
arm=obj.find_armature()
def census():
 return (tuple(b.name for b in arm.data.bones),tuple(m.name for m in me.materials),
  len(me.vertices),len(me.edges),len(me.polygons),len(me.loops),tuple(uv.name for uv in me.uv_layers))
prior=census()
assert sum(len(face.vertices)-2 for face in me.polygons)==122000
assert len(prior[0])==45 and len(prior[1])==7
def key(values):return tuple(round(float(x)*1000000) for x in values)
def xyz(v):return (v[0],-v[2],v[1])
def near(a,b):return max(abs(x-y) for x,y in zip(a,b))<2.e-7
def same(a,b):return all(abs(a.get(k,0.)-b.get(k,0.))<.000012 for k in set(a)|set(b))
def groups(i):return {obj.vertex_groups[g.group].name:float(g.weight) for g in me.vertices[i].groups if g.weight>0}
vertices=[tuple(v.co) for v in me.vertices]
lookup={}
for i,p in enumerate(vertices):lookup.setdefault(key(p),[]).append(i)
pos={};wt={}
for row in doc['points']:
 old=xyz(row['from'])
 ids=lookup.get(key(old)) or [i for i,v in enumerate(vertices) if near(v,old)]
 assert ids and all(near(vertices[i],old) for i in ids)
 for i in ids:
  if 'to' in row:
   target=xyz(row['to'])
   assert near(pos.get(i,target),target)
   pos[i]=target
  if 'weights' in row:
   oldw=groups(i);neww=row['weights']
   assert same(row['prior'],oldw) and same(wt.get(i,neww),neww)
   assert (set(oldw)|set(neww))<={'pelvis','thigh.L','thigh.R'}
   assert abs(sum(neww.values())-1)<1e-5 and min(neww.values())>=0
   wt[i]=neww
for i,t in pos.items():me.vertices[i].co=t
for i,new in wt.items():
 for name in set(groups(i))-set(new):obj.vertex_groups[name].remove([i])
 for name,w in new.items():obj.vertex_groups[name].add([i],w,'REPLACE')
me.update()
bpy.context.view_layer.update()
assert census()==prior
assert all(near(v.co,pos.get(i,vertices[i])) for i,v in enumerate(me.vertices))
assert all(same(groups(i),w) for i,w in wt.items())
print('Echo native vertex changes',len(pos),'weights',len(wt),'census',prior[2:6],flush=True)
saved=bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True,copy=True)
if saved!={'FINISHED'}:raise RuntimeError('save failed')
