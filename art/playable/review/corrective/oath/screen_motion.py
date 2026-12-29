"""Native 1280x720-equivalent leg masks. Include seam, cloth and boot. CPU samples at pixel centres."""
from holdout import *
def boundary(mask):
    t=np.pad(mask,1)
    inside=t[1:-1,1:-1]&t[0:-2,1:-1]&t[2:,1:-1]&t[1:-1,:-2]&t[1:-1,2:]
    return np.argwhere(mask&~inside)
def distance(u,v):
    a=boundary(u);b=boundary(v)
    dd=((a[:,None,:]-b[None,:,:])**2).sum(2)
    return np.sqrt(np.r_[dd.min(0),dd.min(1)])
def silhouette(p,s,origin,span):
    q=screenpos(p,s)
    raster=screen.raster(q,T,np.flatnonzero(cloth|shoe),origin,span,0,span)
    return raster[1]>=0
def change():
    shots=[];bounds=[]
    for k in range(590,595):
        s=get(k)
        a=deform(s.m)[0];b=posed(s,d)[0]
        shots.append((k,s,a,b))
        bounds.extend([screenpos(p[vert(cloth|shoe)],s)[:,:2] for p in [a,b]])
    box=np.vstack(bounds);xy=np.floor((box.max(0)+box.min(0))/2.)
    span=int(np.ceil(np.ptp(box,axis=0).max()/2.)+6)*2
    origin=np.r_[xy,0.]
    previous=None;data=[]
    for k,s,a,b in shots:
        D=silhouette(a,s,origin,span);K=silhouette(b,s,origin,span)
        assert not (D|K)[[0,-1]].any() and not (D|K)[:,[0,-1]].any()
        row=dict(step=k,xor=int((D^K).sum()),D_px=int(D.sum()),K_px=int(K.sum()),
            original_vs_key_boundary_p95_max=np.quantile(distance(D,K),[.95,1]).round(3).tolist())
        if previous is not None:
            row.update(D_step_boundary_p95_max=np.quantile(distance(D,previous[0]),[.95,1]).round(3).tolist(),
                K_step_boundary_p95_max=np.quantile(distance(K,previous[1]),[.95,1]).round(3).tolist())
        previous=D,K
        data.append(row)
        print(row,flush=True)
    return dict(pack=PACK_SHA,center=origin.tolist(),size=span,samples=data)
if __name__=='__main__':Path('screen_motion.json').write_text(json.dumps(change(),indent=1),'utf8')

