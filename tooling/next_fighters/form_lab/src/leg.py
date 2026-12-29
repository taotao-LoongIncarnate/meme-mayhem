"""Small pose-space diagnostic. glTF metres, +Y up and +Z front."""
import numpy as np, hashlib,json,struct
from pathlib import Path
ASSET='d887dacd58e6b92e5db7802a4678099d12308bb25353e607af1bd0b98ced1a8d'
POSES='c2cff2bf95fcafb317d416be68bf236fe35bab3d29b80171c3b0ef5593a67016'
def data(f,sha):
    raw=f.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==sha,(f,sha)
    return raw
def load(d):
    b=data(d/'echo.glb',ASSET)
    n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n])
    def get(i):
        a=g['accessors'][i];bv=g['bufferViews'][a['bufferView']]
        dtype={5126:'<f4',5123:'<u2',5121:'B'}[a['componentType']]
        off=n+28+a.get('byteOffset',0)+bv.get('byteOffset',0)
        assert 'byteStride' not in bv and not a.get('normalized')
        size={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
        return np.frombuffer(b,dtype,count=size*a['count'],offset=off).reshape(-1,size)
    names=[g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
    p=[];q=[];w=[];f=[];mat=[];offset=0
    for part in g['meshes'][0]['primitives']:
        a=part['attributes'];xyz=get(a['POSITION'])
        p.append(xyz);q.append(get(a['JOINTS_0']));w.append(get(a['WEIGHTS_0']))
        f.append(get(part['indices']).reshape(-1,3).astype(int)+offset)
        mat.extend([g['materials'][part['material']]['name']]*len(xyz))
        offset+=len(xyz)
    p,q,w,f,mat=np.vstack(p).astype(float),np.vstack(q),np.vstack(w),np.vstack(f),np.array(mat)
    assert len(f)==127248 and len(p)==77383
    poses=json.loads(data(d/'live_motion.json',POSES))
    return p,q,w,f,mat,names,poses
def lbs(x,q,w,names,pose):
    tf=np.array([pose[k] for k in names]);h=np.column_stack((x,np.ones(len(x))))
    return sum(np.einsum('ij,ijk->ik',h,tf[q[:,i]])*w[:,i,None] for i in range(4))
def unit(x):return x/np.linalg.norm(x,axis=-1,keepdims=True)
H,K,A=np.array([[-.119,.91,0],[-.159,.484,.046],[-.185,.108,0]])
def geometry(m):
    a=np.array(m['thigh.R']).T;b=np.array(m['shin.R']).T
    p=[T@np.r_[v,1.] for T,v in [(a,H),(a,K),(b,K),(b,A)]]
    h,j,k,f=p
    d,e=unit(j-h),unit(f-k)
    return np.degrees(np.arccos(np.clip(d@e,-1,1))), (j+k)/2,unit(d-e),unit(d+e)
if __name__=='__main__':
    p,q,w,f,mat,names,poses=load(Path(__file__).parent)
    for k,m in poses.items():
        a,c,n,v=geometry(m)
        print(k,round(a,1),n.round(2),v.round(2))
    sl=(p[:,0]<0)&(abs(p[:,1]-.484)<.012)
    print(np.unique(mat[sl],return_counts=True))
    for matname in np.unique(mat[sl]):
        sub=p[sl&(mat==matname)]
        print(matname,len(sub),sub.min(0),sub.max(0))
