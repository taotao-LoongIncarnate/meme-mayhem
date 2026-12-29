"""Echo 30107a1d. One candidate. Only right palm positions/normals and seat weights."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
import json,struct,numpy as np,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent

import bpy
assert bpy.app.background and not (D/'deliver').exists()
P=Path(__file__).resolve().parents[3]
base=D.parent/'echo_v12'/'bearing'
raw=(base/'echo.glb').read_bytes()
sha=hashlib.sha256(raw).hexdigest()
assert sha=='30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d'
magic,v,length,n,t=struct.unpack_from('<4s4I',raw)
assert magic==b'glTF' and v==2 and len(raw)==length
d=json.loads(raw[20:20+n])
def read(i):
 a=d['accessors'][i]
 b=d['bufferViews'][a['bufferView']]
 count={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1,'MAT4':16}[a['type']]
 assert 'byteStride' not in b
 dtype={5126:'<f4',5121:'B',5123:'<u2',5125:'<u4'}[a['componentType']]
 pos=28+n+b.get('byteOffset',0)+a.get('byteOffset',0)
 return np.frombuffer(raw,dtype,count*a['count'],pos).reshape(-1,count)
joints=[d['nodes'][j]['name'] for j in d['skins'][0]['joints']]
assert len(joints)==len(set(joints))==45
assert {'palm_socket.R','prop_socket.L','jaw','hair.L','brow.R','eye.L','lid.L','thumb.R','fingers.L'}<=set(joints)
assert len(d['meshes'])==len(d['skins'])==1

def unit(x):return x/np.maximum(1e-9,np.linalg.norm(x,axis=-1,keepdims=True))
def fall(r):
 a=np.clip(r,0,1)
 return a*a*(3-2*a)
def G(r):return np.exp(-r*r)

def deform(m,pts,q,w):
 T=sum(m[q[:,j]]*w[:,j,None,None] for j in range(4))
 return np.einsum('ij,ijk->ik',np.column_stack([pts,np.ones(len(pts))]),T)
def cross_test(a,b):
 # Open edges vs triangle. Excludes adjacency separately. No claim about
 # coplanar boundaries, swept contacts, or untested motions.
 hit=np.zeros(len(a),bool)
 for u,v in ((a,b),(b,a)):
  h,j,k=v.transpose(1,0,2);r=j-h;s=k-h;N=np.cross(r,s)
  for i in range(3):
   x=u[:,i]-h;t=u[:,i-1]-u[:,i]
   det=(t*N).sum(1)
   good=abs(det)>1e-10
   l=-(x*N).sum(1)/np.where(good,det,1.)
   pt=x+l[:,None]*t
   b1=(N*np.cross(pt,s)).sum(1)
   b2=(N*np.cross(r,pt)).sum(1)
   hit|=good&(l>0)&(l<1)&(b1>0)&(b2>0)&(b1+b2<(N*N).sum(1))
 return hit
def collision(a,b,own=None):
 # Pairs involving any altered triangle versus the complete skin and outfit.
 lo=a.min(1);hi=a.max(1)
 left=b.min(1);right=b.max(1)
 I=np.where(((left<=hi.max(0))&(right>=lo.min(0))).all(1))[0]
 if not len(I):return []
 ll=left[I];rr=right[I];pairs=[]
 for start in range(0,len(a),16):
  u,v=np.where(((lo[start:start+16,None]<=rr)&(hi[start:start+16,None]>=ll)).all(2))
  u+=start;v=I[v]
  if own is not None:
   match=(own[0][u,:,None]==own[1][v,None,:]).any((1,2))
   u=u[~match];v=v[~match]
  if len(u):
   pick=cross_test(a[u],b[v])
   pairs.extend(zip(u[pick].tolist(),v[pick].tolist()))
 return pairs

def M(a):return np.vstack([np.asarray(a).reshape(3,4),[0,0,0,1]])
motion=P/'.runs/next_fighters/motion'
files={'594':motion/'strike_5414d48c/.new/trajectory.tsv.594.0.json','162':motion/'recall_5414d48c/.new/trajectory.tsv.162.0.json'}
frames={k:json.loads(path.read_bytes())['echo'] for k,path in files.items()}
def frame(key):
 e=frames.get(key,frames['594'])
 W=M(e['skeleton_to_world'])
 m=np.linalg.inv(W)@np.array([M(e['m'][e['names'].index(j)]) for j in joints])
 pose={j:M(v)[:3,3] for j,v in e['rest' if key=='rest' else 'pose'].items()}
 if key=='rest':m=np.tile(np.eye(4),(45,1,1))
 return m[:,:3].transpose(0,2,1),pose,M(e['rest']['neck'])[1,3]
pr=d['meshes'][0]['primitives'][5]
assert d['materials'][pr['material']]['name']=='echo.Canvas'
p,q,w=[read(pr['attributes'][k]) for k in ['POSITION','JOINTS_0','WEIGHTS_0']]
f=read(pr['indices']).reshape(-1,3).astype(int)
idx=np.arange(len(p));x,y,z=p.T*1000
yoke=((idx>=2300)&(idx<4320))|((idx>=5200)&(idx<7200))
pocket=((idx>=18111)&(idx<=18468))|(idx>=28792)
panel=((idx>=18111)&(idx<=18169))|((idx>=28792)&(idx<=28847))
L=joints.index('thigh.L');R=joints.index('thigh.R');B=joints.index('pelvis')
def recut(strength):
 # A trouser yoke carries the upper pocket and tapers into the posterior
 # thigh. Apply the same field through the patch, gusset, welt and seat.
 out=w.copy();joint=q.copy()
 inband=(yoke|pocket)&(abs(x)<230)&(y>645)&(y<987)&(z<-57)
 hip=(q==L)|(q==R)
 has=(hip&(w>0)).any(1)&(((q==B)|hip|(w==0)).all(1))
 mask=inband&has
 side=fall((230-abs(x))/95)
 rear=fall((-z-57)/66)
 h=fall((y-657)/157)*fall((986-y)/102)
 gain=strength*side*rear*h
 change=(w*hip).sum(1)*gain
 change[~mask]=0
 change[change<.0005]=0
 extra=(change>0)&~((q==B)&(w>0)).any(1)
 joint[extra,1]=B
 out+=((joint==B).astype('f')-hip.astype('f'))*change[:,None]
 assert np.max(abs(out.sum(1)-w.sum(1)))<1e-5 and out.min()>=0
 return joint,out
def clearance(points,tris):
 # Exact point to triangle distances. End point tests cover all three edges.
 a,b,c=tris.transpose(1,0,2)
 n=unit(np.cross(b-a,c-a))
 out=[]
 for pt in points:
  dist=((pt-a)*n).sum(1)**2
  valid=np.ones(len(a),bool)
  for l,r in [(a,b),(b,c),(c,a)]:
   E=r-l
   valid&=(np.cross(E,pt-l)*n).sum(1)>=0
  dist[~valid]=np.inf
  for l,r in [(a,b),(b,c),(c,a)]:
   E=r-l
   k=np.clip(((pt-l)*E).sum(1)/np.maximum(1.e-10,(E*E).sum(1)),0,1)
   dist=np.minimum(dist,((pt-l-k[:,None]*E)**2).sum(1))
  out.append(float(np.sqrt(dist.min())))
 return np.round(np.percentile(out,[0,50,95,100]),2).tolist()
def carve(rest):
 # x radial, y distal, z palmar in mm. The thumb tip, all four long rays
 # and the carpal/forearm blend are excluded even at full extension.
 x,y,z=rest.T
 mask=fall((y-23)/20)*fall((94-y)/15)*fall((69-x)/13)*fall((x+50)/13)
 # Preserve small-finger commissure and index cleft.
 mask*=fall((92+.16*np.minimum(x,0)-y)/10)
 # Move obliquely out of the thenar heel. The old groove is near (47,59).
 # Support its floor without rounding the thumb shaft or filling the saddle.
 contour=fall((z-4)/17)
 mound=G((x-27-.49*(y-35))/19)*G((y-47)/27)
 saddle=G((x-46-.09*(y-54))/11.8)*G((y-56)/14)
 crest=G((x-18)/12)*G((y-52)/21)
 wedge=G((x-51-.53*(y-44))/12)*G((y-43)/16)
 # Fan out the rectilinear longitudinal grooves. Keep the central cup,
 # roll a low transverse apron below the finger bases.
 hollow=G((x-1+.20*(y-54))/13)*G((y-63)/23)
 arch=G((y-80-.15*x+.004*x*x)/10.8)*G((x+1)/36)
 ulnar=G((x+29+.13*(y-47))/14)*G((y-49)/26)
 slope=G((x+13-.24*(y-57))/12)*G((y-54)/20)
 dz=contour*(3.6*mound+3.45*saddle-1.15*crest+2.2*hollow+2.0*arch+1.55*ulnar+1.15*slope)
 dx=contour*(1.85*crest-.96*ulnar-2.75*G((x-4)/20)*G((y-68)/17))
 dx+=1.3*wedge*fall((z+3)/16)
 dy=-2.25*wedge*fall((z+3)/16)-1.40*contour*mound+1.35*arch*contour
 delta=np.column_stack((dx,dy,dz))*mask[:,None]
 delta[np.linalg.norm(delta,axis=1)<.04]=0
 return delta

def palm():
 wrist=np.array([-.724,.989,.024])
 axes=np.array([[-.639118290793534,-.7578103988415507,.13134386084153982],[.7691084516328968,-.6297297680514294,.10914489844578663],[0,.17077417438682832,.9853101955031711]])
 skin=d['meshes'][0]['primitives'][0]
 att=skin['attributes']
 xyz=read(att['POSITION'])
 tri=read(skin['indices']).reshape(-1,3).astype(int)
 ids,f=np.unique(tri[(xyz[tri,0]<-.50).all(axis=1)].ravel(),return_inverse=True)
 f=f.reshape(-1,3)
 assert (len(ids),len(f))==(2343,4682)
 p=xyz[ids].astype(float)
 rest=1000*(p-wrist)@axes
 delta=carve(rest)
 touch=np.linalg.norm(delta,axis=1)>0
 affected=touch[f].any(axis=1)
 p2=(p+.001*delta@axes.T).astype('<f4')
 assert touch.sum()==159 and affected.sum()==398
 return (0,ids[touch],p2[touch],ids[np.unique(f[affected])],None,None)
def screening(Q,W,changed,hand):
 # Test garment geometry and skin vs both hip panels through the actions.
 poses=json.loads((D/'live_motion.json').read_bytes())
 matrices={k:np.asarray([a[j] for j in joints]) for k,a in poses.items()}
 matrices.update({k:frame(k)[0] for k in files})
 skin=d['meshes'][0]['primitives'][0]
 v,j,g=[read(skin['attributes'][k]) for k in ('POSITION','JOINTS_0','WEIGHTS_0')]
 new=v.copy()
 new[hand[1]]=hand[2]
 fingers=read(skin['indices']).reshape(-1,3)
 fingers=fingers[(abs(v[fingers,0])>.5).all(1)]
 # Unify GLB UV splits by exact position for the adjacency exclusion.
 weld=np.unique(p,axis=0,return_inverse=True)[1].reshape(-1)
 trids=np.where(yoke[f].all(1)&(y[f].max(1)>500))[0]
 moving=trids[changed[f[trids]].any(1)]
 patch=np.where(panel[f].all(1))[0]
 allseat=np.where(changed[f].any(1))[0]
 posed={}
 for key,m in matrices.items():
  results=[]
  for version in [0,1]:
   qp,wp=(Q,W) if version else (q,w)
   pantaloon=deform(m,p,qp,wp)*1000
   palms=deform(m,new if version else v,j,g)*1000
   def pairs(a,b):
    aa=f[a];bb=f[b]
    rawpairs=collision(pantaloon[aa],pantaloon[bb],(weld[aa],weld[bb]))
    return sorted(set(tuple(sorted((int(a[k]),int(b[l])))) for k,l in rawpairs))
   mesh=pairs(moving,trids)
   panelpairs=pairs(patch,trids)
   skins=collision(pantaloon[f[allseat]],palms[fingers])
   near=f[trids]
   near=near[(y[near].max(1)>610)&(z[near].min(1)<-38)]
   dist=clearance(pantaloon[panel],pantaloon[near])
   results.append({'self':mesh,'panel':panelpairs,'hands':len(skins),'gap_mm':dist})
  posed[key]=results
 return posed

def deliver(changes):
 import bpy
 assert bpy.app.background and not (D/'deliver').exists()
 blend=base/'echo.blend'
 # The queue binds the native input by digest before launching Blender.
 bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False,use_scripts=False)
 bpy.context.preferences.filepaths.save_version=0
 obj=bpy.data.objects['Echo']
 assert len(obj.find_armature().data.bones)==45 and len(obj.data.materials)==7
 me=obj.data
 coords=np.array([tuple(v.co) for v in me.vertices])
 where=coords[:,[0,2,1]]*[1,1,-1]
 lookup={}
 def key(v):return tuple(np.round(v*1000000).astype(int))
 for i,x in enumerate(where):lookup.setdefault(key(x),[]).append(i)
 def find(pos):
  vals=lookup.get(key(pos),[])
  if not vals:vals=np.flatnonzero((abs(where-pos)<2e-7).all(axis=1)).tolist()
  assert vals and all(abs(where[j]-pos).max()<2e-7 for j in vals)
  return vals
 def weights(qq,ww):return {joints[j]:float(k) for j,k in zip(qq,ww) if k>0}
 hmap={};records=[];patch=bytearray(raw)
 def apply(prim,ch,indices,values):
  original=read(prim['attributes'][ch])
  offset=original.ctypes.data-np.frombuffer(raw,dtype='u1').ctypes.data
  assert len(indices)==len(values)
  stride=original.strides[0]
  vals=values.astype(original.dtype)
  assert 0<offset<len(raw) and len(vals[0].tobytes())==stride
  writable=np.ndarray(original.shape,dtype=original.dtype,buffer=patch,offset=offset)
  assert np.array_equal(original,writable)
  writable[indices]=vals
  assert np.array_equal(writable[indices],vals)
 prims=d['meshes'][0]['primitives']
 for prim_id,ids,pos,halo,Q,W in changes:
  prim=prims[prim_id]
  orig=read(prim['attributes']['POSITION'])
  if pos is not None:
   for i,v in zip(ids,pos):
    target=find(orig[i])
    assert len(target)==1
    j=target[0]
    me.vertices[j].co=(float(v[0]),float(-v[2]),float(v[1]))
    records.append(dict(primitive=prim_id,index=int(i),blend=j,xyz=v.tolist()))
   apply(prim,'POSITION',ids,pos)
   me.update();bpy.context.view_layer.update()
   normals=[]
   for i in halo:
    j=find(orig[i])[0]
    v=me.vertices[j].normal
    normals.append((v[0],v[2],-v[1]))
   normals=np.array(normals)
   assert np.min(np.linalg.norm(normals,axis=1))>.999
   assert (normals*read(prim['attributes']['NORMAL'])[halo]).sum(1).min()>.82
   apply(prim,'NORMAL',halo,normals)
  if Q is not None:
   q0=read(prim['attributes']['JOINTS_0']);w0=read(prim['attributes']['WEIGHTS_0'])
   assert abs(W.sum(1)-1).max()<1e-5 and W.min()>=0
   for i,qrow,wrow in zip(ids,Q,W):
    old=weights(q0[i],w0[i]);new=weights(qrow,wrow)
    for j in find(orig[i]):
     if j in hmap:
      assert hmap[j]==new
      continue
     before={obj.vertex_groups[g.group].name:g.weight for g in me.vertices[j].groups if g.weight>0}
     assert all(abs(before.get(k,0)-old.get(k,0))<.00001 for k in (set(before)|set(old)))
     for name in set(before)-set(new):obj.vertex_groups[name].remove([j])
     for name,val in new.items():obj.vertex_groups[name].add([j],val,'REPLACE')
     records.append(dict(primitive=prim_id,index=int(i),blend=j,old=old,new=new))
     hmap[j]=new
   apply(prim,'JOINTS_0',ids,Q)
   apply(prim,'WEIGHTS_0',ids,W)
 assert len(raw)==len(patch) and raw[:28+n]==patch[:28+n]
 dst=D/'deliver'
 dst.mkdir()
 saved=bpy.ops.wm.save_as_mainfile(filepath=str(dst/'echo.blend'),compress=True,copy=True)
 if saved!={'FINISHED'}:raise RuntimeError('native save failed')
 with (dst/'echo.glb').open('xb') as file:
  if file.write(patch)!=len(patch):raise IOError('short GLB write')
 info={'baseline':sha,'changed_bytes':int((np.frombuffer(raw,'u1')!=np.frombuffer(patch,'u1')).sum()),
       'candidate':hashlib.sha256(patch).hexdigest(),'source':None,'native_saved':True,
       'edits':records}
 (dst/'delta.json').write_text(json.dumps(info,indent=1))
 print('delivered',info['candidate'],info['source'],info['changed_bytes'],flush=True)

def main():
 hand=palm()
 Q,W=recut(.49)
 change=(W!=w).any(1)
 ids=np.flatnonzero(change)
 assert len(ids)==971 and np.sum(change&pocket)==716
 assert not (change&~(yoke|pocket)).any()
 assert not (change&(y<=645)).any()
 seat=(5,ids,None,None,Q[ids],W[ids])
 print('Bounded hand and hip deltas',len(hand[1]),len(hand[3]),len(ids),flush=True)
 records=screening(Q,W,change,hand)
 assert len(records)==28
 with (D/'limits.json').open('x',encoding='utf8') as log:json.dump(records,log,indent=1)
 excluded=[]
 for k,(a,b) in records.items():
  if any(pair not in a[zone] for zone in ('self','panel') for pair in b[zone]) or b['hands']>a['hands']:
   excluded.append(k)
 print('New disjoint trouser face pairs or hand count increase',excluded,flush=True)
 if excluded:return
 deliver([hand,seat])
if __name__=='__main__':main()

