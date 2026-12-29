"""One side only, stream existing GLB. In-memory differential over the same indexed surface."""
"""One hand, one GLB at a time. Small CPU material check. No Blender, attachments or jobs."""
import numpy as np,json,struct,mmap,sys,math
from pathlib import Path
from PIL import Image
B=Path(__file__).resolve().parent;D=B/'wrist/closeup'

import hashlib
from PIL import ImageDraw
from fingers import Form,subdiv,s,bell,unit
side='R';assert side in ('L','R')
L=side=='L';dst=D/'studies'
with (D/'Bolt.glb').open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
assert sha==json.loads((D/'closeup.json').read_text())['glb'] and sha.startswith('774728c7')
from fingers import Form,subdiv,s,bell,unit
def detail(g):
    # Shape the separate cage rows before subdivision. No weld or displacement texture.
    L=g.left
    v=(np.array(g.v)-g.C)@np.linalg.inv(g.M).T
    palm=np.unique(np.array([q for q,k in zip(g.f,g.tag) if k==0]))
    x,y,z=v[palm].T
    inner=s((-y-.15)/4.8);outer=s((y-1)/5)
    y+=inner*(2.19*bell(x-2,7.2)*bell(z-1,10)
         -1.64*bell(x+10+.4*z,6.8)*bell(z+6,9.4)
         -1.3*bell(x-12+.24*z,5.9)*bell(z+5,13)
         +.92*bell(z-6+.28*x,1.78)*bell(x,15.4)
         -.64*bell(z-11+.22*x,3.1)*bell(x,17)
         +.80*bell(x+3+.33*z,1.7)*bell(z+5,8))
    for i,bone in enumerate(g.kn):
        y+=outer*(1.22*bell(x-bone,3.3)*bell(z-14-g.rise[i],3.05)
                   +.49*bell(x-bone*(.79+.013*z),1.44)*bell(z-5,9.5))
    v[palm,1]=y
    for finger in range(1,6):
        faces=[q for q,k in zip(g.f,g.tag) if k==finger]
        rings=np.array([q[3] for q in faces if len(q)==4]).reshape(-1,20)
        tip=faces[-1][-1];i=finger-1
        guide=np.array(g.guides[finger])
        thumb=i==4
        T=np.array([2,4,6,9,12,14,15.5,17,18.5,20,22,24.5,26,27.5,29,30.5,32,33,33.6,34.3,36,38.5,39.8,40.5,41.1,41.75,42.4,42.85]) if not thumb else np.linspace(0,42.85,len(rings))
        for j,(indices,k,center) in enumerate(zip(rings,T,guide)):
            pts=v[indices].copy()
            if thumb and j<5:
                # The carpometacarpal root descends along the thenar pad.
                pts[:,1]-=.98*bell(j-1.6,2)*bell(pts[:,0]+18,8)*s(-pts[:,1]/6)
                v[indices]=pts
                continue
            a=unit(pts[7]+pts[8]-pts[17]-pts[18])
            b=unit(pts[12]+pts[13]-pts[2]-pts[3])
            b=unit(b-np.dot(a,b)*a)
            X=(pts-center)@a;Y=(pts-center)@b
            if not thumb:
                P=bell(k-16.4,2.7);D=bell(k-29.4,2.25)
                # Broader PIP and DIP, flatter shaft facets, narrowing terminal phalanx.
                sx=1-.078*bell(k-10.6,3)+.027*P-.069*bell(k-24.6,3.6)+.042*D-.123*s((k-30)/9)
                off=.56*P+.52*D-.38*bell(k-23.5,3.8)-.39*bell(k-11,2.8)
                depth=1-.13*bell(k-13,3.7)+.056*P-.113*bell(k-25.8,3)+.067*D-.119*s((k-29)/10)
                pad=.53*bell(k-8.5,3.3)+.52*bell(k-22.7,2.95)+.59*bell(k-37,3.25)
                pad-=.36*bell(k-18,1.34)+.31*bell(k-31.5,1.22)
                shift=np.zeros(3)
                if L:
                    # Asymmetric curl. Distal little finger comes inward with the palm arch.
                    shift[0]=[-.06,-.22,-.63,-1.43][i]*s((k-15)/27)
                    shift[1]=[-1.25,-.21,.15,.52][i]*s((k-21)/22)
                    shift[2]=[1.46,.34,-.37,-1.1][i]*s((k-20)/22)
                    shift[2]+=.48*bell(k-16.2,3.1)
                    shift[1]-=.59*bell(k-29.4,3.24)
                else:
                    shift[0]=[-.62,0.,.08,-.55][i]*s((k-20)/22)
                    shift[1]=[.12,.26,-.02,-.33][i]*s((k-16)/20)
                shift*=s(k/5.)
            else:
                P=bell(j-8.6,1.25)
                sx=1+.08*bell(j-5,1.8)+.04*P-.084*s((j-9)/5)
                off=.46*P-.18*bell(j-11,1.4);pad=.36*bell(j-14,2.5)
                depth=1+.10*bell(j-5,1.8)+.08*P-.091*s((j-10)/5)
                shift=np.array([.55,-.55,-1.04])*s((j-10)/8) if L else np.zeros(3)
            dy=Y*(depth-1)+off*s((Y+.45)/2.5)-pad*s(-Y/2.75)
            # Delicate raised plate; shoulders run around the nail rather than across it.
            amount=bell(k-37.6,3.8) if not thumb else bell(j-13.7,2.45)
            dy+=amount*s(Y/2.5)*(.135*bell(X,1.7)-.18*bell(abs(X)-2.7,.73))
            weight=.76 if L or thumb else .48
            v[indices]=pts+weight*(np.outer(X*(sx-1),a)+np.outer(dy,b))+shift
        v[tip]+=shift
    g.v=list(g.C+v@g.M.T)
    return g

def arm():
    with np.load(B/'study'/('arm_'+side+'.npz'),allow_pickle=False) as data:
        it,ma,lab=data['t'],data['a'],data['l']
        p=np.full(data['p'].shape,np.nan);normal=p.copy()
    t=np.empty_like(it);mats=[]
    filename=D/'Bolt.glb'
    with filename.open('rb') as file:
        stream=mmap.mmap(file.fileno(),0,access=mmap.ACCESS_READ)
        size=struct.unpack_from('<I',stream,12)[0];doc=json.loads(stream[20:20+size])
        def arr(i):
            ac=doc['accessors'][i];view=doc['bufferViews'][ac['bufferView']]
            return np.ndarray((ac['count'],3) if ac['type']=='VEC3' else (ac['count']//3,3),{5123:'<u2',5125:'<u4',5126:'<f4'}[ac['componentType']],stream,28+size+view.get('byteOffset',0)+ac.get('byteOffset',0))

        assert not doc.get('animations') and not doc.get('skins')
        node=next(o for o in doc['nodes'] if o['name'][:2]==('17' if L else '15'))
        for j,pr in enumerate(doc['meshes'][node['mesh']]['primitives']):
            ids=np.unique(it[ma==j])
            p[ids]=arr(pr['attributes']['POSITION'])
            normal[ids]=arr(pr['attributes']['NORMAL'])
            t[ma==j]=ids[arr(pr['indices'])]
            mats.append(doc['materials'][pr['material']])
        assert np.isfinite(p).all()
    return p[:,[0,2,1]]*[1,-1,1]/.00238,normal[:,[0,2,1]]*[1,-1,1],t,ma,lab,mats
p,n,t,ma,lab,mats=arm()
g=Form(L);g.palm();detail(g);base=subdiv(g)[0]
def soften(p):
    # Source coordinates. Apply offsets only in the local transverse and dorsal directions.
    g=Form(False);g.palm();detail(g)
    before=subdiv(g)[0]
    v=(np.asarray(g.v)-g.C)@np.linalg.inv(g.M).T
    # Target lateral silhouettes at existing segment stations, in index-finger units.
    W=np.array([[8.64,8.78,8.85,8.81,8.60,8.34,8.17,8.01,7.92,7.98,7.94,7.74],
                [8.66,8.77,8.83,8.78,8.57,8.36,8.23,8.02,7.96,7.98,7.94,7.72],
                [8.62,8.72,8.86,8.82,8.54,8.29,8.12,7.97,7.90,8.01,8.00,7.72],
                [8.59,8.70,8.81,8.72,8.54,8.33,8.18,8.02,7.92,7.92,7.84,7.61]])
    # Lightly tapered volar sweep between the two wider digital pads.
    P=[4.62,4.53,4.44,4.38,4.37,4.43,4.51,4.38,4.19,4.05,3.94,3.81]
    for i in range(4):
        rings=np.array([f[3] for f,k in zip(g.f,g.tag) if len(f)==4 and k==i+1]).reshape(-1,20)
        guide=np.array(g.guides[i+1]);size=[1,1,.944,.85][i]
        for k in range(5,16):
            ids=rings[k];pts=v[ids].copy();origin=guide[k]
            u=unit(pts[7]+pts[8]-pts[17]-pts[18])
            h=unit(pts[12]+pts[13]-pts[2]-pts[3]);h=unit(h-u*np.dot(u,h))
            x=(pts-origin)@u;y=(pts-origin)@h
            target=W[i,k-4]*size
            radius=np.ptp(x)/2
            # Preserve one shoulder more strongly. Vary which side according to the finger.
            delta=(target*.5-radius)*x/radius
            delta*=1+np.array([.31,.18,-.24,-.32])[i]*(x/radius)
            # Ease only palmar bulk. Preserve the dorsal landmark and guide centre.
            palm=s(-y/(3.5*size))
            keep=[.73,.78,.69,.75][i]
            # Retain a low flexor fold oblique to the finger axis, without engraving a line.
            depth=(-P[k-4]*size-y.min())*palm*keep
            depth+=palm*(.118*bell(k-6.2-.42*x/radius,.93)-.07*bell(k-8.55,1.18))*size
            ytrim=(.18*bell(k-9,1.15)+.20*bell(k-12,.98)-.16*bell(k-14,1.15))*s(y/(3.9*size))
            v[ids]=pts+np.outer(delta,u)+np.outer(depth+ytrim,h)
    g.v=list(g.C+v@g.M.T)
    out=p.copy();delta=subdiv(g)[0]-before
    delta[abs(delta)<1.e-8]=0
    assert np.max(np.linalg.norm((p[-len(delta):]-before)[np.any(delta!=0,axis=1)],axis=1))<.09
    out[-len(delta):]+=delta
    return out
q=soften(p)
distance=np.linalg.norm(q-p,axis=1)
active=distance>1.e-7
assert not active[t[(lab<=0)|(lab==5)|(ma==1)]].any()
for i in range(1,5):
    ids=np.unique(t[lab==i])
    root=np.intersect1d(ids,np.unique(t[lab!=i]))
    m=np.zeros(len(p),bool);m[root]=True
    for j in range(8):m[t[m[t].any(1)]]=True
    assert not active[m].any()
    print(i,sum(active[ids]),distance[ids].max()*2.38)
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
W=408;H=408;N=W*H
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
    output=np.zeros((N,3),'f4');output[:]=[.005,.010,.017]
    a=np.radians(deg if type(deg)==int else 0);cs,sn=np.cos(a),np.sin(a)
    R=np.array([[cs,0,sn],[0,1,0],[-sn,0,cs]],'f4')

    if type(deg)!=int:R=np.array(deg,'f4')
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

root=B.parents[1]/'playable/review/v12/tiles/bolt'
views=json.loads((root/'evidence.json').read_text('utf8'))['views']
def cam(k):
    c=views[k];return c['axes'],np.array(c['center'])/.00238,c['span']/.00238
angles=[cam('palm'),cam('angle'),cam('back'),(156,[-163,424,112],72)]
def measure(im,threshold=65):
    out=[]
    for x,cy in [(258,164),(214,148),(172,160),(130,180),(214,100)]:
        r=[]
        for y in (cy-16,cy,cy+16):
            hits=[]
            for row in im[y-2:y+3,:,0]:
                xx=np.flatnonzero(row>threshold)
                runs=[z for z in np.split(xx,np.flatnonzero(np.diff(xx)>1)+1) if len(z)>4]
                hits.append(len(min(runs,key=lambda z:abs(z.mean()-x))))
            r.append(int(np.median(hits)))
        out.append(r)
    return out
def pair():
    grid=np.empty((H*2,W*4,3),'u1')
    for row,xyz in enumerate((p,q)):
        N1=recalc(xyz)
        for col,angle in enumerate(angles):
            a=photo(xyz,N1,*angle)
            if col==0:print(row,measure(a))
            grid[row*H:(row+1)*H,col*W:(col+1)*W]=a
    return grid

D2=D/'knuckle';D2.mkdir(exist_ok=True)
Image.fromarray(pair()).save(D2/'trial_b.png')
