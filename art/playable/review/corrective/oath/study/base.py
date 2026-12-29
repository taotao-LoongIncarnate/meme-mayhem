"""Oath D, selected leg only. Positions world and rest in mm, glTF +Y up."""
import os,sys,json,hashlib,struct
from pathlib import Path
from types import SimpleNamespace
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[key]='1'
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
os.chdir(here)
# Study may be copied outside the project. The game is never written.
P=Path(os.environ['OATH_PROJECT']).resolve() if os.environ.get('OATH_PROJECT') else next(
    (p for p in here.parents if (p/'art/playable/oath_v12/lidfit/oath.glb').is_file()), None)
if P is None: raise RuntimeError('Set OATH_PROJECT to the project root')
run=here/'poses'
review_dir=P/'tooling/skills/fighter-sculpt-review/scripts'
assert hashlib.sha256((review_dir/'review.py').read_bytes()).hexdigest()=='e6232657b9deae03417f0a91ee576f90cf1ffe9b88d4b7be633a36053778d3ad'
sys.path.insert(0,str(review_dir))
import review as screen
def path(step):return run/f'trajectory.tsv.{step}.0.json'
glb=P/'art/playable/oath_v12/lidfit/oath.glb'
sha=screen.sha
assert sha(glb)=='406a4aac4623171d0478d0ac028c31b19e42d16f9731192f8b9e80d784a3a797'
assert sha(path(894))=='69968ac3d6f870f800719ddf1763666df2ad45e82787a75ac22a62f2c1190b60'
def read():
    with glb.open('rb') as f:
        f.seek(12);length=struct.unpack('<I',f.read(4))[0];f.seek(20)
        g=json.loads(f.read(length))
        names=[g['nodes'][i]['name']for i in g['skins'][0]['joints']]
        def field(i):
            a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
            f.seek(28+length+a.get('byteOffset',0)+v.get('byteOffset',0))
            typ={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']]
            w={'VEC3':3,'VEC4':4,'SCALAR':1,'VEC2':2,'MAT4':16}[a['type']]
            data=np.fromfile(f,typ,a['count']*w).reshape(-1,w)
            return data/np.iinfo(typ).max if a.get('normalized') else data
        bind=np.linalg.inv(field(g['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)).astype(float)
        verts=[];tri=[];region=[];count=0;source=[];ids=[]
        for i,pr in enumerate(g['meshes'][0]['primitives']):
            attrs=pr['attributes']
            p=field(attrs['POSITION']).astype(float)*1000
            t=field(pr['indices']).reshape(-1,3)
            mask=(p[t,1].min(1)<919)&(p[t,0].mean(1)<-.1)
            sel,idx=np.unique(t[mask],return_inverse=True)
            if not len(sel):continue
            source.extend([[i,v]for v in sel]);ids.extend([[i,w]for w in np.where(mask)[0]])
            tri.append(idx.reshape(-1,3)+count);region.extend([i]*mask.sum())
            verts.append([p[sel],*[field(attrs[k])[sel]for k in ('NORMAL','COLOR_0','JOINTS_0','WEIGHTS_0')]])
            count+=len(sel)
        return names,bind,np.vstack(tri),np.array(region),np.array(source),np.array(ids),*[np.vstack(a) for a in zip(*verts)]
pathcache=here/'leg.npz'
if not pathcache.exists():
    items=read()
    np.savez(pathcache,*items)
with np.load(pathcache) as z:
    names,bind,T,region,source,ids,X,N,C,J,W=[z[k] for k in z.files]
names=names.tolist()
C=C[:,:3].astype(float);N=N.astype(float);W=W.astype(float)
unit=screen.unit
def components():
    _,indices,back=np.unique(X,axis=0,return_index=True,return_inverse=True)
    t=back.ravel()[T]
    par=np.arange(len(indices))
    for _ in range(48):
        np.minimum.at(par,t.ravel(),par[t].min(1).repeat(3));par=par[par]
        if np.all(par[t]==par[t[:,0],None]):break
    uniq,n=np.unique(par[t[:,0]],return_counts=True)
    rank=uniq[np.argsort(-n)]
    return np.array([np.where(rank==a)[0][0]for a in par[t[:,0]]]),back.ravel(),indices
part,welded,orig=components()
def mat(a):
    return np.vstack([np.array(a).reshape(3,4),[0,0,0,1]])
def get(step,seat=0):
    d=json.loads((run/f'trajectory.tsv.{step}.{seat}.json').read_bytes());o=d['oath']
    mats=np.array([mat(o['m'][o['names'].index(a)])for a in names])
    cam=np.linalg.inv(mat(d['camera']))
    return SimpleNamespace(m=mats,actor=o,cam=cam,f=360/np.tan(np.deg2rad(d['fov']*.5)),j={k:np.array(v[:3])*1000 for k,v in o['j'].items()},step=step)
def deform(m,x=X,j=J,w=W,n=N):
    a=np.einsum('ij,ijkl->ikl',w,m[j,:,:])
    return np.einsum('ijk,ik->ij',a[:,:3,:3],x)+a[:,:3,3]*1000,unit(np.einsum('ijk,ik->ij',a[:,:3,:3],n))
def screenpos(q,s):
    p=q@s.cam[:3,:3].T+s.cam[:3,3]*1000
    return np.column_stack([-s.f*p[:,:2]/p[:,2:],-1/p[:,2]])
def info(s):
    l=['thigh.R','shin.R','foot.R','toe.R'];i=[names.index(a)for a in l]
    coords=np.vstack([s.j[k]for k in l])
    u=bind[i,:3,3]*1000
    a=s.m[i]
    print(s.step,'fov focal',s.f,'rest',u.round(1),'position',coords.round(2))
    print('diff',((a@bind[i])[:,:3,3]*1000-coords).round(4),'svd',np.linalg.svd(a[:,:3,:3],compute_uv=False))
    print('proj diff',screenpos(coords,s)[:,:2]*[1,-1]+[640,360]-np.array([s.actor['j'][k][3:] for k in l]))
if __name__=='__main__':
    info(get(894))
    print(names,len(X),len(T))
    for i in range(max(part)+1):
        a=np.unique(T[part==i]);v=X[a]
        if i>15 and v[:,1].min()>500:continue
        print(i,np.unique(region[part==i]).tolist(),(part==i).sum(),v.min(0).round().astype(int),v.max(0).round().astype(int))

