"""Local, CPU only. Topology, orientation and triangle intersections of the entire underlying hand."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import numpy as np
from pathlib import Path
from collections import Counter,defaultdict
import json,sys
sys.path.insert(0,'inputs')
import fighter_rig as rig
from mitt_form import sculpt,unit,thumb_constraint
P=rig.anchors('oath')
B=rig.bones('oath')
W=np.array(P['wrist.R'])
Z=unit(P['palm.R']-W)
X=unit(np.array([0,0,1])-Z*Z[2])
M=np.array([X,np.cross(Z,X),Z]).T
def rot(i,t):
    m=np.eye(3);j,k=(i+1)%3,(i+2)%3
    m[j,j]=m[k,k]=np.cos(t)
    m[k,j]=np.sin(t);m[j,k]=-np.sin(t)
    return m
def pose(p,w,curl):
    result=p.copy()
    if curl is None:return result
    if w.ndim==2:
        influence=w[:,1];w=-w[:,2];follower=np.zeros_like(w)
    else:
        follower=np.array([thumb_constraint(u) for u in w])
        influence=np.maximum(w,0)+follower
    for key,index,ww,local in [('thumb.R',w<0,-w-follower,rot(1,-.05)@rot(0,.08*curl)@rot(2,-.19*curl)),('fingers.R',influence>0,influence,rot(0,.13*curl))]:
        a,b,_=B[key]
        pivot=M.T@(np.array(a)-W)*1000
        A=M.T@np.array(rig.axes(a,b)).T
        full=A@local@A.T
        result[index]+=ww[index,None]*((p[index]-pivot)@(full.T-np.eye(3)))
    return result
def triangles(faces,zones):
    t=[];g=[]
    for i,face in enumerate(faces):
        for k in range(1,len(face)-1):
            t.append([face[0],face[k],face[k+1]])
            g.append(zones[i])
    return np.array(t),np.array(g)
def dot(a,b):return np.einsum('ij,ij->i',a,b)
def test(A,B):
    v=B[:,1]-B[:,0];u=B[:,2]-B[:,0]
    found=np.zeros(len(A),bool)
    for i in range(3):
        origin=A[:,i]
        direction=A[:,i-1]-origin
        h=np.cross(direction,u)
        det=dot(v,h)
        ok=abs(det)>1e-10
        det[~ok]=1
        d=origin-B[:,0]
        q=np.cross(d,v)
        a=dot(d,h)/det;b=dot(direction,q)/det;t=dot(u,q)/det
        found|=ok&(np.minimum.reduce([a,b,1-a-b,t,1-t])>1e-7)
    return found
def cross(p,t,group):
    tri=p[t]
    lo=tri.min(1);hi=tri.max(1)
    idx=lo[:,0].argsort()
    active=[];pairs=[]
    for i in idx:
        active=[j for j in active if hi[j,0]>=lo[i,0]]
        if active:
            q=np.asarray(active)
            q=q[(lo[q,1]<=hi[i,1])&(hi[q,1]>=lo[i,1])&(lo[q,2]<=hi[i,2])&(hi[q,2]>=lo[i,2])]
            if len(q):
                pairs.extend((j,i) for j in q)
        active.append(i)
    a,b=np.array(pairs).T
    ok=(t[a,:,None]==t[b,None,:]).sum((1,2))<2
    a=a[ok];b=b[ok]
    valid=test(tri[a],tri[b])|test(tri[b],tri[a])
    return [(int(i),int(j))for i,j in zip(a[valid],b[valid])]
def topology(p,t):
    E=defaultdict(list)
    for i,f in enumerate(t):
        for a,b in zip(f,[f[1],f[2],f[0]]):
            E[min(a,b),max(a,b)].append((i,int(b>a)))
    edges=Counter(len(v) for v in E.values())
    opposite=sum(1 for v in E.values() if len(v)==2 and v[0][1]==v[1][1])
    return dict(unreferenced=len(p)-len(set(t.flatten())),edges=edges,orientation=opposite,euler=len(set(t.flatten()))-len(E)+len(t))
def report(p,t,grp,verbose=False):
    contacts=cross(p,t,grp)
    info=defaultdict(list)
    for i,j in contacts:
        a,b=sorted((i,j))
        A,B=grp[a],grp[b]
        info[A+'-'+B].append((a,b))
    if verbose:
        for name,events in info.items():
            a,b=zip(*events)
            print(name,len(a),min(a),max(a),min(b),max(b),[(t[i].tolist(),t[j].tolist())for i,j in events[:2]])
    return {k:len(v) for k,v in info.items()}
if __name__=='__main__':
    p,f,_,w,zones,_,_=sculpt()
    t,g=triangles(f,zones)
    print(len(t),topology(p,t))
    for curl in [None,0.,1.]:
        q=pose(p,w,curl)
        print(curl,report(q,t,g,curl is None or curl==1.))

