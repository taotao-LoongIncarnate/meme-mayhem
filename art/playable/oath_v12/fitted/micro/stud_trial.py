"""Numerical delta for the two brass heads only. Never write to either asset."""
from pathlib import Path
exec(Path('rivet.py').read_text('utf8'))
import numpy as np
def basis(sk):
    a=affine(sk['rest']['hand.R'])
    b=affine(sk['local']['hand.R'])
    return np.linalg.inv(b)@a
def counts(A,B):
    i,j=np.where(np.all((A.min(1)[:,None]<=B.max(1))&(A.max(1)[:,None]>=B.min(1)),axis=2))
    return int((test(A[i],B[j])|test(B[j],A[i])).sum())
# Right forearm only
to_arm=np.unique(m.t[arm])
t=m.t[arm]
chosen=t[(np.linalg.norm(m.x[t]-W@C.T,axis=2)<.26).all(1)]
pts,ind=np.unique(chosen,return_inverse=True)
bases=ind.reshape(-1,3)
J=[m.bones[i]for i in np.unique(m.j[pts])]
def arm_local(mats):
    if mats is None:
        return m.x[pts][bases]*1000
    inv=np.linalg.inv(mats['hand.R'])
    r=np.zeros((len(pts),3))
    for joint in np.unique(m.j[pts]):
        w=((m.j[pts]==joint)*m.w[pts]).sum(1)
        q=inv@mats[m.bones[joint]]
        r+=(m.x[pts]@q[:3,:3].T+q[:3,3])*w[:,None]
    return r[bases]*1000
cuts={k:arm_local(v) for k,v in {'bind':None,**poses}.items()}
