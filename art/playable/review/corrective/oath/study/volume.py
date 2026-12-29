"""A pose-independent experiment on existing trouser rings. No runtime driver."""
from local import *
def art(ridge=16.,rise=10.,bridge=0.,lean=0.,proto=(.062,.098,.036)):
    j,w=local(*proto,zone=230.,zone_end=167.,slope=.05)
    x,y,z=X.T
    band=np.zeros(len(X));band[vert(cloth)]=1.
    bell=lambda u:np.exp(-(u*u))
    # Shape the lateral, uncompressed half of the folds. Leave the deep medial contact alone.
    crest=smooth((-x-172)/55.)*smooth((-z-18)/72.)
    q=y-396-0.32*(x+220)
    pad=bell(q/47)*bell((x+225)/72)
    back=bell((y-576-.13*(x+234))/49.)*bell((x+238)/64)
    mid=bell((y-494+.24*(x+235))/56.)*bell((x+221)/91.)
    yy=band*smooth((y-279)/66)*smooth((704-y)/67)
    D=np.zeros_like(X)
    D[:,2]-=yy*crest*(pad*ridge+rise*back+bridge*mid)
    D[:,1]+=yy*crest*(.24*ridge*pad-.69*rise*back)
    D[:,0]-=lean*yy*smooth((-x-255)/73)*bell((y-430+.32*z)/72)
    return X+D,j,w
def normals_for(x):
    a,b,c=x[T].transpose(1,0,2)
    normal=np.cross(b-a,c-a)
    g=np.zeros_like(X)
    for i in range(3):np.add.at(g,welded[T[:,i]],normal)
    return unit(g[welded])
def shading(x):
    # Rotate existing vertex normals by the local change in area-weighted surface normals.
    u=normals_for(X);v=normals_for(x)
    k=np.cross(u,v);h=np.cross(k,N)
    return unit(N+h+np.cross(k,h)/np.maximum(.01,1+dot(u,v))[:,None])
def form_check(x,n):
    lower=trouser&(X[T,1].min(1)<675)
    a,b=intersect(x,trouser)
    return [int(lower[a].any(1).sum()),int((normals(x,n,lower)[0]<0).sum())]
def appraise(args,steps=(588,591,894)):
    x,j,w=art(*args)
    n=shading(x)
    return [form_check(*deform(get(k).m,x,j,w,n)) for k in steps]
def plate(states,stem,step=894):
    s=get(step);deck=[('D',*deform(s.m),None)]
    for key,values in states:
        x,j,w=art(*values);n=shading(x)
        deck.append((key,*deform(s.m,x,j,w,n),None))
    compare(stem,s,deck,vs=('game','side','rear'),size=226,mode='clay')
if __name__=='__main__':
    rows=[('A',(14,8,4,6)),('B',(20,14,12,8)),('C',(24,17,20,10))]
    for k,args in rows:print(k,appraise(args),flush=True)
    plate(rows,'pads')
