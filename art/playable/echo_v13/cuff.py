"""Echo rise. Local skin depth and dye attribution in camera space. 30107a1d."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
import json,struct,numpy as np,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent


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

def fall(r):
 a=np.clip(r,0,1)
 return a*a*(3-2*a)

from PIL import Image

def grade(rgb):return np.where(rgb<.0031308,rgb*12.92,1.055*np.maximum(rgb,0)**(1/2.4)-.055)
def norm_rows(v):return np.linalg.norm(v,axis=-1)
def mat_table():
 # glTF indices are local to each primitive.
 return [(d['materials'][pr['material']]['name'].split('.')[-1],read(pr['indices']).reshape(-1,3).astype('i'),
    [read(pr['attributes'][key]) for key in ('POSITION','NORMAL','COLOR_0','JOINTS_0','WEIGHTS_0')])
    for pr in d['meshes'][0]['primitives']]
def hand_to_cam(m,p,n,q,w,R,t):
 B=sum(m[q[:,j]]*w[:,j,None,None] for j in range(4))
 v=np.einsum('ij,ijk->ik',np.column_stack([p,np.ones(len(p))]),B)
 nn=np.einsum('ij,ijk->ik',n,B[:,:3])
 return v@R+t,unit(nn@R)
def trace(c,f,l,screen,tri,window):
 # Pixel centres, no culling, perspective-correct barycentric interpolation.
 x0,y0,x1,y1=window
 v=screen[tri]
 mn=v.min(axis=1)
 mx=v.max(axis=1)
 near=np.where((mn[:,0]<x1)&(mn[:,1]<y1)&(mx[:,0]>x0)&(mx[:,1]>y0))[0]
 for k in near:
  u,v,w=screen[tri[k]]
  x,y=u
  a,b=v-u;h,j=w-u
  det=a*j-b*h
  if abs(det)<1e-7:continue
  lx,ly=np.maximum([x0,y0],np.floor(mn[k])).astype(int)
  rx,ry=np.minimum([x1,y1],np.ceil(mx[k])).astype(int)
  xx=np.arange(lx,rx)+.5-x;yy=(np.arange(ly,ry)+.5-y)[:,None]
  aa=(xx*j-yy*h)/det;bb=(yy*a-xx*b)/det
  weights=np.stack((1-aa-bb,aa,bb),axis=-1)
  inv=weights/(-c[tri[k],2]);depth=1/inv.sum(axis=2)
  tile=np.s_[ly-y0:ry-y0,lx-x0:rx-x0]
  ok=(weights.min(axis=2)>-1e-8)&(depth<l['d'][tile])
  if not ok.any():continue
  l['d'][tile][ok]=depth[ok]
  l['i'][tile][ok]=f;l['k'][tile][ok]=k
  l['w'][tile][ok]=inv[ok]*depth[ok][:,None]
def shade(n,V):
 # Match the view-space angle term, before texture, normal derivative damping and tone map.
 ndot=(n*V).sum(2)
 nn=n*(2*fall((ndot+.075)/.15)-1)[:,:,None]
 tx,ty=(nn[:,:,:2]-V[:,:,:2]*abs(ndot)[:,:,None]).transpose(2,0,1)
 sun=fall((.86*ty+.73*np.clip(3.7*V[:,:,0],-1,1)*tx+.09*abs(tx)-.035)/.825)
 r=.2*sun*(.24+2.15*(1-abs(ndot))**2)
 return ndot,r
def analyse(tab,m,R,t,proj,rect,original=None):
 x0,y0,x1,y1=rect
 shape=(y1-y0,x1-x0)
 l={'i':np.full(shape,-1,dtype='i'),'k':np.full(shape,-1,dtype='i'),
    'w':np.zeros(shape+(3,)),'d':np.full(shape,np.inf)}
 visible=[];ns=np.zeros(shape+(3,));rgb=ns.copy();view=ns.copy()
 rest=ns.copy();geom=ns.copy()
 for i,(name,tri,(p,n,color,q,w)) in enumerate(tab):
  c,N=hand_to_cam(m,p,n,q,w,R,t)
  xy=proj(c)
  trace(c,i,l,xy,tri,rect)
  visible.append((c,N))
 ids=l['i']
 cnt=lambda mask:{tab[i][0] if i>=0 else 'sky':int(np.sum(ids[mask]==i)) for i in np.unique(ids[mask])}
 for i,(name,tri,(p,n,color,q,w)) in enumerate(tab):
  c,N=visible[i];mask=ids==i
  if not mask.any():continue
  f=tri[l['k'][mask]]
  def interp(a):return np.einsum('ij,ijk->ik',l['w'][mask],a[f])
  ns[mask]=unit(interp(N))
  rgb[mask]=interp(grade(color[:,:3]))
  view[mask]=unit(-interp(c))
  rest[mask]=interp(p)
  a,b,d0=c[f].transpose(1,0,2)
  geom[mask]=unit(np.cross(b-a,d0-a))*np.sign(np.linalg.det(R))
 ndot,amber=shade(ns,view)
 gn=(geom*view).sum(2)
 agree=(ns*geom).sum(2)
 ok=ids>=0
 y,x=np.indices(shape);x+=x0;y+=y0
 patch=(x>=733)&(x<=775)&(y>=337)&(y<=366)
 violet=(rgb[:,:,2]>rgb[:,:,0]+.025)&(rgb[:,:,2]>rgb[:,:,1]+.09)
 masks={'box':patch,'visible':ok,'violet':ok&violet,'amber':ok&violet&(amber>.16)}
 if original is not None:
  # Author's screenshot is sampled numerically only. No raster alterations.
  rr,gg,bb=original[y0:y1,x0:x1,:3].astype(int).transpose(2,0,1)
  masks['pink']=patch&(rr>=90)&(rr>gg+20)&(bb>=gg+12)&(bb<=rr+12)
  masks['pink_core']=masks['pink']&(rr>=127)&(rr>=bb)
 def report(mask):
  o={'total':int(mask.sum()),'materials':cnt(mask)}
  a=mask&ok
  if not a.any():return o
  o.update(triangles=int(len(np.unique(np.c_[ids[a],l['k'][a]],axis=0))),violet=int(np.sum(a&violet)),
     back=int(np.sum(a&(gn<0))),opposite=int(np.sum(a&(agree<0))),
     xyz_mm=[np.round(fn(rest[a]*1000,axis=0),1).tolist() for fn in (np.min,np.max)],
     pigment=np.round(np.median(rgb[a]*255,axis=0),1).tolist(),
     warm=np.round(np.percentile(amber[a],[10,50,90]),4).tolist(),dot=np.round(np.percentile(ndot[a],[10,50,90]),3).tolist(),
     depth_mm=[round(float(fn(l['d'][a])*1000),1) for fn in (np.min,np.max)])
  return o
 results={k:report(v) for k,v in masks.items()}
 canvas=next(i for i,item in enumerate(tab) if item[0]=='Canvas')
 name,tri,(p,n,color,q,w)=tab[canvas]
 inspect=(ids==canvas)&violet&(abs(rest[:,:,0])>.12)&(abs(rest[:,:,0])<.40)&(rest[:,:,1]>1.12)&(rest[:,:,1]<1.46)&(amber>.06)
 if original is not None:inspect=(ids==canvas)&masks['pink']
 faces=np.unique(l['k'][inspect])
 if len(faces):
  C,N=visible[canvas]
  P=C[tri[faces]]*1000
  pairs=collision(P,C[tri]*1000,(tri[faces],tri))
  results['fold']={'pairs':len(pairs),'faces':int(len(faces)),'involved':len(set(s for s,_ in pairs)),
     'max_edge_mm':round(float(norm_rows(P-np.roll(P,1,axis=1)).max()),2)}
  if original is not None:
   results['fold']['face_ids']=faces.tolist()
   results['fold']['pairs_sample']=[[int(faces[j]),int(k)] for j,k in pairs[:16]]
   results['points']=[]
   for yy,xx in [(350,740),(348,745),(352,748),(355,752),(360,754),(350,760),(348,766),(345,770),(340,748)]:
    Y,X=yy-y0,xx-x0
    results['points'].append(dict(x=xx,y=yy,frame=original[yy,xx,:3].tolist(),material=tab[ids[Y,X]][0],
     triangle=int(l['k'][Y,X]),rgb=np.round(rgb[Y,X]*255).astype(int).tolist(),depth=round(float(l['d'][Y,X]),5),
     ndot=round(float(ndot[Y,X]),3),warm=round(float(amber[Y,X]),3),gn=round(float(gn[Y,X]),3)))
 return results,l,rgb,amber,agree,gn

def atlas(batch):
 results,l,rgb,amber,agree,gn=batch
 # Diagnostic colour tiles from unmodified GLB geometry, not a painted screenshot.
 a=np.minimum(1,rgb)
 ok=l['i']>=0
 b=np.where(ok[:,:,None],np.where((gn<0)[:,:,None],[.96,.37,.1],[.18,.66,.82]),0)
 b[ok&(agree<0)]=[.92,.1,.39]
 c=np.clip(amber/.43,0,1)[:,:,None]*[1,.68,.39]+.18*a
 h=np.clip((np.median(l['d'][ok])-l['d'])*2.5+.5,0,1)
 depth=np.where(ok[:,:,None],h[:,:,None]*[.9,.95,1],0)
 return np.rint(np.clip(np.hstack([a,b,c,depth]),0,1)*255).astype('u1')
def crop_stats(sim,ref):
 o,l,rgb,amb,agree,gn=sim
 hr,hg,hb=ref.astype(float).transpose(2,0,1)[:3]
 pink=(hr>=90)&(hr>hg+20)&(hb>=hg+12)&(hb<=hr+12)
 good=(rgb[:,:,2]>rgb[:,:,0]+.025)&(rgb[:,:,2]>rgb[:,:,1]+.09)
 val=hr-hb
 stats={}
 for name,mask in [('pink',pink),('other',~pink&good)]:
  if not mask.any():continue
  stats[name]=dict(red_minus_blue=float(np.median(val[mask])),rim=float(np.median(amb[mask])))
 if np.sum(good)>2:stats['corr']=round(float(np.corrcoef(val[good],amb[good])[0,1]),4)
 return stats
def screen(c):return [640,360]+c[:,:2]/(-c[:,2:])*[1107.966074,-1107.966074]


bones=Path('candidates/2b866e6d/evidence/qa/hero-bones')
photo=Path('candidates/2b866e6d/evidence/echo.png')
def M(a):
 return np.vstack((np.array(a).reshape(3,4),[0,0,0,1]))
def get_frame(k,lane):
 rawpath=bones/f'trajectory.tsv.{k}.{lane}.json'
 pose_bytes=rawpath.read_bytes()
 data=json.loads(pose_bytes)
 e=data['echo']
 cam=M(data['world_to_camera'])
 model=M(e['mesh_to_world'])
 T=(cam@model)[:3].T
 ms=np.array([M(e['m'][e['names'].index(name)]) for name in joints])
 skin=np.linalg.inv(model)@ms
 m=skin[:,:3].transpose(0,2,1)
 J=np.array([e['j'][name] for name in joints])
 px=screen(J[:,:3]@cam[:3,:3].T+cam[:3,3])
 residual=np.max(norm_rows(px-J[:,3:]))
 assert residual<.002
 return m,T[:3],T[3],e['j']['upper_arm.R'][3:],float(residual),hashlib.sha256(pose_bytes).hexdigest()
def main():
 from io import BytesIO
 frame_bytes=photo.read_bytes()
 assert hashlib.sha256(frame_bytes).hexdigest()=='fec298d761defdf1e48019aa579427d815e89a0359ec06e58fd8824d995da0a1'
 ref=np.asarray(Image.open(BytesIO(frame_bytes)).convert('RGB'))
 tab=mat_table()
 dst=D/'armpit'
 dst.mkdir()
 report={'glb':sha,'frames':{}}
 tiles=[]
 for k in range(234,239):
  row=[]
  for lane in [0,1]:
   m,R,t,anchor,residual,fp=get_frame(k,lane)
   X,Y=np.rint(anchor).astype('i')
   x=int(X-(61 if lane==0 else 35));y=int(Y-15)
   rect=(x,y,x+96,y+88)
   actual=k==236 and lane==0
   sim=analyse(tab,m,R,t,screen,rect,ref if actual else None)
   result=sim[0]
   result.update(roi=rect,residual=residual,source=fp)
   if actual:result['compare']=crop_stats(sim,ref[y:y+88,x:x+96])
   report['frames'][f'{k}.{lane}']=result
   row.append(atlas(sim))
   print(k,lane,result.get('pink',{}).get('materials','-'),round(residual,6),flush=True)
  tiles.append(np.hstack(row))
 Image.fromarray(np.vstack(tiles)).save(dst/'atlas.png')
 (dst/'trace.json').write_text(json.dumps(report,indent=2,default=lambda v:v.item()))
if __name__=='__main__':main()
