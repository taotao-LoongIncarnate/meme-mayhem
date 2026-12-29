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

chosen=None
def fix():
 fan,spread=42,.62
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
 # Spread the load below the pocket across the rounded rear thigh instead
 # of carrying the narrow side seam ramp all the way down.
 transition=fall((878-y)/101)
 lower=.49*fall((-z-24)/127)*low*high
 gain=gain+transition*(lower-gain)
 # Cloth runs out sooner along the inner seam where the original chain
 # already bends onto the knee. Leave pocket and pocket welt untouched.
 if chosen is not None:
  width,ankle,reach=chosen
  fade=fall((abs(x)-width)/reach)
  gate=fall((y-ankle)/(813-ankle))
  gain*=gate+fade*(1-gate)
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
 return np.array(out)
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

# Fixed regions on 30107a1d. The two full 9-by-7 grids include UV splits
# whose duplicate has the neighbouring gusset paint.
allpanels=np.r_[25634:25730,38084:38180]
assert set(patch)<=set(allpanels)
def unique_geom(ids):
 a=np.unique(np.asarray(ids).ravel())
 return a[np.unique(p[a],axis=0,return_index=True)[1]]
faceverts=unique_geom(f[allpanels])
def pick(a):
 a=np.array(a).reshape(-1,3);slots=np.where(pocket)[0]
 ds=np.linalg.norm((p[slots]*1000)-a[:,None],axis=2)
 minval=ds.min(1)
 if max(minval)>.4:print('seam max displacement from designed',max(minval),flush=True)
 return slots[ds.argmin(1)]
def station(u,v,side):
 xx=(115+56*u)*(1-.06*v)
 depth=20+(166+13*np.sin(np.pi*v*.86))*np.cos(np.arcsin(xx/(242+18*v)))
 return [side*xx,944-111*v-17*(1-abs(u))*v**4,-depth]
grid=pick([station(i/4,j/6,s) for s in (-1,1) for j in range(7) for i in range(-4,5)]).reshape(2,7,9)
def seam_edges():
 # Derive all actual cross-links from the 56 sidewall triangles on each pocket.
 ii=np.r_[25730:25786,38180:38236]
 edge={}
 for tri in f[ii]:
  for i in range(3):
   a,b=tri[i-1],tri[i]
   if z[a]>z[b]:a,b=b,a
   if abs(x[a]-x[b])<.3 and abs(y[a]-y[b])<.3 and 25.5<z[b]-z[a]<26.5:
    edge[(weld[a],weld[b])]=(a,b)
 return np.array(list(edge.values()),int)
stitches=seam_edges()
def stitch_span(V,tri):
 # Actual 26 mm-deep gusset edges versus the cloth, using a line test.
 # Report both penetrations and lines which did not reach the shell.
 a,b,c=tri.transpose(1,0,2);r=b-a;s=c-a;n=np.cross(r,s)
 scale=(n*n).sum(1)
 out=[]
 for i,j in stitches:
  t=V[j]-V[i];v=V[i]-a
  den=t@n.T
  h=-(v*n).sum(1)/np.where(abs(den)>1e-10,den,np.inf)
  X=v+h[:,None]*t
  u=(np.cross(X,s)*n).sum(1)
  w=(np.cross(r,X)*n).sum(1)
  valid=(u>=-1e-6)&(w>=-1e-6)&(u+w<=scale+1e-6)&(abs(den)>1.e-10)
  hits=h[valid]
  out.append(float(hits[np.argmin(abs(hits-.50))]) if len(hits) else -999.)
 return np.array(out)
def metrics(V,cloth):
 distances=clearance(V[faceverts],cloth)
 span=stitch_span(V,cloth)
 missed=np.where((span<0)|(span>1))[0]
 bag={}
 for tag,i in [('R',0),('L',1)]:
  a=V[grid[i]]
  lengths=np.linalg.norm(np.diff(a,axis=0),axis=2).sum(0)
  bag[tag]=[round(float(k),3) for k in lengths[[0,4,8]]]
 return dict(missed_stitches=missed.tolist(),depth=span.round(5).tolist(),sides_mm=bag,
             clearance_mm=np.percentile(distances,[0,50,95,100]).round(3).tolist())
def assemble():
 hand=palm()
 skin=d['meshes'][0]['primitives'][0]
 v,j,g=[read(skin['attributes'][k]) for k in ('POSITION','JOINTS_0','WEIGHTS_0')]
 new=v.copy();new[hand[1]]=hand[2]
 fingers=read(skin['indices']).reshape(-1,3)
 fingers=fingers[(abs(v[fingers,0])>.5).all(1)]
 return (v,new,j,g,fingers)
def run_case(key,m,old,correct,handdata,maskold,maskall):
 v,new,j,g,fingers=handdata
 results=[]
 changed_tris=np.where(maskall[f].any(1))[0]
 orig_tris=np.where(maskold[f].any(1))[0]
 moving=trids[maskall[f[trids]].any(1)]
 orig=trids[maskold[f[trids]].any(1)]
 upper=f[trids];upper=upper[(y[upper].max(1)>610)&(z[upper].min(1)<-38)]
 for version,(V0,Q,W) in enumerate([old,correct]):
  V=deform(m,V0,Q,W)*1000
  H=deform(m,new if version else v,j,g)*1000
  A=pairs(V,moving,trids)
  B0=pairs(V,allpanels,trids)
  C=collision(V[f[changed_tris]],H[fingers])
  orig_set=set(orig.tolist());patch_set=set(patch.tolist())
  legacy_self=[list(pair) for pair in A if any(i in orig_set for i in pair)]
  legacy_panel=[list(pair) for pair in B0 if any(i in patch_set for i in pair)]
  legacy_hands=sum(1 for i,jj in C if changed_tris[i] in orig_tris)
  legacy=dict(self=legacy_self,panel=legacy_panel,hands=legacy_hands,gap_mm=np.percentile(clearance(V[panel],V[upper]),[0,50,95,100]).round(2).tolist())
  if version==0 and key in data['previous']:
   oldrec=data['previous'][key][0]
   assert legacy==oldrec,(key,legacy,oldrec)
  coverage=metrics(V,V[upper])
  # Track stretch, including the lower edge of the rear panel. Do not hide
  # a reduction in collisions by letting the cloth stretch into a spike.
  X=f[moving]
  def lengths(coords):return np.linalg.norm(coords[X]-np.roll(coords[X],1,axis=1),axis=2)
  ratios=lengths(V)/np.maximum(1.e-6,lengths(V0*1000))
  coverage['edge_ratios']=np.percentile(ratios,[0,5,50,95,99,100]).round(4).tolist()
  coverage['longest_triangle']=int(moving[np.unravel_index(np.argmax(ratios),ratios.shape)[0]])
  results.append(dict(self=A,panel=B0,hands=[(int(changed_tris[i]),int(t)) for i,t in C],
          legacy=legacy,coverage=coverage))
 before,after=results
 changes={k:[pair for pair in after[k] if pair not in before[k]] for k in ['self','panel','hands']}
 miss=[i for i in after['coverage']['missed_stitches'] if i not in before['coverage']['missed_stitches']]
 changes['missed_stitches']=miss
 return dict(original=before,repaired=after,added=changes)
def assess(cases):
 old=p,q,w
 new=fix()
 V,Q,W=new
 prev=recut(.49)[1]
 chpos=(V!=p).any(1);chw=(W!=w).any(1)
 maskold=(prev!=w).any(1)
 # Include the previous side-fold test footprint, even on now-fixed seams.
 hip=((q==L)|(q==R))
 baseline=(yoke|pocket)&(hip&(w>0)).any(1)&(((q==B)|hip|(w==0)).all(1))
 gain0=fall((-z-36)/26)*(.49-.02*fall((abs(x)-137)/65))*fall((-z+20)/142)*fall((y-656)/165)*fall((1032-y)/93)
 footprint=baseline&((w*hip).sum(1)*gain0>=.0005)
 mask=chpos|chw|maskold|footprint|review_band
 assert not (mask&~(pocket|yoke)).any()
 summary=dict(baseline=sha,posture_count=len(cases),panel_old=int(len(patch)),panel_full=len(allpanels),
   panel_points=len(faceverts),stitches=stitches.tolist(),weights=int(chw.sum()),seat_coords=int(chpos.sum()),
   max_press=float(np.linalg.norm(V-p,axis=1).max()*1000),weight_peak=float(abs(W-w).max()))
 hand=assemble()
 print({k:v for k,v in summary.items() if k!='stitches'},'seams',len(stitches),flush=True)
 result={}
 for k,m in cases.items():
  r=run_case(k,m,old,new,hand,maskold,mask)
  result[k]=r
  print(k,'added',[len(v) for v in r['added'].values()],'missed',[len(r[u]['coverage']['missed_stitches']) for u in ['original','repaired']],flush=True)
 return {'stats':summary,'cases':result}
import zlib
def png(file,b):
 def chunk(k,v):return struct.pack('>I',len(v))+k+v+struct.pack('>I',zlib.crc32(k+v))
 assert b.shape==(2048,1024,3)
 data=b''.join(b'\0'+row.tobytes() for row in b)
 file.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',1024,2048,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(data,2))+chunk(b'IEND',b''))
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

def compare(files):
 # A and B are viewed through precisely the same camera, in two directions.
 # Respect hard seams, while sharing normals across duplicate UV indices.
 V,Q,W=fix()
 normals=read(pr['attributes']['NORMAL'])
 seam=np.unique(np.column_stack([p,normals]),axis=0,return_inverse=True)[1].reshape(-1)
 keep=f[(y[f].max(1)>290)&(y[f].min(1)<1440)]
 ff=seam[keep]
 # Stationary clavicle and collar are cropped naturally by the camera.
 front=np.full((4*512,1024,3),[29,39,51],dtype='u1')
 rear=front.copy()
 for row,key in enumerate(files):
  if key in frames:m,pose,h=frame(key)
  else:
   m=np.array([data['live'][key][j] for j in joints])
   reference=frames['594']['rest']
   pose={j:np.r_[M(reference[j])[:3,3],1.]@m[i] for i,j in enumerate(joints)}
   h=M(reference['neck'])[1,3]
  for i,(v,qr,wr) in enumerate([(p,q,w),(V,Q,W)]):
   g=deform(m,v,qr,wr)
   u=np.zeros((int(seam.max())+1,3));u[seam]=g
   nn=normal(u*1000,ff)[0][seam]
   for target,angle,tilt in [(rear,-137,-3),(front,26,-3)]:
    roll=key in ['ko','sweep']
    if roll and angle==-137:angle=145
    az,el=np.deg2rad([angle,tilt])
    z0=np.array([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)])
    x0=np.array([np.cos(az),0,-np.sin(az)])
    axes=np.stack([x0,np.cross(z0,x0),z0],axis=1)
    center=.82*pose['pelvis']+.18*pose['shin.R']
    if roll:axes=m[B,:3].T@axes
    proj=(g-center)@axes
    scale=.56*h
    proj[:,:2]=255.5+proj[:,:2]*[512/scale,-512/scale]
    N=nn@axes
    shade=.13+.84*np.maximum(0,N@unit(np.array([-.61,.76,.53])))+.17*np.maximum(0,N[:,0])
    col=shade[:,None]**(.45)*[223.,220.,212.]
    # A subtle fabric tint on the patch helps distinguish its edge and the topstitch.
    col[pocket]*=[.90,1,1.07]
    img=target[row*512:row*512+512,i*512:i*512+512]
    raster(img,np.full((512,512),-10.),proj,keep,col)
  print('view',key,flush=True)
 return front,rear
def write_delta(dest):
 V,Q,W=fix()
 hand=palm()
 skin=d['meshes'][0]['primitives'][0]
 orig=read(skin['attributes']['POSITION'])
 results=dict(glb=sha,blend='05d7ba724dd41881712a97309bbd2c02ed3ee314c8e38a9ef175e1493e4034ed',
  units='metres / glTF, Y up / absolute targets',points=[])
 for i,pos in zip(hand[1],hand[2]):
  results['points'].append({'zone':'Skin','id':int(i),'from':orig[i].tolist(),'to':pos.tolist()})
 def weights(row,weight):return {joints[j]:float(k) for j,k in zip(row,weight) if k>0}
 for i in np.flatnonzero((V!=p).any(1)|(W!=w).any(1)):
  row={'zone':'Canvas','id':int(i),'from':p[i].tolist()}
  if not np.array_equal(p[i],V[i]):row['to']=V[i].tolist()
  if not np.array_equal(w[i],W[i]):
   row['prior']=weights(q[i],w[i]);row['weights']=weights(Q[i],W[i])
  results['points'].append(row)
 assert len(hand[1])==159
 with dest.open('x',encoding='utf8') as file:json.dump(results,file,separators=(',',':'))


def candidate_study(matrices):
 # Single global result for all motions. Compare the same vertices and
 # edges including those restored to their original rest weights.
 global chosen,review_band
 chosen=None
 review_band=(fix()[2]!=w).any(1)
 prev=recut(.49)[1]
 hip=((q==L)|(q==R))
 baseline=(yoke|pocket)&(hip&(w>0)).any(1)&(((q==B)|hip|(w==0)).all(1))
 gain0=fall((-z-36)/26)*(.49-.02*fall((abs(x)-137)/65))*fall((-z+20)/142)*fall((y-656)/165)*fall((1032-y)/93)
 footprint=baseline&((w*hip).sum(1)*gain0>=.0005)
 mask=review_band|footprint|(prev!=w).any(1)
 selected=f[trids[mask[f[trids]].any(1)]]
 I,T=np.unique(selected.ravel(),return_inverse=True);T=T.reshape(-1,3)
 def edges(g):
  X=g[T];return np.linalg.norm(X-np.roll(X,1,axis=1),axis=2)
 def ratios(asset):
  v,Q,W=asset
  base=edges(v[I]*1000);out={}
  for key,m in matrices.items():
   s=edges(deform(m,v[I],Q[I],W[I])*1000)/base
   out[key]=np.percentile(s,[95,99,100]).tolist()
  return out
 orig=ratios((p,q,w));before=ratios(fix())
 check=[]
 for width in (48,66,84):
  for height in (707,721):
   for extent in (74,117):
    chosen=(width,height,extent)
    sampled=ratios(fix())
    worse=max(v[-1]-orig[k][-1] for k,v in sampled.items())
    excess=max(v[0]-orig[k][0] for k,v in sampled.items())
    peak=max(v[-1] for v in sampled.values())
    item=dict(point=chosen,worst_increase=worse,p95_increase=excess,peak=peak)
    check.append(item)
    print(chosen,'peak',round(peak,4),'increase',round(worse,4),'p95 increase',round(excess,4),flush=True)
 # Compare extrema across ordinary samples, without using the independent ten.
 # Tie break by absolute maximum, then by the smallest edited range.
 best=min(check,key=lambda e:(max(e['worst_increase'],0),e['peak'],e['p95_increase']))
 chosen=best['point']
 return dict(base=orig,first=before,screen=check,selected=best)
def main():
 dst=D/'relief'
 dst.mkdir()
 regular={k:np.array([r[j] for j in joints]) for k,r in data['live'].items()}
 regular.update({k:frame(k)[0] for k in ('594','162','rest')})
 study=candidate_study(regular)
 with (dst/'stretch.json').open('x',encoding='utf8') as file:json.dump(study,file,indent=1)
 print('selected',study['selected'],flush=True)
 orig=assess(regular)
 with (dst/'regular.json').open('x',encoding='utf8') as file:json.dump(orig,file,indent=1)
 if any(any(v['added'].values()) for v in orig['cases'].values()):return
 cases={k:frame(k)[0] for k in frames if k not in ('594','162')}
 assert len(cases)==10
 held=assess(cases)
 with (dst/'independent.json').open('x',encoding='utf8') as file:json.dump(held,file,indent=1)
 if any(any(v['added'].values()) for v in held['cases'].values()):return
 write_delta(dst/'delta.json')
 front,rear=compare(['594','162','sweep','ko'])
 png(dst/'front.png',front);png(dst/'back.png',rear)
if __name__=='__main__':main()
