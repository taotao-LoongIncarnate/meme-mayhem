"""Volume of a fixed material interval, closed by ruled fans to the centroid of each cut.
Clip in material coordinates then measure in posed space. Self-overlaps count algebraically."""
from fan import *
stations=[300.,440.,550.,680.]
def directed(x,level):
    t=T[trouser]
    d=X[t,1]-level
    nf=(d<=0).sum(1)
    inside=x[t[nf>=2]]
    a,b=section(X[:,1],level,x)
    origin=(a+b).mean(0)*.5
    def integral(tr):
        A,B,C=(tr-origin[None,None,:]).transpose(1,0,2)
        norm=np.cross(B-A,C-A)
        return np.r_[dot(norm,A).sum()/6.,norm.sum(0)*.5]
    v=integral(inside)
    for count,sign in [(1,1.),(2,-1.)]:
        u=t[nf==count];w=d[nf==count]
        i=np.argmax(w*sign<0,1)
        i=np.argmin(w*sign,1)
        rows=np.arange(len(i))
        start=x[u[rows,i]]
        def at(k):
            z=w[rows,i]/(w[rows,i]-w[rows,k])
            return start+(x[u[rows,k]]-start)*z[:,None]
        v+=sign*integral(np.stack([start,at((i+1)%3),at((i-1)%3)],axis=1))
    err=v[1:]-.5*np.cross(a-origin,b-origin).sum(0)
    assert abs(err).max()<.04,err
    return v[0]
def volumes(x):
    return abs(np.diff([directed(x,level) for level in stations]))/1000
if __name__=='__main__':
    print('rest',volumes(X))
    for k in (894,591,588,282,1085):
        s=get(k);print(k)
        for tag,args in [('D',None),('FIX',()),('SOFT',(.14,.45,.57,.7,.55,1.1,0.)),('DEEP',(1.,.67,.85,.89,.84,1.2,0.))]:
            ref,j,w=(X,J,W) if args is None else fan(*args)
            x,n=deform(s.m,ref,j,w)
            v=volumes(x)
            print(tag,v.round(),(v/volumes(ref)*100).round())

