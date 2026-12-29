from fit import *
def local(alpha=.154,gamma=.175,lat=.08,width=74,center=395,cut=135.,ramp=92.,rear=.123,lo=390.,hi=630.,band=85.,span=110.,pull=1.14,zone=285.,zone_end=152.,slope=0.):
    Y=X[:,1];Z=X[:,2]
    a=np.zeros(len(X));b=np.zeros(len(X))
    a[vert(cloth)]=1.;b[vert(shoe)]=1.
    assert not (a*b).any()
    # Let the entire shaft remain more upright on the ankle. No influence below boot flex line.
    shin=(W*(J==42)).sum(1)
    ankle=gamma*smooth((Y-133)/110)*shin
    # At the anterior ankle, ease trouser compression down to a single turning point.
    # Keep the nearly collinear tessellation row around 390 mm in a uniform weight field.
    drive=smooth((Y-248)/118)*(1-smooth((Y-404)/142))
    front=smooth((Z-14)/64)
    side=smooth((-X[:,0]-231)/86.)*smooth((Z+98)/80.)
    coat=alpha*drive*front
    stream=lat*np.exp(-((Y-center)/width)**2)*side*(1-front)*smooth((639-Y)/120.)*smooth((Y-182)/92.)
    cloth_shift=ankle*(1-smooth((Y-250)/120))+coat+stream
    # Avoid medial knee folds in deep hip rotation. Ease the posterior hinge independently.
    lateral=smooth((-X[:,0]-cut)/ramp)
    ankle_mask=(1-smooth((Y-275.)/75.))*(1.-lateral)
    shift=np.minimum(.68*shin,a*cloth_shift*(lateral+ankle_mask)+b*ankle)
    j=J.copy();w=W.copy()
    active=shift>1e-7
    w[active]-=(J[active]==42)*shift[active,None]
    already=(j==43).any(1)
    fix=np.where(active&~already)[0]
    assert not np.any(w[fix].min(1)>1e-7)
    j[fix,np.argmin(w[fix],1)]=43
    w[active]+=(j[active]==43)*shift[active,None]
    assert np.max(abs(w.sum(1)-1))<.00001 and w.min()>-1e-8
    if rear:
        d=a*rear*smooth((83-Z)/112.)*smooth((X[:,0]+zone-slope*(Y-325))/(zone-zone_end))
        shift=d*(np.exp(-((Y-lo)/band)**2)-pull*np.exp(-((Y-hi)/span)**2))
        shift*=smooth((Y-272.)/55.)*smooth((776.-Y)/72.)
        shift=np.clip(shift,-(w*(j==41)).sum(1)*.6,(w*(j==42)).sum(1)*.6)
        sel=abs(shift)>1e-6
        for bone in (41,42):
            fill=np.flatnonzero(sel&~(j==bone).any(1))
            assert not np.any(w[fill].min(1)>1e-7)
            j[fill,np.argmin(w[fill],1)]=bone
        w[sel]+=((j[sel]==41).astype(float)-(j[sel]==42))*shift[sel,None]
    return j,w
