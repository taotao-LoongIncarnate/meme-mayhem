"""Echo rear pocket. Weight trial only, on 30107a1d. No asset output."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
import json,struct,numpy as np,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent

import zlib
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
def png(file,b):
 def chunk(k,v):return struct.pack('>I',len(v))+k+v+struct.pack('>I',zlib.crc32(k+v))
 assert b.shape==(1536,1024,3)
 data=b''.join(b'\0'+row.tobytes() for row in b)
 file.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',1024,1536,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(data,2))+chunk(b'IEND',b''))
def raster(buffer,depth,xyz,faces,col):
 # Triangle-local bounding boxes. At most one 512x512 calculation at any time.
 tri=xyz[faces]
 lo=np.maximum(0,np.ceil(tri[:,:,:2].min(axis=1))).astype('i')
 hi=np.minimum(511,np.floor(tri[:,:,:2].max(axis=1))).astype('i')
 for i in np.flatnonzero((hi>=lo).all(axis=1)):
  (x,y,z),(a,b,c),(d,e,f)=tri[i]
  det=(a-x)*(e-y)-(d-x)*(b-y)
  if abs(det)<1.e-7:continue
  x0,y0=lo[i];x1,y1=hi[i]+1
  xx=np.arange(x0,x1)-x;yy=(np.arange(y0,y1)-y)[:,None]
  u=(xx*(e-y)-yy*(d-x))/det
  v=(yy*(a-x)-xx*(b-y))/det
  zbuf=depth[y0:y1,x0:x1]
  z1=z+(c-z)*u+(f-z)*v
  inside=(u>=-1.e-8)&(v>=-1.e-8)&(u+v<=1.00000001)&(z1>zbuf)
  if not inside.any():continue
  zbuf[inside]=z1[inside]
  c0,c1,c2=col[faces[i]]
  buffer[y0:y1,x0:x1][inside]=c0+(c1-c0)*u[inside,None]+(c2-c0)*v[inside,None]

def normal(p,f):
 tri=p[f]
 a,b,c=tri.transpose(1,0,2)
 g=np.cross(b-a,c-a)
 nn=unit(g)
 r=np.zeros_like(p,dtype=float)
 for i in range(3):
  l=tri[:,(i+1)%3]-tri[:,i];h=tri[:,i-1]-tri[:,i]
  angle=np.arctan2(np.linalg.norm(g,axis=1),(l*h).sum(1))
  np.add.at(r,f[:,i],nn*angle[:,None])
 return unit(r),nn,np.linalg.norm(g,axis=1)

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
def anchors(side):
 # Locate nine sample points across each horizontal station of the panel.
 def orig(i,j):
  u=i/4;v=j/6;xx=(115+56*u)*(1-.06*v)
  return np.array([side*xx,944-v*111-17*(1-abs(u))*v**4,-20-(166+13*np.sin(np.pi*v*.86))*np.cos(np.arcsin(xx/(242+18*v)))])
 a=np.array([[orig(i,j) for i in range(-4,5)] for j in range(7)])
 sel=np.flatnonzero(panel&(side*x>0))
 dist=np.linalg.norm(p[sel]*1000-a[:,:,None],axis=3)
 return sel[dist.argmin(2)]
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
def inspect(v,affected):
 P=v*1000
 trousers=f[yoke[f].all(1)&(y[f].max(1)>550)]
 patches=f[panel[f].all(1)]
 moving=trousers[affected[trousers].any(1)]
 body=collision(P[moving],P[trousers],(moving,trousers))
 body_pairs=set(tuple(sorted([tuple(moving[i]),tuple(trousers[j])])) for i,j in body)
 result={'crossings_pants':len(body_pairs),'panel_hit':len(collision(P[patches],P[trousers]))}
 for side,name in [(-1,'R'),(1,'L')]:
  a=anchors(side)
  used=np.where(panel&(x*side>0))[0]
  g=P[a]
  verts=p[used]*1000
  under=trousers[(x[trousers]*side>=0).all(1)&(z[trousers].min(1)<-42)&(y[trousers].max(1)>630)]
  def dist(v):return np.linalg.norm(v,axis=-1)
  lengths=dist(g[1:]-g[:-1]).sum(axis=0)
  result[name]={'sides_mm':np.round(lengths[[0,4,8]],1).tolist(),
    'widths_mm':np.round(dist(g[:,-1]-g[:,0])[[0,3,6]],1).tolist(),
    'drop_mm':round(float((g[0,4]-g[-1,4])[1]),2),
    'clearance_mm':clearance(P[used],P[under])}
 return result
def tile(v,pose,scale,img):
 # Same -137 / -3 degree rear oblique as the full_motion hip tile.
 center=.62*pose['pelvis']+.38*pose['shin.R']
 t,h=np.deg2rad([-137,-3]);zv=np.array([np.sin(t)*np.cos(h),np.sin(h),np.cos(t)*np.cos(h)])
 xv=np.array([np.cos(t),0,-np.sin(t)])
 V=np.stack([xv,np.cross(zv,xv),zv],axis=1)
 pts=(v-center)@V
 pts[:,:2]=255.5+pts[:,:2]*[512/(.615*scale),-512/(.615*scale)]
 N=normal(v*1000,f)[0]@V
 lum=.19+.70*np.maximum(0,N@unit(np.array([-.61,.79,.44])))+.11*np.maximum(0,N[:,0])
 col=lum[:,None]**(.45)*[231.,226.,219.]
 raster(img,np.full((512,512),-10.),pts,f,col)
def main():
 dst=D/'seat'
 dst.mkdir()
 img=np.full((1536,1024,3),[30,40,53],dtype='u1')
 out={'sha':sha,'frames':{}}
 Q,W=recut(.49)
 affected=(W!=w).any(1)
 out['delta']={'all':int(affected.sum()),'patch':int((affected&pocket).sum()),'peak':float(abs(W-w).max())}
 for row,k in enumerate(['rest','594','162']):
  m,pose,H=frame(k);out['frames'][k]=[]
  for i,weight in enumerate((w,W)):
   v=deform(m,p,Q if i else q,weight)
   tile(v,pose,H,img[row*512:row*512+512,i*512:i*512+512])
   stats=inspect(v,affected)
   out['frames'][k].append(stats)
   print(k,i,stats,flush=True)
 png(dst/'hip.png',img)
 (dst/'result.json').write_text(json.dumps(out,indent=1))
if __name__=='__main__':main()


