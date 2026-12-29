"""Measure triangle sections and orthographic posterior aperture. All lengths in mm."""
from fold import *
levels=[340,380,410,445,480,525,570,615]
def section(field,level,x,faces=trouser):
    t=T[faces]
    d=field[t]-level
    sel=(d.min(1)<=0)&(d.max(1)>0)
    t=t[sel];d=d[sel];r=d>0
    a=np.argmax(r&~np.roll(r,1,1),1)
    b=np.argmax(~r&np.roll(r,1,1),1)
    row=np.arange(len(t))
    def at(k):
        q=d[row,k]/(d[row,k]-d[row,k-1])
        start=x[t[row,k]]
        return start+(x[t[row,k-1]]-start)*q[:,None]
    return at(a),at(b)
def area(x,level):
    a,b=section(X[:,1],level,x)
    center=(a+b).mean(0)/2.
    assert abs((a-b).sum(0)).max()<.003
    return length(np.cross(a-center,b-center).sum(0))*.5
def sections(x):return np.array([area(x,h) for h in levels])
def poseframe(s,x):
    A,K,H,F,up,f,out,ke=axes(s)
    xx=unit(unit(H-K)+unit(A-K));yy=unit(unit(H-K)-unit(A-K))
    return (x-K)@np.array([xx,yy,ke]).T
def gaps(s,x,view='knee',planes=np.arange(40,301,10)):
    # Side view posterior silhouette gap at fixed depth behind knee. Clip to central +/-130.
    if view=='side':
        A,K,H,F,up,f,out,ke=axes(s)
        pos=(x-K)@np.array([-f,up,out]).T
    else:pos=poseframe(s,x)
    result=[]
    for level in planes:
        a,b=section(pos[:,0],level,pos)
        y0=np.minimum(a[:,1],b[:,1]);y1=np.maximum(a[:,1],b[:,1])
        order=np.argsort(y0)
        y0=y0[order];y1=y1[order]
        hi=np.maximum.accumulate(y1)
        gap=np.minimum(y0[1:],130)-np.maximum(hi[:-1],-130)
        result.append(round(float(gap.max(initial=0)),1))
    return np.array(result)
if __name__=='__main__':
    print('rest',sections(X).round(0),flush=True)
    for k in (894,591):
        s=get(k)
        for key,args in [('D',None),('C1',(.8,.9,.123,0.,.97)),('C2',(.8,.9,.027,0.,.97))]:
            x,n=deform(s.m,*(shape(*args) if args else []))
            print(k,key,(sections(x)/sections(X)*100).round().astype(int),flush=True)
            for v in ('knee','side'):
                print(v,gaps(s,x,v).round().astype(int),flush=True)

