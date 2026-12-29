from fit import *
def trial(alpha=.16,gamma=.16,lat=.18,stop=526):
    Y=X[:,1];Z=X[:,2]
    a=np.zeros(len(X));b=np.zeros(len(X))
    a[vert(cloth)]=1.;b[vert(shoe)]=1.
    assert not (a*b).any()
    # Let the entire shaft remain more upright on the ankle. No influence below boot flex line.
    shin=(W*(J==42)).sum(1)
    ankle=gamma*smooth((Y-133)/110)*shin
    # At the anterior ankle, ease trouser compression down to a single turning point.
    # Keep the nearly collinear tessellation row around 390 mm in a uniform weight field.
    drive=smooth((Y-256)/120)*(1-smooth((Y-404)/(stop-404)))
    front=smooth((Z+36)/113)
    side=smooth((-X[:,0]-291)/54)
    cloth_shift=ankle*(1-smooth((Y-262)/100))+alpha*drive*(front+lat*(1-front)*side)
    shift=np.minimum(.68*shin,a*cloth_shift+b*ankle)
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
if __name__=='__main__':
    s=get(894)
    deck=[]
    for tag,a,b,c in [('D',0,0,0),('A',.14,.18,.18),('B',.18,.23,.26)]:
        j,w=trial(a,b,c)
        x,n=deform(s.m,j=j,w=w)
        print(tag,brief(s,x,n),flush=True)
        deck.append((tag,x,n,None))
    compare('weight02',s,deck,vs=('game','side','rear'),size=250)

