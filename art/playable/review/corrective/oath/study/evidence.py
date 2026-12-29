"""Contact readout on exact original game trajectory. Side/profile and inferred crease diagnostics."""
from support import *
endcord=np.isin(part,[14,15])
cord=endcord|lace
def sample(s,x,n,v='game',size=464):
    full=draw(s,x,n,v,part!=6,size,data=True)[1]
    shoeOnly=draw(s,x,n,v,shoe,size,data=True)[1]
    def tally(m):
        exposed=(shoeOnly>=0)&m[shoeOnly]
        occluded=exposed&(full>=0)&cloth[full]
        return [int(exposed.sum()),int(occluded.sum()),int(exposed.sum()-occluded.sum()),round(100*int(occluded.sum())/max(1,int(exposed.sum())),2)]
    return {tag:tally(m)for tag,m in [('laces_only',lace),('cord_ends',endcord),('all_gold_cord',cord),('eyelets',eyelet),('collar',cuff),('upper',boot)]}
def seam(s,x):
    a=orig[np.unique(welded[T[part==5]])]
    centers=a[X[a,1].argsort()].reshape(23,6)[:17]
    pos=x[centers].mean(1)
    def measure(p):
        diff=unit(np.diff(p,axis=0))
        hinge=np.degrees(np.arccos(np.clip(dot(diff[1:],diff[:-1]),-1,1)))
        return dict(peak_deg=round(float(hinge.max()),3),at_ring=int(hinge.argmax())+1,angles=hinge.round(2).tolist())
    return dict(world=measure(pos),game=measure(screenpos(pos,s)[:,:2]),side=measure(cut(s,pos,np.ones_like(pos),'side')[0][:,:2]))
def ray_origin(x,pts,s,view):
    # Nearest point ahead of each intersection along a unit ray to camera.
    if view=='game':return unit(np.linalg.inv(s.cam)[:3,3]*1000-pts)
    A,K,H,F,up,f,out,ke=axes(s)
    return np.tile(out if view=='side' else unit(out-.86*f+.21*up),(len(pts),1))
def visibility(x,p,s,v,restrict=None):
    if not len(p):return np.array([])
    view=ray_origin(x,p,s,v)
    a,b,c=x[T[(part!=6) if restrict is None else restrict]].transpose(1,0,2)
    u=b-a;w=c-a;norm=np.cross(u,w)
    maxdist=[]
    for q,d in zip(p,view):
        denom=norm@d
        span=(a-q)
        h=dot(norm,span)/np.where(abs(denom)<1.e-10,1.,denom)
        mask=(h>.02)&(abs(denom)>1.e-10)
        relative=q-a[mask]+d*h[mask,None]
        offset=c[mask]-b[mask]
        valid=(dot(np.cross(u[mask],relative),norm[mask])>=-1e-7)&(dot(np.cross(relative,w[mask]),norm[mask])>=-1e-7)&(dot(np.cross(offset,relative-u[mask]),norm[mask])>=-1e-7)
        maxdist.append(np.max(h[mask][valid],initial=0.))
    return np.array(maxdist)
def contact(s,x):
    pairs,pts=intersect(x,trouser,shoe)
    side=np.ptp(X[T[pairs[:,1]],1],1)>.01
    detail={}
    for key,mask in [('shaft',boot),('collar',cuff),('other',~(boot|cuff))]:
        sel=mask[pairs[:,1]]
        wall=side&sel
        tri=T[pairs[wall,1]]
        points=pts[wall]
        data=dict(caps=int((sel&~side).sum()),side=int(wall.sum()))
        if wall.any():
            data['rest_band_mm']=[float(X[tri,1].min()),float(X[tri,1].max())]
            data['visible_hits']={v:int((visibility(x,points,s,v)==0).sum())for v in ['game','side','rear']}
        detail[key]=data
    return detail
def geometry(s,x,n):
    r=metrics(x,n);r['lace_and_end_crossings']=len(intersect(x,cloth,cord|eyelet)[0])
    r['floor_mm']=float(x[vert(shoe),1].min())
    r['cuff']=cuff_angle(x)
    r['seam']=seam(s,x)
    return r
if __name__=='__main__':
    s=get(894)
    for order,pr in [('D',(0,0,0,0)),('A',(.14,.17,.15,0)),('B',(.18,.23,.26,0)),('C',(.14,.17,.15,.06))]:
        j,w=support(*pr)
        x,n=deform(s.m,j=j,w=w)
        print(order,'seam',[(k,p['peak_deg'],p['at_ring'])for k,p in seam(s,x).items()],flush=True)
        print(sample(s,x,n),flush=True)
        if order in ('D','B'):print(contact(s,x),flush=True)

