"""Local contours and ankle/knee weighting study on 1.2D only. No export or runtime."""
from slices import *
from evidence import *
def drape(rear=.123,flare=1.,ridge=1.,heel=.45):
    j,w=local(.041*heel,.09*heel,.018*heel,zone=230.,zone_end=167.,slope=.05,rear=rear)
    x,y,z=X.T
    d=np.zeros_like(X)
    band=np.zeros(len(X));band[vert(cloth)]=1.
    bell=lambda a:np.exp(-a*a)
    lateral=smooth((-x-224)/83.)
    outer=smooth((-x-178)/71.)
    # Spread lateral high point away from the bending crease.
    plane=bell((y-413-.27*z+.13*(x+276))/50.)
    fold=bell((y-529+.36*z+.20*(x+310))/35.)
    dip=bell((y-476+.15*z+.02*(x+315))/21.)
    lower=bell((y-329-.22*z)/22.)
    crossing=smooth((83-z)/57.)
    ang=(14*plane+10*fold-5*dip+6*lower)*ridge
    d[:,0]-=lateral*crossing*(ang+flare*(8*bell((y-471)/116.)))
    d[:,2]-=smooth((-x-221)/53.)*smooth((-z-2)/68.)*bell((y-393-.16*(x+261))/55.)*18*flare
    d[:,1]+=lateral*crossing*(plane*6-fold*5)*ridge
    # Remaining inflation into the kneecap and anterior shin, uniform across slender diagonal cuts.
    dip2=smooth((y-290)/96.)*smooth((644-y)/80.)
    face=smooth((z-5.)/78.)
    d[:,2]+=face*flare*dip2*(16+6*smooth((y-414)/55.))
    d[:,0]-=smooth((y-398)/50.)*face*lateral*dip2*9*flare
    d*=band[:,None]*smooth((y[:,None]-270)/65)*smooth((675-y[:,None])/66)
    return X+d,j,w
def trial(s,v):
    if v is None:return deform(s.m)
    x,j,w=drape(*v)
    return deform(s.m,x,j,w,shading(x))
def screen_test(rows,tag,steps=(894,591),size=244):
    for k in steps:
        s=get(k);deck=[]
        for name,v in rows:
            x,n=trial(s,v)
            deck.append((name,x,n,None))
            print(k,name,form_check(x,n),'area %',(sections(x)/sections(X)*100).round().astype(int),'gap',gaps(s,x,'side',[140,175,210]),flush=True)
        compare(tag+'-'+str(k),s,deck,vs=('game','side','rear'),size=size,mode='clay')
if __name__=='__main__':
    screen_test([('D',None),('FIX',(.123,1.,1.)),('M',(.084,.85,.95)),('S',(.03,.87,.86))],'s1')

