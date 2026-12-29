"""Static CPU supplements only. Same shader as render.py. Keep only one tile and one block."""
import os,sys,hashlib,json,struct,zlib
from pathlib import Path
assert os.environ.get('NEXT_FIGHTERS_SERIAL_ACTIVE')=='1' and not sys.flags.optimize
for name in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[name]='1'
import numpy as np
d=Path('art/playable/review/v12')
src=Path('art/maquette_refinements')
master=d.parent/'pro_reference/manifest.json'
assert len(sys.argv)==2 and sys.argv[1] in ('ronaldo','knuckle')
key=sys.argv[1]
out=d/'tiles'/key
assert not out.exists()
def digest(f):
    with f.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
assert digest(master)=='7029bfba1fdf1e7ef0aec0b7f79001dcd3146c8214ea251ee63bc0e2251956a6'
if key=='ronaldo':
    old=src/'14/v4/Ronaldo.glb';new=src/'14/v5/Ronaldo.glb'
    a='27ca69d089a5b64d9ecf7e4758f093840e708d197a193d3bdd6c420b4311159b'
    b='fa527020a2650521c9bbbbcaade20215d498f76bac652598176ccef34dba01e3'
    views=json.loads(master.read_bytes())['14']['views'];affected={20,21,23,24};names=['palm','back','angle']
else:
    base=src/'04_hands/wrist/closeup'
    old=base/'Bolt.glb';new=base/'knuckle/Bolt.glb'
    a='774728c79efd580ef540414d3af11424b56173b36d1a344f009b1245a0f0e577'
    b='b51f875fb5c7700ca8d4992d5d87132c3dc7b43ebbd6d2fa657aa960ea9c11fe'
    views=json.loads(master.read_bytes())['04']['views'];affected={14};names=[]
assert digest(old)==a and digest(new)==b
def parse(path):
    with path.open('rb') as fp:
        magic,v,length,n,t=struct.unpack('<4sIIII',fp.read(20))
        assert magic==b'glTF' and v==2 and n<1000000 and length==path.stat().st_size<40000000
        desc=json.loads(fp.read(n))
        assert not desc.get('animations') and not desc.get('skins')
        assert all(set(o)=={'mesh','name'} for o in desc['nodes'])
        assert not any(m.get('alphaMode')=='BLEND' for m in desc['materials'])
        blocks=[];checks={}
        for o in desc['nodes']:
            index=o['mesh'];h=hashlib.sha256()
            for p in desc['meshes'][index]['primitives']:
                assert p.get('mode',4)==4
                row=[]
                for k in [p['attributes']['POSITION'],p['attributes']['NORMAL'],p['indices']]:
                    acc=desc['accessors'][k];bv=desc['bufferViews'][acc['bufferView']]
                    assert 'byteStride' not in bv and not bv.get('buffer',0) and 'sparse' not in acc
                    dt=np.dtype({5123:'<u2',5125:'<u4',5126:'<f4'}[acc['componentType']])
                    length=acc['count']*dt.itemsize*{'SCALAR':1,'VEC3':3}[acc['type']]
                    start=28+n+bv.get('byteOffset',0)+acc.get('byteOffset',0)
                    assert length<=10000000
                    h.update(struct.pack('<II',length,acc['componentType']))
                    fp.seek(start)
                    for i in range(0,length,65536):h.update(fp.read(min(65536,length-i)))
                    row.append((start,length,dt))
                blocks.append((index,row))
            checks[index]=[o['name'],h.hexdigest()]
    return checks,blocks
prior,_=parse(old);current,blocks=parse(new)
assert prior.keys()==current.keys()
changed={i for i in current if current[i]!=prior[i]}
assert changed and changed<=affected
def unit(x):return x/np.maximum(1e-10,np.linalg.norm(x,axis=-1,keepdims=True))
def chunk(s,b):return struct.pack('>I',len(b))+s+b+struct.pack('>I',zlib.crc32(s+b))
def save(f,rgb):
    n=len(rgb);assert rgb.shape==(n,n,3)
    h=hashlib.sha256()
    with f.open('xb') as fp:
        def emit(data):
            count=fp.write(data)
            assert count==len(data)
            h.update(data)
        emit(bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0)))
        emit(chunk(b'IDAT',zlib.compress(b''.join(bytes([0])+a.tobytes() for a in rgb),3))+chunk(b'IEND',b''))
    return h.hexdigest()
def draw_block(pos,norm,tri,center,axes,span,clip,size,D,N,A):
    ids,idx=np.unique(tri.ravel(),return_inverse=True);ix=idx.reshape(-1,3)
    cam=(pos[ids]-center)@axes
    ok=(abs(cam[:,:2])<span*.62).all(1)&(abs(cam[:,2])<clip)
    take=ok[ix].any(1)
    if not take.any():return
    ix=ix[take];tri=tri[take]
    xy=cam[:,:2]*[size/span,-size/span]+(size-1)*.5
    lo=np.maximum(np.ceil(xy[ix].min(1)).astype(int),0)
    hi=np.minimum(np.floor(xy[ix].max(1)).astype(int),size-1)
    wh=np.maximum(0,hi-lo+1);count=wh.prod(1);ends=count.cumsum()
    for start in range(0,int(ends[-1]),12000):
        off=np.arange(start,min(start+12000,ends[-1]))
        i=ends.searchsorted(off,side='right');offset=off-ends[i]+count[i]
        u,v=lo[i].T;u+=offset%wh[i,0];v+=offset//wh[i,0]
        p,q,r=xy[ix[i]].transpose(1,2,0);ax,ay=q-p;bx,by=r-p;den=ax*by-ay*bx
        u0=u-p[0];v0=v-p[1];good=abs(den)>1e-10;den[~good]=1
        l=(u0*by-v0*bx)/den;h=(ax*v0-ay*u0)/den
        ok=good&(l>=-1e-8)&(h>=-1e-8)&(l+h<=1+1e-8)
        pix=(u+size*v)[ok];bc=np.stack((1-l-h,l,h),1)[ok];i=i[ok]
        z=(bc*cam[ix[i],2]).sum(1)
        np.maximum.at(D,pix,z);win=D[pix]==z
        pix=pix[win];i=i[win];bc=bc[win]
        if len(pix)==0:continue
        N[pix]=unit(np.einsum('ij,ijk->ik',bc,norm[tri[i]]))@axes
        if A is not None:
            corners=xy[ix[i]];sides=corners[:,[1,2,0]]-corners[:,[2,0,1]]
            double=abs(sides[:,0,0]*sides[:,1,1]-sides[:,0,1]*sides[:,1,0])
            dist=bc*double[:,None]/np.maximum(1.e-9,np.linalg.norm(sides,axis=2))
            A[pix]=np.clip(1.34-dist.min(1),0,.78)
def finish(D,N,A,span,size):
    D=D.reshape(size,size);oc=np.zeros(D.shape,np.float32)
    with np.errstate(invalid='ignore'):
        for factor in (.008,.024,.052):
            rad=max(2,round(factor*size))
            for dy,dx in [(0,1),(1,0),(-1,0),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
                y,x=rad*dy,rad*dx
                for k in range(max(-y,0),min(size,size-y),32):
                    j=min(k+32,size,size-y)
                    a=slice(k+y,j+y),slice(max(x,0),min(x+size,size))
                    b=slice(k,j),slice(max(-x,0),min(-x+size,size))
                    d=(D[a]-D[b])/(factor*span)
                    oc[b]+=np.where((d>.12)&(d<4),np.minimum(d-.12,1)*(1-d/4),0)/24
    rgb=np.full((size*size,3),[31,42,54],np.uint8)
    light=unit([-.62,.72,.66]);assert np.isfinite(D).any()
    for start in range(0,size*size,16000):
        ids=start+np.flatnonzero(np.isfinite(D.ravel()[start:start+16000]))
        normal=N[ids];normal*=np.where(normal[:,2:3]<0,-1.,1.)
        key=np.maximum(0.,(normal@light+.20)/1.2)
        rim=np.maximum(0.,normal@unit([.94,.43,-.30]))**2
        spec=np.maximum(0.,normal@unit(light+[0,0,1]))**22
        intensity=np.clip((.16+.66*key+.17*rim+.08*spec)*(1-1.38*oc.ravel()[ids]).clip(.35,1),0,1)**.65
        col=np.array([25,36,48])+intensity[:,None]*[221,208,185]
        if A is not None:col=col*(1-A[ids,None])+[11.,52.,61.]*A[ids,None]
        rgb[ids]=np.clip(col,0,255).astype('u1')
    return rgb.reshape(size//2,2,size//2,2,3).mean((1,3)).astype('u1')
def draw(tag):
    c=views[tag];size=1024 if tag=='mesh' else 816
    D=np.full(size*size,-np.inf);N=np.zeros((size*size,3))
    A=np.zeros(size*size) if tag=='mesh' else None
    with new.open('rb') as fp:
        def read(block):
            off,n,t=block;fp.seek(off);return np.frombuffer(fp.read(n),t).reshape(-1,3)
        for idx,row in blocks:
            pos,norm,tri=map(read,row)
            for i in range(0,len(tri),4800):
                draw_block(pos,norm,tri[i:i+4800],np.array(c['center']),np.array(c['axes']),c['span'],c['z_limit'],size,D,N,A)
            del pos,norm,tri
    return finish(D,N,A,c['span'],size)
out.mkdir()
meta=dict(old=a,current=b,old_meshes=prior,meshes=current,changed=sorted(changed),views={})
for tag in names+['web','mesh','front','side','rear','chest','knee']:
    f=out/(tag+'.png')
    meta['views'][tag]={**views[tag],'actual_sha256':save(f,draw(tag))}
    print(key,tag,flush=True)
with (out/'delta.json').open('x',encoding='utf8') as fp:json.dump(meta,fp,ensure_ascii=False,indent=1)
