"""Local orthographic inspection plates. Run from project root through run_serial.py."""
import os, sys, struct, json, math, hashlib
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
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

def probe():
    for k in roles:
        parts,b,ed,h=data(k);v,n,t=join(parts)
        print(k,v.min(0),v.max(0))
        for name,pos,_,_ in parts:
            if name.endswith('head') or name.startswith(('01','04.2','04.3','15 ','16 ')):print(name,pos.min(0),pos.max(0))
        width(v,t,*hand(k,b))
if __name__=='__main__' and 'probe' in sys.argv:probe()
