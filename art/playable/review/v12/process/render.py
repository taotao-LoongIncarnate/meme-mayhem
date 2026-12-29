"""CPU only, reuse the 14 camera records per role. Three locked single-file jobs."""
import os,sys,hashlib,struct,json,math
from pathlib import Path
for var in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[var]='1'
assert os.environ.get('NEXT_FIGHTERS_SERIAL_ACTIVE')=='1'
import numpy as np
keys={"bolt":"774728c79efd580ef540414d3af11424b56173b36d1a344f009b1245a0f0e577","oath":"91b0634ce87e86ea3738409ff30dbb46eb1a9161f26e25476adb184fc6e157ad","echo":"30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d"}
files={"bolt":"art/maquette_refinements/04_hands/wrist/closeup/Bolt.glb","oath":"art/playable/oath_v12/fitted/micro/oath.glb","echo":"art/playable/echo_v12/bearing/echo.glb"}
dest=Path('art/playable/review/v12')
camera=dest.parent/'pro_reference/manifest.json'
def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-10)
def glb(file):
    raw=Path(file).read_bytes()
    j=struct.unpack_from('<I',raw,12)[0]
    g=json.loads(raw[20:20+j])
    def arr(idx):
        a=g['accessors'][idx];b=g['bufferViews'][a['bufferView']]
        assert 'sparse' not in a and not b.get('buffer',0)
        dt=np.dtype({5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']])
        w={'VEC3':3,'SCALAR':1}[a['type']]
        return np.ndarray((a['count'],w),dt,raw,j+28+b.get('byteOffset',0)+a.get('byteOffset',0),strides=(b.get('byteStride',w*dt.itemsize),dt.itemsize))
    for obj in g['nodes']:
        if 'mesh' not in obj:continue
        assert not any(k in obj for k in ['translation','rotation','scale','matrix']),obj.get('name')
        for p in g['meshes'][obj['mesh']]['primitives']:
            m=g['materials'][p['material']]
            if m.get('alphaMode')=='BLEND' and m.get('pbrMetallicRoughness',{}).get('baseColorFactor',[1]*4)[3]<.5:continue
            assert p.get('mode',4)==4
            att=p['attributes']
            yield obj['name'],arr(att['POSITION']),arr(att['NORMAL']),arr(p['indices']).reshape(-1,3).astype(np.int32)
def sha(f):
    with Path(f).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def join(parts):
    off=0;t=[]
    for _,v,n,f in parts:
        t.append(f+off);off+=len(v)
    return np.concatenate([p[1] for p in parts]),np.concatenate([p[2] for p in parts]),np.concatenate(t)
def raster(x,t,center,span,basis,size,clip):
    # Orthographic z buffer. Process a bounded number of candidate samples per block.
    cam=(x-center)@basis
    ok=(abs(cam[:,:2])<span*.62).all(1)&(abs(cam[:,2])<clip)
    ix=np.flatnonzero(ok[t].any(1))
    assert len(ix),center
    xy=cam[:,:2]*[size/span,-size/span]+(size-1)*.5
    xy=np.clip(xy,-1e6,1e6)
    lo=np.maximum(np.ceil(xy[t[ix]].min(1)).astype(int),0)
    hi=np.minimum(np.floor(xy[t[ix]].max(1)).astype(int),size-1)
    wh=np.maximum(0,hi-lo+1)
    count=wh.prod(1);ends=count.cumsum()
    depth=np.full(size*size,-np.inf); face=np.full(size*size,-1)
    bc=np.zeros((size*size,3))
    for start in range(0,int(ends[-1]),26000):
        off=np.arange(start,min(start+26000,ends[-1]))
        i=ends.searchsorted(off,side='right')
        offset=off-ends[i]+count[i]
        u,v=lo[i].T;u+=offset%wh[i,0];v+=offset//wh[i,0]
        j=ix[i]; tri=t[j];p,q,r=xy[tri].transpose(1,2,0)
        ax,ay=q-p;bx,by=r-p
        den=ax*by-ay*bx
        u0=u-p[0];v0=v-p[1]
        good=abs(den)>1e-10
        den[~good]=1
        l=(u0*by-v0*bx)/den;h=(ax*v0-ay*u0)/den
        ok=good&(l>=-1e-8)&(h>=-1e-8)&(l+h<=1+1e-8)
        pix=(u+size*v)[ok]; b=np.stack((1-l-h,l,h),1)[ok]
        z=(b*cam[tri[ok],2]).sum(1)
        np.maximum.at(depth,pix,z)
        win=depth[pix]==z
        face[pix[win]]=j[ok][win];bc[pix[win]]=b[win]
    return depth.reshape(size,size),face.reshape(size,size),bc,basis

def shade(v,n,t,center,span,basis,size,clip=20,edges=None,wire=False):
    D,F,B,_=raster(v,t,center,span,basis,size,clip)
    keep=F.ravel()>=0;tri=t[F.ravel()[keep]]
    normal=unit(np.einsum('ij,ijk->ik',B[keep],n[tri]))@basis
    normal*=np.where(normal[:,2:3]<0,-1.,1.)
    light=unit([-.62,.72,.66])
    key=np.maximum(0.,(normal@light+.20)/1.2)
    rim=np.maximum(0.,normal@unit([.94,.43,-.30]))**2
    spec=np.maximum(0.,normal@unit(light+[0,0,1]))**22
    # Same screen-space contact contrast in every tile, deliberately shallow.
    oc=np.zeros(D.shape,np.float32)
    for factor in (.008,.024,.052):
        rad=max(2,round(factor*size))
        for dy,dx in [(0,1),(1,0),(-1,0),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
            y,x=rad*dy,rad*dx
            a=slice(max(y,0),min(y+size,size)),slice(max(x,0),min(x+size,size))
            b=slice(max(-y,0),min(-y+size,size)),slice(max(-x,0),min(-x+size,size))
            with np.errstate(invalid='ignore'):
                d=(D[a]-D[b])/(factor*span)
                oc[b]+=np.where((d>.12)&(d<4),np.minimum(d-.12,1)*(1-d/4),0)/24
    intensity=np.clip((.16+.66*key+.17*rim+.08*spec)*(1-1.38*oc.ravel()[keep]).clip(.35,1),0,1)**.65
    col=np.array([25,36,48])+intensity[:,None]*[221,208,185]
    if wire:
        xy=((v-center)@basis[:,:2])*(size/span)
        a=xy[tri];sides=a[:,[1,2,0]]-a[:,[2,0,1]]
        double=abs(sides[:,0,0]*sides[:,1,1]-sides[:,0,1]*sides[:,1,0])
        dist=B[keep]*double[:,None]/np.maximum(1e-9,np.linalg.norm(sides,axis=2))
        if edges is not None:
            def ids(a,b):return np.minimum(a,b).astype('int64')*len(v)+np.maximum(a,b)
            edge_ids=ids(edges[:,0],edges[:,1])
            dist[~np.isin(ids(tri[:,[1,2,0]],tri[:,[2,0,1]]),edge_ids,kind='sort')]=20
        alpha=np.clip(1.34-dist.min(1),0,.78)[:,None]
        col=col*(1-alpha)+[11.,52.,61.]*alpha
    rgb=np.full((size*size,3),[31,42,54],np.uint8)
    rgb[keep]=np.clip(col,0,255).astype('u1')
    return rgb.reshape(size//2,2,size//2,2,3).mean((1,3)).astype('u1')
def save(path,img):
    import zlib
    def chunk(s,d):return struct.pack('>I',len(d))+s+d+struct.pack('>I',zlib.crc32(s+d))
    h,w,_=img.shape
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(bytes([0])+a.tobytes() for a in img),3))+chunk(b'IEND',b''))
def basis(r,u,n,deg):
    a=math.radians(deg)
    return np.stack([math.cos(a)*r-math.sin(a)*n,u,math.cos(a)*n+math.sin(a)*r],1)

def run(tag):
    assert tag in keys and sha(camera)=='7029bfba1fdf1e7ef0aec0b7f79001dcd3146c8214ea251ee63bc0e2251956a6'
    info=json.loads(camera.read_bytes())
    k='04' if tag=='bolt' else tag
    views=info[k]['views'];assert len(views)==14
    controls={}
    if k=='04':
        for a,label in [(0,'lead'),(38,'leadAngle'),(90,'leadSide'),(180,'leadBack')]:
            controls[label]=([.359,1.495,-.176],.196,a,.138)
        controls['leadClose']=([.378,1.507,-.142],.132,0,.122)
    if k=='echo':
        controls['prop']=([.879,1.03,.080],.48,0,.32)
        controls['propBack']=([.879,1.03,.080],.48,180,.32)
    if k=='oath':
        controls['prop']=([1.037,.99,.054],.736,0,.51)
        controls['propBack']=([1.037,.99,.054],.736,180,.51)
        controls['belt']=([0,1.067,.08],.52,0,.36)
    r,u,n=np.eye(3)
    for label,(c,span,a,z) in controls.items():
        views[label]=dict(center=c,span=span,axes=basis(r,u,n,a).tolist(),z_limit=z)
    target=dest/'tiles'/tag
    assert not target.exists() and sha(files[tag])==keys[tag]
    original=Path({'04':'art/maquette_refinements/face_audit/04/ready/Bolt.glb','echo':'art/playable/echo/echo.glb','oath':'art/playable/oath/oath.glb'}[k])
    assert sha(original)==info[k]['source_sha256']
    target.mkdir(parents=True)
    def batch(source,frame_tags,prefix):
        v,n,t=join(list(glb(source)))
        print(prefix,tag,len(v),len(t),flush=True)
        for label in frame_tags:
            cam=views[label];wire=label=='mesh'
            im=shade(v,n,t,np.array(cam['center']),cam['span'],np.array(cam['axes']),1024 if wire else 816,cam['z_limit'],None,wire)
            f=target/(prefix+label+'.png');save(f,im)
            cam[prefix+'actual_sha256']=sha(f)
            print(prefix+label,flush=True)
    batch(files[tag],views,'')
    batch(original,controls,'old-')
    (target/'evidence.json').write_text(json.dumps(dict(current=keys[tag],old=info[k]['source_sha256'],views=views),indent=1),encoding='utf8')
if __name__=='__main__':
    assert len(sys.argv)==2
    run(sys.argv[1])
