"""Hand geometry and plate-space inspection. Recompute all coordinates from the GLB."""
import os,sys,json
import numpy as np
from pathlib import Path
D=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__import__("os").environ.get("FIGHTER_PROJECT_ROOT", Path(__file__).resolve().parents[2])) / "tooling/next_fighters/rig"))
import fighter_rig as sharedrig
from mathutils.bvhtree import BVHTree
exec((D/'sections.py').read_text())
def hands(version):
 ctx={'__file__':str(D/'audit.py')}
 sys.argv=['audit.py',version]
 exec((D/'audit.py').read_text().split('pos,w,idx=map')[0],ctx)
 np=ctx['np'];d=ctx['d'];prims=ctx['prims'];read=ctx['read']
 skin=next(v for v in prims if d['materials'][v['material']]['name']=='echo.Skin')
 att=skin['attributes']
 xyz,q,w=[read(att[k]) for k in ['POSITION','JOINTS_0','WEIGHTS_0']]
 xyz=xyz.astype(float)
 tri=read(skin['indices']).reshape(-1,3).astype(int)
 joints=ctx['joints']
 bones=sharedrig.bones('echo');anchors=sharedrig.anchors('echo')
 records={'sha':ctx['result']['sha256']}
 def bvh(pts,faces):
  tree=BVHTree.FromPolygons(pts.tolist(),faces.tolist(),all_triangles=True)
  pairs=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(faces[i]).intersection(faces[j])]
  return pairs
 def gltf(p):return np.array([p[0],p[2],-p[1]])
 raw_poses=json.loads((D/'live_motion.json').read_text())
 motion=json.loads(Path(str(Path(__import__("os").environ.get("FIGHTER_PROJECT_ROOT", Path(__file__).resolve().parents[2])) / ".runs/next_fighters/motion/contact_fix/live_motion.json")).read_text())
 for s,side in [(-1,'.R'),(1,'.L')]:
  axis=np.array([gltf(v) for v in sharedrig.axes(*bones['hand'+side][:2])])
  wrist=gltf(anchors['wrist'+side])
  plate=1e3*(gltf(anchors['prop_socket.L'])-wrist)@axis.T+np.array([-133,8,0])
  selected=tri[(xyz[tri,0]*s>.50).all(axis=1)]
  ids,local=np.unique(selected.ravel(),return_inverse=True)
  p=xyz[ids]
  pp=(p-wrist)@axis.T*1e3
  local=local.reshape(-1,3)
  # Skin has no UV split at the wrist. Verify boundary edge degree without welding.
  edges=np.sort(np.concatenate([local[:,[i,(i+1)%3]] for i in range(3)]),axis=1)
  unique,counts=np.unique(edges,return_counts=True,axis=0)
  nbr={}
  for i,j in unique:nbr.setdefault(i,set()).add(j);nbr.setdefault(j,set()).add(i)
  groups=[]
  while nbr:
   stack=[next(iter(nbr))];group=set()
   while stack:
    i=stack.pop()
    if i not in group:group.add(i);stack+=list(nbr.pop(i,set())-group)
   groups.append(len(group))
  rec=records[side]=dict(vertices=len(p),triangles=len(local),boundary=int((counts==1).sum()),over2=int((counts>2).sum()),islands=sorted(groups,reverse=True))
  print('TOPOLOGY',version,side,rec,flush=True)
  rec['poses']={}
  pivot=joints.index('prop_socket.L')
  if s>0:
   parts=hardware(prims,d,read,pivot,wrist,axis,plate)
   rec['board_triangles']={k:len(v) for k,v in parts.items()}
   trees={k:hit_tree(v) for k,v in parts.items()}
   rec['cuts']=slices({'hand':pp[local],**parts})
  test={'rest':None,**raw_poses,**motion,**{k:v['skin'] for k,v in json.loads((D/'contact.json').read_text()).items()}}
  for key,m in test.items():
   v=p
   # The hand and the board share the same live prop socket. Project back
   # into its rest frame after skinning; do not measure against a fixed plane.
   if m:
    mats=np.array([m[k] for k in joints])
    h=np.column_stack([p,np.ones(len(p))])
    v=sum(np.einsum('ij,ijk->ik',h,mats[q[ids,i]])*w[ids,i,None] for i in range(4))
    if s>0:v=(v-mats[pivot,3])@np.linalg.inv(mats[pivot,:3])
   pairs=bvh(v,local)
   row=rec['poses'][key]={'self_pairs':len(pairs)}
   if pairs and key in ('rest','recall','guard','idle'):
    mid=pp[local[np.array(pairs)]].mean(axis=2)
    row['crossing_mm']=mid[:4].round(3).tolist()
    print('X',version,side,key,len(pairs),mid[:1].round(2).tolist(),flush=True)
   if s>0:
    pts=(v-wrist)@axis.T*1e3
    x,y,z=pts.T
    tree=hit_tree(pts[local])
    row['collisions']={k:len(tree.overlap(t)) for k,t in trees.items()}
    if key=='rest':
     print('CASE',rec['board_triangles'],row['collisions'],flush=True)
    # Clear right-edge bevel (<=5.5), bottom/top corners, arrow, display, torx and wrench.
    flat=(x<5.5)&(x>-90)&(y>37)&(y<156)
    z0=plate[2]
    gap=z-(z0+11)
    # Contact bands delimited by the independent fingertip gaps.
    fing=[]
    for name,lo,hi in [('index',122,156),('middle',97,122),('ring',73,97),('little',37,73),('thumb',37,156)]:
     thumb=name=='thumb'
     which=flat&(y>lo)&(y<hi)&(x<-42 if thumb else x<5.5)&(z<z0 if thumb else z>=z0)
     g=(z0-11-z) if thumb else gap
     i=np.argmin(np.where(which,g,np.inf))
     near=pts[which&(g<=.25)]
     fing.append(dict(name=name,projected_mm2=projected_area(pts,local,which,g),minimum_mm=round(float(g[i]),4),where_mm=pts[i].round(3).tolist(),near_vertices=len(near),widths_mm=np.ptp(near,axis=0).round(3).tolist() if len(near) else []))
    row['pads']=fing
    row['core_under_plane']=int((flat&(np.abs(z-z0)<11-.05)).sum())
    row['board_center_mm']=plate.tolist()
    if key=='rest':print('PADS',version,fing,flush=True)
  print('SELF',version,side,max(v['self_pairs'] for v in rec['poses'].values()),flush=True)
 (D/('hand_'+version+'.json')).write_text(json.dumps(records,indent=2)+'\n')
for k in ['A','C']:hands(k)


