"""Cross-sections and unchanged-geometry regression from GLB, excluding only hand skins and nail islands."""
import os,sys,hashlib,json,numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(__import__("os").environ.get("FIGHTER_PROJECT_ROOT", Path(__file__).resolve().parents[2])) / "tooling/next_fighters/rig"))
import fighter_rig as rig
def basis(s):
 def conv(q):return np.array((q[0],q[2],-q[1]))
 return conv(rig.anchors('echo')['wrist.'+s]),np.array([conv(v) for v in rig.axes(*rig.bones('echo')['hand.'+s][:2])])
def section(p,t,axis,c,abscissa):
 # Nodes correspond to cut edges. Connected 2-regular loops are independent
 # closed contours. No proximity weld and no reliance on the original indices.
 above=p[:,axis]>c
 graph={};pos={}
 for face in t[above[t].any(axis=1)&~above[t].all(axis=1)]:
  edges=[]
  for i,j in zip(face,[face[1],face[2],face[0]]):
   if above[i]==above[j]:continue
   k=tuple(sorted((i,j)))
   edges.append(k)
   pos[k]=p[i]+(p[j]-p[i])*(c-p[i,axis])/(p[j,axis]-p[i,axis])
  i,j=edges;graph.setdefault(i,[]).append(j);graph.setdefault(j,[]).append(i)
 bad=sum(len(v)!=2 for v in graph.values())
 spans=[]
 while graph:
  seen=set();stack=[next(iter(graph))]
  while stack:
   i=stack.pop()
   if i not in seen:seen.add(i);stack.extend(graph.pop(i))
  q=np.array([pos[i] for i in seen])[:,abscissa]
  spans.append([float(q.min()),float(q.max())])
 spans.sort()
 return dict(closed_rings=len(spans),bad_degree=bad,width_ranges=np.round(spans,4).tolist(),projected_gaps=[round(b[0]-a[1],4) for a,b in zip(spans,spans[1:])])
def digest(a):
 return hashlib.sha256(a.tobytes()).hexdigest()
def observe(version):
 tmp={'__file__':str(D/'audit.py')}
 sys.argv=['audit.py',version]
 exec((D/'audit.py').read_text(encoding='utf8').split('pos,w,idx=map')[0],tmp)
 doc=tmp['d'];read=tmp['read'];names=tmp['joints']
 report=dict(sha=tmp['result']['sha256'],preserved={})
 for pr in tmp['prims']:
  key=doc['materials'][pr['material']]['name']
  attr=pr['attributes']
  p=read(attr['POSITION'])
  t=read(pr['indices']).astype(int).reshape(-1,3)
  q=read(attr['JOINTS_0']);w=read(attr['WEIGHTS_0'])
  keep=np.ones(len(p),dtype=bool)
  if key=='echo.Skin':
   keep=np.abs(p[:,0])<.5
   for s in ['R','L']:
    wrist,axes=basis(s)
    coords=(p-wrist)@axes.T*1000
    if s=='R':
     faces=t[(p[t,0]<-.5).all(axis=1)]
     report['R']={f'A{c}':section(coords,faces,1,c,0) for c in [95.17,122.31,147.27,164.71]}
    else:
     faces=t[((p[t,0]>.5)&(coords[t,2]>41)).all(axis=1)]
     report['L']={f'U{c}':section(coords,faces,0,c,1) for c in [-12.27,-22.43,-35.17]}
  if key=='echo.Satin':
   # Nails were ellipsoids in A, are curved open keratin sheets in C.
   # Screen readout and shell are reserved by their much larger extent.
   sel=np.isin(q,[names.index(k) for k in ['thumb.L','thumb.R','fingers.L','fingers.R','prop_socket.L','hand.L','hand.R']])
   region=t[((sel*w).sum(axis=1)[t]>.95).all(axis=1)]
   graph={}
   for i,j,k in region:
    graph.setdefault(i,set()).update((j,k));graph.setdefault(j,set()).update((k,i));graph.setdefault(k,set()).update((i,j))
   nails=[]
   while graph:
    stack=[next(iter(graph))];seen=set()
    while stack:
     i=stack.pop()
     if i not in seen:seen.add(i);stack.extend(graph.pop(i)-seen)
    if np.ptp(p[list(seen)],axis=0).max()<.05:
     nails.append(len(seen))
     keep[list(seen)]=False
   report['nails']=nails
  mask=keep[t].all(axis=1)
  # Remap within the filtered vertex array. Retain GLB order and winding.
  idx=(keep.cumsum()-1)[t[mask]]
  report['preserved'][key]={name:digest(read(a)[keep]) for name,a in attr.items()}
  report['preserved'][key].update(tris=len(idx),indices=digest(idx))
 return report
a=observe('A');b=observe('C')
delta={k:[field for field in v if v[field]!=b['preserved'][k].get(field)] for k,v in a['preserved'].items()}
print('NONHAND',delta,'NAILS',a['nails'],b['nails'],flush=True)
print('CUT',b['R'],b['L'],flush=True)
(D/'branches.json').write_text(json.dumps(dict(A=a,C=b,difference=delta),indent=2))

