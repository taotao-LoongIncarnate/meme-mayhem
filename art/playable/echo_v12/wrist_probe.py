"""Isolate rest-space triangle locations in the wrist, separate from contact pads.
No changes to the scene, mesh, or poses. Signature check tolerates vertex reordering.
"""
from pathlib import Path
import sys,json,hashlib
import numpy as np
from mathutils.bvhtree import BVHTree
D=Path(__file__).resolve().parent
N=Path(str(Path(__import__("os").environ.get("FIGHTER_PROJECT_ROOT", Path(__file__).resolve().parents[2])) / ".runs/next_fighters"))
sys.path.insert(0,str(N/'rig'));sys.dont_write_bytecode=True
import fighter_rig as rig
exec((D/'sections.py').read_text(encoding='utf8'))
exec((D/'branches.py').read_text(encoding='utf8').split('def section(')[0])
def immutable(ctx):
 d,read,names=ctx['d'],ctx['read'],ctx['joints']
 sig={}
 for pr in d['meshes'][0]['primitives']:
  mat=d['materials'][pr['material']]['name']
  if mat not in ['echo.Canvas','echo.Satin']:continue
  att=pr['attributes']
  q,w,p=[read(att[k]) for k in ('JOINTS_0','WEIGHTS_0','POSITION')]
  faces=read(pr['indices']).reshape(-1,3).astype(int)
  if mat=='echo.Satin':
   exclude=np.isin(q,[names.index(k) for k in ['thumb.L','thumb.R','fingers.L','fingers.R','prop_socket.L','hand.L','hand.R']])
   h=(exclude*w).sum(axis=1)>.95
   graph={}
   for i,j,k in faces[h[faces].all(axis=1)]:
    for a,b in [(i,j),(j,k),(k,i)]:
     graph.setdefault(a,set()).add(b);graph.setdefault(b,set()).add(a)
   nails=np.zeros(len(p),bool)
   while graph:
    stack=[next(iter(graph))];seen=set()
    while stack:
     i=stack.pop()
     if i not in seen:seen.add(i);stack.extend(graph.pop(i)-seen)
    if np.ptp(p[list(seen)],axis=0).max()<.05:nails[list(seen)]=True
   faces=faces[~nails[faces].any(axis=1)]
  sig[mat]={}
  for group,keys in [('shape',['POSITION']),('all',sorted(att))]:
   # Each triangle is canonicalized by cyclic shifts only; opposite winding is significant.
   columns=[read(att[k]).view('u1').reshape(len(p),-1) for k in keys]
   values=list(map(bytes,np.column_stack(columns)))
   keys3=[]
   for i,j,k in faces:
    a,b,c=values[i],values[j],values[k]
    keys3.append(min(a+b+c,b+c+a,c+a+b))
   sig[mat][group]=hashlib.sha256(b''.join(sorted(keys3))).hexdigest()
 return sig
def source(version):
 ctx={'__file__':str(D/'audit.py')}
 sys.argv=['audit.py',version]
 exec((D/'audit.py').read_text(encoding='utf8').split('pos,w,idx=map')[0],ctx)
 return ctx
previous=immutable(source('A'));ctx=source('C')
new=immutable(ctx)
result={'sha':ctx['result']['sha256'],'A':previous,'C':new}
print('CANONICAL',previous,new,flush=True)
d,read,names=ctx['d'],ctx['read'],ctx['joints']
prims=d['meshes'][0]['primitives']
skin=next(p for p in prims if d['materials'][p['material']]['name']=='echo.Skin')
a=skin['attributes']
xyz=read(a['POSITION']).astype(float);q=read(a['JOINTS_0']);w=read(a['WEIGHTS_0'])
tri=read(skin['indices']).reshape(-1,3).astype(int)
poses={**json.loads((D/'live_motion.json').read_text()),**json.loads((N/'motion/contact_fix/live_motion.json').read_text()),**{k:v['skin'] for k,v in json.loads((D/'contact.json').read_text()).items()}}
for side in ['L','R']:
 wrist,axes=basis(side)
 mask=(xyz[:,0]>.5) if side=='L' else (xyz[:,0]<-.5)
 ids,f=np.unique(tri[mask[tri].all(axis=1)].ravel(),return_inverse=True)
 f=f.reshape(-1,3);p=xyz[ids];rest=1e3*(p-wrist)@axes.T
 h=np.column_stack((p,np.ones(len(p))))
 prop=names.index('prop_socket.L')
 if side=='L':
  parts=hardware(prims,d,read,prop,wrist,axes,None)
  trees={k:hit_tree(v) for k,v in parts.items()}
 frames=result[side]={}
 def limits(indices):
  centers=rest[f[np.unique(indices)]].mean(axis=1)
  return [centers.min(axis=0).round(2).tolist(),centers.max(axis=0).round(2).tolist()]
 for label,pose in poses.items():
  mats=np.array([pose[k] for k in names])
  v=sum(np.einsum('ij,ijk->ik',h,mats[q[ids,i]])*w[ids,i,None] for i in range(4))
  tree=hit_tree(v[f])
  pairs=np.array([(i,j) for i,j in tree.overlap(tree) if i<j and not set(f[i]).intersection(f[j])])
  row=frames[label]=dict(self_pairs=len(pairs))
  if len(pairs):row['self_bounds']=limits(pairs.ravel())
  if side=='L':
   local=1e3*((v-mats[prop,3])@np.linalg.inv(mats[prop,:3])-wrist)@axes.T
   tree=hit_tree(local[f])
   overlaps=[i for t in trees.values() for i,j in tree.overlap(t)]
   if overlaps:
    row['device_bounds']=limits(overlaps)
    near=local[f[np.unique(overlaps)]].mean(axis=1)
    row['posed_bounds']=[near.min(axis=0).round(2).tolist(),near.max(axis=0).round(2).tolist()]
    print('BEZEL',side,label,row,flush=True)
 span=np.array([r['self_bounds'] for r in frames.values() if r['self_pairs']])
 if span.size:print('RANGE',side,span[:,0,:].min(axis=0),span[:,1,:].max(axis=0),flush=True)
(D/'wrist_report.json').write_text(json.dumps(result,indent=2))

