"""Pressure relief in rest space, and pose-specific target shapes for research ONLY."""
from drape import *
def pressure(load=1.,release=1.,shape=.7,fold=1.,rear=1.,upright=.0):
    ref,j,w=drape(.123*load,shape,.61,upright)
    x,y,z=X.T
    if load:
        _,k,g=drape(0.,shape,.61,upright)
        diff=(w*(j==41)).sum(1)-(g*(k==41)).sum(1)
        # Concentrate release of the hamstring from 575 mm. Preserve the material at the medial edge.
        medial=smooth((x+108.)/48.)*smooth((z+102)/56.)*smooth((y-536.)/111.)
        factor=1.-release*medial
        delta=diff*(factor-1.)
        w+=((j==41).astype(float)-(j==42))*delta[:,None]
        assert w.min()>-1e-6 and abs(w.sum(1)-1).max()<1e-5
    mask=np.zeros(len(X));mask[vert(cloth)]=1.
    G=lambda a:np.exp(-a*a)
    crest=mask*smooth((-x-220)/65.)*smooth((y-285)/70.)*smooth((654-y)/58.)*smooth((83-z)/38.)
    t=y-446.-.40*z+.056*(x+280)
    upper=y-515.+.37*z-.07*(x+274)
    # Directional fold fans into a short overlapping shoulder on the lateral knee.
    bulge=G((t+21.)/20.)-1.14*G((t-9)/15.)+.64*G((t-34)/17.)
    back=.9*G(upper/22.)-.38*G((upper+29)/17.)-.42*G((upper-39)/16.)
    d=(11.5*bulge+10.*back)*crest*fold
    ref[:,0]-=d
    ref[:,2]+=d*np.clip((z-4)/102.,-1.,.7)
    ref[:,1]+=d*.10
    # Carry the fabric into the lateral mouth, leaving the inner contact untouched.
    tummy=mask*smooth((-x-222.)/53.)*smooth((-z-31.)/64.)*G((y-411-.24*(x+278))/56)*smooth((y-296.)/38.)*smooth((500-y)/53.)*rear
    ref[:,2]-=tummy*13.5
    ref[:,1]+=tummy*6.
    return ref,j,w
def stack(s,entries):
    for name,args in entries:
        if args is None:x,n=deform(s.m)
        else:
            ref,j,w=pressure(*args);x,n=deform(s.m,ref,j,w,shading(ref))
        yield name,x,n,None
def render(tag,entries,k,size=240,mode='clay',report=True):
    s=get(k);deck=list(stack(s,entries))
    if report:
        for name,x,n,mask in deck:
            print(k,name,form_check(x,n),'area %',(sections(x)/sections(X)*100).round().astype(int),'gap',gaps(s,x,'side',[140,175,210]),flush=True)
    compare(tag+'-'+str(k),s,deck,vs=('game','side','rear'),size=size,mode=mode)
if __name__=='__main__':
    for k in (894,591):
        render('press1',[('D',None),('FIX',(1.,1.)),('RIDGE',(1.,1.,.58,1.59,.95)),('POSE',(.14 if k==894 else 1.,.2,.75,1.18,.63))],k,273,'color')

