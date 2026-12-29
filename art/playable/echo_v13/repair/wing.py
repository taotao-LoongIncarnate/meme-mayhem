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

def fix(fan=20,spread=.47):
 strength,side,back,relief=.49,.47,20,4.2
 # The seat, yoke, pocket and turned seam all share the same spatial field.
 # Blend across the SIDE of the hip rather than stopping at a fixed x.
 out=w.copy();joint=q.copy();v=p.copy()
 hip=(q==L)|(q==R)
 mask=(yoke|pocket)&(hip&(w>0)).any(1)&(((q==B)|hip|(w==0)).all(1))
 outer=fall((abs(x)-137)/65)
 high=fall((1032-y)/93)
 low=fall((y-656)/165)
 arc=fall((-z+back)/(122+back))
 # Retain the side seam, including its folded neighbours up to z=-36 mm.
 gain=fall((242-abs(x))/21)*fall((-z-36)/26)*(strength+(side-strength)*outer)*arc*low*high
 # Fan the leading side toward, but not through, the front pleat.
 reach=fall((-z+fan)/(122+fan))*fall((48-z)/45)
 fulcrum=fall((abs(x)-170)/56)*fall((y-766)/104)*(x>0)
 wing=(strength+(spread-strength)*outer)*reach*low*high
 gain=gain+fulcrum*(wing-gain)
 change=(w*hip).sum(1)*gain
 change[~mask]=0
 change[change<.0005]=0
 joint[(change>0)&~((q==B)&(w>0)).any(1),1]=B
 out+=((joint==B).astype('f')-hip.astype('f'))*change[:,None]
 # Press the high spot on the two rear trouser shells below the outer
 # pocket facing into the lining. Keep all four welt arcs unchanged.
 hollow=yoke*G((abs(x)-157)/27)*G((y-914)/26)*fall((-z-90)/48)
 hollow[hollow<.02]=0
 v[:,0]-=np.sign(x)*.00036*relief*hollow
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

def inspect(vertices):
 ix=trids[((x[f[trids]]>164)&(y[f[trids]]>755)&(y[f[trids]]<1000)&(z[f[trids]]<56)).any(1)]
 panel=np.arange(38084,38180)
 a=pairs(vertices,ix,trids)
 b=pairs(vertices,panel,trids)
 def measures(P):
  t=P[f[ix]];e=t-np.roll(t,1,axis=1)
  return np.linalg.norm(np.cross(e[:,0],e[:,1]),axis=1),np.linalg.norm(e,axis=2)
 area,edge=measures(vertices)
 oldarea,oldedge=measures(p*1000)
 ratio=area/np.maximum(oldarea,1.e-7)
 return dict(self=a,panel=b,min_area=round(float(ratio.min()),4),
  thin=int((ratio<.20).sum()),stretch=round(float((edge/np.maximum(oldedge,1.e-7)).max()),4))
def main():
 result={}
 dst=D/'wing.json';assert not dst.exists()
 # Only the three already-disclosed compression cases. No holdouts.
 poses={k:np.array([data['live'][k][j] for j in joints]) for k in ('air','sweep','seal')}
 for fan,spread in [(None,None)]+[(x,y) for x in (12,24,42,62,84) for y in (.42,.52,.62)]:
  v,a,b=fix(fan,spread) if fan else (p,q,w)
  record={k:inspect(deform(m,v,a,b)*1000) for k,m in poses.items()}
  print(fan,spread,[(k,len(r['self']),len(r['panel'])) for k,r in record.items()],flush=True)
  result[str((fan,spread))]=record
 with dst.open('x',encoding='utf8') as file:json.dump(result,file,indent=1)
if __name__=='__main__':main()
