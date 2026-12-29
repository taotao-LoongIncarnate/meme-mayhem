from trial import *
def support(alpha=.142,gamma=.18,lat=.18,back=.09,stop=519):
    j,w=trial(alpha,gamma,lat,stop)
    a=np.zeros(len(X));a[vert(cloth)]=1.
    Y=X[:,1];Z=X[:,2]
    shift=a*back*smooth((40-Z)/145)*(np.exp(-((Y-407)/65.)**2)-.87*np.exp(-((Y-597)/69.)**2))
    shift*=smooth((Y-289)/72.)*smooth((722-Y)/64.)
    shift=np.minimum(shift,(w*(j==42)).sum(1)*.6)
    shift=np.maximum(shift,-(w*(j==41)).sum(1)*.6)
    active=abs(shift)>1e-6
    for id in (41,42):
        fix=np.where(active&~(j==id).any(1))[0]
        assert not np.any(w[fix].min(1)>1e-7)
        j[fix,np.argmin(w[fix],1)]=id
    w[active]+=((j[active]==41).astype(float)-(j[active]==42))*shift[active,None]
    assert np.max(abs(w.sum(1)-1))<.00001 and w.min()>-1e-8
    return j,w
if __name__=='__main__':
    s=get(894)
    deck=[]
    for tag,pr in [('D',(0,0,0,0)),('C',(.14,.17,.15,.10)),('E',(.14,.17,.15,.16))]:
        j,w=support(*pr)
        x,n=deform(s.m,j=j,w=w)
        print(tag,brief(s,x,n),flush=True)
        deck.append((tag,x,n,None))
    compare('weight03',s,deck,vs=('game','side','rear'),size=257)

