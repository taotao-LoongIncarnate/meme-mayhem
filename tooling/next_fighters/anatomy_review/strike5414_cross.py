"""Local strict crossings and how much of their seam is visible at the sample camera."""
from strike5414_view import *

def volumes(src,vr):
    def select(k,lo=0,hi=None,heads=None):
        p,v,f,w,j=src.parts[k]
        if heads is None:mask=(f.min(1)>=lo)&(f.max(1)<(hi or len(v)))
        else:
            bones=np.array(p.model.joints)[j[np.arange(len(j)),w.argmax(axis=1)]]
            mask=np.isin(bones,heads)[f].any(1)
        return vr[k][f[mask]]
    return {"glove":select(("oath",6),7378,14550),"metal":select(("oath",5),6364,12751),
            "upper":select(("oath",0),7581,7924),"twill":select(("oath",4)),
            "head":select(("echo",0),0,8680),"hand":select(("echo",0),8680,11023),
            "glass":np.concatenate([select(("echo",pi),heads=["head"])for pi in (3,4)]),
            "hair":select(("echo",2),heads=["head","hair.L","hair.R"]),
            "coat":select(("echo",5),425,1905),"arm":select(("echo",5),8619,14207),
            "other":select(("echo",5),19312,24881)}

def pairs(a,b):
    la,ha=a.min(1),a.max(1)
    lb,hb=b.min(1),b.max(1)
    i=np.where(((la<=hb.max(0))&(ha>=lb.min(0))).all(1))[0]
    if not len(i):return
    j=np.where(((lb<=ha[i].max(0))&(hb>=la[i].min(0))).all(1))[0]
    if not len(j):return
    if len(i)>len(j):
        for y,x in pairs(b[j],a[i]):yield i[x],j[y]
        return
    left,right=la[i],ha[i]
    c,d=lb[j].T,hb[j].T
    batch=max(2,min(256,65000//len(j)))
    for start in range(0,len(i),batch):
        l=left[start:start+batch].T
        h=right[start:start+batch].T
        ok=(h[0,:,None]>=c[0])&(l[0,:,None]<=d[0])
        for k in (1,2):ok&=(h[k,:,None]>=c[k])&(l[k,:,None]<=d[k])
        x,y=np.where(ok)
        if len(x):yield i[x+start],j[y]

def normals(t):
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    return n/np.maximum(1e-12,np.linalg.norm(n,axis=1))[:,None]

def seg(t,d):
    # Opposite-sign edge endpoints on the other triangle's plane.
    i=np.arange(len(t));u=np.argmin(d,axis=1);v=np.argmax(d,axis=1);w=3-u-v
    def cut(a,b):
        f=d[i,a]/(d[i,a]-d[i,b])
        return t[i,a]+f[:,None]*(t[i,b]-t[i,a])
    return cut(u,v),cut(np.where(d[i,w]>=0,u,v),w)

def crossing(a,b):
    out=[]
    for x,y in pairs(a,b):
        p,q=a[x],b[y]
        u,v=normals(p),normals(q)
        d=np.einsum('ijk,ik->ij',p-q[:,:1,:],v)
        e=np.einsum('ijk,ik->ij',q-p[:,:1,:],u)
        ok=(d.min(1)<-1e-6)&(d.max(1)>1e-6)&(e.min(1)<-1e-6)&(e.max(1)>1e-6)
        if not ok.any():continue
        r,s=seg(p[ok],d[ok]);z,t=seg(q[ok],e[ok])
        h=s-r
        denom=(h*h).sum(1)
        zl=((z-r)*h).sum(1)/np.maximum(denom,1e-16)
        tl=((t-r)*h).sum(1)/np.maximum(denom,1e-16)
        start=np.maximum(0,np.minimum(zl,tl))
        end=np.minimum(1,np.maximum(zl,tl))
        active=(end-start)*np.sqrt(denom)>1e-6
        if not active.any():continue
        # Check against the earlier independent polygon-clipping formulation too.
        k=np.where(ok)[0][np.where(active)[0][0]]
        if not proper([tuple(v)for v in p[k]],[tuple(v)for v in q[k]]):
            if (end-start)[active][0]*np.sqrt(denom)[active][0]>.05:raise ValueError("cross-check")
        out.append(np.stack((r[active]+h[active]*start[active,None],r[active]+h[active]*end[active,None]),axis=1))
    return np.concatenate(out)if out else np.empty((0,2,3))

def outline(segments,proj):
    q=proj(segments.reshape(-1,3)).reshape(-1,2,3)
    xy=q[:,:,:2].reshape(-1,2)
    return {"pairs":len(q),"bbox_px":[*xy.min(0),*xy.max(0)],
            "span_px":np.ptp(xy,axis=0).tolist(),
            "length_mm":float(np.linalg.norm(segments[:,1]-segments[:,0],axis=1).sum())}

def visibility(sel,src,vr,proj,save=None):
    # Trace rays through segment midpoints at <=0.65 display pixels per interval.
    pts=[];ns=[];pieces=[]
    for tag,t in sel.items():
        q=proj(t.reshape(-1,3)).reshape(-1,2,3)
        count=np.maximum(1,np.ceil(np.linalg.norm(q[:,1,:2]-q[:,0,:2],axis=1)/.65).astype(int))
        idx=np.repeat(np.arange(len(t)),count)
        s=(np.arange(len(idx))-(count.cumsum()-count)[idx]+.5)/count[idx]
        p=t[idx,0]+s[:,None]*(t[idx,1]-t[idx,0])
        pts.append(proj(p))
        pieces.append(np.linalg.norm(t[idx,1]-t[idx,0],axis=1)/count[idx])
        ns.append(len(p))
    if not pts:return {}
    rays=np.concatenate(pts)
    x,y,z=rays.T
    nearest=z.copy()
    for k,(_,v,f,_,_)in src.parts.items():
        q=proj(vr[k])[f]
        lo=q[:,:,:2].min(1);hi=q[:,:,:2].max(1)
        keep=np.where((lo[:,0]<=x.max())&(hi[:,0]>=x.min())&(lo[:,1]<=y.max())&(hi[:,1]>=y.min()))[0]
        if not len(keep):continue
        tr=q[keep]
        a,b=lo[keep].T;c,d=hi[keep].T
        batch=max(4,min(96,100000//len(keep)))
        for start in range(0,len(x),batch):
            u=x[start:start+batch,None];v=y[start:start+batch,None]
            i,j=np.where((u>=a)&(u<=c)&(v>=b)&(v<=d))
            if not len(i):continue
            i+=start
            valid,depth=solve(x[i],y[i],tr[j])
            np.minimum.at(nearest,i[valid],depth[valid])
    gap=z-nearest
    ans={}
    start=0
    for tag,n,len_mm in zip(sel,ns,pieces):
        d=gap[start:start+n]
        seen=d<.10
        xy=rays[start:start+n,:2][seen]
        if save is not None: save[tag]=(rays[start:start+n,:2].copy(),seen.copy())
        stats0={"samples":n,"front_samples":int(seen.sum()),"front_mm":float(len_mm[seen].sum()),"depth_mm_percentiles":np.percentile(d,[0,5,50,95,100]).tolist(),
                "front_span_px":np.ptp(xy,axis=0).tolist()if len(xy)else[0,0]}
        ans[tag]=stats0
        start+=n
    return ans

def examine(src,q,inspect=True,extra=False):
    vr=src.pose(q)
    proj,err=projector(q)
    items=volumes(src,vr);report={"camera_residual_px":err,"counts":{},"seams":{}}
    locate={}
    for x in ("glove","metal"):
        others=["head","glass","coat","hair","arm","other","hand"]
        if x=="metal":others+=["upper","twill"]
        for y in others:
            a,b=items[x],items[y]
            t=crossing(a,b)
            tag=x+"_"+y
            report["counts"][tag]=len(t)
            if len(t):
                report["seams"][tag]=outline(t,proj)
                if inspect and (tag in ("metal_upper","metal_twill","glove_hand")or extra):locate[tag]=t
    if inspect:report["visibility"]=visibility(locate,src,vr,proj)
    return report

def scene(src,job):
    result={"source":manifest,"series":{}}
    if job=="wall":
        frames=[("wall_0_0",n,"final")for n in (9,10,11,12,29,30,31,32)]+[("wall_0_0",10,"original"),("wall_0_0",11,"original"),("throw_0_40",10,"final")]
    if job=="light":
        frames=[("light_0_"+str(m),n,"final")for m in (30,31)for n in (2,3,4,5,6)]
        frames+=[("light_0_30",5,"original"),("light_0_31",4,"original")]
    for lane,n,ver in frames:
        q=read(lane,n,ver);r=read(lane.replace("_0_","_1_"),n,ver)
        assert pair(q,r)==0
        label=f"{ver}.tsv.{lane}.{n}.json"
        info=result["series"][label]=examine(src,q,ver=="final")
        info["input"]=stamp(folder/label)
        print(label,{k:v for k,v in info["counts"].items()if v},
              {k:(v["front_samples"],round(v["front_mm"],2)) for k,v in info.get("visibility",{}).items()},flush=True)
        out("strike5414_"+job+"_geom.json",result)

if __name__=="__main__":
    src=Source()
    for job in sys.argv[1:]:scene(src,job)
