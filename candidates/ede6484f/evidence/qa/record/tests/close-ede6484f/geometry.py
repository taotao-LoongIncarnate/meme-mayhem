"""Check closed-shell containment from captured matrices. No renderer. Match original GLB indices."""
from pathlib import Path
import os
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import sys,struct,json,csv,hashlib
import numpy as np
from compare import need,read,digest,cache
def load(game,role,part,lo,hi):
    path=game/'fighters'/(role+'.glb')
    need(digest(path)==cache.STABLE['fighters/'+role+'.glb'],role)
    buf=path.read_bytes()
    n=struct.unpack_from('<I',buf,12)[0];docs=json.loads(buf[20:20+n])
    def acc(idx):
        a=docs['accessors'][idx];v=docs['bufferViews'][a['bufferView']]
        shape=(a['count'],{'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']])
        dt={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]
        return np.ndarray(shape,dt,buffer=buf,offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v['byteStride'],np.dtype(dt).itemsize) if 'byteStride' in v else None)
    p=docs['meshes'][0]['primitives'][part]
    pos,bones,weights=[acc(p['attributes'][a])[lo:hi+1] for a in ('POSITION','JOINTS_0','WEIGHTS_0')]
    points=np.column_stack([pos,np.ones(len(pos))])
    tri=acc(p['indices']).reshape(-1,3).astype(np.int32)
    tri=tri[(tri.min(1)>=lo)&(tri.max(1)<=hi)]-lo
    names=[docs['nodes'][b]['name'].replace('_L','.L').replace('_R','.R') for b in docs['skins'][0]['joints']]
    def apply(d):
        f=d[role];mat=np.array([f['m'][f['names'].index(k)] for k in names]).reshape(-1,3,4)
        return np.einsum('nvij,nj,nv->ni',mat[bones],points,weights)
    return apply,tri
def count_interior(shell,idx,pts):
    # Intersect both signs of each Cartesian ray with the projected closed mesh. Filter by 2D AABB first.
    box=np.all((pts>=shell.min(0))&(pts<=shell.max(0)),axis=1)
    pts=pts[box]
    if not len(pts):return 0,0,None
    votes=[]
    for axis in range(3):
        v=np.roll(shell,-axis,axis=1)[idx];p=np.roll(pts,-axis,axis=1)
        a=v[:,0];b=v[:,1]-a;c=v[:,2]-a
        det=b[:,1]*c[:,2]-b[:,2]*c[:,1];left=v.min(1);right=v.max(1)
        for i in range(0,len(pts),96):
            q=p[i:i+96]
            u,j=np.nonzero((left[:,1]<=q[:,1,None])&(right[:,1]>=q[:,1,None])&(left[:,2]<=q[:,2,None])&(right[:,2]>=q[:,2,None])&(np.abs(det)>1e-14))
            s=q[u]-a[j]
            h=(s[:,1]*c[j,2]-s[:,2]*c[j,1])/det[j]
            k=(s[:,2]*b[j,1]-s[:,1]*b[j,2])/det[j]
            t=h*b[j,0]+k*c[j,0]-s[:,0]
            ok=(h>=0)&(k>=0)&(h+k<=1)
            votes.append(np.array([np.bincount(u[ok&(t*sgn>0)],minlength=len(q))%2 for sgn in [-1,1]]))
    z=np.concatenate(votes,axis=1).reshape(2,3,-1).sum((0,1))
    inside=np.flatnonzero(z==6)
    return len(inside),int(((z>0)&(z<6)).sum()),int(np.flatnonzero(box)[inside[0]]+8680) if len(inside) else None
def main(wd):
    glove,tri=load(wd/'stage','oath',6,7378,9840)
    hand,_=load(wd/'stage','echo',0,8680,11022)
    need(len(tri)==4140,'shell mapping')
    p=wd/'supplement/poses'
    tracks=[json.loads(l) for l in (p/'trace.jsonl').open('rb')]
    result=[];seen={}
    for r in tracks:
        k,side,n,t=r[:4]
        if not r[-1] or k=='lightlow':continue
        f=p/f'{k}_{n}.{t}.{side}.json'
        d=read(f)
        a,b=glove(d),hand(d)
        need(len(b)==2343 and np.isfinite(a).all() and np.isfinite(b).all(),'vertices')
        key=hashlib.sha256(a.tobytes()+b.tobytes()).digest()
        if key not in seen:seen[key]=count_interior(a,tri,b)
        count,ambig,first=seen[key]
        result.append([f.name,k,side,t,r[5],r[6],r[8],r[9],r[11],r[12],count,ambig,first])
    dest=wd/'supplement/interior.tsv'
    with dest.open('x',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('file lane side tick gap oath frame echo echo_hp freeze inside ambiguous first_vertex'.split());w.writerows(result)
    for k in sorted(set(r[1] for r in result)):
        g=[r for r in result if r[1]==k and r[2]==0]
        print(k,len(g),'inside',[(x[3],x[10]) for x in g if x[10]],'ambiguous',sum(x[11] for x in g))
if __name__=='__main__':main(Path(sys.argv[1]))
