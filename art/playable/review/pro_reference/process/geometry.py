"""Local orthographic inspection plates. Run from project root through run_serial.py."""
import os, sys, struct, json, math, hashlib
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
from pathlib import Path

import numpy as np
out=Path(__file__).resolve().parents[1]
cache=Path('.runs/next_fighters/skill-forward-art/pro-reference')
files={'04':'art/maquette_refinements/face_audit/04/ready/Bolt.glb','14':'art/maquette_refinements/14/v4/Ronaldo.glb','echo':'art/playable/echo/echo.glb','oath':'art/playable/oath/oath.glb'}
roles=['rain','snow','ellie','04','14','echo','oath']
titles=['Rain','Snow','Ellie','04  /  Bolt','14  /  v4','Echo  /  1.0','Oath  /  1.0']
sub=['工作室 · 原姿','工作室 · 原姿','工作室 · 原姿','旧版 · 并指','静态 · 展指','可动 · 张掌','可动 · 半指拳套']
def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-10)
def xyz(x):return np.asarray(x)[...,[0,2,1]]*np.array([1,1,-1],np.float32)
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
def data(k):
    if k in files:return list(glb(files[k])),{},None,sha(files[k])
    root=cache/('snow-tiled' if k=='snow' else k)
    d=json.loads((root/'meta.json').read_bytes());a=root/'assembly.npz'
    assert sha(a)==json.loads((root/'receipt.json').read_bytes())['snapshot_sha256']
    with np.load(a,allow_pickle=False) as z:
        parts=[(v['name'],xyz(z[f'v{i}']),xyz(z[f'n{i}']),z[f'f{i}']) for i,v in enumerate(d['objects'])]
        assert parts[0][0].endswith('body')
        return parts,{name:xyz(value[0]) for name,value in d['landmarks'].items()},z['edge0'],d['sha256']
def join(parts):
    off=0;t=[]
    for _,v,n,f in parts:
        t.append(f+off);off+=len(v)
    return np.concatenate([p[1] for p in parts]),np.concatenate([p[2] for p in parts]),np.concatenate(t)
def hand(k,b):
    if b:
        keys=['Index2','Middle2','Pinky2','Hand'] if k=='rain' else ['Finger_Index1','Finger_Middle1','Finger_Pinky1','Finger_Middle_Carpal']
        i,m,p,w=[b['DEF-'+name+'.R'] for name in keys]
        u=unit(m-w);n=unit(np.cross(i-p,u));c=(i+p)*.5;W=dict(rain=.079,snow=.097,ellie=.066)[k]
    elif k=='04':
        c=np.array([-156,439,113])*.00238;u=unit([-.28,-.96,-.06]);n=[0,0,-1];W=.098
    elif k=='14':
        u=unit([-.515,-.854,-.075]);c=(np.array([-185,403,-40])+35*u)*.00231;n=-np.cross(u,[-.855,.515,0]);W=.097
    elif k=='echo':
        u=unit([-.071,-.059,.016]);c=np.array([-.724,.989,.024])+u*.098;n=[0,0,1];W=.096
    elif k=='oath':
        u=unit([-.090,-.077,.020]);c=np.array([-.940,1.055,.025])+u*.106;n=-np.cross(u,[0,1,0]);W=.20
    r=unit(np.cross(u,n));n=unit(np.cross(r,u))
    if k=='14':c-=.237*r*W
    return c,r,u,n,W
def width(v,t,c,r,u,n,W):
    # Transverse section just proximal to MCP. Print intersections to cross-check thumb exclusion.
    local=(v-c)@np.stack([r,u,n],1)/W
    a=local[t];a=a[(abs(a)<[1.1,.45,.85]).all((1,2))].reshape(-1,3,3)
    for cut in [-.20,-.14,-.08,0]:
        s=a.reshape(-1,3);e=np.roll(a,1,1).reshape(-1,3)
        mask=(s[:,1]>cut)!=(e[:,1]>cut);A=s[mask];B=e[mask]
        pts=A+(B-A)*(cut-A[:,1:2])/(B[:,1:2]-A[:,1:2])
        q=np.sort(pts[:,0]);parts=np.split(q,np.where(np.diff(q)>.09)[0]+1)
        print(cut,[(round(float(h.min()),3),round(float(h.max()),3)) for h in parts if len(h)])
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
    for start in range(0,int(ends[-1]),65000):
        off=np.arange(start,min(start+65000,ends[-1]))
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
def run(k,mode):
    parts,b,ed,h=data(k);v,n,t=join(parts)
    test=mode.startswith('draft')
    folder=(cache/'preview' if test else out/'images')
    meta={'source_sha256':h,'views':{},'bounds':[v.min(0).tolist(),v.max(0).tolist()]}
    def tile(tag,c,span,axes,clip=20,wire=False):
        size=320 if test else (1024 if wire else 816)
        img=shade(v,n,t,c,span,axes,size,clip,ed,wire)
        path=folder/(k+'-'+tag+'.png');save(path,img)
        meta['views'][tag]=dict(center=c.tolist(),span=float(span),axes=axes.tolist(),z_limit=float(clip),sha256=sha(path))
    if 'hand' in mode:
        c,r,u,n0,W=hand(k,b)
        if test:
            print(k,meta['bounds'])
            for name,pos,_,_ in parts:
                if name.endswith('head') or name.startswith(('01','04.2','04.3','15 ','16 ')): print(name,pos.min(0),pos.max(0))
            width(v,t,c,r,u,n0,W)
        meta['width']=W
        for tag,angle in [('palm',0),('back',180),('angle',42),('web',-57),('mesh',-57)]:
            zoom=tag in ('web','mesh')
            tile(tag,c+W*(.19*u+(.21*r if zoom else 0)),W*(1.03 if zoom else 2.64),basis(r,u,n0,angle),1.34*W,tag=='mesh')
    if 'body' in mode:body(k,v,tile)
    (folder/(k+'-'+mode+'.json')).write_text(json.dumps(meta,indent=1),encoding='utf8')
    print('OK',mode,k,flush=True)
def body(k,v,tile):
    lo=v.min(0);hi=v.max(0);mid=(hi+lo)*.5;H=float(hi[1]-lo[1])
    r,u,n=np.eye(3)
    assert hi[0]-lo[0]<1.295*H,k
    for tag,a in [('front',0),('side',-90),('rear',180)]:tile(tag,mid,1.30*H,basis(r,u,n,a))
    x={'04':.055,'oath':0,'echo':0}.get(k,0)
    tile('chest',np.array([x,lo[1]+H*.676,mid[2]]),H*.51,basis(r,u,n,-22))
    tile('knee',np.array([x,lo[1]+H*.36,mid[2]]),H*.53,basis(r,u,n,18))
    center,F,yaw,pitch,roll,ey,lips={
        'rain':([0,1.46,.045],.239,0,0,0,[-.046,1.47,.11],[0,1.36,.13]),
        'snow':([0,1.58,.05],.255,0,0,0,[-.043,1.62,.125],[0,1.49,.145]),
        'ellie':([0,1.112,0],.299,0,0,0,[-.046,1.14,.10],[0,1.046,.12]),
        '04':([.184,1.72,.012],.16,.323,.026,-.155,[.161,1.728,.087],[.211,1.664,.081]),
        '14':([.006,1.718,.033],.179,.29,-.347,-.034,[-.015,1.73,.106],[.032,1.675,.120]),
        'echo':([0,1.679,.071],.302,0,0,0,[-.065,1.677,.16],[0,1.585,.165]),
        'oath':([0,1.898,.081],.354,0,0,0,[-.073,1.915,.222],[0,1.785,.25])
    }[k]

    # Source Euler order Z,X,Y in Blender (Y maps to -Z), except 04 Z,Y,X.
    def rot(d,a):
        m=np.eye(3);i,j=(d+1)%3,(d+2)%3
        m[i,i]=m[j,j]=math.cos(a);m[i,j]=-math.sin(a);m[j,i]=math.sin(a)
        return m
    rx=rot(0,pitch);ry=rot(1,yaw);rz=rot(2,-roll)
    r,u,n=np.array(ry@(rz@rx if k=='04' else rx@rz)).T
    for tag,angle,span,c in [('face',0,1.7,center),('profile',-90,1.7,center),('eye',-18,.55,ey),('lip',18,.63,lips)]:
        tile(tag,np.array(c),span*F,basis(r,u,n,angle),F*1.2)
if __name__=='__main__':
    mode,*selected=sys.argv[sys.argv.index('--')+1:]
    assert os.environ.get('NEXT_FIGHTERS_SERIAL_ACTIVE')=='1'
    assert mode in ('hand','body','drafthand','draftbody')
    for k in selected or roles:
        assert k in roles
        run(k,mode)
