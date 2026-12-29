"""Bounded, one-view-at-a-time CPU z-buffer for wrist inspection. Only GLB geometry and live poses.
This diagnostic uses Pigment and imported normals, without cloth texture, shadows or antialiasing."""
from pathlib import Path
import json,sys,struct,zlib
import numpy as np
D=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
exec((D/'branches.py').read_text(encoding='utf8').split('def section(')[0])
poses=json.loads((D/'live_motion.json').read_text())
poses.update({k:v['skin'] for k,v in json.loads((D/'contact.json').read_text()).items()})
views={
 'palmar':('R','rest',(17,84,0),(0,0,1),282),
 'dorsal':('R','rest',(17,84,0),(.05,.04,-1),282),
 'web':('R','rest',(0,110,0),(-.12,.82,.60),182),
 'thenar':('R','rest',(42,70,1),(.67,.47,.83),192),
 'grip':('L','rest',(-12,91,32),(0,0,1),226),
 'reverse':('L','rest',(-14,75,6),(.03,.22,-1),240),
 'sidewall':('L','rest',(9,85,25),(1,.28,.14),190),
 'idle':('R','idle',(10,35,2),(.51,.16,1),253),
 'light':('R','light',(10,35,2),(.51,.16,1),253),
 'release':('R','release',(10,35,2),(.51,.16,1),253),
 'block':('R','block',(10,35,2),(-.55,.4,-.86),253),
 'hit':('L','hit',(0,26,0),(.61,.04,-1),260),
 'seal':('L','seal',(0,44,12),(.32,.03,-1),246),
 'ninth':('L','ninth',(0,44,12),(.5,-.12,1),246),
 '894':('L','894',(0,44,12),(.62,.1,-1),246)}
def unit(x):return x/np.maximum(1e-9,np.linalg.norm(x,axis=-1,keepdims=True))
def png(file,b):
 def chunk(k,v):return struct.pack('>I',len(v))+k+v+struct.pack('>I',zlib.crc32(k+v))
 assert b.shape==(512,512,3)
 data=b''.join(b'\0'+row.tobytes() for row in b)
 file.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',512,512,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(data,2))+chunk(b'IEND',b''))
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
def take(version):
 ctx={'__file__':str(D/'audit.py')}
 sys.argv=['audit.py',version]
 src=(D/'audit.py').read_text(encoding='utf8').split('pos,w,idx=map')[0].replace("else D)/'echo.glb'","else D/'bearing')/'echo.glb'")
 exec(src,ctx)
 doc,read,names=ctx['d'],ctx['read'],ctx['joints']
 assert ctx['result']['sha256'].startswith('30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d' if version=='C' else '103a78bbd58aacb0fab29b93772a35de122f763ab731f6b7762c63c8d706c8b5')
 dst=D/'bearing'/'wrist_views'
 dst.mkdir(exist_ok=True)
 for name,(s,key,target,direction,span) in views.items():
  buf=np.full((512,512,3),[22,29,43],dtype='u1')
  depth=np.full((512,512),-1.e4)
  wrist,axes=basis(s)
  m=np.array([poses[key][bone] for bone in names]) if key!='rest' else np.tile(np.eye(4)[:,:3],(45,1,1))
  pivot=m[names.index('hand.R' if s=='R' else 'prop_socket.L')]
  center=(wrist+np.array(target)@axes*.001)@pivot[:3]+pivot[3]
  aim=unit(np.array(direction)@axes@pivot[:3])
  right=unit(np.cross(axes[1]@pivot[:3],aim))
  up=unit(np.cross(aim,right))
  V=np.array([right,up,aim]).T
  for pr in ctx['prims']:
   att=pr['attributes'];p=read(att['POSITION'])
   faces=read(pr['indices']).reshape(-1,3)
   pick=(p[:,0]*(-1 if s=='R' else 1)>.46)
   faces=faces[pick[faces].any(axis=1)]
   if not len(faces):continue
   ids,faces=np.unique(faces.ravel(),return_inverse=True)
   faces=faces.reshape(-1,3)
   h=np.column_stack([p[ids],np.ones(len(ids))]);n=read(att['NORMAL'])[ids]
   q,w=[read(att[k])[ids] for k in ('JOINTS_0','WEIGHTS_0')]
   T=sum(m[q[:,j]]*w[:,j,None,None] for j in range(4))
   xyz=(np.einsum('ij,ijk->ik',h,T)-center)@V
   xyz[:,:2]=255.5+xyz[:,:2]*[512000/span,-512000/span]
   normal=unit(np.einsum('ij,ijk->ik',n,T[:,:3])@V)
   col=read(att['COLOR_0'])[ids,:3].astype(float)
   col/=max(1,{'5121':255,'5123':65535}.get(str(doc['accessors'][att['COLOR_0']]['componentType']),1))
   k=normal@unit(np.array([-.52,.70,.6]))
   lum=.34+.78*np.maximum(k,-.29)+.19*np.maximum(0,normal[:,0]+.3*normal[:,1])
   col=255*(np.minimum(1,col*lum[:,None])**(1/2.2))
   raster(buf,depth,xyz,faces,col)
  png(dst/(version+'_'+name+'.png'),buf)
  print(version,name,flush=True)
for version in ['A','C']:take(version)


