"""Euclidean minimum over disjoint triangular patches. For surfaces with
a strict crossing the separate crossing test takes precedence. Millimetres."""
from check_mitt import *
def nearest(q,a,b,c):
    # closest point on triangle plane or any of the three segments
    e1=b-a;e2=c-a
    n=np.cross(e1,e2)
    t=dot(n,q-a)/dot(n,n)
    x=q-t[:,None]*n
    inside=(dot(np.cross(e1,x-a),n)>=0)&(dot(np.cross(e2,x-a),n)<=0)&(dot(np.cross(c-b,x-b),n)>=0)
    out=x
    d=np.where(inside,t*t*dot(n,n),1e10)
    for i,j in [(a,b),(b,c),(c,a)]:
        e=j-i
        h=i+np.clip(dot(q-i,e)/dot(e,e),0,1)[:,None]*e
        d2=dot(h-q,h-q)
        out[d2<d]=h[d2<d];d=np.minimum(d,d2)
    return out
def minimum(x,y):
    # Upper bound from one sample point per triangle.
    limit=1e9
    for k in range(0,len(x),32):
        delta=x[k:k+32,None,0]-y[None,:,0]
        limit=min(limit,np.min(np.sum(delta**2,axis=2)))
    a0=x.min(1);a1=x.max(1);b0=y.min(1);b1=y.max(1)
    best=(1e10,None,None)
    for k in range(0,len(x),64):
        diff=np.maximum(0,np.maximum(a0[k:k+64,None]-b1[None],b0[None]-a1[k:k+64,None]))
        a,b=np.where(np.sum(diff**2,axis=2)<=limit+1e-6)
        if not len(a):continue
        l,h=x[k+a],y[b]
        def attempt(u,v,valid=True):
            nonlocal best
            d=np.where(valid,dot(u-v,u-v),1e10)
            i=d.argmin()
            if d[i]<best[0]:best=(d[i],u[i],v[i])
        for i in range(3):
            attempt(l[:,i],nearest(l[:,i],*h.transpose(1,0,2)))
            attempt(nearest(h[:,i],*l.transpose(1,0,2)),h[:,i])
            for j in range(3):
                A=l[:,i];B=h[:,j]
                u=l[:,i-1]-A;v=h[:,j-1]-B
                n=np.cross(u,v);det=dot(n,n)
                safe=np.maximum(det,1e-14)
                s=dot(np.cross(B-A,v),n)/safe
                t=dot(np.cross(B-A,u),n)/safe
                attempt(A+s[:,None]*u,B+t[:,None]*v,(det>1e-12)&(s>=0)&(s<=1)&(t>=0)&(t<=1))
        limit=min(limit,best[0])
    return np.sqrt(best[0]),best[1],best[2]
def gaps(pts,tri,labels,zone):
    fingers=['index','middle','ring','little','thumb']
    lookup={d:pts[tri[(labels==d)&zone]] for d in fingers}
    result={}
    for i,j in [(4,0),(4,1),(0,1),(1,2),(2,3)]:
        name=fingers[i]+'-'+fingers[j]
        gap,p,q=minimum(lookup[fingers[i]],lookup[fingers[j]])
        result[name]=[round(float(gap),4),p.round(3).tolist(),q.round(3).tolist()]
    return result
if __name__=='__main__':
    p,f,inks,w,tag,skin,names=sculpt()
    t,g=triangles(f,tag)
    zone=triangles(f,skin)[1].astype(bool)
    for u in [None,0.,.5,1.]:
        q=pose(p,w,u)
        data=gaps(q,t,g,zone)
        print(u,' '.join(k+' '+str(z[0])for k,z in data.items()))
        print(data['thumb-index'],data['thumb-middle'])
