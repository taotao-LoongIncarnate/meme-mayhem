"""Local comparison only. Read the same vertices and PBR values for both rows."""
from profile04 import *
assert side in ('L','R')
dst.mkdir(exist_ok=True)
V=(np.array(g.v)-g.C)@np.linalg.inv(g.M).T
sections=[]
for i in range(4):
    rings=np.array([f[3] for f,k in zip(g.f,g.tag) if len(f)==4 and k==i+1]).reshape(-1,20)
    c=V[rings].mean(1)
    w=unit(V[rings[20,7]]+V[rings[20,8]]-V[rings[20,17]]-V[rings[20,18]])
    d=unit(c[22]-c[18]);h=unit(np.cross(d,w));w=unit(np.cross(h,d))
    sections.append((g.C+g.M@c[20],g.M@w,g.M@h,g.M@d))
    for k in range(16,26):
        pts=V[rings[k]].copy()
        x=unit(pts[7]+pts[8]-pts[17]-pts[18])
        ax=unit(c[k+1]-c[k-1]);y=unit(np.cross(ax,x));ax=unit(np.cross(x,y))
        # Roll the lateral nail folds around the terminal pad, taper both corners.
        end=bell(k-18,1.05);tip=bell(k-22,1.12)
        for j in range(9,17):
            a=(j-12.5)/2.5
            lateral=abs(a)
            weight=1 if lateral<=1 else .31
            shift=weight*(.31*bell(k-20,2.65)+.63*end+.50*tip)
            pts[j]+=x*a*shift+y*(.60*shift*min(lateral,1)**2-.065*weight*bell(k-20,2))
            pts[j]+=ax*(.34*end-.34*tip)*min(lateral,1)**2*weight
        V[rings[k]]=pts
if not L:
    ids=np.unique([j for f,k in zip(g.f,g.tag) if k==0 for j in f])
    x,y,z=V[ids].T
    back=s((y-.7)/3.85);front=s((-y-.05)/3.9)
    for i,bone in enumerate(g.kn):
        lane=x-bone
        along=z-14-g.rise[i]
        # Reduce round apex, move volume toward the metacarpal side.
        V[ids,1]+=back*(-[1.42,1.08,1.72,1.91][i]*bell(lane,3.55)*bell(along,3.35)
           +[.76,.87,.54,.23][i]*bell(lane-.115*along,3.06)*bell(along+4.8,5.4))
        V[ids,2]+=back*[.35,.71,-.26,-.79][i]*bell(lane,4.85)*bell(along,4.5)
    V[ids,1]+=front*(1.02*bell(z-11+.22*x,3.5)*bell(x,15)
                 +.94*bell(z-12-.11*x,4.38)*bell(x,18)
                 -.85*bell(x+11.4,5.72)*bell(z-13,5.2)
                 -1.07*bell(x+3,5.2)*bell(z-14.2,5.05)
                 -.84*bell(x-9.8,6.4)*bell(z-8.6,5.7)
                 -.42*bell(z-6+.28*x,2.55)*bell(x,15))
g.v=list(g.C+V@g.M.T)
q=p.copy();q[-len(base):]+=subdiv(g)[0]-base
if L:
    ids=np.flatnonzero((p[:,0]>120)&(abs(p[:,2]-587)<11))
    z=p[ids,2]-581
    u=p[ids,:2]-np.column_stack([146.4+.354*z,80.09-.117*z]);u/=np.linalg.norm(u,axis=1)[:,None]
    # Ease local slope discontinuity at the ulnar rim without changing the wrist station.
    gain=s((u[:,0]+.09)/.94)
    q[ids,:2]+=u*((-.54*bell(z-4.47,3.58)+.66*bell(z-10.4,3.68))*gain*s((z+5)/3)*s((17-z)/3))[:,None]
distance=np.linalg.norm(q-p,axis=1)
active=distance>1.e-7
affected=active[t].any(1)
def normal(P,F):
    A,B_,C=P[F].transpose(1,0,2)
    area=np.cross(B_-A,C-A)
    return area/np.linalg.norm(area,axis=1)[:,None]
turn=(normal(p,t[affected])*normal(q,t[affected])).sum(1)
print(side,len(turn),float(turn.min()),distance.max(),flush=True)
assert np.isfinite(turn).all() and turn.min()>0
# Match both sides to the same angle-weighted calculation in the changed neighbourhood.
def recalc(P):
    mask=np.zeros(len(P),bool);mask[t[affected]]=True
    f=t[mask[t].any(1)]
    no=normal(P,f);out=n.copy();out[mask]=0
    for j in range(3):
        a,b,c=P[np.roll(f,j,1)].transpose(1,0,2)
        angle=np.arctan2(np.linalg.norm(np.cross(b-a,c-a),axis=1),((b-a)*(c-a)).sum(1))
        np.add.at(out,np.roll(f,j,1)[:,0],no*angle[:,None])
    out[mask]/=np.linalg.norm(out[mask],axis=1)[:,None]
    out[~mask]=n[~mask]
    return out
W=404;H=430;N=W*H
def lit(n,mat):
    m=mat['pbrMetallicRoughness']
    rgb=np.array(m['baseColorFactor'][:3],np.float32)
    assert m.get('metallicFactor',1)==0
    r=m['roughnessFactor'];a2=r**4;k=(r+1)**2/8
    v=np.array([0.,0.,1.],'f4');nv=np.clip(n[:,2],.01,1)
    color=rgb[None,:]*(.36+.20*n[:,1:2])
    for direction,power in [([-.55,.72,.52],3.0),([.83,.19,.44],1.0),([.55,.64,-.56],2.6)]:
        l=np.array(direction,'f4');l/=np.linalg.norm(l);h=l+v;h/=np.linalg.norm(h)
        nl=np.clip(n@l,0,1);nh=np.clip(n@h,0,1);F=.04+.96*(1-h[2])**5
        GGX=a2/(np.pi*(nh*nh*(a2-1)+1)**2)
        vis=.25/((nv*(1-k)+k)*(nl*(1-k)+k))
        color+=power*nl[:,None]*(rgb/np.pi+(F*GGX*vis)[:,None])
    return color
def photo(P,normals,deg,target,span):
    depth=np.full(N,-1.e8,'f4')
    output=np.zeros((N,3),'f4');output[:]=[.038,.047,.060]
    a=np.radians(deg);cs,sn=np.cos(a),np.sin(a)
    R=np.array([[cs,0,sn],[0,1,0],[-sn,0,cs]],'f4')

    target=np.array(target,'f4');scale=H/span
    pos=(P[:,[0,2,1]]*[1,1,-1]*.00238).astype('f4')
    nrm=(normals[:,[0,2,1]]*[1,1,-1]).astype('f4')
    for j,color in enumerate(mats):
        faces=triangles[ma==j]
        for step in range(0,len(faces),768):
            t=faces[step:step+768]
            t=t[(((pos[:,1]>1.33)&(pos[:,0]>.285) if L else pos[:,1]<1.20)[t]).any(1)]
            if len(t)==0:continue
            sub,g=np.unique(t,return_inverse=True);t=g.reshape(-1,3)
            pts=(pos[sub]/.00238-target)@R
            normal=nrm[sub]@R
            pts*=np.array([scale,-scale,1],'f4');pts+=np.array([W*.5-.5,H*.5-.5,0],'f4')
            tri=pts[t];xmin,ymin,_=np.maximum(0,np.ceil(tri.min(1)).astype('i4')).T
            xmax,ymax,_=np.minimum([W-1,H-1,2000],np.floor(tri.max(1)).astype('i4')).T
            dx=np.maximum(0,xmax-xmin+1);dy=np.maximum(0,ymax-ymin+1)
            count=dx*dy;idx=np.repeat(np.arange(len(t)),count)
            local=np.arange(len(idx))-np.repeat(np.cumsum(count)-count,count)
            px=xmin[idx]+local%dx[idx];py=ymin[idx]+local//dx[idx]
            u=tri[:,1]-tri[:,0];v=tri[:,2]-tri[:,0]
            det=(u[:,0]*v[:,1]-u[:,1]*v[:,0])[idx];ok=np.abs(det)>1.e-8
            det[~ok]=1
            x=px-tri[idx,0,0];y=py-tri[idx,0,1]
            b=(x*v[idx,1]-y*v[idx,0])/det;c=(y*u[idx,0]-x*u[idx,1])/det
            ok&=(b>=-1e-6)&(c>=-1e-6)&(b+c<=1.000001)
            if not ok.any():continue
            pix=(py*W+px)[ok];idx=idx[ok]
            weights=np.stack([1-b-c,b,c],1)[ok].astype('f4')
            d=(tri[idx,:,2]*weights).sum(1)
            np.maximum.at(depth,pix,d)
            visible=depth[pix]==d
            nn=(normal[t[idx[visible]]]*weights[visible,:,None]).sum(1)
            nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],.000001)
            output[pix[visible]]=lit(nn,color)
    return ((np.clip(output*1.95,0,1)**(1/2.2))*255).astype('uint8').reshape(H,W,3)

triangles=t
grid=np.empty((H*2,W*3,3),'u1')
angles=[(14,[155,617,-70],101),(-28,[151,633,-56],50),(90,[154,589,-79],52)] if L else [(10,[-155,444,111],112),(14,[-160,440,111],62),(156,[-160,445,111],65)]
for row,xyz in enumerate((p,q)):
    N1=recalc(xyz)
    for col,angle in enumerate(angles):grid[row*H:(row+1)*H,col*W:(col+1)*W]=photo(xyz,N1,*angle)
assert all(np.ptp(c)>50 for r in np.split(grid,2) for c in np.split(r,3,1))
Image.fromarray(grid).save(dst/f'trial_{side}.png')

# Plane/triangle intersections only. No fill or reconstructed surfaces.
def cut(X,select,O,U,V,W):
    sub=t[select];dist=(X-O)@W
    keep=(dist[sub].min(1)<0)&(dist[sub].max(1)>=0)
    f=sub[keep];a=f.ravel();b=np.roll(f,-1,1).ravel()
    m=(dist[a]<0)!=(dist[b]<0)
    a=a[m];b=b[m]
    xyz=X[a]+(X[b]-X[a])*(dist[a]/(dist[a]-dist[b]))[:,None]
    return ((xyz-O)@np.stack((U,V)).T).reshape(-1,2,2),ma[select][keep]
canvas=Image.new('RGB',(1440,905),'#16212d')
draw=ImageDraw.Draw(canvas)
stats=dict(source=sha,side=side,affected_faces=int(affected.sum()),max_delta_mm=float(distance.max()*2.38),min_before_after_normal_dot=float(turn.min()),nail_width_over_digit=[],model_written=False)
def trace(seg,m,cx,cy,scale,test):
    lines=(seg*[scale,-scale]+[cx,cy]).round().astype(int)
    for a,j in zip(lines,m):
        draw.line(tuple(a.ravel().tolist()),(('#7d91b0','#ff9c49'),('#5ae4d5','#ffe9a8'))[test][int(j)],width=3 if test else 5)
for i,(o,u,v,w) in enumerate(sections):
    rate=[]
    for col,P in enumerate((p,q)):
        seg,m=cut(P,lab==i+1,o,u,v,w)
        local=np.linalg.norm(seg,axis=2).max(1)<5.4
        seg,m=seg[local],m[local]
        trace(seg,m,180+i*360,185,38,col)
        rate.append(round(float(np.ptp(seg[m==1,:,0])/np.ptp(seg[:,:,0])),4))
    stats['nail_width_over_digit'].append(rate)
    draw.text((142+i*360,355),'%0.1f%%   /   %0.1f%%'%(100*rate[0],100*rate[1]),fill='#d8e5fe')
if L:
    for j,angle in enumerate((0,36)):
        a=np.radians(angle);axis=np.array([.354,-.117,1]);u=np.array([np.cos(a),np.sin(a),0]);w=unit(np.cross(axis,u))
        for col,P in enumerate((p,q)):
            seg,m=cut(P,(p[t[:,0],0]>120),np.array([146.4,80.09,581]),u,np.array([0,0,1]),w)
            seg[:,:,0]-=seg[:,:,1]*(axis@u)
            # Horizontal coordinate is distance from the slanted forearm axis.
            sel=(seg[:,0,0]>4)&(seg[:,0,1]>-6)&(seg[:,0,1]<16)
            trace(seg[sel],m[sel],j*720+80,745,22,col)
else:
    for j,station in enumerate((10.2,14.1)):
        for col,P in enumerate((p,q)):
            seg,m=cut(P,(lab>=0)&(lab<5),g.C+g.M[:,2]*station,*g.M.T)
            trace(seg,m,360+720*j,648,15,col)
canvas.save(dst/f'contour_{side}.png')
(dst/f'trial_{side}.json').write_text(json.dumps(stats,indent=2),'utf8')
print(stats)
