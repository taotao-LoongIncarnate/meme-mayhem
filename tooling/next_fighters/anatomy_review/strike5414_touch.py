"""Selected vertex-to-surface checks on the closed glove body; no mesh edits."""
from strike5414_cross import *

def inside(pts,tri):
    # For the closed glove body, agree on two opposing rays for each axis independently.
    votes=[]
    for order in ((0,1,2),(1,2,0),(2,0,1)):
        a=tri[:,:,order]
        lo=a.min(1);hi=a.max(1)
        x,y,z=pts[:,order].T
        left=np.zeros(len(pts),int);right=left.copy()
        for b in range(0,len(x),48):
            u=x[b:b+48,None];v=y[b:b+48,None]
            i,j=np.where((u>lo[:,0])&(u<hi[:,0])&(v>lo[:,1])&(v<hi[:,1]))
            if not len(i):continue
            i+=b
            # Barycentric linear point-depth intersection along each world axis.
            s,t,r=a[j].transpose(1,2,0)
            sx,sy,sz=s;tx,ty,tz=t;rx,ry,rz=r
            det=(tx-sx)*(ry-sy)-(ty-sy)*(rx-sx)
            with np.errstate(invalid="ignore",divide="ignore"):
                m=((x[i]-sx)*(ry-sy)-(y[i]-sy)*(rx-sx))/det
                n=((y[i]-sy)*(tx-sx)-(x[i]-sx)*(ty-sy))/det
                use=(m>=0)&(n>=0)&(m+n<=1)
                depth=sz+(tz-sz)*m+(rz-sz)*n
            np.add.at(left,i[use&(depth<z[i])],1)
            np.add.at(right,i[use&(depth>z[i])],1)
        votes.extend([left%2,right%2])
    return np.array(votes).sum(0)

def nearest(pts,tri):
    # Exact unsigned distance of each sampled vertex to closest triangle in the given group.
    dist2=[]
    normals0=normals(tri)
    for k in range(0,len(pts),14):
        pp=pts[k:k+14]
        d=pp[:,None,:]-tri[None,:,0,:]
        height=np.einsum("bji,ji->bj",d,normals0)
        within=np.ones(height.shape,bool)
        best=np.full(len(pp),np.inf)
        for u,v in ((0,1),(1,2),(2,0)):
            edge=tri[:,v]-tri[:,u]
            off=pp[:,None,:]-tri[None,:,u,:]
            basis=np.cross(normals0,edge)
            within&=np.einsum("bji,ji->bj",off,basis)>=-1e-9
            t=np.einsum("bji,ji->bj",off,edge)/np.maximum(1e-20,(edge*edge).sum(1))
            dif=off-np.clip(t,0,1)[:,:,None]*edge
            best=np.minimum(best,np.einsum("bji,bji->bj",dif,dif).min(1))
        best=np.minimum(best,np.where(within,height*height,np.inf).min(1))
        dist2.extend(best)
    return np.sqrt(dist2)

def selected(src,samples=None,save_as="strike5414_touch.json",provenance=None):
    p,v,f,w,j=src.parts["oath",6]
    f=f[(f.min(1)>=7378)&(f.max(1)<9841)]
    u,ii=np.unique(v,axis=0,return_inverse=True)
    g=ii.reshape(-1)[f]
    edges=np.sort(np.concatenate([g[:,:2],g[:,1:],g[:,[2,0]]]),axis=1)
    counts=np.unique(edges,axis=0,return_counts=True)[1]
    assert (counts==2).all()and len(f)==4140
    b,v,_,w,j=src.parts["echo",0]
    bones=np.array(b.model.joints)[j[np.arange(len(j)),w.argmax(axis=1)]][8680:11023]
    report={"source":manifest if provenance is None else provenance,"glove":"p6 [7378,9840], closed main shell after position indexing only",
        "faces":len(f),"undirected_edges_multiplicity_two":len(counts),"points":"Echo p0 [8680,11022], split by dominant bone",
        "steps":{}}
    if samples is None:samples=((n,read("wall_0_0",n))for n in (30,31,32))
    for n,q in samples:
        proj,_=projector(q)
        vr=src.pose(q);t=vr["oath",6][f];a=vr["echo",0][8680:11023]
        guesses=inside(a,t)
        ix=np.where(guesses==6)[0]
        deep=nearest(a[ix],t)
        stats=report["steps"][n]={"ray_disagreements":int(((guesses>0)&(guesses<6)).sum()),"count":len(ix),"bones":{},
             "step":q["step"],"oath":[q["oath"]["state"],q["oath"]["frame"]],"echo":[q["echo"]["state"],q["echo"]["frame"]]}
        for name in sorted(set(bones.tolist())):
            mask=bones[ix]==name
            group=stats["bones"][name]={"inside":int(mask.sum()),"total":int((bones==name).sum())}
            if not mask.any():continue
            peak=np.argmax(np.where(mask,deep,-1))
            group["mm_median_p95_max"]=np.percentile(deep[mask],[50,95,100]).tolist()
            group["vertex"]=int(ix[peak]+8680)
            group["position"]=a[ix[peak]].tolist()
            group["screen"]=proj(a[ix[peak:peak+1]])[0].tolist()
        print(n,stats["ray_disagreements"],{k:[v["inside"],v["total"],round(v.get("mm_median_p95_max",[0])[-1],2)]for k,v in stats["bones"].items()})
    if save_as is not None:out(save_as,report)
    return report

if __name__=="__main__":selected(Source())
