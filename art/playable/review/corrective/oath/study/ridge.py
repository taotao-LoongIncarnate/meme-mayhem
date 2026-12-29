"""Investigate fixed vs pose-specific pressure. Existing mesh only, no engine hooks."""
from capacity import *
def ridge(high=.98,width=50.,release=.75,load=1.,flare=.70,outer=1.,fold=.89,belly=1.,bulge=1.):
    r,j,w=fan(load,0.,flare,outer,.73,fold,0.)
    _,k,g=pressure(0.,0.,0.,0.,0.,0.)
    x,y,z=X.T
    medial=smooth((x+60.+width)/width)*smooth((z+112)/56.)*smooth((y-580.)/64.)
    low=smooth((x+108.)/48.)*smooth((z+102)/56.)*smooth((y-536.)/111.)
    diff=(w*(j==41)).sum(1)-(g*(k==41)).sum(1)
    delta=-diff*np.maximum(release*low,high*medial)
    delta=np.clip(delta,-(w*(j==41)).sum(1)*.72,(w*(j==42)).sum(1)*.72)
    w+=((j==41).astype(float)-(j==42))*delta[:,None]
    assert w.min()>-1e-6 and abs(w.sum(1)-1).max()<1e-5
    # Offset lower calf, opposing the upper ridge at an angle.
    band=np.zeros(len(X));band[vert(cloth)]=1.
    bulge1=band*smooth((-x-245.)/70.)*smooth((83.-z)/70.)*smooth((y-282.)/46.)*smooth((425.-y)/62.)
    bow=band*smooth((-x-178.)/93.)*smooth((83.-z)/68.)*smooth((y-491.)/117.)*smooth((704.-y)/90.)
    r[:,0]-=bulge1*belly*11.+bow*bulge*9.0
    r[:,2]-=bulge1*smooth((-z-4)/80.)*belly*5.
    return r,j,w
if __name__=='__main__':
    for i,args in enumerate([(.98,), (1.1,), (1.2,42), (1.2,32), (1.29,35), (1.34,32)]):
        r,j,w=ridge(*args);n=shading(r)
        print(args,end=' ')
        for k in [894,591,588]:
            s=get(k);x,n0=deform(s.m,r,j,w,n)
            print(k,form_check(x,n0),gaps(s,x,'side',[140.,175.,210.])if k==894 else '',end=' ')
        print(flush=True)

