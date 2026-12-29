"""Trace two apparent bumps into the exact triangles of the source GLB."""
import os,sys
os.environ['OPENBLAS_NUM_THREADS']='1'
from leg import *
def inspect(x,f,p,mat,names,q,w,view):
    back=unit(np.array(view['at'])-view['target'])
    right=unit(np.cross([0,0,1],back));up=unit(np.cross(back,right))
    coords=(x[:,[0,2,1]]*[1,-1,1]-view['target'])@np.stack([right,up,back],axis=1)
    coords[:,:2]=coords[:,:2]*[456/.54,-456/.54]+228
    X=coords[f];lo=X[:,:,:2].min(1);hi=X[:,:,:2].max(1)
    hits={}
    for u,v in [(253,145),(249,175),(226,276),(236,283)]:
        tri=np.flatnonzero(((lo<[u,v])&(hi>[u,v])).all(1))
        hit=[]
        for i in tri:
            A=X[i,:,:2]
            if abs(np.linalg.det(A[1:]-A[0]))<1e-12:continue
            a,b=np.linalg.solve((A[1:]-A[0]).T,np.array([u,v])-A[0]);r=1-a-b
            if min(a,b,r)<0:continue
            ids=f[i]
            hit.append((float(np.round(np.array([r,a,b])@X[i,:,2]*1000,2)),int(i),str(mat[ids[0]]),names[q[ids[0],np.argmax(w[ids[0]])]]))
        hits[str((u,v))]=sorted(hit,reverse=True)[:3]
    return hits
if __name__=='__main__':
    d=Path(sys.argv[1])
    r=json.loads((d/'readback.json').read_bytes())
    p,q,w,f,mat,names,poses=load(d);m=poses['recall']
    key=np.load(d/'knee_R.npz',allow_pickle=False)
    out={}
    for case in ['A','B']:
        a=p.copy()
        if case=='B':a[key['indices']]+=key['delta_xyz']*r['poses']['recall']['weight']+key['rear_xyz']*r['poses']['recall']['rear_weight']
        x=lbs(a,q,w,names,m)
        out[case]=inspect(x,f,p,mat,names,q,w,r['camera']['three_quarter'])
    (d/'rays.json').write_text(json.dumps(out,indent=2),encoding='utf8')
    print(out)
