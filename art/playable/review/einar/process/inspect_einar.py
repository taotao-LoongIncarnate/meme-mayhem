"""Charge, Einar v1. Pure NumPy CPU inspection of original stored coordinates, no evaluated code."""
import os,sys,hashlib,math,json,struct
from pathlib import Path
assert os.environ.get('NEXT_FIGHTERS_SERIAL_ACTIVE')=='1'
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[k]='1'
import numpy as np
base=Path('.runs/next_fighters/pro_reference/einar')
out=Path('art/playable/review/einar/images')
def sha(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-10)
def scene():
    raw=base/'einar.raw';info=base/'meshes.json'
    assert sha(raw)=='e83e3f6259339edf54e0ea373ae3a59d47701167459e02f81a32e1876242b3b2'
    assert sha(info)=='0ce181059480167d7c5f52f8804377723f5dedbf10b764e664a48ca5b4c801d0'
    items=json.loads(info.read_bytes())
    positions=[];edges=[];tris=[];off=0;used={}
    with raw.open('rb') as f:
        for name,m in items.items():
            if not name.startswith('GEO-') or any(w in name for w in ['blood','wrench','dart','surfdef','surfacedeform','head.base','eye.cornea','meniscus','broken','messy','proxy']):continue
            if not m['layers'].get('25') or not m['layers'].get('26'):continue
            def load(i,sz,dt):
                start,n,kind,count=m['layers'][str(i)]
                assert n==count*sz and n<4000000
                f.seek(start);return np.frombuffer(f.read(n),dt).reshape(count,sz//4)
            v=load(0,16,'<f4')[:,:3];fcs=load(25,12,'<i4');loop=load(26,8,'<i4')[:,0];ed=load(3,12,'<i4')[:,:2]
            matrix=np.asarray(m['mat'],np.float32).reshape(4,4)
            world=v@matrix[:3,:3]+matrix[3,:3]
            pos=world[:,[0,2,1]]*np.array([1,1,-1],np.float32)
            assert np.isfinite(pos).all() and loop.min()>=0 and loop.max()<len(v)
            assert fcs[:,1].max()<1000
            faces=[]
            for j in range(2,fcs[:,1].max()):
                starts=fcs[fcs[:,1]>j,0]
                faces.append(loop[starts[:,None]+np.array([0,j-1,j],np.int32)])
            tri=np.concatenate(faces)
            positions.append(pos);edges.append(ed+off);tris.append(tri+off)
            used[name]=[len(v),len(fcs),len(ed),len(tri),int((fcs[:,1]==4).sum())]
            off+=len(v)
    assert all('GEO-einar_'+k in used for k in ['head','jacket_main','sweater','pants_main','boot_main.L','boot_main.R','glove','fingers'])
    v=np.concatenate(positions);t=np.concatenate(tris);e=np.concatenate(edges)
    n=np.zeros_like(v)
    for a in range(0,len(t),16000):
        q=t[a:a+16000];p0,p1,p2=v[q].transpose(1,0,2)
        nf=np.cross(p1-p0,p2-p0)
        for ids in q.T:np.add.at(n,ids,nf)
    print('stored geometry',len(used),len(v),len(t),v.min(0),v.max(0),flush=True)
    return v,unit(n),t,e,used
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
    for start in range(0,int(ends[-1]),22000):
        off=np.arange(start,min(start+22000,ends[-1]))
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
    return rgb.reshape(size,1,size,1,3).mean((1,3)).astype('u1')
def save(path,img):
    import zlib
    def chunk(s,d):return struct.pack('>I',len(d))+s+d+struct.pack('>I',zlib.crc32(s+d))
    h,w,_=img.shape
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(bytes([0])+a.tobytes() for a in img),3))+chunk(b'IEND',b''))
def basis(r,u,n,deg):
    a=math.radians(deg)
    return np.stack([math.cos(a)*r-math.sin(a)*n,u,math.cos(a)*n+math.sin(a)*r],1)

def plates():
    assert len(sys.argv)==2 and sys.argv[1] in ('sample','final')
    sample=sys.argv[1]=='sample'
    folder=base/'trial' if sample else out
    v,n,t,ed,used=scene();views={}
    def tile(tag,c,span,axes,clip=5,wire=False):
        size=172 if sample else (512 if wire else 448)
        img=shade(v,n,t,np.array(c),span,axes,size,clip,ed,wire)
        path=folder/('einar-'+tag+'.png');save(path,img)
        views[tag]=dict(center=list(c),span=float(span),axes=axes.tolist(),clip=clip,sha256=sha(path))
        print(tag,flush=True)
    W=.104;F=.155
    c=np.array([-.437,.851,.085]);u=unit([-.09,-1.,.12]);n0=unit([1.,-.1,.02]);r=unit(np.cross(u,n0));n0=unit(np.cross(r,u))
    for tag,degrees in [('palm',0),('back',180),('angle',42),('web',-57),('mesh',-57)]:
        close=tag in ('web','mesh')
        tile(tag,c+W*(.19*u+(.21*r if close else 0)),W*(1.03 if close else 2.64),basis(r,u,n0,degrees),1.34*W,tag=='mesh')
    r,u,n0=np.eye(3)
    front=[0,1.661,.045]
    for tag,angle,span,center in [('face',0,1.70,front),('profile',-90,1.70,front),('eye',-18,.55,[-.031,1.675,.12]),('wire',-18,.55,[-.031,1.675,.12]),('lip',18,.63,[0,1.616,.144]),('cheek',-53,1.14,[-.039,1.638,.094]),('jaw',-53,1.14,[-.039,1.638,.094])]:
        tile(tag,center,span*F,basis(r,u,n0,angle),F*1.2,tag in ('wire','jaw'))
    lo=v.min(0);hi=v.max(0);mid=(hi+lo)*.5;H=float(hi[1]-lo[1])
    for tag,angle in [('front',0),('side',-90),('rear',180)]:
        tile(tag,mid,1.3*H,basis(r,u,n0,angle))
    for tag,angle,span,center in [('chest',-22,H*.51,[0,lo[1]+H*.676,mid[2]]),('knee',18,H*.53,[0,lo[1]+H*.36,mid[2]]),('socket',28,.455,[.169,1.421,.025]),('cuff',-42,.44,[-.356,1.055,.06]),('hinge',-20,.42,[.51,1.48,.0]),('sleeve',-22,.48,[-.201,1.41,.04])]:
        tile(tag,center,span,basis(r,u,n0,angle))
    (folder/'views.json').write_text(json.dumps(dict(views=views,parts=used,W=W,F=F,H=H),default=float,indent=1),encoding='utf8')
if __name__=='__main__':plates()
