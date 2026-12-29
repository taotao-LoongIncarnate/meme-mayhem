"""Maintain contour through lateral fullness. Transfer only a small part of the boot weight."""
from volume import *
def shape(gather=1.,inflate=1.,amount=.123,upper=1.,calf=1.,shift=0.):
    j,w=local(.041,.09,.018,zone=230.,zone_end=167.,slope=.05,rear=amount)
    x,y,z=X.T
    d=np.zeros_like(X)
    mask=np.zeros(len(X));mask[vert(cloth)]=1.
    side=smooth((-x-218)/72.)
    # Rearward bias across the gastrocnemius, fanning into a broader upper ridge.
    rear=smooth((-z-2)/68.)
    bell=lambda f:np.exp(-f*f)
    rear_calf=bell((y-395-.16*(x+261))/54.)*smooth((-x-220)/46.)*rear*calf
    upper_back=bell((y-593-.15*(x+251))/47.)*smooth((-x-189)/48.)*rear*upper
    d[:,2]-=(rear_calf*26.5+upper_back*16.)*inflate
    d[:,1]+=(rear_calf*12-upper_back*25.)*inflate
    # Two supporting cloth ridges on the outer half. The angle opens towards the side seam.
    near=side*smooth((98-z)/50.)
    p=y-410-.39*z+.10*(x+308)+shift
    r=y-514+.31*z+.08*(x+312)+shift
    q=y-339-.27*z
    fold=(10.5*bell(p/26)-6.0*bell((p-33)/17)+9.8*bell(r/27)-5.6*bell((r+32)/18)+6.1*bell(q/22)-3.2*bell((q-23)/13))
    ridge=near*(gather*fold+inflate*(7*bell((y-421)/64)+5*bell((y-532)/58)))
    d[:,0]-=ridge
    d[:,2]+=np.clip((z-13.)/127.,-1,1)*ridge*.84
    d[:,1]+=.21*near*fold*gather
    d*=mask[:,None]*smooth((y[:,None]-283)/46)*smooth((682-y[:,None])/55)
    return X+d,j,w
def check(args,steps=(588,591,894)):
    x,j,w=shape(*args)
    n=shading(x)
    return [form_check(*deform(get(k).m,x,j,w,n)) for k in steps]
def views(rows,stem,step=894,size=226,mode='clay',vs=('game','side','rear')):
    s=get(step);deck=[('D',*deform(s.m),None)]
    for key,args in rows:
        x,j,w=shape(*args)
        n=shading(x)
        deck.append((key,*deform(s.m,x,j,w,n),None))
    compare(stem,s,deck,vs=vs,size=size,mode=mode)
if __name__=='__main__':
    rows=[('F',(.84,1.)),('G',(1.28,1.4)),('H',(1.3,1.7,.098,1.,1.))]
    for k,args in rows:print(k,check(args),flush=True)
    views(rows,'fold1')

