from base import *
def angle(a,b):return float(np.degrees(np.arccos(np.clip(unit(a)@unit(b),-1.,1.))))
length=np.linalg.norm
trouser=part==0
piping=np.isin(part,[5,10])
cuff=part==7
boot=part==1
lace=(part>=65)
eyelet=(region==5)&(X[T,1].max(1)<300)
shoe=(X[T,1].max(1)<300)&(~(trouser|piping))
cloth=trouser|piping
def vert(mask):return np.unique(T[mask])
def stat(s):
    nl=['thigh.R','shin.R','foot.R','toe.R']
    i=[names.index(a)for a in nl]
    U=bind[i,:3,3]*1000
    p=np.array([s.j[k]for k in nl])
    pr=screenpos(p,s)[:,:2]
    delta=pr*[1,-1]+[640,360]-np.array([s.actor['j'][n][3:]for n in nl])
    assert abs(delta).max()<.002
    d=np.diff(p,axis=0);b=np.diff(U,axis=0)
    ankle=-d[1];front=d[2]*[1,0,1]
    z=front/length(front)
    sx=np.cross([0,1,0],z)
    a=s.m[i,:3,:3]
    return dict(step=s.step,xyz=p.tolist(),projected_px=[s.actor['j'][n][3:]for n in nl],max_error_px=float(abs(delta).max()),rest_length=length(b,axis=1).tolist(),length=length(d,axis=1).tolist(),singular_values=np.linalg.svd(a,compute_uv=False).tolist(),projected_length_px=length(np.diff(pr,axis=0),axis=1).tolist(),ankle_knee_to_toe=angle(ankle,z),forward_lean=float(np.degrees(np.arctan2(ankle@z,ankle[1]))),side_lean=float(np.degrees(np.arctan2(ankle@sx,ankle[1]))),bend=angle(d[0],d[1]),relative_rot=[float(np.degrees(np.arccos(np.clip((np.trace(q.T@r)-1)/2,-1,1))))for q,r in zip(a,a[1:])],shin_ref_px=float(s.f*length(d[1])/(-((p[1]+p[2])*.5@s.cam[2,:3]+s.cam[2,3]*1000))))
def dot(a,b):return np.einsum('ij,ij->i',a,b)
def test(A,B):
    v=B[:,1]-B[:,0];u=B[:,2]-B[:,0]
    found=np.zeros(len(A),bool);pts=np.zeros_like(v)
    for i in range(3):
        origin=A[:,i]
        direction=A[:,i-1]-origin
        h=np.cross(direction,u)
        det=dot(v,h)
        ok=abs(det)>1e-9
        det[~ok]=1
        d=origin-B[:,0]
        q=np.cross(d,v)
        a=dot(d,h)/det;b=dot(direction,q)/det;t=dot(u,q)/det
        hit=ok&(np.minimum.reduce([a,b,1-a-b,t,1-t])>1e-6)
        found|=hit
        pts[hit]=origin[hit]+direction[hit]*t[hit,None]
    return found,pts
def intersect(x,mask,mask2=None):
    ia=np.flatnonzero(mask)
    ib=ia if mask2 is None else np.flatnonzero(mask2)
    ta=x[T];lo=ta.min(1);hi=ta.max(1)
    mids=(lo[ia].max(0)>hi[ib].min(0))
    # sort along primary longitudinal dimension and vectorise 48-triangle groups
    ia=ia[np.argsort(lo[ia,1])]
    aa=[];bb=[]
    for l in range(0,len(ia),48):
        sub=ia[l:l+48]
        other=ib[(hi[ib,1]>=lo[sub,1].min())&(lo[ib,1]<=hi[sub,1].max())]
        if not len(other):continue
        p,q=np.where((lo[sub,None,:]<=hi[other]).all(2)&(hi[sub,None,:]>=lo[other]).all(2))
        aa.append(sub[p]);bb.append(other[q])
    if not aa:return np.empty((0,2),int),np.empty((0,3))
    a,b=np.concatenate(aa),np.concatenate(bb)
    if mask2 is None:
        keep=(a<b)&~(welded[T[a]][:,:,None]==welded[T[b]][:,None,:]).any((1,2))
        a=a[keep];b=b[keep]
    f,p=test(ta[a],ta[b]);g,q=test(ta[b],ta[a])
    ok=f|g
    p[~f]=q[~f]
    return np.stack([a,b],axis=1)[ok],p[ok]
def normals(x,n,mask):
    t=T[mask]
    eg=x[t[:,1:]]-x[t[:,0],None];gg=np.cross(eg[:,0],eg[:,1]);area=length(gg,axis=1)
    gn=unit(gg)
    norm=unit(n[t].mean(1))
    return dot(gn,norm),area
def metrics(x,n,verbose=False):
    a,b=intersect(x,trouser,shoe)
    d,e=intersect(x,trouser)
    l,f=intersect(x,boot)
    cu,_=intersect(x,cuff)
    po,_=intersect(x,piping,shoe)
    angles,z=normals(x,n,trouser);ang0,z0=normals(X,N,trouser)
    bend=(angles<0)
    if verbose:
        for desc,t in [('pants vs shoe',a[:,0]),('self',d.ravel()),('opposed',np.where(trouser)[0][bend])]:
            if len(t):print(desc,len(t),np.unique(part[t],return_counts=True),'rest XYZ min/max',X[T[t]].min((0,1)).round(2),X[T[t]].max((0,1)).round(2))
    return dict(pants_boot=len(a),pants_shell=int(boot[a[:,1]].sum()),pants_cuff=int(cuff[a[:,1]].sum()),pants_laces=int(lace[a[:,1]].sum()),pants_eyes=int(eyelet[a[:,1]].sum()),seam_boot=len(po),pants_self=len(d),main_shell_self=len(l),cuff_self=len(cu),pants_opposed=int(bend.sum()),area_quantiles=np.quantile(z/z0,[0,.05,.5,.95,1.]).round(3).tolist())
def cuff_angle(x):
    idx=vert(cuff);idx=idx[X[idx,1]>293.5]
    v=x[idx];center=v.mean(0)
    _,_,basis=np.linalg.svd(v-center,full_matrices=False)
    n=basis[-1]*np.sign(basis[-1,1])
    return dict(deg=angle(n,np.array([0,1,0])),minmax=[float(v[:,1].min()),float(v[:,1].max())],center=center.tolist())
if __name__=='__main__':
    print('rest',metrics(X,N,True))
    for step in (894,282,594,1099):
        s=get(step)
        x,n=deform(s.m)
        print(step,stat(s)if step==894 else round(stat(s)['bend'],2))
        print(metrics(x,n,True),cuff_angle(x))
