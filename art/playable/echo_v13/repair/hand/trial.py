"""Echo right palm. Strictly local geometry trial on 30107a1d, millimetre coordinates."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
import json,struct,numpy as np,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent

import zlib
P=Path(__file__).resolve().parents[5]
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
 assert b.shape==(512,1024,3)
 data=b''.join(b'\0'+row.tobytes() for row in b)
 file.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',1024,512,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(data,2))+chunk(b'IEND',b''))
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
def volume(p,f):
 a,b,c=p[f].transpose(1,0,2)
 return float((np.cross(a,b)*c).sum()/6000) # mm^3 -> cm^3
def fall(r):
 a=np.clip(r,0,1)
 return a*a*(3-2*a)
def G(r):return np.exp(-r*r)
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
cams=json.loads((P/'art/playable/review/studio_detail/method.json').read_text(encoding='utf8'))['views']
wrist=np.array([-.724,.989,.024])
axes=np.array(cams['palm']['echo']['axes'])
ctr=np.array(cams['palm']['echo']['center'])
prims=d['meshes'][0]['primitives']
skin=next(pr for pr in prims if d['materials'][pr['material']]['name']=='echo.Skin')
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
p2=(p+.001*delta@axes.T).astype('<f4').astype(float)
q,w=[read(att[k])[ids] for k in ('JOINTS_0','WEIGHTS_0')]
assert np.array_equal(p[~touch],p2[~touch])
assert not (touch&((rest[:,1]<23)|(rest[:,1]>92)|(rest[:,0]>=69))).any()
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
def audit(m,both):
 # Cull all unrelated primitives in posed space before pair testing.
 reports=[{},{}]
 for pr in prims:
  slots=pr['attributes']
  obj=d['materials'][pr['material']]['name']
  v,j,g=[read(slots[k]) for k in ('POSITION','JOINTS_0','WEIGHTS_0')]
  b=deform(m,v,j,g)
  faces=read(pr['indices']).reshape(-1,3)
  for i,t in enumerate(both):
   same=pr is skin
   if same:b[ids]=t
   pairs=collision(t[f[affected]]*1000,b[faces]*1000,(ids[f[affected]],faces) if same else None)
   if pairs:reports[i][obj]=pairs
 return reports
def draw(pts,frame,center,V,span):
 xyz=(pts-center)@V
 xyz[:,:2]=255.5+xyz[:,:2]*[512/span,-512/span]
 ns=normal(pts*1000,f)[0]@V
 fac=np.maximum(0,ns@unit(np.array([-.58,.68,.62])))
 light=.13+.71*fac+.11*np.maximum(0,ns@unit(np.array([.93,-.1,.34])))
 col=np.array([236,232,223])*light[:,None]**(1/2.2)
 raster(frame,np.full((512,512),-1e4),xyz,f,col)
def section(pts,y,targets):
 tri=pts[f]
 a,b,c=tri.transpose(1,0,2)
 b=b-a;c=c-a
 out=[]
 for x in targets:
  dx=x-a[:,0];dy=y-a[:,1]
  den=b[:,0]*c[:,1]-b[:,1]*c[:,0]
  den=np.where(abs(den)<1e-8,np.nan,den)
  u=(dx*c[:,1]-dy*c[:,0])/den;v=(b[:,0]*dy-b[:,1]*dx)/den
  z=(a[:,2]+u*b[:,2]+v*c[:,2])[(u>=0)&(v>=0)&(u+v<=1)]
  out.append(round(float(z.max()),3) if len(z) else None)
 return out

def main():
 poses=json.loads((D/'live_motion.json').read_text())
 assert len(poses)==26
 dst=D/'trial'
 dst.mkdir()
 out={'source':sha,'script':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
  'poses':hashlib.sha256((D/'live_motion.json').read_bytes()).hexdigest(),
  'points':int(touch.sum()),'triangles':int(affected.sum()),'max_mm':float(np.linalg.norm(delta,axis=1).max()),
  'bounds_mm':[rest[touch].min(0).tolist(),rest[touch].max(0).tolist()],'frames':{}}
 profiles={}
 for depth in (36,48,60,72,82):
  samples=list(range(-36,66,4))
  profiles[depth]={'x':samples,'before':section(rest,depth,samples),'after':section(1000*(p2-wrist)@axes,depth,samples)}
 out['sections_mm']=profiles
 E=np.tile(np.eye(4)[:,:3],(45,1,1))
 for key in ['rest',*poses]:
  m=E if key=='rest' else np.array([poses[key][j] for j in joints])
  both=[deform(m,v,q,w) for v in [p,p2]]
  H=m[joints.index('hand.R')]
  pair=[(v-(wrist@H[:3]+H[3]))*1000 for v in both]
  a,b=[normal(v,f) for v in pair]
  ratio=b[2][affected]/a[2][affected]
  out['frames'][key]={'volume_cm3':[volume(v,f) for v in pair],
   'area_ratio':[float(ratio.min()),float(ratio.max())],
   'min_normal_cosine':float((a[1][affected]*b[1][affected]).sum(1).min()),
   'crossings':audit(m,both)}
  if key not in ('rest','block','guard','release'):continue
  # Orthographic cameras identical for each A/B pair. Palm/angle reuse Snow study's Echo framing.
  for view in (['palm','angle','side'] if key=='rest' else ['angle']):
   anchor=ctr@H[:3]+H[3]
   V=axes[:,[2,1,0]]*[-1,1,1] if view=='side' else np.array(cams[view]['echo']['axes'])
   if key=='block' or key=='release':
    # An additional near-axial view across the MCP bases, looking back at the thenar pad.
    aim=unit(np.array([-.32,.58,.76])@axes.T);r=unit(np.cross(axes[:,1],aim))
    V=np.column_stack((r,np.cross(aim,r),aim))
   V=H[:3].T@V
   frame=np.full((512,1024,3),[30,40,53],dtype='u1')
   for i,v in enumerate(both):draw(v,frame[:,i*512:i*512+512],anchor,V,cams['palm']['echo']['span'])
   stem=view if key=='rest' else key
   png(dst/(stem+'.png'),frame)
   print(key,stem,flush=True)
 (dst/'result.json').write_text(json.dumps(out,indent=2))
 print('done',out['points'],out['max_mm'],out['frames']['rest']['volume_cm3'],flush=True)
if __name__=='__main__':main()


