"""Oath D right knee. Compute two sparse PRE-armature keys from posed target surfaces.
No writes outside this directory. Bone/vertex arrays and baseline weights are read only."""
import os,sys,json,hashlib
from pathlib import Path
here_keys=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(here_keys/'study'))
assert (here_keys/'study'/'leg.npz').is_file()
from decision import *
os.chdir(here_keys)
from functools import lru_cache
knots=(74.,95.,117.)
def factors(deg,edges=knots):
    a,b,c=edges
    low=smooth((deg-a)/(b-a))
    high=smooth((deg-b)/(c-b))
    return np.array([low*(1.-high),high])
def flex(s):
    A,K,H=[s.j[i] for i in ('foot.R','shin.R','thigh.R')]
    return float(angle(A-K,K-H))
def posed_delta(s,desired):
    M=np.einsum('ij,ijkl->ikl',W,s.m[J,:3,:3])
    diff=desired-deform(s.m)[0]
    delta=np.linalg.solve(M,diff[:,:,None])[:,:,0]
    assert abs(np.einsum('ijk,ik->ij',M,delta)-diff).max()<1e-5
    return delta
@lru_cache(None)
def shapes():
    data=[]
    for step in (894,591):
        s=get(step)
        ref,j,w,n=case('TARGET',step)
        posed=deform(s.m,ref,j,w,n)[0]
        d=posed_delta(s,posed)
        d[length(d,axis=1)<.0001]=0
        assert abs(d[vert(~cloth)]).max()==0
        assert abs(d-d[orig[welded]]).max()<.0005
        data.append(d)
    return np.array(data)
def posed(s,t=None,coef=None):
    if t is None:t=shapes()
    if coef is None:coef=factors(flex(s))
    offset=np.einsum('i,ijk->jk',coef,t)
    p=X+offset
    return deform(s.m,p,J,W,shading(p))
def checks(s,p,n):
    lower=trouser&(X[T,1].min(1)<675.)
    a,b=intersect(p,trouser)
    d=normals(p,n,lower)[0]*np.sign(np.linalg.det(s.m[42,:3,:3]))
    return [int(lower[a].any(1).sum()),int((d<0).sum()),round(seam(s,p)['game']['angles'][6],1)]
def detail(s,p,n):
    return checks(s,p,n)+[volumes(p).round().astype(int).tolist(),gaps(s,p,'knee',[140,175,210]).tolist()]
if __name__=='__main__':
    print('keys',flush=True)
    for delta in shapes():
        keep=length(delta,axis=1)>.00001
        print(keep.sum(),len(np.unique(welded[keep])),np.quantile(length(delta[keep],axis=1),[0,.5,.95,1.]),X[keep].min(0),X[keep].max(0),flush=True)
    for k in [894,591,588]:
        s=get(k)
        print(k,flex(s),factors(flex(s)),detail(s,*posed(s)),flush=True)

