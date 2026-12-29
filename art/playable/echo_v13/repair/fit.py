"""Echo 30107a1d. Static rest-space trouser yoke and pocket seam fit investigation."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
import json,struct,numpy as np,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent




base=D.parents[1]/'echo_v12'/'bearing'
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
data=json.loads((D/'poses.json').read_bytes())
frames=data['capture']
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

def fix(strength=.52,side=.55,back=30,relief=4.2):
 # The seat, yoke, pocket and turned seam all share the same spatial field.
 # Blend across the SIDE of the hip rather than stopping at a fixed x.
 out=w.copy();joint=q.copy();v=p.copy()
 hip=(q==L)|(q==R)
 mask=(yoke|pocket)&(hip&(w>0)).any(1)&(((q==B)|hip|(w==0)).all(1))
 outer=fall((abs(x)-137)/65)
 high=fall((1032-y)/93)
 low=fall((y-656)/165)
 arc=fall((-z+back)/(122+back))
 gain=(strength+(side-strength)*outer)*arc*low*high
 change=(w*hip).sum(1)*gain
 change[~mask]=0
 change[change<.0005]=0
 joint[(change>0)&~((q==B)&(w>0)).any(1),1]=B
 out+=((joint==B).astype('f')-hip.astype('f'))*change[:,None]
 # Press the high spot on the right rear trouser shell below the outer
 # pocket facing into the lining. Keep all four welt arcs unchanged.
 hollow=yoke*G((x+157)/27)*G((y-914)/26)*fall((-z-90)/48)
 hollow[hollow<.02]=0
 v[:,0]+=.00036*relief*hollow
 v[:,2]+=.00093*relief*hollow
 assert np.max(abs(out.sum(1)-w.sum(1)))<1e-5 and out.min()>=0
 return v,joint,out
trids=np.where(yoke[f].all(1)&(y[f].max(1)>500))[0]
patch=np.where(panel[f].all(1))[0]
weld=np.unique(p,axis=0,return_inverse=True)[1].reshape(-1)
def pairs(V,a,b):
 aa=f[a];bb=f[b]
 rawpairs=collision(V[aa],V[bb],(weld[aa],weld[bb]))
 return sorted(set(tuple(sorted((int(a[k]),int(b[l])))) for k,l in rawpairs))
def check(m,geometry):
 v,j,g=geometry
 V=deform(m,v,j,g)*1000
 moving=trids[((y[f[trids]]>640)&(y[f[trids]]<1000)).any(1)]
 a=pairs(V,moving,trids)
 b=pairs(V,patch,trids)
 # Right pocket's centerline and shape change of the left upper thigh.
 right=np.flatnonzero(panel&(x<0))
 def center(t):
  s=t/6
  xx=-115*(1-.06*s)
  yy=944-s*111-17*s**4
  return right[((x[right]-xx)**2+(y[right]-yy)**2).argmin()]
 C=V[[center(i) for i in range(7)]]
 # Evaluate area ratio on affected panels separately from collisions.
 group=f[moving]
 def area(A):
  d,e,h=A[group].transpose(1,0,2)
  return np.linalg.norm(np.cross(e-d,h-d),axis=1)
 rat=area(V)/np.maximum(1e-8,area(v*1000))
 return dict(self=a,panel=b,center=round(float(np.linalg.norm(np.diff(C,axis=0),axis=1).sum()),2),
  tiny=int((rat<.25).sum()),area=np.percentile(rat,[0,1,99,100]).round(4).tolist())
def main():
 dest=D/'fit.json'
 assert not dest.exists()
 matrices={k:np.array([data['live'][k][j] for j in joints]) for k in ['ko','sweep']}
 matrices.update({k:frame(k)[0] for k in ('rest','594','162')})
 result={}
 # Bounded material-ease tests. No pose-dependent function and no GLB output.
 for setting in [None,(.49,.47,20,4.2),(.49,.66,44,4.2),(.49,.8,60,4.2),(.49,.74,80,5.5)]:
  geom=(p,q,w) if not setting else fix(*setting)
  rows={k:check(m,geom) for k,m in matrices.items()}
  print(str(setting),[(k,len(r['self']),len(r['panel']),r['center'],r['tiny']) for k,r in rows.items()],flush=True)
  result[str(setting)]=rows
 with dest.open('x',encoding='utf8') as file:json.dump(result,file,indent=1)
if __name__=='__main__':main()
