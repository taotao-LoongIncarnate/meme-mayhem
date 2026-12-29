"""Echo.R: pre-skin corrective. No full model is written."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[key]='1'
from leg import *
def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)
def response(deg):
    return float(smooth((deg-52)/72))
def flexion(deg):
    return float(smooth((deg-101)/19))
def displacement(p,allowed,spacing=.12*np.linalg.norm(A-K)):
    # A designer's low-frequency displacement field, proximal -> distal in metres.
    # 12 azimuthal sectors; center and its two handles, gradual falloffs beyond.
    rings=spacing*np.array([-3.8,-2.5,-1.7,-1,0,1,1.55,2.1,2.6])
    front=np.array([0,4,12,20,24,19,11,3,0])*1e-3
    theta=np.linspace(-np.pi,np.pi,13)
    # Broad front plane with beveled corners. Never inflate the popliteal region.
    cap=np.array([0,0,0,0,.46,.96,1,.96,.46,0,0,0,0])
    wing=np.array([0,0,0,0,-.038,-.029,0,.029,.038,0,0,0,0])
    ctrl=front[:,None,None]*np.stack([wing,np.zeros_like(wing),cap],axis=1)[None,:,:]
    idx=np.flatnonzero(allowed & (p[:,1]>K[1]+rings[0]) & (p[:,1]<K[1]+rings[-1]))
    x,y,z=(p[idx]-K).T
    x-=.087*y
    z+=.22*abs(y)
    a=np.arctan2(x,z)
    # Monotone Hermite interpolation with zero tangents at extrema and pinned ends.
    i=np.searchsorted(rings,y)-1;j=np.searchsorted(theta,a,side='right').clip(1,len(theta)-1)-1
    t=(y-rings[i])/(rings[i+1]-rings[i])
    u=(a-theta[j])/(theta[j+1]-theta[j])
    def cubic(x,values,i,v):
        d=np.diff(values)/np.diff(x)
        grad=np.zeros(len(x))
        same=d[:-1]*d[1:]>0
        grad[1:-1][same]=2*d[:-1][same]*d[1:][same]/(d[:-1][same]+d[1:][same])
        return ((1-smooth(v))*values[i]+smooth(v)*values[i+1]
            +(x[i+1]-x[i])*v*(1-v)*((1-v)*grad[i]-v*grad[i+1]))
    field=np.zeros_like(p)
    amp=cubic(rings,front,i,t)
    field[idx,2]=amp*cubic(theta,cap,j,u)
    field[idx,0]=amp*cubic(theta,wing,j,u)
    return field,dict(rings_mm=(1000*rings).tolist(),angles_deg=np.rad2deg(theta[:-1]).tolist(),offsets_mm=(1000*ctrl[:,:-1]).tolist())
def select(p,q,w,mat,names):
    leg=np.isin(q,[names.index('thigh.R'),names.index('shin.R')])
    return ((w*leg).sum(1)>.45)&(mat=='echo.Canvas')&(p[:,0]<0)&(p[:,1]>.222)&(p[:,1]<.797)
def bake(raw,m,q,w,names):
    # Solve B_i * d_bind = d_art. Anchor to one pose, preserve tangential length.
    idx=np.flatnonzero(np.linalg.norm(raw,axis=1)>1e-10)
    _,_,n,t=geometry(m);side=unit(np.cross(n,t))
    target=raw[idx,2,None]*n+raw[idx,0,None]*side-raw[idx,1,None]*t
    matrix=np.array([m[k] for k in names])[:,:3,:]
    B=np.einsum('ij,ijxy->iyx',w[idx],matrix[q[idx]])
    assert np.linalg.cond(B).max()<3
    out=np.zeros_like(raw)
    out[idx]=np.linalg.solve(B,target[:,:,None])[:,:,0]
    return out
def hinge(p,region,force=.026,width=.075):
    x,h,z=(p-K).T
    # Only the back panel, two opposing smooth ramps. Seam, thigh flap and ankle are pinned.
    rear=smooth((-z-.029)/.067)*smooth((.128-abs(x-.087*h))/.076)
    window=smooth((h+.216)/.092)*smooth((.273-h)/.107)
    sign=np.tanh(h/width)
    y=sign*force*window*rear
    return np.stack([np.zeros_like(h),y,np.zeros_like(h)],axis=-1)*region[:,None]
def cross(a):return np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
def measure(p,b,c,region,tri,center,n):
    mid=region&(abs(p[:,1]-K[1])<.008)
    front=mid&(p[:,2]>K[2]+.085)
    apex=mid&(abs(p[:,0]-K[0])<.036)&(p[:,2]>.12)
    behind=region&(p[:,2]<.005)
    def depth(pts,where):
        return float(np.percentile((pts[where]-center)@n,95))*1000
    # Face-normal sign changes relative to original LBS, not a self-intersection test.
    cb,cc=cross(b[tri]),cross(c[tri]);base=np.linalg.norm(cross(p[tri]),axis=1)
    flips=((cb*cc).sum(1)<0)&(base>1e-10)
    def ratios(v):
        r=np.linalg.norm(cross(v[tri]),axis=1)/np.maximum(base,1e-12)
        return np.round(np.percentile(r[base>1e-10],[5,50,95]),4).tolist()
    return dict(front95_mm=[round(depth(x,front),3) for x in (b,c)],apex95_mm=[round(depth(x,apex),3) for x in (b,c)],
       peak_mm=round(1000*float(np.linalg.norm(c-b,axis=1).max()),3),back_max_mm=round(1000*float(np.linalg.norm((c-b)[behind],axis=1).max()),5),
       flipped=int(flips.sum()),area_p05_p50_p95=[ratios(x) for x in (b,c)])
def evaluate(folder,out,spacing=None):
    p,q,w,f,mat,names,poses=load(folder)
    region=select(p,q,w,mat,names)
    field,ctrl=displacement(p,region,spacing) if spacing is not None else displacement(p,region)
    field=bake(field,poses['recall'],q,w,names)
    rear=bake(hinge(p,region),poses['recall'],q,w,names)
    affected=(np.linalg.norm(field,axis=1)+np.linalg.norm(rear,axis=1))>1e-10
    assert affected.any() and not affected[~region].any()
    tri=f[region[f].all(1)]
    data={'asset':ASSET,'poses':POSES,'changed_vertices':int(affected.sum()),'selection':int(region.sum()),'triangles':len(tri),'tests':{}}
    d=np.r_[np.linspace(0,135,136),np.linspace(134,0,135)]
    values=np.array([response(a) for a in d])
    assert np.max(abs(values-values[::-1]))==0 and values[-1]==0 and np.all(np.diff(values[:136])>=0)
    data['sweep']=dict(count=len(values),max_per_degree=float(np.max(np.abs(np.diff(values)))),residual_mm=float(values[-1]*50))
    data['rest95_mm']=round(float(np.percentile((p[region&(abs(p[:,1]-.484)<.008)&(p[:,2]>K[2]+.085)]-K)[:,2],95))*1000,3)
    for key,m in poses.items():
        angle,knee,n,_=geometry(m)
        val=response(angle)
        b=lbs(p[region],q[region],w[region],names,m)
        c=lbs((p+field*val+rear*flexion(angle))[region],q[region],w[region],names,m)
        B=p.copy();B[region]=b;C=p.copy();C[region]=c
        row=measure(p,B,C,region,tri,knee,n)
        row.update(angle=round(float(angle),3),factor=round(val,5),rear_factor=flexion(angle));data['tests'][key]=row
        print(key,row['angle'],row['factor'],row['front95_mm'],row['flipped'],row['area_p05_p50_p95'])
    print(data['rest95_mm'],data['changed_vertices'],data['sweep'])
    (out/'metrics.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    (out/'cage.json').write_text(json.dumps(ctrl,indent=2),encoding='utf8')
    # Sparse, asset-bound rest-position deltas only. No duplicate player or render geometry.
    np.savez_compressed(out/'knee_R.npz',asset_sha256=ASSET,indices=np.flatnonzero(affected),rest_xyz=p[affected],delta_xyz=field[affected],rear_xyz=rear[affected])
    return p,q,w,f,mat,names,poses,field,rear,region
if __name__=='__main__':
    folder=Path(__file__).resolve().parent
    evaluate(folder,folder)
