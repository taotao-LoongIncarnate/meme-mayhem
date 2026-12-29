"""Interpolate only the two training poses using rigid matrices and rest link offsets.
This creates an independent transition diagnostic, not new gameplay records."""
from masking import *
def ortho(m):
    u,s,v=np.linalg.svd(m)
    r=u@v
    assert np.linalg.det(r)>0.999
    return r
def virtual(t):
    a,b=get(894),get(591)
    m=a.m.copy()
    positions={}
    for i in (1,41,42,43,44):
        r=ortho((1.-t)*a.m[i,:3,:3]+t*b.m[i,:3,:3])
        coord=bind[i,:3,3]
        if i==41:h=a.j['thigh.R']*.001
        elif i==1:h=a.j['thigh.R']*.001+r@(coord-bind[41,:3,3])
        else:h=m[i-1,:3,:3]@coord+m[i-1,:3,3]
        positions[names[i]]=h*1000.
        m[i,:3,:3]=r;m[i,:3,3]=h-r@coord
    return SimpleNamespace(m=m,j=positions,step=a.step,actor=a.actor,cam=a.cam,f=a.f)
def sweep(d,count,offset=0):
    a=[]
    for i in range(offset,count+1):
        s=virtual(i/count)
        theta=flex(s);co=factors(theta)
        x,n=posed(s,d)
        h=checks(s,x,n)
        print(i,round(theta,2),co.round(3),h[:2],gaps(s,x,'knee',[175.]),flush=True)
        a.append(dict(i=i,t=i/count,bend=theta,weights=co.tolist(),intersections=h[0],opposed=h[1]))
    return a
if __name__=='__main__':
    sweep(adjusted('wide'),10)

