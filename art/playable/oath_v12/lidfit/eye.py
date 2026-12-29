"""Tiny local visibility check only. Millimetres. No asset edits."""
import os,sys,json,struct,hashlib,math
from pathlib import Path
for key in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[key]='1'
import numpy as np
from PIL import Image, ImageDraw,ImageFont
os.chdir(Path(__file__).resolve().parent)
project = Path(os.environ.get('FIGHTER_PROJECT_ROOT', Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(project / 'tooling/skills/fighter-sculpt-review/scripts'))
os.environ['FIGHTER_RIG'] = str(Path('../fitted/micro/inputs').resolve())
import review as screen
source=Path('../fitted/micro/oath.glb')
assert screen.sha(source)=='91b0634ce87e86ea3738409ff30dbb46eb1a9161f26e25476adb184fc6e157ad'
def collect(src):
    rows=[]
    with src.open('rb') as f:
        f.seek(12);length=struct.unpack('<I',f.read(4))[0]
        f.seek(20);g=json.loads(f.read(length))
        joint=[g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
        def field(i):
            a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
            f.seek(28+length+a.get('byteOffset',0)+v.get('byteOffset',0))
            typ={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']]
            w={'VEC3':3,'VEC4':4,'SCALAR':1,'MAT4':16}[a['type']]
            data=np.fromfile(f,typ,a['count']*w).reshape(-1,w)
            return data/np.iinfo(typ).max if a.get('normalized') else data
        rest=np.linalg.inv(field(g['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)).astype(float)
        for prim,pr in enumerate(g['meshes'][0]['primitives'][:4]):
            p={k:field(a)for k,a in pr['attributes'].items() if k!='TEXCOORD_0'}
            tri=field(pr['indices']).reshape(-1,3)
            xyz=p['POSITION'].astype(float)*1000
            low=xyz[tri].min(1);high=xyz[tri].max(1)
            sel=(high[:,1]>1660)&(low[:,1]<2170)&(high[:,2]>-12)
            ids,idx=np.unique(tri[sel],return_inverse=True)
            rows.append((prim,xyz[ids],p['NORMAL'][ids],p['COLOR_0'][ids,:3],p['JOINTS_0'][ids],p['WEIGHTS_0'][ids],idx.reshape(-1,3)))
    return rows,joint,rest
def components(pos,t):
    _,ix=np.unique(pos,axis=0,return_inverse=True)
    t=ix.ravel()[t]
    parent=np.arange(ix.max()+1)
    for _ in range(40):
        m=parent[t].min(1)
        np.minimum.at(parent,t.ravel(),m.repeat(3));parent=parent[parent]
        if (parent[t]==parent[t[:,0],None]).all():break
    return parent[t[:,0]]

prior=source
current=Path('oath.glb')
def setup(path,side):
    global sign,labels,t,x,n,c,j,w,names,rest,m,eye,lid,brow
    rows,names,rest=collect(path)
    sign=-1 if side=='.R' else 1
    eye='eye'+side
    lid='lid'+side
    brow='brow'+side
    labels=[];tri=[];vsum=0
    for prim,p,n,c,j,w,t in rows:
        masks=components(p,t)
        labels.extend(['other']*len(t))
        ids0=len(labels)-len(t)
        for num in np.unique(masks):
            ix=np.where(masks==num)[0];a=np.unique(t[ix])
            if len(a)<20:continue
            if sign*p[a,0].mean()>13 and p[a,1].mean()>1870 and p[a,2].mean()>132:
                mark=None
                if prim==1 and (j[a]==names.index(eye)).any():mark='iris'
                if prim==0 and (j[a]==names.index(lid)).any():mark='upper'
                if prim==0 and len(ix)==160 and len(np.unique(j[a][w[a]>.01]))==1:mark='white'
                if prim==0 and len(ix)==200 and (j[a]==names.index('jaw')).any():mark='lower'
                if prim==3 and (j[a]==names.index(brow)).any():mark='brow'
                if mark:
                    for i in ix:labels[ids0+i]=mark
        tri.append(t+vsum);vsum+=len(p)
    labels=np.array(labels)
    x,n,c,j,w=[np.concatenate([row[k] for row in rows])for k in range(1,6)]
    t=np.vstack(tri)
    assert sum(labels=='upper')==200 and sum(labels=='white')==160 and sum(labels=='iris')>0
    m=SimpleNamespace(t=t,c=c)
from types import SimpleNamespace
def rotation(i,a):
    A=np.eye(3);q=(i+1)%3;r=(i+2)%3
    A[q,q]=A[r,r]=math.cos(a)
    A[q,r]=-math.sin(a);A[r,q]=math.sin(a)
    return A
def pos(blink,look=0,pan=0):
    X=x.copy();N=n.astype(float)
    for joint,rot,dis in [(lid,np.eye(3),[0,-32*blink,0]),(eye,rotation(0,look)@rotation(2,pan),[0,0,0]),(brow,rotation(2,-sign*.0198*blink),[0,-3.3*blink,0]),('jaw',rotation(0,-.024*blink),[0,0,0])]:
        a=names.index(joint);W=((j==a)*w).sum(1);v=W>0
        basis=rest[a,:3,:3];pivot=rest[a,:3,3]*1000
        D=basis@rot@np.linalg.inv(basis)-np.eye(3)
        X[v]+=((X[v]-pivot)@D.T+basis@dis)*W[v,None]
        N[v]+=(N[v]@D.T)*W[v,None]
    return X,N
size=264;span=141

def shot(az,el,blink=0,look=0,pan=0):
    view=rotation(1,math.radians(az))@rotation(0,math.radians(-el))
    X,N=pos(blink,look,pan)
    xyz=(X-[74*sign,1905,204])@view
    ids=np.flatnonzero(((xyz[t,:2].min(1)<span*.5)&(xyz[t,:2].max(1)>-span*.5)).all(1))
    buf=screen.raster(xyz,t,ids,np.zeros(3),span,0,size)
    de,fi=buf[:2]
    a=np.where(fi>=0,labels[fi],'hole')
    rgb=screen.shade(m,xyz,N@view,buf,'color')
    s=np.s_[65:200,18:245]
    mat=a[s]
    xx,yy=np.meshgrid(np.arange(mat.shape[1]),np.arange(mat.shape[0]))
    region=((mat=='white')|(mat=='iris'))
    result={'az':az,'el':el,'blink':blink,'tilt':look,'pan':pan,'visible_white':int((mat=='white').sum()),'iris':int((mat=='iris').sum()),'empty':int((mat=='hole').sum())}
    if region.any():result.update(width=round(span/size*(np.ptp(xx[region])+1),2),thick=round(span/size*region.sum()/len(np.unique(xx[region])),2))
    paint=np.zeros((*a.shape,3),np.uint8)+45
    for k,col in {'white':[238,233,222],'iris':[11,169,190],'upper':[200,109,67],'lower':[148,75,55],'brow':[98,80,70],'hole':[243,39,93]}.items():paint[a==k]=col
    return result,rgb.crop((0,54,264,210)),Image.fromarray(paint).crop((0,54,264,210))
