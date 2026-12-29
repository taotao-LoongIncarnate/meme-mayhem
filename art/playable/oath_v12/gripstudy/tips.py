from source import *
from form import revise
def inspect(Q):
    for v in [None,1.]:
        q=pose(Q,weights,v)
        idx=np.array(cross(q,T,group),int)
        if len(idx):
            for pair in np.unique(np.sort(group[idx],1),axis=0):
                s=idx[(np.sort(group[idx],1)==pair).all(1)]
                for tt in pair:
                    pts=np.unique(T[s[group[s]==tt]])
                    print(v,pair,tt,len(pts),'id',pts.min(),pts.max(),'center',q[pts].mean(0).round(2))
        face=q[T]
        normal=screen.geom(q,T)[0]
        sn=normals(apply(Q-X))[J]
        ns=pose(Q+sn,weights,v)-q
        metric=dot(normal,screen.unit(ns[T].mean(1)))
        print('dot min',metric.min(),len(metric[metric<.2]),T[metric.argmin()])
if __name__=='__main__':inspect(revise(X))
