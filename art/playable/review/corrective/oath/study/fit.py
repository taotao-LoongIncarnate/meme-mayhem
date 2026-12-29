"""Numerical weight test on Oath D; no rest, bone, UV, vertex order or rig changes."""
from view import *
def smooth(x):
    f=np.clip(x,0.,1.)
    return f*f*(3-2*f)
def testfit(alpha=.2,gamma=.16,beta=.7,start=233,peak=377,end=528):
    Y=X[:,1];Z=X[:,2]
    # Distinguish fabric in compression and cuff cap. Entire shoe follows same ankle gradient.
    a=np.zeros(len(X));b=np.zeros(len(X))
    a[vert(cloth)]=1.;b[vert(shoe)]=1.
    assert not (a*b).any()
    rise=smooth((Y-start)/(peak-start));fall=smooth((end-Y)/(end-peak))
    front=smooth((Z+55)/191)
    lateral=smooth((-X[:,0]-228)/85.)
    line=np.exp(-((Y-274.)/63.)**2)
    ankle=gamma*smooth((Y-133)/115)
    ht=ankle*(b+a*(1-smooth((Y-266)/106.)))
    toe=alpha*rise*fall*(front+beta*(1-front)*(.41+.59*lateral))*a
    shin=np.sum((J==42)*W,1)
    shift=np.minimum(shin*.6,ht*shin+toe)
    j=J.copy();w=W.copy()
    active=shift>1e-7
    w[active]-=(J[active]==42)*shift[active,None]
    already=(j==43).any(1)
    fix=np.where(active&~already)[0]
    assert not np.any(w[fix].min(1)>1e-7)
    j[fix,np.argmin(w[fix],1)]=43
    w[active]+=(j[active]==43)*shift[active,None]
    assert np.max(abs(w.sum(1)-1))<.00001 and w.min()>-1e-8
    return j,w
def brief(s,x,n):
    angles,z=normals(x,n,trouser);_,z0=normals(X,N,trouser)
    l,h=intersect(x,trouser,shoe)
    k=np.ptp(X[T[l[:,1]],1],1)
    return dict(self_cross=len(intersect(x,trouser)[0]),seam_cross=len(intersect(x,piping,lace|eyelet)[0]),lace_cross=int((lace|eyelet)[l[:,1]].sum()),upper_side=int((boot[l[:,1]]&(k>.01)).sum()),cuff_side=int((cuff[l[:,1]]&(k>.01)).sum()),opposed=int((angles<0).sum()),area_p95=round(np.percentile(z/z0,95),3),covered=laceview(s,x,n,size=336)['lace'][2],tilt=round(cuff_angle(x)['deg'],1))
if __name__=='__main__':
    s=get(894)
    deck=[]
    for tag,a,b in [('D',0,0),('T1',.15,.15),('T2',.23,.24)]:
        j,w=testfit(a,b)
        x,n=deform(s.m,j=j,w=w)
        print(tag,brief(s,x,n),flush=True)
        deck.append((tag,x,n,None))
    compare('weight01',s,deck,vs=('game','side','rear'),size=260)

